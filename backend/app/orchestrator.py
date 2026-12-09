"""Orchestration: status events, handoffs, audit, repair loop and validation."""
from __future__ import annotations

import asyncio
import time
from datetime import date

from . import agents, generator, llm, validators
from .models import EventRequest
from .presets import preset_for

AGENTS = [
    {
        "id": "mastermind",
        "name": "Mastermind",
        "role": "Decomposition & assignment",
        "tagline": "Breaks the event into owned work",
        "color": "amber",
    },
    {
        "id": "workhorse",
        "name": "Workhorse",
        "role": "Schedule, budget & checklist",
        "tagline": "Builds the plan artifacts",
        "color": "teal",
    },
    {
        "id": "advocate",
        "name": "Devil's Advocate",
        "role": "Validation & risk",
        "tagline": "Audits numbers and timing",
        "color": "rose",
    },
]


def _event_summary(req: EventRequest) -> dict:
    days = (req.event_date - date.today()).days
    return {
        "event_type": req.event_type,
        "event_date": req.event_date.isoformat(),
        "event_date_label": req.event_date.strftime("%a, %b %d %Y"),
        "total_budget": round(req.total_budget, 2),
        "guest_count": req.guest_count,
        "days_until": days,
        "budget_per_guest": round(req.total_budget / max(req.guest_count, 1), 2),
        "preset": preset_for(req.event_type)["label"],
    }


def _status(agent: str, status: str, message: str) -> dict:
    return {"type": "agent_status", "agent": agent, "status": status, "message": message}


def _handoff(source: str, target: str, message: str) -> dict:
    return {"type": "handoff", "from": source, "to": target, "message": message}


def _audit_rows(req, mastermind_out: dict, final_plan: dict, issues: list[dict], corrections: list[dict]) -> list[dict]:
    """Pair each detected issue with the correction that closed it and the re-check result."""
    remaining = validators.review(req, mastermind_out, final_plan, 2)["issues"]
    rows: list[dict] = []
    used: set[int] = set()
    seen: set[tuple[str, str]] = set()

    for issue in issues:
        key = (issue.get("category", ""), issue.get("title", "").lower())
        if key in seen:
            continue
        seen.add(key)
        same_category = [item for item in remaining if item["category"] == issue["category"]]
        exact = [item for item in same_category if item["title"].lower() == issue["title"].lower()]

        correction = None
        for item in corrections:
            if item.get("issue_id") and item["issue_id"] == issue.get("id"):
                correction = item
                break
        if correction is None:
            for item in corrections:
                if item["category"] == issue["category"] and id(item) not in used:
                    correction = item
                    break
        if correction is None:
            # One repair can close several findings in the same category.
            for item in corrections:
                if item["category"] == issue["category"]:
                    correction = item
                    break
        if correction is not None:
            used.add(id(correction))

        if exact:
            status = "open"
        elif correction is not None:
            status = "resolved"
        elif same_category:
            status = "open"
        else:
            status = "cleared"

        rows.append(
            {
                "id": issue.get("id"),
                "severity": issue.get("severity", "medium"),
                "category": issue.get("category", "coverage"),
                "title": issue.get("title", "Issue"),
                "detail": issue.get("detail", ""),
                "fix": issue.get("fix", ""),
                "status": status,
                "correction": correction["action"] if correction else "",
                "before": correction.get("before") if correction else None,
                "after": correction.get("after") if correction else None,
                "verification": (
                    "The re-audit no longer finds this problem."
                    if status in ("resolved", "cleared")
                    else "The re-audit still finds this problem."
                ),
            }
        )

    for item in remaining:
        if any(row["title"].lower() == item["title"].lower() for row in rows):
            continue
        rows.append(
            {
                **item,
                "status": "open",
                "correction": "",
                "before": None,
                "after": None,
                "verification": "Found for the first time on the re-audit.",
            }
        )
    return rows


