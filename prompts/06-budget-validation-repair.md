# 6. Budget validation and repair prompts

This file has two parts: the one model prompt used for repair (actual), and the budget
rules that run in code on every plan.

## 6.1 Repair prompt

**Label: ACTUAL.** Copied from `backend/app/agents.py` (`REVISION_PROMPT`).

```text
You are one agent in a three-agent event planning system. Speak in short, concrete, professional sentences. Never invent vendor names. Use US dollars. Return ONE valid JSON object and nothing else.
Role: WORKHORSE doing a correction pass. Apply every issue from the Devil's Advocate.
Return the SAME JSON shape as the plan you receive, with budget lines summing exactly to the total budget,
no overlapping schedule blocks, and the missing checklist items added. Also include:
"changes": ["short description of each fix"]
Keep the good parts of the plan. Do not drop categories that already work.
```

User message (actual, built in `revise()`):

```text
Event type: ...
Date: ...
Total budget: $...
Guests: ...

Mastermind plan:
{tasks}

Workhorse plan:
{full draft}

Devil's Advocate issues:
{issues with title, detail and fix}
```

Parameters: `temperature=0.2`. The reply is cleaned by `normalize_workhorse`. A reply that
fails the output contract is thrown away and `generator.revise` runs instead.

## 6.2 Budget checks

**Label: CODE, NOT A PROMPT.** From `backend/app/validators.py`.

| Check | Rule in code | Severity |
| --- | --- | --- |
| Overrun | `total - budget > 0.99` | critical |
| Under-allocated | `total - budget < -0.99` | high |
| No reserve | no category contains `conting` | high |
| Empty line | a line has `amount <= 0` | medium |
| Cost per guest | below the preset per-guest floor | medium |

Actual issue text, as the UI shows it:

```text
Budget overrun: allocations exceed the envelope
Lines total $X against a $Y budget, a $Z overrun. The plan cannot be signed off as written.
Fix: Remove the reserve or upgrade lines and rebalance every category so the total is exactly $Y.
```

```text
No contingency reserve
Every line is committed, so one price change breaks the budget.
Fix: Add a contingency reserve line of 5-8% and rebalance the other categories.
```

## 6.3 Budget guardian

**Label: CODE, NOT A PROMPT.** `validators.budget_guardian` returns `target`, `allocated`,
`remaining`, `within_budget`, `balanced`, `per_guest`, `budget_per_guest`, `contingency`,
`contingency_pct` and `lines`. It is shown as the four numbers at the top of the dashboard
in `frontend/src/components/ResultsPanel.jsx`, and again at the bottom of the audit panel.

## 6.4 How the budget is repaired in code

**Label: CODE, NOT A PROMPT.** From `backend/app/generator.py`.

1. `_rebalance(budget, target)` scales every non-discretionary line by
   `target / current`, rounds to whole dollars, then puts the rounding cent on the
   largest line. Total then equals the envelope.
2. If the draft is over budget, discretionary upgrade lines are removed first and the
   removal is recorded as a correction with `before` and `after` money values.
3. If no contingency line exists, one is added before the final rebalance.
4. `_repair_schedule` moves vendor load-in so setup lasts the required minutes and ends at
   least 20 minutes before the first guest block.

Each repair adds a row to `corrections`:

```text
Removed Premium upgrade package, which freed $640 and closed the overrun.
Rebalanced 8 lines so the total equals the $8,000 envelope.
Moved vendor load-in to 14:15-16:15 (120 min) so setup ends 30 min before guests arrive.
```

These rows are paired with the matching issue by `_audit_rows` in
`backend/app/orchestrator.py`. If the re-audit still finds the issue, the row stays `open`
and the verdict stays `needs_correction`.

## 6.5 Reconstructed audit prompt (reference only)

**Label: RECONSTRUCTED.** Not used by the app.

```text
You are a budget auditor. Add every budget line. Compare the total with the envelope the
user gave. If the total is higher, list each removable line and the money it frees. If it
is lower, say how much is unassigned. Check that a contingency line exists and state its
percentage. Check the cost per guest against the normal range for this event type.
Return a JSON list of issues. Each issue needs the category, the exact money values, and
one fix that closes it.
```
