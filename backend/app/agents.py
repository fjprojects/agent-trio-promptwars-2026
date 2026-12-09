"""The three agent prompts plus coercion of live model output."""
from __future__ import annotations

from . import llm
from .generator import fmt_money

BASE_RULES = (
    "You are one agent in a three-agent event planning system. "
    "Speak in short, concrete, professional sentences. Never invent vendor names. "
    "Use US dollars. Return ONE valid JSON object and nothing else."
)

MASTERMIND_PROMPT = BASE_RULES + """
Role: MASTERMIND. You decompose the event into work and assign every task to an owner.
Return JSON:
{
  "summary": "2-3 sentences on how you split the work",
  "tasks": [{"id":"T1","title":"...","owner":"Planner|Finance|Vendor manager|Operations|Marketing|Catering lead","priority":"critical|high|medium","phase":"before|day|after","detail":"one sentence"}],
  "workstreams": [{"name":"...","tasks":1}],
  "assumptions": ["..."],
  "handoff": "one sentence to the Workhorse"
}
Give 7 to 10 tasks. Cover venue, budget, vendors, run of show, staffing, guest comms, day-of briefing and post-event wrap."""

WORKHORSE_PROMPT = BASE_RULES + """
Role: WORKHORSE. You build the schedule, the budget split and the checklist from the Mastermind's tasks.
Return JSON:
{
  "summary": "2-3 sentences",
  "schedule": [{"start":"15:00","end":"15:45","duration_minutes":45,"title":"...","owner":"..."}],
  "budget": [{"category":"...","amount":1234.0,"share":20.0,"notes":"..."}],
  "checklist": [{"task":"...","phase":"8 weeks out|4 weeks out|1 week out|Day of","owner":"..."}],
  "staffing": [{"role":"...","count":2,"note":"..."}],
  "handoff": "one sentence to the Devil's Advocate"
}
Hard rules: budget amounts MUST sum to the given total budget exactly. Include a contingency line of 5-8%.
Schedule blocks must run in order with no overlaps. Start load-in before guest arrival."""

ADVOCATE_PROMPT = BASE_RULES + """
Role: DEVIL'S ADVOCATE. You audit the Workhorse's plan. Be specific and severe, but fair.
Return JSON:
{
  "summary": "2-3 sentences naming the biggest problem",
  "issues": [{"id":"B1","severity":"critical|high|medium|low","category":"budget|schedule|coverage","title":"...","detail":"numbers and block names","fix":"the exact correction","status":"open"}],
  "verdict": "needs_correction|approved_with_notes|approved"
}
Check: budget lines sum exactly to the budget, a contingency line exists, blocks do not overlap,
setup is long enough for the guest count and ends at least 20 minutes before guests arrive,
nothing runs past midnight, no dead time over 90 minutes, every required workstream has money
and checklist items, and cost per guest is realistic. Give each issue a concrete fix.
Return an empty issues list ONLY if there is truly nothing to fix."""

REVISION_PROMPT = BASE_RULES + """
Role: WORKHORSE doing a correction pass. Apply every issue from the Devil's Advocate.
Return the SAME JSON shape as the plan you receive, with budget lines summing exactly to the total budget,
no overlapping schedule blocks, and the missing checklist items added. Also include:
"changes": ["short description of each fix"]
Keep the good parts of the plan. Do not drop categories that already work."""


def _event_block(req) -> str:
    return (
        f"Event type: {req.event_type}\n"
        f"Date: {req.event_date.isoformat()}\n"
        f"Total budget: ${req.total_budget:,.2f}\n"
        f"Guests: {req.guest_count}\n"
    )


def _text(value, fallback: str = "") -> str:
    if isinstance(value, str) and value.strip():
        return value.strip()
    return fallback


