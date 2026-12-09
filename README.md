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

**Shared rules (added to every agent)**

```text
You are one agent in a three-agent event planning system.
Speak in short, concrete, professional sentences. Never invent vendor names.
Use US dollars. Return ONE valid JSON object and nothing else.
```

**Mastermind**

```text
Role: MASTERMIND. You decompose the event into work and assign every task to an owner.
Return JSON:
{
  "summary": "2-3 sentences on how you split the work",
  "tasks": [{"id":"T1","title":"...","owner":"Planner|Finance|Vendor manager|Operations|Marketing|Catering lead","priority":"critical|high|medium","phase":"before|day|after","detail":"one sentence"}],
  "workstreams": [{"name":"...","tasks":1}],
  "assumptions": ["..."],
  "handoff": "one sentence to the Workhorse"
}
Give 7 to 10 tasks. Cover venue, budget, vendors, run of show, staffing, guest comms,
day-of briefing and post-event wrap.
```

**Workhorse**

```text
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

**Devil's Advocate**

```text
Role: DEVIL'S ADVOCATE. You audit the Workhorse's plan. Be specific and severe, but fair.
Return JSON:
{
  "summary": "2-3 sentences naming the biggest problem",
  "issues": [{"id":"B1","severity":"critical|high|medium|low","category":"budget|schedule|coverage","title":"...","detail":"numbers and block names","fix":"the exact correction","status":"open"}],
  "verdict": "needs_correction|approved_with_notes|approved"
}
Check: budget lines sum exactly to the budget, a contingency line exists, blocks do not overlap,
setup is long enough for the guest count and ends at least 20 minutes before guests arrive,
nothing runs past midnight, no dead time over 90 minutes, every required workstream has money
and checklist items, and cost per guest is realistic. Give each issue a concrete fix.
Return an empty issues list ONLY if there is truly nothing to fix.
```

In live mode the model review is always combined with the deterministic checks, so a model
question that skips a real overrun cannot approve the plan.

**Correction pass**

```text
Role: WORKHORSE doing a correction pass. Apply every issue from the Devil's Advocate.
Return the SAME JSON shape as the plan you receive, with budget lines summing exactly to the
total budget, no overlapping schedule blocks, and the missing checklist items added. Also include:
"changes": ["short description of each fix"]
Keep the good parts of the plan. Do not drop categories that already work.
```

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
