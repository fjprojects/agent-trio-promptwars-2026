# 2. Mastermind agent instructions

**Label: ACTUAL.** Copied word for word from `backend/app/agents.py`.

## System prompt (`MASTERMIND_PROMPT`)

The text below is `BASE_RULES` followed by the Mastermind role block. In the code these
two strings are joined with `+`.

```text
You are one agent in a three-agent event planning system. Speak in short, concrete, professional sentences. Never invent vendor names. Use US dollars. Return ONE valid JSON object and nothing else.
Role: MASTERMIND. You decompose the event into work and assign every task to an owner.
Return JSON:
{
  "summary": "2-3 sentences on how you split the work",
  "tasks": [{"id":"T1","title":"...","owner":"Planner|Finance|Vendor manager|Operations|Marketing|Catering lead","priority":"critical|high|medium","phase":"before|day|after","detail":"one sentence"}],
  "workstreams": [{"name":"...","tasks":1}],
  "assumptions": ["..."],
  "handoff": "one sentence to the Workhorse"
}
Give 7 to 10 tasks. Cover venue, budget, vendors, run of show, staffing, guest comms, day-of briefing and post-event wrap.
```

Note: `BASE_RULES` is one line in the source. It is shown on one line here on purpose, so
the text matches the code.

## User message (actual)

Built by `_event_block(req)` in `backend/app/agents.py`:

```text
Event type: {event_type}
Date: {event_date}
Total budget: ${total_budget}
Guests: {guest_count}
```

## Parameters (actual)

- Model call: `llm.json_completion(MASTERMIND_PROMPT, user, temperature=0.4)`
- Output is cleaned by `normalize_mastermind`.
- The call is skipped in demo mode and replaced by `generator.mastermind`.

## Output contract enforced in code

`normalize_mastermind` drops the reply (returns `{}`) when it has fewer than 4 valid
tasks. It caps the list at 12 tasks, rebuilds `workstreams` by counting owners, caps
`assumptions` at 5, and fills defaults for `summary` and `handoff`. A dropped reply makes
the orchestrator fall back to the deterministic planner and record a note.

## Where it is used

`backend/app/agents.py` → `mastermind()`; called from the first stage of
`run_pipeline` in `backend/app/orchestrator.py`. Its `handoff` text becomes the first
`handoff` event in the stream, which the UI shows in `frontend/src/components/AgentPipeline.jsx`.
