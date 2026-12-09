# Agent Trio — prompt library

This directory records the prompts that build and run Agent Trio.

Every file carries a label, so you can see how much of it is real:

| Label | Meaning |
| --- | --- |
| **ACTUAL** | Copied word for word from the project source at the time of this document. |
| **CODE, NOT A PROMPT** | This step is done by Python code, not by a model. The file shows the real messages and rules from the code. |
| **RECONSTRUCTED** | Written for this document to describe the work. It is not the prompt used at build time. |
| **NOT RECORDED** | The original prompt was not saved in the repository and cannot be shown. |

We do not claim that a reconstructed prompt was used. Where the exact text is not in the repository, the file says so.

## The prompts the running app uses

These are the only model prompts in the product. They live in `backend/app/agents.py`.

| File | Purpose | Where it is used |
| --- | --- | --- |
| [02-mastermind.md](02-mastermind.md) | Split the event into owned tasks. | `MASTERMIND_PROMPT`, first model call in a run. Orchestrated by `run_pipeline` in `backend/app/orchestrator.py`. |
| [03-workhorse.md](03-workhorse.md) | Build the schedule, budget and checklist. | `WORKHORSE_PROMPT`, second model call. Receives the Mastermind output as user content. |
| [04-devils-advocate.md](04-devils-advocate.md) | Audit the draft and list issues with a fix. | `ADVOCATE_PROMPT`, third model call. Its issues are merged with the deterministic checks. |
| [06-budget-validation-repair.md](06-budget-validation-repair.md) | Repair pass after an audit. | `REVISION_PROMPT`, fourth model call, only when the audit found issues. Also holds the real budget rules and validator messages. |

All four share one prefix, `BASE_RULES`:

```text
You are one agent in a three-agent event planning system...
```

The exact text is in `backend/app/agents.py` and repeated in each file below.

## The prompts that build the project

| File | Purpose | Where it is used |
| --- | --- | --- |
| [01-project-build.md](01-project-build.md) | The brief that started the project. | Not recorded. A reconstructed brief is given for reference. |
| [05-orchestration.md](05-orchestration.md) | How the three agents are sequenced and handed off. | Not a prompt. It is the `run_pipeline` function and its handoff strings. |
| [07-stress-testing.md](07-stress-testing.md) | Fault injection and the re-audit. | Not a prompt. `apply_stress` and `validators.review` in code. |
| [08-frontend-backend-dev.md](08-frontend-backend-dev.md) | How the UI and API were specified. | Not recorded. Reconstructed development prompts are given. |

## What happens without an API key

The app runs in demo mode. No model prompt is sent. The deterministic planner in
`backend/app/generator.py` produces the same JSON shape, and the same validators in
`backend/app/validators.py` run. So the prompt files describe live AI mode only.

## Rules the prompts are held to

The prompts ask for JSON, but the code does not trust the model. `normalize_*` functions
in `backend/app/agents.py` drop a reply that is too thin, and the orchestrator always adds
the deterministic checks. A model reply cannot approve a plan that breaks a budget or
schedule rule.

No API key, password or private credential appears in this directory.