async def run_pipeline(req: EventRequest, pace: float = 0.0):
    """Yield orchestration events, then the finished plan."""
    started = time.perf_counter()
    preset = preset_for(req.event_type)
    mode = "ai" if llm.ai_enabled() else "demo"
    notes: list[str] = []
    errors: list[str] = []
    injected: list[dict] = []

    async def pause(seconds: float) -> None:
        if pace:
            await asyncio.sleep(seconds)

    yield {
        "type": "run_started",
        "event": _event_summary(req),
        "agents": AGENTS,
        "mode": mode,
        "model": llm.model_name() if mode == "ai" else None,
        "stress_test": req.stress_test,
        "note": (
            "Stress test on: faults are injected into the Workhorse draft, then detected and repaired."
            if req.stress_test
            else (
                "Live AI agents are enabled."
                if mode == "ai"
                else "Demo mode: no API key found, so deterministic planning agents run instead."
            )
        ),
    }
    await pause(0.4)

    # ---- 1. Mastermind ---------------------------------------------------- #
    yield _status("mastermind", "working", f"Reading the brief for {req.guest_count} guests and splitting the work.")
    await pause(0.7)
    mastermind_out: dict = {}
    if mode == "ai":
        try:
            mastermind_out = await agents.mastermind(req)
        except llm.LLMError as exc:
            errors.append(f"Mastermind: {exc}")
    if not mastermind_out:
        if mode == "ai":
            mode = "fallback"
            notes.append("The AI API did not answer. The run continued in fallback demo mode.")
        mastermind_out = generator.mastermind(req, preset)
    yield {"type": "agent_result", "agent": "mastermind", "round": 1, "payload": mastermind_out}
    yield _status(
        "mastermind",
        "done",
        f"{len(mastermind_out['tasks'])} tasks assigned across {len(mastermind_out.get('workstreams', []))} owners.",
    )
    await pause(0.4)
    yield _handoff("mastermind", "workhorse", mastermind_out["handoff"])
    await pause(0.6)

    # ---- 2. Workhorse draft ----------------------------------------------- #
    yield _status("workhorse", "working", "Building the run of show, budget split and checklist.")
    await pause(0.9)
    workhorse_out: dict = {}
    if mode == "ai":
        try:
            workhorse_out = await agents.workhorse(req, mastermind_out)
        except llm.LLMError as exc:
            errors.append(f"Workhorse: {exc}")
    if not workhorse_out:
        if mode == "ai":
            mode = "fallback"
            notes.append("Workhorse fell back to the deterministic planner.")
        workhorse_out = generator.workhorse(req, preset, mastermind_out)
    workhorse_out.setdefault("corrections", [])

    yield {"type": "agent_result", "agent": "workhorse", "round": 1, "payload": workhorse_out}
    yield _status("workhorse", "done", workhorse_out["summary"])

    if req.stress_test:
        workhorse_out, injected = generator.apply_stress(workhorse_out, req, preset)
        yield {"type": "stress_test", "enabled": True, "injected": injected}
        yield _status(
            "workhorse",
            "done",
            f"Draft submitted. Stress test injected {len(injected)} faults: "
            + ", ".join(item["label"].lower() for item in injected)
            + ".",
        )
        await pause(0.5)

    await pause(0.4)
    yield _handoff("workhorse", "advocate", workhorse_out["handoff"])
    await pause(0.6)

    # ---- 3. Devil's Advocate, round 1 ------------------------------------- #
    yield _status(
        "advocate",
        "working",
        "Auditing the real draft: budget totals, setup time, overlaps and task coverage.",
    )
    await pause(0.9)
    review_1: dict = {}
    if mode == "ai":
        try:
            review_1 = await agents.advocate(req, mastermind_out, workhorse_out, 1)
        except llm.LLMError as exc:
            errors.append(f"Devil's Advocate: {exc}")
            review_1 = {}

    deterministic = validators.review(req, mastermind_out, workhorse_out, 1)
    if review_1:
        known = {issue["title"].lower() for issue in review_1.get("issues", [])}
        for issue in deterministic["issues"]:
            if issue["title"].lower() not in known:
                review_1.setdefault("issues", []).append(issue)
    else:
        review_1 = deterministic

    if review_1.get("issues"):
        review_1["verdict"] = "needs_correction"
        review_1["summary"] = (
            f"{len(review_1['issues'])} issue{'s' if len(review_1['issues']) != 1 else ''} found. "
            f"Main problem: {review_1['issues'][0]['title'].lower()}."
        )
    review_1["guardian"] = validators.budget_guardian(req, workhorse_out)

    yield {"type": "agent_result", "agent": "advocate", "round": 1, "payload": review_1}
    yield _status("advocate", "done", review_1["summary"])
    await pause(0.5)

    all_issues = list(review_1.get("issues", []))
    corrections = list(workhorse_out.get("corrections", []))
    resubmitted = bool(all_issues)

    # ---- 4. Repair loop --------------------------------------------------- #
    if resubmitted:
        yield _handoff("advocate", "workhorse", f"Fix {len(all_issues)} issue(s), then re-submit.")
        await pause(0.6)
        yield _status("workhorse", "working", "Applying corrections: budget, schedule and coverage.")
        await pause(0.9)
        revised: dict = {}
        if mode == "ai":
            try:
                revised = await agents.revise(req, mastermind_out, workhorse_out, review_1)
            except llm.LLMError as exc:
                errors.append(f"Revision: {exc}")
        if not revised:
            revised = generator.revise(req, preset, workhorse_out, review_1)

        revised.setdefault("corrections", [])
        post = validators.review(req, mastermind_out, revised, 2)
        if post["issues"]:
            revised = generator.revise(req, preset, revised, post)
            if mode == "ai":
                notes.append("The orchestrator ran a deterministic repair pass on the model output.")

        corrections = revised.get("corrections", [])
        workhorse_out = revised

        yield {"type": "agent_result", "agent": "workhorse", "round": 2, "payload": revised}
        yield _status(
            "workhorse",
            "done",
            f"{len(corrections)} corrections applied. "
            f"Budget now {generator.fmt_money(validators.budget_total(revised))}, "
            f"{len(revised.get('schedule', []))} schedule blocks.",
        )
        await pause(0.4)
        yield _handoff("workhorse", "advocate", "Corrected plan submitted. Please re-check.")
        await pause(0.6)

        yield _status(
            "advocate",
            "working",
            f"Re-checking {len(all_issues)} corrected item(s) against the same rules.",
        )
        await pause(0.9)

    review_2 = validators.review(req, mastermind_out, workhorse_out, 2)
    audit = _audit_rows(req, mastermind_out, workhorse_out, all_issues, corrections)
    blocking = [row for row in audit if row["status"] == "open" and row["severity"] in ("critical", "high")]
    resolved_count = len([row for row in audit if row["status"] in ("resolved", "cleared")])
    open_count = len([row for row in audit if row["status"] == "open"])
    review_out = {
        "summary": (
            f"Final audit: {resolved_count} of {len(audit)} issue(s) closed. "
            + (
                "Budget fits the envelope and the timeline has no conflicts."
                if not blocking
                else f"{len(blocking)} blocking issue(s) remain open."
            )
        ),
        "issues": audit,
        "verdict": "needs_correction" if blocking else "approved",
        "round": 2,
        "checked": review_2.get("checked", []),
        "guardian": validators.budget_guardian(req, workhorse_out),
        "handoff": "Plan approved. Building the final dashboard." if not blocking else "Corrections incomplete.",
    }
    yield {"type": "agent_result", "agent": "advocate", "round": 2, "payload": review_out}
    yield _status("advocate", "done", review_out["summary"])

    # ---- 5. Final validation --------------------------------------------- #
    validation = validators.validate(req, mastermind_out, workhorse_out, review_out)
    risk_report = validators.risks(req)

    elapsed = int((time.perf_counter() - started) * 1000)
    plan = {
        "event": _event_summary(req),
        "mode": mode,
        "model": llm.model_name() if mode == "ai" else None,
        "notes": notes,
        "errors": errors,
        "agents": AGENTS,
        "mastermind": mastermind_out,
        "workhorse": workhorse_out,
        "advocate": review_out,
        "reviews": [review_1, review_out] if resubmitted else [review_out],
        "corrections": corrections,
        "audit": audit,
        "stress_test": {"enabled": req.stress_test, "injected": injected},
        "validation": validation,
        "risks": risk_report,
        "meta": {
            "duration_ms": elapsed,
            "rounds": 2 if resubmitted else 1,
            "issues_raised": len(audit),
            "issues_resolved": resolved_count,
            "issues_open": open_count,
            "corrections": len(corrections),
            "generated_at": date.today().isoformat(),
        },
    }
    yield {"type": "plan_complete", "plan": plan}
