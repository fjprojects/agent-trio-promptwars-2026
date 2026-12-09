"""Deterministic demo planner.

This module produces the same structures the AI agents return, so demo mode and
live mode share one contract. It also backs the per-agent fallback when the model
is unreachable, the stress-test fault injection, and the repair pass.
"""
from __future__ import annotations

from datetime import date

from . import timeline
from .presets import preset_for

ROUND_TO = 25
BUFFER = timeline.GUEST_ARRIVAL_BUFFER

# Lines the planner added on top of the envelope. The Devil's Advocate rejects them.
DISCRETIONARY = ("planning reserve", "premium upgrade")


def money(value: float) -> float:
    return round(float(value) + 0.0, 2)


def fmt_money(value: float) -> str:
    return f"${value:,.0f}"


def _days_until(event_date: date) -> int:
    return (event_date - date.today()).days


def _hhmm(minutes: int) -> str:
    return timeline.to_hhmm(minutes)


def _minutes(hhmm: str) -> int:
    return timeline.to_minutes(hhmm)


# --------------------------------------------------------------------------- #
# Mastermind
# --------------------------------------------------------------------------- #
def mastermind(req, preset: dict) -> dict:
    guests = req.guest_count
    per_guest = req.total_budget / guests
    categories = [line[0] for line in preset["budget"]]
    days = _days_until(req.event_date)

    tasks = [
        {
            "id": "T1",
            "title": f"Lock a {preset['label'].lower()} venue that seats {guests} guests",
            "owner": "Planner",
            "priority": "critical",
            "phase": "before",
            "detail": "Confirm capacity, load-in window, insurance and cancellation terms.",
        },
        {
            "id": "T2",
            "title": "Approve the budget envelope and payment schedule",
            "owner": "Finance",
            "priority": "critical",
            "phase": "before",
            "detail": f"Hold every category inside {fmt_money(req.total_budget)} with deposits due 30 days out.",
        },
        {
            "id": "T3",
            "title": "Select and contract the food and beverage supplier",
            "owner": "Vendor manager",
            "priority": "critical",
            "phase": "before",
            "detail": "Tasting, dietary coverage, staffing ratio and final headcount deadline.",
        },
        {
            "id": "T4",
            "title": f"Build a {preset['label'].lower()} run of show for {guests} guests",
            "owner": "Planner",
            "priority": "high",
            "phase": "before",
            "detail": "Setup window, guest flow, buffer between blocks and a hard end time.",
        },
        {
            "id": "T5",
            "title": "Confirm staffing, volunteers and day-of contacts",
            "owner": "Operations",
            "priority": "high",
            "phase": "day",
            "detail": "One named lead per zone, radio or chat channel, and an escalation path.",
        },
        {
            "id": "T6",
            "title": "Publish the guest communications and RSVP deadline",
            "owner": "Marketing",
            "priority": "medium",
            "phase": "before",
            "detail": "Invitations, directions, dress code and the RSVP cut-off.",
        },
        {
            "id": "T7",
            "title": "Run a final vendor and safety briefing",
            "owner": "Operations",
            "priority": "high",
            "phase": "day",
            "detail": "Access times, power, allergies, emergency exits and cleanup duties.",
        },
        {
            "id": "T8",
            "title": "Settle invoices and capture the post-event review",
            "owner": "Finance",
            "priority": "medium",
            "phase": "after",
            "detail": "Compare actual spend to plan and log vendor performance.",
        },
    ]

    workstreams: dict[str, int] = {}
    for task in tasks:
        workstreams[task["owner"]] = workstreams.get(task["owner"], 0) + 1

    assumptions = [
        f"The event runs for one day on {req.event_date:%B %d, %Y}.",
        f"Budget per guest is {fmt_money(per_guest)} across {len(categories)} categories.",
        "All prices are planning estimates, not live vendor quotes.",
    ]
    if days < 30:
        assumptions.append(f"Only {max(days, 0)} days remain, so vendor choice is limited.")

    return {
        "summary": (
            f"Split a {preset['label'].lower()} for {guests} guests into {len(tasks)} tasks across "
            f"{len(workstreams)} owners, with {len(categories)} budget categories and a single-day run of show."
        ),
        "tasks": tasks,
        "workstreams": [{"name": k, "tasks": v} for k, v in workstreams.items()],
        "assumptions": assumptions,
        "handoff": "Workhorse: turn these tasks into a schedule, a budget split and a checklist.",
    }


# --------------------------------------------------------------------------- #
# Workhorse (first draft)
# --------------------------------------------------------------------------- #
def _planning_reserve(total: float) -> float:
    return money(round((total * 0.02) / ROUND_TO) * ROUND_TO)


