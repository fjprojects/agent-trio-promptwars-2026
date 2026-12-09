# Agent Trio — AI Event Planner

Three AI agents plan an event and one of them tries to break the plan.

Built for the **PromptWars × Syntax Squad** hackathon.

- **Mastermind** decomposes the event into owned tasks and hands them off.
- **Workhorse** builds the schedule, the budget split and the checklist.
- **Devil's Advocate** audits the real draft: budget overruns, schedule overlaps, short setup windows and missing tasks. It returns specific issues with a fix, and the Workhorse repairs them.

The final dashboard shows an audit and repair log, the budget guardian, the schedule, the checklist and the risk report. Budget allocation never exceeds the entered budget.

**Stress test:** one switch injects a budget overrun, a schedule conflict and a missing task into the draft, then the same agents detect and repair them. Nothing is faked: every issue and correction comes from the generated plan.

---

## Stack

| Layer    | Tech                                        |
| -------- | ------------------------------------------- |
| Frontend | React 18 + Vite 6 + Tailwind CSS 4          |
| Backend  | Python 3.10+ + FastAPI + httpx              |
| AI       | Any OpenAI-compatible chat completions API  |
| Fallback | Deterministic planner (no key needed)       |

---

## Run it locally

### 1. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

The API is at `http://localhost:8000`. Docs are at `/docs`, health at `/api/health`.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`. Vite proxies `/api` to the backend on port 8000.

### 3. Optional: turn on live AI

The app works with no key at all: it runs the **demo engine**, which uses the same data contract and the same validators as live mode.

For live agents:

```bash
cd backend
cp .env.example .env
# then edit .env and set OPENAI_API_KEY
```

Supported variables:

| Variable             | Default                     | Notes                                        |
| -------------------- | --------------------------- | -------------------------------------------- |
| `OPENAI_API_KEY`     | –                           | Empty means demo mode                        |
| `OPENAI_MODEL`       | `gpt-4o-mini`               | Any chat model that supports JSON output     |
| `OPENAI_BASE_URL`    | `https://api.openai.com/v1` | Groq, Together, vLLM and others also work    |
| `LLM_TIMEOUT_SECONDS`| `45`                        | Per-agent request timeout                    |

The key is read **only** by the backend. The frontend never receives it: the browser talks to `/api/plan/stream`, and the server makes the model call.

If the model fails or times out, the run continues in **fallback demo mode** and says so in the UI. The deterministic checks still run.

---

## Production build (single server)

```bash
cd frontend && npm run build      # writes frontend/dist
cd ../backend && uvicorn app.main:app --host 0.0.0.0 --port 8000
```

FastAPI serves `frontend/dist` when it exists, so one process serves the API and the UI at `http://localhost:8000`.

---

## API

| Method | Path                | Purpose                                     |
| ------ | ------------------- | ------------------------------------------- |
| `GET`  | `/api/health`       | Mode (`ai` or `demo`) and model name        |
| `GET`  | `/api/agents`       | Agent roster                                |
| `POST` | `/api/plan`         | Run all three agents, return the full plan  |
| `POST` | `/api/plan/stream`  | Same run as Server-Sent Events              |

Request body:

```json
{
  "event_type": "Rooftop wedding",
  "event_date": "2027-06-12",
  "total_budget": 45000,
  "guest_count": 120,
  "stress_test": false
}
```

Stream event types: `run_started`, `agent_status`, `agent_result`, `handoff`, `stress_test`, `plan_complete`, `error`.

The plan object adds `audit` (issue, correction, status, verification), `corrections` (before and after values), `stress_test` (injected faults) and a `validation.budget` block with allocated, remaining, cost per guest and contingency.

---

## Orchestration

```
brief ──▶ Mastermind ──▶ Workhorse (draft) ──▶ Devil's Advocate
                                                     │
                                        blocking issues?
                                                     │
                              ┌──── no ──────────────┴──── yes ────┐
                              ▼                                   ▼
                         final validation              Workhorse revision
                              │                                   │
                              │                          Devil's Advocate re-audit
                              ▼                                   │
                        dashboard  ◀──────────────────────────────┘
```

Rules enforced in code, in both demo and AI mode (`backend/app/validators.py`):

- Budget lines must total the user's budget within $1.
- Every plan needs a contingency line.
- Schedule blocks must not overlap and must not run past midnight.
- Dead time over 90 minutes is flagged.
- Every required workstream needs money and checklist coverage.
- Cost per guest must be inside the range for the event type.

