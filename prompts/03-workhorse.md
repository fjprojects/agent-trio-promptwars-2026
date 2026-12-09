# 3. Workhorse agent instructions

**Label: ACTUAL.** Copied word for word from `backend/app/agents.py`.

## System prompt (`WORKHORSE_PROMPT`)

`BASE_RULES` plus the Workhorse role block:

```text
You are one agent in a three-agent event planning system. Speak in short, concrete, professional sentences. Never invent vendor names. Use US dollars. Return ONE valid JSON object and nothing else.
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
Schedule blocks must run in order with no overlaps. Start load-in before guest arrival.
```

## User message (actual)

Built in `workhorse()`:

```text
Event type: {event_type}
Date: {event_date}
Total budget: ${total_budget}
Guests: {guest_count}

Mastermind plan:
{mastermind_output_as_indented_json}
```

The Mastermind block is `json.dumps(..., indent=1)` and is cut at 12,000 characters by
`_dump`.

## Parameters (actual)

- `llm.json_completion(WORKHORSE_PROMPT, user, temperature=0.3)`
- Output is cleaned by `normalize_workhorse`.
- Maximum kept: 20 schedule blocks, 14 budget lines, 40 checklist items, 6 staffing rows.

## Output contract enforced in code

`normalize_workhorse` returns `{}` unless the reply has at least 3 schedule blocks,
4 budget lines and 4 checklist items. It sorts the schedule by start time, marks every
budget line `"estimate": true`, and turns a `changes` list into `corrections` rows with
category `coverage`.

The "hard rules" in the prompt are not trusted alone. `backend/app/validators.py`
recomputes the budget total, the overlap check and the setup window on the returned plan.

## Where it is used

`backend/app/agents.py` → `workhorse()`; second stage of `run_pipeline` in
`backend/app/orchestrator.py`. In stress test mode `generator.apply_stress` changes the
draft after this step. The draft is shown in `frontend/src/components/AgentPipeline.jsx`
and in the dashboard `frontend/src/components/ResultsPanel.jsx`.