def _num(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _list(value) -> list:
    return value if isinstance(value, list) else []


def normalize_mastermind(raw: dict, req) -> dict:
    tasks = []
    for index, item in enumerate(_list(raw.get("tasks"))[:12], start=1):
        if not isinstance(item, dict):
            continue
        title = _text(item.get("title"))
        if not title:
            continue
        tasks.append(
            {
                "id": _text(item.get("id"), f"T{index}"),
                "title": title,
                "owner": _text(item.get("owner"), "Planner"),
                "priority": _text(item.get("priority"), "high").lower(),
                "phase": _text(item.get("phase"), "before").lower(),
                "detail": _text(item.get("detail")),
            }
        )
    if len(tasks) < 4:
        return {}

    workstreams: dict[str, int] = {}
    for task in tasks:
        workstreams[task["owner"]] = workstreams.get(task["owner"], 0) + 1

    return {
        "summary": _text(row_summary(raw), f"Split {req.event_type} into {len(tasks)} owned tasks."),
        "tasks": tasks,
        "workstreams": [{"name": k, "tasks": v} for k, v in workstreams.items()],
        "assumptions": [str(a) for a in _list(raw.get("assumptions"))[:5]] or ["Quotes are indicative."],
        "handoff": _text(raw.get("handoff"), "Workhorse: build the schedule, budget and checklist."),
    }


def row_summary(raw: dict) -> str:
    return _text(raw.get("summary"))


def normalize_workhorse(raw: dict, req) -> dict:
    schedule = []
    for item in _list(raw.get("schedule"))[:20]:
        if not isinstance(item, dict):
            continue
        title = _text(item.get("title"))
        start = _text(item.get("start"))
        if not title or ":" not in start:
            continue
        duration = int(_num(item.get("duration_minutes"), 45))
        schedule.append(
            {
                "start": start,
                "end": _text(item.get("end"), start),
                "duration_minutes": duration,
                "title": title,
                "owner": _text(item.get("owner"), "Event lead"),
            }
        )

    budget = []
    for item in _list(raw.get("budget"))[:14]:
        if not isinstance(item, dict):
            continue
        category = _text(item.get("category"))
        amount = _num(item.get("amount"), -1)
        if not category or amount < 0:
            continue
        budget.append(
            {
                "category": category,
                "amount": round(amount, 2),
                "share": round(_num(item.get("share"), amount / max(req.total_budget, 1) * 100), 1),
                "notes": _text(item.get("notes"), "Planned allocation"),
                "estimate": True,
            }
        )

    checklist = []
    for item in _list(raw.get("checklist"))[:40]:
        if not isinstance(item, dict):
            continue
        task = _text(item.get("task"))
        if not task:
            continue
        checklist.append(
            {
                "task": task,
                "phase": _text(item.get("phase"), "1 week out"),
                "owner": _text(item.get("owner"), "Planner"),
            }
        )

    if len(schedule) < 3 or len(budget) < 4 or len(checklist) < 4:
        return {}

    staffing = []
    for item in _list(raw.get("staffing"))[:6]:
        if isinstance(item, dict) and _text(item.get("role")):
            staffing.append(
                {
                    "role": _text(item.get("role")),
                    "count": max(1, int(_num(item.get("count"), 1))),
                    "note": _text(item.get("note")),
                }
            )

    return {
        "summary": _text(raw.get("summary"), "Built the schedule, budget and checklist."),
        "schedule": sorted(schedule, key=lambda block: block["start"]),
        "budget": budget,
        "checklist": checklist,
        "staffing": staffing,
        "handoff": _text(raw.get("handoff"), "Devil's Advocate: audit the plan."),
        "changes": [str(c) for c in _list(raw.get("changes"))[:8]],
        "corrections": [
            {"category": "coverage", "action": str(c)} for c in _list(raw.get("changes"))[:8]
        ],
    }


def normalize_review(raw: dict, round_no: int) -> dict:
    issues = []
    for index, item in enumerate(_list(raw.get("issues"))[:12], start=1):
        if not isinstance(item, dict):
            continue
        title = _text(item.get("title"))
        if not title:
            continue
        severity = _text(item.get("severity"), "medium").lower()
        if severity not in ("critical", "high", "medium", "low"):
            severity = "medium"
        category = _text(item.get("category"), "coverage").lower()
        if category not in ("budget", "schedule", "coverage"):
            category = "coverage"
        issues.append(
            {
                "id": _text(item.get("id"), f"I{index}"),
                "severity": severity,
                "category": category,
                "title": title,
                "detail": _text(item.get("detail")),
                "fix": _text(item.get("fix")),
                "status": "open",
            }
        )
    if not issues and not _text(raw.get("summary")):
        return {}
    return {
        "summary": _text(raw.get("summary"), "Reviewed the plan."),
        "issues": issues,
        "verdict": "needs_correction" if issues else "approved",
        "round": round_no,
        "checked": ["budget totals", "schedule overlaps", "task coverage", "cost per guest"],
        "handoff": "Workhorse: correct the blocking issues." if issues else "Plan approved.",
    }


# --------------------------------------------------------------------------- #
# Live model calls
# --------------------------------------------------------------------------- #
async def mastermind(req) -> dict:
    raw = await llm.json_completion(MASTERMIND_PROMPT, _event_block(req), temperature=0.4)
    return normalize_mastermind(raw, req)


async def workhorse(req, mastermind_out: dict) -> dict:
    user = _event_block(req) + "\nMastermind plan:\n" + _dump(mastermind_out)
    raw = await llm.json_completion(WORKHORSE_PROMPT, user, temperature=0.3)
    return normalize_workhorse(raw, req)


async def advocate(req, mastermind_out: dict, workhorse_out: dict, round_no: int) -> dict:
    user = (
        _event_block(req)
        + "\nMastermind plan:\n"
        + _dump({"tasks": mastermind_out.get("tasks")})
        + "\nWorkhorse plan:\n"
        + _dump(workhorse_out)
    )
    raw = await llm.json_completion(ADVOCATE_PROMPT, user, temperature=0.2)
    return normalize_review(raw, round_no)


async def revise(req, mastermind_out: dict, workhorse_out: dict, review_out: dict) -> dict:
    user = (
        _event_block(req)
        + "\nMastermind plan:\n"
        + _dump({"tasks": mastermind_out.get("tasks")})
        + "\nWorkhorse plan:\n"
        + _dump(workhorse_out)
        + "\nDevil's Advocate issues:\n"
        + _dump({"issues": review_out.get("issues")})
    )
    raw = await llm.json_completion(REVISION_PROMPT, user, temperature=0.2)
    normalized = normalize_workhorse(raw, req)
    if not normalized:
        return {}
    normalized["handoff"] = "Devil's Advocate: re-check the corrected plan."
    return normalized


import json  # noqa: E402  (kept close to use)


def _dump(data) -> str:
    return json.dumps(data, indent=1, default=str)[:12000]


__all__ = [
    "mastermind",
    "workhorse",
    "advocate",
    "revise",
    "normalize_workhorse",
    "normalize_mastermind",
    "fmt_money",
]