If the model plan drifts, the orchestrator rebalances the budget so the envelope always holds, and records the correction.

---

## Key prompts

Each agent is one model call with a strict JSON contract. These are the exact prompts in `backend/app/agents.py`.

The full prompt library is in **[prompts/](prompts/README.md)**. Each file says whether its text is
**actual** (copied from the source), **code, not a prompt**, **reconstructed** or **not recorded**,
and it names the function that uses it.

| Prompt | File |
| --- | --- |
| Shared rules, Mastermind | [prompts/02-mastermind.md](prompts/02-mastermind.md) |
| Workhorse | [prompts/03-workhorse.md](prompts/03-workhorse.md) |
| Devil's Advocate | [prompts/04-devils-advocate.md](prompts/04-devils-advocate.md) |
| Correction pass | [prompts/06-budget-validation-repair.md](prompts/06-budget-validation-repair.md) |
| Orchestration (code, not a prompt) | [prompts/05-orchestration.md](prompts/05-orchestration.md) |
| Stress test and verification (code) | [prompts/07-stress-testing.md](prompts/07-stress-testing.md) |

In live mode the model review is always combined with the deterministic checks, so a model
question that skips a real overrun cannot approve the plan.

**Demo mode has no prompts.** Without an API key the deterministic planner in
`backend/app/generator.py` uses the same output shape, then the same validators run.

---

## Project layout

```
backend/
  app/
    main.py          FastAPI app, SSE endpoint, static hosting
    orchestrator.py  agent sequence, handoffs, correction loop
    agents.py        prompts, model calls, output normalization
    validators.py    budget, schedule and coverage checks + risk register
    generator.py     deterministic planner, stress faults and repair pass
    timeline.py      shared time and setup rules
    presets.py       event-type knowledge base and required tasks
    llm.py           OpenAI-compatible client
frontend/
  src/
    App.jsx
    components/EventForm.jsx
    components/AgentPipeline.jsx
    components/AuditPanel.jsx
    components/ResultsPanel.jsx
    lib/api.js
    lib/format.js
```

---

## Demo script (2 minutes, for judges)

1. Open the app. Click **Run the sample birthday event** in the left panel. It fills the form (45 guests, $8,000, birthday) and starts the run.
2. Watch the agent cards. Mastermind assigns 8 tasks, Workhorse drafts the plan, Devil's Advocate rejects the draft.
3. Read the **Audit & repair log**. It lists the detected issue, the correction and the re-check result. The budget line shows $8,150 in the draft against the $8,000 envelope.
4. Click **Clear dashboard**, turn on **Stress test**, then run again. This time the draft is faulted on purpose:
   - a premium upgrade line pushes the total to $8,800,
   - vendor load-in is cut to 25 minutes and overlaps guest arrival,
   - the dietary checklist item is deleted.
5. The audit log shows 5 findings, each with a correction and a fixed status. The budget ends at $8,000 with $250 in reserve, setup ends 30 minutes before guests arrive, and the missing task is back in the checklist.
6. Switch tabs: **Budget** shows the category mix and the remaining balance, **Schedule** shows the adjusted load-in block, **Risk report** shows the remaining risks.

### Sample briefs

| Event                  | Budget  | Guests |
| ---------------------- | ------- | ------ |
| Birthday party         | $8,000  | 45     |
| Rooftop wedding        | $45,000 | 120    |
| AI product conference  | $78,000 | 260    |
| Product launch party   | $26,000 | 90     |

## Guardrails

These run on every plan, in demo mode and in live mode (`backend/app/validators.py`):

| Check | Rule |
| ----- | ---- |
| Budget overrun | Allocations must not exceed the entered budget |
| Budget balance | Final total must equal the budget within $1 |
| Contingency | A reserve line must exist |
| Overlaps | No block may start before the block before it ends |
| Setup window | Setup must be long enough for the guest count |
| Turnaround | Setup must end at least 20 minutes before guests arrive |
| Midnight | The program must not run past 24:00 |
| Dead time | Gaps over 90 minutes are flagged |
| Coverage | Each event type has required workstreams and tasks (dietary plan, seating, payment schedule, ...) |
| Cost per guest | Must sit inside the range for the event type |

If a repair pass cannot close an issue, it stays **open** in the audit log and the verdict stays `needs_correction`. The dashboard does not report success for an open issue.

All amounts are labelled as planning estimates, not live market quotes.
