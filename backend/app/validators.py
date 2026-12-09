"""Deterministic checks. These always run, in demo mode and in live AI mode.

The Devil's Advocate uses these on the real generated plan. Nothing here is
hard-coded to pass: every issue is computed from the plan the Workhorse returned.
"""
from __future__ import annotations

from datetime import date

from . import timeline
from .presets import preset_for

OVERLAP_TOLERANCE = 5


def _num(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def budget_total(workhorse: dict) -> float:
    return round(sum(_num(line.get("amount")) for line in workhorse.get("budget", [])), 2)


def budget_guardian(req, workhorse: dict) -> dict:
    lines = workhorse.get("budget", [])
    allocated = budget_total(workhorse)
    contingency = round(
        sum(_num(line.get("amount")) for line in lines if "conting" in str(line.get("category", "")).lower()),
        2,
    )
    target = round(req.total_budget, 2)
    return {
        "target": target,
        "allocated": allocated,
        "remaining": round(target - allocated, 2),
        "within_budget": allocated <= target + 0.01,
        "balanced": abs(target - allocated) < 1,
        "per_guest": round(allocated / max(req.guest_count, 1), 2),
        "budget_per_guest": round(target / max(req.guest_count, 1), 2),
        "contingency": contingency,
        "contingency_pct": round(contingency / target * 100, 1) if target else 0.0,
        "lines": len(lines),
        "estimates": True,
    }


# --------------------------------------------------------------------------- #
# Budget checks
# --------------------------------------------------------------------------- #
def budget_issues(req, workhorse: dict) -> list[dict]:
    issues: list[dict] = []
    total = budget_total(workhorse)
    diff = round(total - req.total_budget, 2)
    lines = workhorse.get("budget", [])

    if diff > 0.99:
        issues.append(
            {
                "id": f"B{len(issues) + 1}",
                "severity": "critical",
                "category": "budget",
                "title": "Budget overrun: allocations exceed the envelope",
                "detail": (
                    f"Lines total ${total:,.2f} against a ${req.total_budget:,.2f} budget, a "
                    f"${diff:,.2f} overrun. The plan cannot be signed off as written."
                ),
                "fix": (
                    "Remove the reserve or upgrade lines and rebalance every category so the "
                    f"total is exactly ${req.total_budget:,.2f}."
                ),
                "status": "open",
            }
        )
    elif diff < -0.99:
        issues.append(
            {
                "id": f"B{len(issues) + 1}",
                "severity": "high",
                "category": "budget",
                "title": "Budget under-allocated",
                "detail": (
                    f"Lines total ${total:,.2f}, which leaves ${abs(diff):,.2f} of the "
                    f"${req.total_budget:,.2f} budget unassigned."
                ),
                "fix": "Assign the unallocated money or lower the stated budget.",
                "status": "open",
            }
        )

    if not any("conting" in str(line.get("category", "")).lower() for line in lines):
        issues.append(
            {
                "id": f"B{len(issues) + 1}",
                "severity": "high",
                "category": "coverage",
                "title": "No contingency reserve",
                "detail": "Every line is committed, so one price change breaks the budget.",
                "fix": "Add a contingency reserve line of 5-8% and rebalance the other categories.",
                "status": "open",
                "missing_task": "contingency reserve",
            }
        )

    if not lines or any(_num(line.get("amount")) <= 0 for line in lines):
        issues.append(
            {
                "id": f"B{len(issues) + 1}",
                "severity": "medium",
                "category": "budget",
                "title": "Empty budget line",
                "detail": "One or more categories have no money assigned.",
                "fix": "Give every category a positive amount or delete it.",
                "status": "open",
            }
        )

    per_guest = req.total_budget / max(req.guest_count, 1)
    low, high = preset_for(req.event_type)["per_guest"]
    if per_guest < low:
        issues.append(
            {
                "id": f"B{len(issues) + 1}",
                "severity": "medium",
                "category": "budget",
                "title": "Budget per guest is below the usual range",
                "detail": (
                    f"${per_guest:,.0f} per guest is under the ${low:,.0f}-${high:,.0f} range for this "
                    "event type. Vendors will likely trim scope."
                ),
                "fix": "Cut the guest count or add budget, then re-check catering and staffing lines.",
                "status": "open",
            }
        )
    return issues


# --------------------------------------------------------------------------- #
# Schedule checks
# --------------------------------------------------------------------------- #
def schedule_issues(schedule: list[dict], guests: int = 0, heavy_setup: bool = False) -> list[dict]:
    issues: list[dict] = []
    if not schedule:
        return issues

    parsed = []
    for block in schedule:
        start = timeline.to_minutes(block.get("start"))
        duration = int(_num(block.get("duration_minutes"), 0))
        parsed.append((start, start + duration, block))
    parsed.sort(key=lambda row: row[0])

    for index in range(1, len(parsed)):
        prev_start, prev_end, prev_block = parsed[index - 1]
        start, _, block = parsed[index]
        if start < prev_end - OVERLAP_TOLERANCE:
            issues.append(
                {
                    "id": f"S{len(issues) + 1}",
                    "severity": "high",
                    "category": "schedule",
                    "title": "Activities overlap on the timeline",
                    "detail": (
                        f"'{prev_block.get('title')}' runs until {prev_block.get('end')}, but "
                        f"'{block.get('title')}' starts at {block.get('start')}. "
                        f"{prev_end - start} minutes are double-booked."
                    ),
                    "fix": (
                        f"Move '{block.get('title')}' so it starts at or after {prev_block.get('end')}, "
                        "or shorten the block before it."
                    ),
                    "status": "open",
                }
            )

    setup = timeline.find_setup(schedule)
    first_guest = timeline.first_guest_block(schedule)
    if setup and first_guest:
        required = timeline.required_setup_minutes(guests, heavy_setup)
        duration = int(_num(setup.get("duration_minutes"), 0))
        if duration < required * 0.75:
            issues.append(
                {
                    "id": f"S{len(issues) + 1}",
                    "severity": "high",
                    "category": "schedule",
                    "title": "Setup window is too short",
                    "detail": (
                        f"Setup has {duration} minutes but {guests} guests need about {required} minutes "
                        "for load-in, styling and a sound check."
                    ),
                    "fix": f"Extend setup to at least {required} minutes and start load-in earlier.",
                    "status": "open",
                }
            )
        buffer = timeline.setup_buffer_minutes(schedule)
        if buffer is not None and buffer < timeline.MIN_SETUP_BUFFER:
            issues.append(
                {
                    "id": f"S{len(issues) + 1}",
                    "severity": "high",
                    "category": "schedule",
                    "title": "Insufficient setup time before guests arrive",
                    "detail": (
                        f"Setup ends at {setup.get('end')} and '{first_guest.get('title')}' starts at "
                        f"{first_guest.get('start')}. Only {max(buffer, 0)} minutes remain."
                    ),
                    "fix": (
                        f"Start vendor load-in earlier so setup ends at least "
                        f"{timeline.GUEST_ARRIVAL_BUFFER} minutes before guests arrive."
                    ),
                    "status": "open",
                }
            )

    for start, end, block in parsed:
        if timeline.is_setup_block(block):
            continue
        if end > 24 * 60:
            issues.append(
                {
                    "id": f"S{len(issues) + 1}",
                    "severity": "medium",
                    "category": "schedule",
                    "title": "Program runs past midnight",
                    "detail": f"'{block.get('title')}' ends at {block.get('end')}. Staff overtime and transport gaps follow.",
                    "fix": "Shorten the last blocks or start the program earlier.",
                    "status": "open",
                }
            )

    for index in range(1, len(parsed)):
        previous_end = parsed[index - 1][1]
        start = parsed[index][0]
        block = parsed[index][2]
        if start - previous_end > 90 and not timeline.is_setup_block(block):
            issues.append(
                {
                    "id": f"S{len(issues) + 1}",
                    "severity": "low",
                    "category": "schedule",
                    "title": "Long dead time in the program",
                    "detail": (
                        f"{start - previous_end} minutes sit between "
                        f"'{parsed[index - 1][2].get('title')}' and '{block.get('title')}'."
                    ),
                    "fix": "Add a networking block or compress the gap.",
                    "status": "open",
                }
            )
            break
    return issues


# --------------------------------------------------------------------------- #
# Coverage checks
# --------------------------------------------------------------------------- #
def coverage_issues(req, workhorse: dict, mastermind: dict) -> list[dict]:
    issues: list[dict] = []
    preset = preset_for(req.event_type)
    categories = " ".join(str(line.get("category", "")).lower() for line in workhorse.get("budget", []))
    checklist = " ".join(str(item.get("task", "")).lower() for item in workhorse.get("checklist", []))
    schedule = " ".join(str(block.get("title", "")).lower() for block in workhorse.get("schedule", []))
    everything = " ".join([categories, checklist, schedule])

    for required in preset["required"]:
        key = required.split(" ")[0].lower()
        if key not in categories:
            issues.append(
                {
                    "id": f"C{len(issues) + 1}",
                    "severity": "high",
                    "category": "coverage",
                    "title": f"Missing budget category: {required}",
                    "detail": f"No money is assigned to {required.lower()}, so the plan understates cost.",
                    "fix": f"Add a budget line for {required}.",
                    "status": "open",
                    "missing_task": required,
                }
            )

    for requirement in preset.get("requirements", []):
        keywords = requirement.get("any", [])
        if keywords and not any(keyword in everything for keyword in keywords):
            issues.append(
                {
                    "id": f"C{len(issues) + 1}",
                    "severity": "high",
                    "category": "coverage",
                    "title": f"Missing task: {requirement['label']}",
                    "detail": requirement.get("detail", "No checklist item or budget line covers this work."),
                    "fix": requirement["fix"],
                    "status": "open",
                    "missing_task": requirement["label"],
                }
            )

    if req.guest_count >= 100 and not any(w in schedule for w in ["regist", "arrival", "check-in", "check in"]):
        issues.append(
            {
                "id": f"C{len(issues) + 1}",
                "severity": "medium",
                "category": "coverage",
                "title": "No arrival or check-in block",
                "detail": f"{req.guest_count} guests need a controlled entry point and a greeting team.",
                "fix": "Add an arrival and check-in block with a named owner.",
                "status": "open",
                "missing_task": "arrival and check-in",
            }
        )

    if len(workhorse.get("checklist", [])) < 6:
        issues.append(
            {
                "id": f"C{len(issues) + 1}",
                "severity": "medium",
                "category": "coverage",
                "title": "Checklist is too thin",
                "detail": f"Only {len(workhorse.get('checklist', []))} checklist items for the whole event.",
                "fix": "Add items for vendor confirmation, staffing and post-event settlement.",
                "status": "open",
                "missing_task": "post-event settlement",
            }
        )
    return issues


# --------------------------------------------------------------------------- #
# Review, risk register, final validation
# --------------------------------------------------------------------------- #
def review(req, mastermind: dict, workhorse: dict, round_no: int = 1) -> dict:
    preset = preset_for(req.event_type)
    issues = budget_issues(req, workhorse)
    issues += schedule_issues(workhorse.get("schedule", []), req.guest_count, preset.get("heavy_setup"))
    issues += coverage_issues(req, workhorse, mastermind)

    for index, issue in enumerate(issues, start=1):
        issue["id"] = issue.get("id") or f"I{index}"

    critical = [i for i in issues if i["severity"] in ("critical", "high")]
    verdict = "needs_correction" if critical else ("approved_with_notes" if issues else "approved")

    if not issues:
        summary = (
            "Checked every budget line against the envelope, ran overlap, setup-time and midnight checks "
            "on the timeline, and covered the required workstreams. No blocking issues found."
        )
    else:
        summary = (
            f"Round {round_no}: {len(issues)} issue{'s' if len(issues) != 1 else ''} found, "
            f"{len(critical)} blocking. Main problem: {issues[0]['title'].lower()}."
        )

    return {
        "summary": summary,
        "issues": issues,
        "verdict": verdict,
        "round": round_no,
        "checked": [
            "budget totals",
            "cost per guest",
            "contingency reserve",
            "schedule overlaps",
            "setup time",
            "task coverage",
        ],
        "guardian": budget_guardian(req, workhorse),
        "handoff": (
            "Workhorse: correct the blocking issues and re-submit."
            if critical
            else "Plan approved. Building the final dashboard."
        ),
    }


def risks(req) -> list[dict]:
    preset = preset_for(req.event_type)
    days = (req.event_date - date.today()).days
    per_guest = req.total_budget / max(req.guest_count, 1)
    low, high = preset["per_guest"]
    items: list[dict] = []

    if days < 30:
        items.append(
            {
                "title": "Short lead time",
                "severity": "high" if days < 14 else "medium",
                "likelihood": "High",
                "impact": f"Only {max(days, 0)} days remain for vendor holds and invitations.",
                "mitigation": "Book the venue and caterer this week and use digital invitations.",
            }
        )
    if per_guest < low:
        items.append(
            {
                "title": "Tight cost per guest",
                "severity": "high",
                "likelihood": "High",
                "impact": f"${per_guest:,.0f} per guest is below the ${low:,.0f} floor for this format.",
                "mitigation": "Reduce the guest count or move to a simpler catering format.",
            }
        )
    if req.guest_count > 120:
        items.append(
            {
                "title": "Crowd flow and capacity",
                "severity": "medium",
                "likelihood": "Medium",
                "impact": f"{req.guest_count} guests stress entry, seating and washroom capacity.",
                "mitigation": "Walk the venue with the floor plan and add a second entry point.",
            }
        )
    items.append(
        {
            "title": "Guest count drift",
            "severity": "medium",
            "likelihood": "Medium",
            "impact": "Late RSVPs and plus-ones push catering and seating over the contracted number.",
            "mitigation": "Set a hard RSVP date and hold the contingency line for the final 5%.",
        }
    )
    items.append(
        {
            "title": "Vendor no-show or late delivery",
            "severity": "high",
            "likelihood": "Low",
            "impact": "A missing supplier at load-in delays the whole run of show.",
            "mitigation": "Get written arrival times, backup contacts and a substitute clause in the contract.",
        }
    )
    items.append(
        {
            "title": "Estimate drift on quoted prices",
            "severity": "medium",
            "likelihood": "Medium",
            "impact": "All amounts here are planning estimates. Real quotes can differ by 10-20%.",
            "mitigation": "Get three written quotes per major category before deposits.",
        }
    )
    return items


def validate(req, mastermind: dict, workhorse: dict, review_out: dict) -> dict:
    guardian = budget_guardian(req, workhorse)
    issues = review_out.get("issues", [])
    open_issues = [i for i in issues if i.get("status") == "open"]
    resolved = len([i for i in issues if i.get("status") == "resolved"])
    preset = preset_for(req.event_type)
    schedule = workhorse.get("schedule", [])

    return {
        "budget": guardian,
        "schedule": {
            "blocks": len(schedule),
            "conflicts": len([i for i in open_issues if i.get("category") == "schedule"]),
            "first_block": schedule[0].get("start") if schedule else None,
            "last_block": schedule[-1].get("end") if schedule else None,
            "setup_buffer_minutes": timeline.setup_buffer_minutes(schedule),
            "required_setup_minutes": timeline.required_setup_minutes(
                req.guest_count, preset.get("heavy_setup")
            ),
        },
        "coverage": {
            "tasks": len(mastermind.get("tasks", [])),
            "checklist_items": len(workhorse.get("checklist", [])),
            "required": preset["required"],
        },
        "issues": {
            "raised": len(issues),
            "resolved": resolved,
            "open": len(open_issues),
        },
        "summary": (
            f"Budget holds at ${guardian['allocated']:,.0f} of ${guardian['target']:,.0f}, "
            f"with ${guardian['contingency']:,.0f} held in reserve. "
            f"{len(open_issues)} issue{'s' if len(open_issues) != 1 else ''} still open."
        ),
    }
