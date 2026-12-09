# 8. Frontend and backend development prompts

**Label: NOT RECORDED.**

The development prompts were given to the coding agent during the build. They were not
saved in the repository, so the original text is not available. The section below states
what the code shows, then gives reconstructed prompts that are clearly marked as new.

## 8.1 What the repository shows

Backend (`backend/app`):

- `main.py` — FastAPI app with `/api/health`, `/api/agents`, `/api/plan` and
  `/api/plan/stream`; serves `frontend/dist` when it exists.
- `models.py` — the `EventRequest` model with exactly four planning fields plus
  `stress_test`.
- `llm.py` — any OpenAI-compatible chat completions endpoint; JSON mode; timeout;
  `ai_enabled()` decides live or demo mode.
- `agents.py`, `orchestrator.py`, `validators.py`, `generator.py`, `presets.py`,
  `timeline.py` — prompts, sequence, checks, demo planner, event knowledge, time rules.
- No key is read by the frontend. `backend/.env` is gitignored; only
  `backend/.env.example` is committed, with an empty key value.

Frontend (`frontend/src`):

- React 18 + Vite 6 + Tailwind CSS 4.
- `App.jsx` holds the run state and reads the stream events.
- `EventForm.jsx`, `AgentPipeline.jsx`, `AuditPanel.jsx`, `ResultsPanel.jsx` render the
  four UI regions: brief, agent cards, audit log, dashboard tabs.
- `lib/api.js` uses `fetch` with a manual Server-Sent Events reader, and falls back to a
  plain request when streaming fails.

## 8.2 Reconstructed backend prompt (reference only)

**Label: RECONSTRUCTED.** New text. Not the prompt used at build time.

```text
Build a FastAPI backend for a three-agent event planner.

Endpoint POST /api/plan takes event_type, event_date, total_budget, guest_count and an
optional stress_test flag. Use Pydantic for the request model with the same field names.
Add POST /api/plan/stream that sends Server-Sent Events with these event types:
run_started, agent_status, agent_result, handoff, stress_test, plan_complete, error.

Read the model settings from the environment: OPENAI_API_KEY, OPENAI_MODEL,
OPENAI_BASE_URL, LLM_TIMEOUT_SECONDS. If the key is empty, run the deterministic planner
from generator.py instead. If a model call fails or times out, continue in fallback demo
mode and say so in a note, do not return an error page.

Keep validators.py independent of the model: every budget, overlap, setup-time and
coverage check must be computed from the plan object itself, so the same rules run in
demo mode and in live mode.
```

## 8.3 Reconstructed frontend prompt (reference only)

**Label: RECONSTRUCTED.** New text. Not the prompt used at build time.

```text
Build the React frontend for Agent Trio with Vite and Tailwind.

One page. Left column: a form with event type, date, budget and guests, a stress test
switch, and a sample-event button that fills the form and starts a run. Right column:
three agent cards (Mastermind, Workhorse, Devil's Advocate), the handoff log, and then the
final dashboard.

Read POST /api/plan/stream with fetch and a manual SSE reader. Treat every event as
partial state: agent_status sets a card to working, agent_result fills it, handoff appends
a line, plan_complete renders the dashboard. If streaming fails, retry with the plain
POST /api/plan endpoint.

Dashboard needs four tabs: Schedule, Budget, Checklist and Risk report. Show the audit and
repair log above the tabs with the issue, the correction, the before and after value, and
the re-check result. Show the budget guardian as four numbers. Never show a green state
while an issue is still open.
```
