# 7. Stress testing and verification

**Label: CODE, NOT A PROMPT.**

Stress test mode and the verification pass are Python code. No model prompt is involved in
injecting a fault, and the re-audit is the deterministic review. This file shows exactly
what the code does. A reconstructed prompt is at the end, clearly marked as unused.

## 7.1 How to turn it on

The request field `stress_test: true` (`backend/app/models.py`) or the "Stress test"
switch in `frontend/src/components/EventForm.jsx`. The orchestrator calls
`generator.apply_stress(workhorse_out, req, preset)` after the Workhorse draft.

## 7.2 The three real faults

From `backend/app/generator.py` → `apply_stress`:

| Fault | What the code changes | What the UI says |
| --- | --- | --- |
| `budget_overrun` | Appends a `Premium upgrade package` line worth about 8% of the budget, rounded to the nearest $10. | "A premium upgrade line adds $X on top of the envelope." |
| `schedule_conflict` | Cuts vendor load-in to 25 minutes and moves it to end 15 minutes before the first guest block. | Shows the old and the new setup window. |
| `missing_task` | Deletes one checklist item that the event type requires, such as the dietary plan. | Names the removed task. |

The faults are computed, not hard-coded to a fixed result. The amount depends on the
budget, and the deleted task depends on the event type. The injected list is sent to the
UI as a `stress_test` event and stored in `plan.stress_test`.

## 7.3 The verification pass

After repair, the orchestrator runs `validators.review(req, mastermind, plan, 2)` again on
the corrected plan. `_audit_rows` in `backend/app/orchestrator.py` pairs each original
issue with its correction and sets one of these statuses:

| Status | Meaning |
| --- | --- |
| `resolved` | A correction exists and the re-audit no longer finds this issue. |
| `cleared` | The re-audit finds nothing in this category at all. |
| `open` | The re-audit still finds the same problem. |

The verification sentence shown in the audit log is literal code text:

```text
The re-audit no longer finds this problem.
The re-audit still finds this problem.
Found for the first time on the re-audit.
```

The run is `approved` only when no `critical` or `high` row is `open`. The dashboard never
reports success over an open blocking issue.

## 7.4 Observed result

With the sample birthday event ($8,000, 45 guests) and stress test on, the local run
showed 5 findings, all closed, budget $8,000 of $8,000 with $250 in reserve, and setup
ending 30 minutes before guests arrive. Without the stress test the same brief gave
1 finding, also closed.

## 7.5 Reconstructed stress-test prompt (reference only)

**Label: RECONSTRUCTED.** The app does not send this text to a model.

```text
You are testing an event planner. Take the draft plan and break it in three ways:
1. Add a realistic upgrade line that pushes the total 5-10% over the budget.
2. Shorten the vendor load-in so setup ends less than 20 minutes before guests arrive.
3. Delete one checklist item that this event type requires.

Return the broken plan and a list of the faults: a machine name, a short label, and one
sentence that names the exact money or time difference. Do not fix the plan. The auditor
must find these faults on its own.
```