def workhorse(req, preset: dict, mastermind_out: dict) -> dict:
    total = req.total_budget
    guests = req.guest_count
    start_hour = preset["start_hour"]

    budget = []
    for name, weight, note in preset["budget"]:
        raw = total * weight / 100.0
        amount = max(ROUND_TO, round(raw / ROUND_TO) * ROUND_TO)
        budget.append(
            {
                "category": name,
                "amount": money(amount),
                "share": weight,
                "notes": note,
                "estimate": True,
            }
        )
    # A planner buffer above the envelope. The Devil's Advocate must reject it.
    budget.append(
        {
            "category": "Planning reserve",
            "amount": _planning_reserve(total),
            "share": 2,
            "notes": "Unassigned buffer for price changes and small additions",
            "estimate": True,
        }
    )

    setup_minutes = timeline.required_setup_minutes(guests, preset.get("heavy_setup"))
    base_minutes = start_hour * 60
    setup_start = ((base_minutes - setup_minutes - BUFFER) // 15) * 15
    schedule = [
        {
            "start": _hhmm(setup_start),
            "end": _hhmm(setup_start + setup_minutes),
            "duration_minutes": setup_minutes,
            "title": "Vendor load-in and setup",
            "owner": "Vendor manager",
        }
    ]
    for offset, duration, title, owner in preset["schedule"]:
        schedule.append(
            {
                "start": _hhmm(base_minutes + offset),
                "end": _hhmm(base_minutes + offset + duration),
                "duration_minutes": duration,
                "title": title,
                "owner": owner,
            }
        )

    checklist = []
    for phase, items in preset["checklist"].items():
        for item in items:
            checklist.append({"task": item, "phase": phase, "owner": "Planner"})
    if guests >= 40:
        checklist.append(
            {
                "task": "Collect dietary, allergy and accessibility needs from every guest",
                "phase": "1 week out",
                "owner": "Vendor manager",
            }
        )
    checklist.append(
        {
            "task": "Confirm the final headcount in writing with catering",
            "phase": "1 week out",
            "owner": "Vendor manager",
        }
    )

    allocated = sum(line["amount"] for line in budget)
    return {
        "summary": (
            f"Built a {len(schedule)}-block run of show from {schedule[0]['start']} to "
            f"{schedule[-1]['end']} and split {fmt_money(allocated)} across "
            f"{len(budget)} budget lines for {guests} guests."
        ),
        "schedule": schedule,
        "budget": budget,
        "checklist": checklist,
        "staffing": _staffing(guests),
        "corrections": [],
        "handoff": "Devil's Advocate: check the totals, the timeline and the task coverage.",
    }


def _staffing(guests: int) -> list[dict]:
    servers = max(2, round(guests / 12))
    return [
        {"role": "Event lead", "count": 1, "note": "Owns the run of show and vendor calls"},
        {"role": "Server / host", "count": servers, "note": "One per 12 guests at a seated event"},
        {"role": "Setup crew", "count": max(2, round(guests / 40)), "note": "Load-in, styling and teardown"},
    ]


# --------------------------------------------------------------------------- #
# Stress test: inject two real faults on purpose
# --------------------------------------------------------------------------- #
def apply_stress(draft: dict, req, preset: dict) -> tuple[dict, list[dict]]:
    plan = {
        **draft,
        "budget": [dict(line) for line in draft.get("budget", [])],
        "schedule": [dict(block) for block in draft.get("schedule", [])],
        "checklist": [dict(item) for item in draft.get("checklist", [])],
        "corrections": list(draft.get("corrections", [])),
    }
    injected: list[dict] = []

    extra = max(ROUND_TO, round((req.total_budget * 0.08) / ROUND_TO) * ROUND_TO)
    plan["budget"].append(
        {
            "category": "Premium upgrade package",
            "amount": money(extra),
            "share": 8,
            "notes": "Vendor upsell: upgraded lighting, florals and furniture",
            "estimate": True,
        }
    )
    over = sum(line["amount"] for line in plan["budget"]) - req.total_budget
    injected.append(
        {
            "fault": "budget_overrun",
            "label": "Budget overrun",
            "detail": (
                f"A premium upgrade line adds {fmt_money(extra)} on top of the envelope. "
                f"Allocations now total {fmt_money(req.total_budget + over)}, which is {fmt_money(over)} over."
            ),
        }
    )

    setup = timeline.find_setup(plan["schedule"])
    if setup:
        required = timeline.required_setup_minutes(req.guest_count, preset.get("heavy_setup"))
        first = timeline.first_guest_block(plan["schedule"])
        first_start = _minutes(first["start"]) if first else _minutes(setup["start"]) + 60
        before = f"{setup['start']}-{setup['end']} ({setup['duration_minutes']} min)"
        setup["duration_minutes"] = 25
        setup["start"] = _hhmm(first_start - 15)
        setup["end"] = _hhmm(first_start - 15 + 25)
        injected.append(
            {
                "fault": "schedule_conflict",
                "label": "Schedule conflict",
                "detail": (
                    f"Vendor load-in was cut to 25 minutes (about {required} are needed) and pushed to "
                    f"{setup['start']}-{setup['end']}. It overlaps "
                    f"'{first['title'] if first else 'the first guest block'}' and leaves no turnaround. "
                    f"Was {before}."
                ),
            }
        )
        timeline.cleanup_blocks(plan["schedule"])

    dietary = [
        item
        for item in plan["checklist"]
        if any(word in item["task"].lower() for word in ("dietary", "allerg"))
    ]
    if dietary:
        dropped = dietary[0]["task"]
        plan["checklist"] = [item for item in plan["checklist"] if item is not dietary[0]]
        injected.append(
            {
                "fault": "missing_task",
                "label": "Missing task",
                "detail": f"The checklist lost this item: '{dropped}'.",
            }
        )

    plan["stressed"] = True
    return plan, injected


# --------------------------------------------------------------------------- #
# Repair pass (deterministic, runs in demo and live mode)
# --------------------------------------------------------------------------- #
def _is_discretionary(line: dict) -> bool:
    name = str(line.get("category", "")).strip().lower()
    return any(marker in name for marker in DISCRETIONARY)


def _overlap_minutes(schedule: list[dict]) -> int:
    total = 0
    ordered = sorted(schedule, key=lambda block: _minutes(block.get("start", "00:00")))
    for index in range(1, len(ordered)):
        previous_end = _minutes(ordered[index - 1]["start"]) + int(ordered[index - 1]["duration_minutes"])
        total += max(0, previous_end - _minutes(ordered[index]["start"]))
    return total


def _rebalance(budget: list[dict], target: float) -> tuple[list[dict], float]:
    """Scale every line so the total hits the target, then absorb the rounding cent."""
    lines = [line for line in budget if not _is_discretionary(line)]
    if not lines:
        return budget, 0.0

    current = sum(line["amount"] for line in lines)
    if current <= 0:
        return budget, 0.0

    factor = target / current
    for line in lines:
        line["amount"] = money(round(line["amount"] * factor))
        line["share"] = round(line["amount"] / target * 100, 1)

    diff = money(target - sum(line["amount"] for line in lines))
    if abs(diff) >= 0.01:
        biggest = max(lines, key=lambda line: line["amount"])
        biggest["amount"] = money(biggest["amount"] + diff)
        biggest["share"] = round(biggest["amount"] / target * 100, 1)

    return lines, money(current - target)


def rebalance(budget: list[dict], target: float) -> tuple[list[dict], float]:
    return _rebalance(budget, target)


def _repair_schedule(schedule: list[dict], guests: int, heavy_setup: bool) -> list[dict]:
    corrections = []
    if not schedule:
        return corrections

    timeline.cleanup_blocks(schedule)
    required = timeline.required_setup_minutes(guests, heavy_setup)
    setup = timeline.find_setup(schedule)
    first = timeline.first_guest_block(schedule)

    if setup and first:
        setup_end = _minutes(setup["start"]) + int(setup["duration_minutes"])
        first_start = _minutes(first["start"])
        short_window = int(setup["duration_minutes"]) < required
        tight_buffer = first_start - setup_end < timeline.MIN_SETUP_BUFFER

        if short_window or tight_buffer:
            before = f"{setup['start']}-{setup['end']} ({setup['duration_minutes']} min)"
            target_start = first_start - BUFFER - required
            target_start = (target_start // 15) * 15
            setup["duration_minutes"] = required
            setup["start"] = _hhmm(target_start)
            timeline.cleanup_blocks(schedule)
            corrections.append(
                {
                    "category": "schedule",
                    "target": setup["title"],
                    "action": (
                        f"Moved vendor load-in to {setup['start']}-{setup['end']} "
                        f"({required} min) so setup ends {BUFFER} min before guests arrive."
                    ),
                    "before": before,
                    "after": f"{setup['start']}-{setup['end']} ({required} min)",
                }
            )

    # Cascade any remaining overlaps forward.
    ordered = sorted(schedule, key=lambda block: _minutes(block.get("start", "00:00")))
    for index in range(1, len(ordered)):
        previous = ordered[index - 1]
        block = ordered[index]
        previous_end = _minutes(previous["start"]) + int(previous["duration_minutes"])
        start = _minutes(block["start"])
        if start < previous_end:
            shift = previous_end - start
            before = f"{block['start']}-{block['end']}"
            block["start"] = _hhmm(start + shift)
            timeline.cleanup_blocks(schedule)
            corrections.append(
                {
                    "category": "schedule",
                    "target": block["title"],
                    "action": f"Moved '{block['title']}' {shift} min later so it starts after the block before it.",
                    "before": before,
                    "after": f"{block['start']}-{block['end']}",
                }
            )
    return corrections


def revise(req, preset: dict, workhorse_out: dict, review: dict) -> dict:
    draft = {
        **workhorse_out,
        "budget": [dict(line) for line in workhorse_out.get("budget", [])],
        "schedule": [dict(block) for block in workhorse_out.get("schedule", [])],
        "checklist": [dict(item) for item in workhorse_out.get("checklist", [])],
        "corrections": list(workhorse_out.get("corrections", [])),
    }
    corrections: list[dict] = list(draft["corrections"])
    issues = review.get("issues", [])

    # 1. Budget: drop the extra lines the planner invented, then fit the envelope.
    before_total = sum(line["amount"] for line in draft["budget"])
    removed = [line for line in draft["budget"] if _is_discretionary(line)]
    if removed:
        draft["budget"] = [line for line in draft["budget"] if not _is_discretionary(line)]
        names = ", ".join(line["category"] for line in removed)
        dropped = sum(line["amount"] for line in removed)
        committed = sum(line["amount"] for line in draft["budget"])
        corrections.append(
            {
                "category": "budget",
                "action": f"Removed {names}, which freed {fmt_money(dropped)} and closed the overrun.",
                "before": f"{fmt_money(before_total)} allocated",
                "after": f"{fmt_money(committed)} committed",
            }
        )

    draft["budget"], _ = _rebalance(draft["budget"], req.total_budget)
    after_total = sum(line["amount"] for line in draft["budget"])
    if abs(before_total - after_total) >= 1:
        corrections.append(
            {
                "category": "budget",
                "action": (
                    f"Rebalanced {len(draft['budget'])} lines so the total equals the "
                    f"{fmt_money(req.total_budget)} envelope."
                ),
                "before": f"{fmt_money(before_total)} total",
                "after": f"{fmt_money(after_total)} total",
            }
        )

    if not any("conting" in line["category"].lower() for line in draft["budget"]):
        draft["budget"].append(
            {
                "category": "Contingency",
                "amount": money(round((req.total_budget * 0.05) / ROUND_TO) * ROUND_TO),
                "share": 5,
                "notes": "Reserve for price changes and last-minute additions",
                "estimate": True,
            }
        )
        draft["budget"], _ = _rebalance(draft["budget"], req.total_budget)
        corrections.append(
            {
                "category": "coverage",
                "action": "Added a 5% contingency line and rebalanced the other categories.",
                "before": "No contingency line",
                "after": "Contingency reserve in place",
            }
        )

    # 2. Schedule: fix setup time and every overlap.
    schedule_fixes = _repair_schedule(draft["schedule"], req.guest_count, preset.get("heavy_setup"))
    corrections.extend(schedule_fixes)

    # 3. Coverage: add the missing work the auditor named.
    present = " ".join(item["task"].lower() for item in draft["checklist"])
    for issue in issues:
        if issue.get("category") != "coverage":
            continue
        label = (issue.get("fix") or issue.get("missing_task") or "").strip()
        if not label:
            continue
        if label.lower() in present:
            continue
        draft["checklist"].insert(
            0,
            {"task": label, "phase": "1 week out", "owner": "Planner"},
        )
        present += " " + label.lower()
        corrections.append(
            {
                "category": "coverage",
                "issue_id": issue.get("id"),
                "action": f"Added a checklist item: {label}",
                "before": "Missing from the checklist",
                "after": label,
            }
        )

    # De-duplicate identical corrections while keeping order.
    seen = set()
    unique = []
    for item in corrections:
        key = (item["category"], item["action"])
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)

    draft["corrections"] = unique
    draft["changes"] = [item["action"] for item in unique]
    draft["summary"] = (
        f"Applied {len(unique)} corrections after the audit. Budget totals "
        f"{fmt_money(sum(line['amount'] for line in draft['budget']))}, and the run of show has no overlaps."
    )
    draft["handoff"] = "Devil's Advocate: re-check the corrected plan."
    return draft
