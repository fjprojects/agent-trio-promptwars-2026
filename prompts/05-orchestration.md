# 5. Agent orchestration instructions

**Label: CODE, NOT A PROMPT.**

Agent Trio has no orchestration prompt. The sequence, the retry and the handoffs are
plain Python in `backend/app/orchestrator.py` (`run_pipeline`). The text below is what the
code actually sends and shows. A prompt was not used here, so nothing is claimed as one.

## Actual sequence

```text
1. Mastermind        → tasks and owners            (model call, or demo planner)
2. Workhorse draft   → schedule, budget, checklist (model call, or demo planner)
3. [stress test]     → faults injected into the draft          (code)
4. Devil's Advocate  → issues, each with a fix     (model call + deterministic checks)
5. if issues exist:
     Workhorse repair → corrected plan             (model call, or demo planner)
     extra repair pass if the checks still fail    (code)
     Devil's Advocate re-audit                     (deterministic checks)
6. Final validation  → budget guardian, schedule facts, issue counts (code)
```

Stream events: `run_started`, `agent_status`, `agent_result`, `handoff`, `stress_test`,
`plan_complete`, `error`. They are consumed by `streamPlan` in
`frontend/src/lib/api.js`.

## Actual handoff messages

These strings come from the code, not from a model.

| From → To | Message |
| --- | --- |
| Mastermind → Workhorse | The `handoff` field from the Mastermind reply. Default: `Workhorse: build the schedule, budget and checklist.` |
| Workhorse → Devil's Advocate | The `handoff` field from the Workhorse reply. Default: `Devil's Advocate: audit the plan.` |
| Devil's Advocate → Workhorse | `Fix {n} issue(s), then re-submit.` |
| Workhorse → Devil's Advocate (round 2) | `Corrected plan submitted. Please re-check.` |
| Workhorse revision output | `Devil's Advocate: re-check the corrected plan.` |
| Devil's Advocate final | `Plan approved. Building the final dashboard.` or `Corrections incomplete.` |

## Actual status messages

```text
mastermind / working : Reading the brief for {guests} guests and splitting the work.
mastermind / done    : {n} tasks assigned across {m} owners.
workhorse  / working : Building the run of show, budget split and checklist.
advocate   / working : Auditing the real draft: budget totals, setup time, overlaps and task coverage.
workhorse  / working : Applying corrections: budget, schedule and coverage.   (repair pass)
advocate   / working : Re-checking {n} corrected item(s) against the same rules.
```

## Actual guard in the loop

A repair is only accepted when it still meets the output contract
(`normalize_workhorse`). If the corrected plan still fails the checks, the orchestrator
runs `generator.revise` itself and adds the note
`The orchestrator ran a deterministic repair pass on the model output.`

A run ends `approved` only when no `critical` or `high` audit row is still open.
Otherwise the verdict stays `needs_correction` and the open row stays visible in the UI.

## Reconstructed orchestration prompt (reference only)

**Label: RECONSTRUCTED.** The app does not send this text to any model. It is included only
to show what an orchestration prompt would look like if the loop were moved into an agent.

```text
You coordinate three agents: Mastermind, Workhorse and Devil's Advocate.
Run them in this order. Pass each agent the brief and the output of the agent before it.
If the Devil's Advocate returns any issue with severity critical or high, send every issue
to the Workhorse for repair, then ask the Devil's Advocate to re-check.
Stop after two rounds. Never report a plan as approved while a blocking issue is open.
Return the final plan, the list of issues, each correction with its before and after value,
and the verdict.
```
