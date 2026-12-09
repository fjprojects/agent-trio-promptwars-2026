# 1. Original project-building prompt

**Label: NOT RECORDED.**

The prompt that started Agent Trio was typed into the coding agent at the start of the
build. It was not saved in the repository or in any project file, so the original text
cannot be shown. We do not have it, and we will not present a new text as if it were the
original.

## What the repository does record

These facts about the first brief can be checked in the code and in the history:

- The target was the **PromptWars × Syntax Squad** hackathon. The name appears in
  `README.md` and in `frontend/src/App.jsx`.
- The product is a **three-agent event planner**. Each agent has a fixed role, and the
  names Mastermind, Workhorse and Devil's Advocate are used in `backend/app/orchestrator.py`.
- The plan must hold a **fixed budget**, a **schedule** and a **checklist** for a given
  event type, date, budget and guest count. This is the request model in
  `backend/app/models.py` (`event_type`, `event_date`, `total_budget`, `guest_count`).
- The app must run with **no API key**. This is why `backend/app/generator.py` exists.
- The Devil's Advocate must **find real problems**, not invent worry. This is why
  `backend/app/validators.py` computes every check from the plan itself.

## Reconstructed brief (for reference only)

**Label: RECONSTRUCTED.** This text was written for this document. It is close to the
work the repository shows, but it is not the original prompt.

```text
Build a hackathon web app called Agent Trio, an AI event planner.

Use three agents with separate jobs:
1. Mastermind breaks the event into tasks and assigns an owner to each.
2. Workhorse builds the run of show, the budget split and a checklist.
3. Devil's Advocate audits that real draft for budget overruns, schedule conflicts,
   short setup time and missing tasks, and gives a concrete fix for each issue.

The Workhorse must then repair the plan and the Devil's Advocate must re-check it.
Show the whole loop in the UI: agent status, handoffs, the audit and repair log, and
the final budget, schedule and checklist.

Stack: FastAPI backend, React + Vite + Tailwind frontend.
The app must run with no API key, using a deterministic planner that has the same
output shape as the live agents.
Do not let the plan spend more than the budget the user enters.
```

## Why this is not the original

The coding-agent chat log was not stored with the project. Only the resulting files and
the git history remain. Anyone who wants the true original can get it from that chat log,
if it still exists, and replace this file.
