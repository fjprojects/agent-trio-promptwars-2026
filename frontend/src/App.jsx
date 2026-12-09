import { useCallback, useEffect, useMemo, useState } from "react";
import AgentPipeline from "./components/AgentPipeline.jsx";
import EventForm from "./components/EventForm.jsx";
import ResultsPanel from "./components/ResultsPanel.jsx";
import { fetchHealth, fetchPlan, streamPlan } from "./lib/api.js";
import { cx } from "./lib/format.js";

const DEFAULT_AGENTS = [
  { id: "mastermind", name: "Mastermind", role: "Decomposition & assignment", tagline: "Breaks the event into owned work" },
  { id: "workhorse", name: "Workhorse", role: "Schedule, budget & checklist", tagline: "Builds the plan artifacts" },
  { id: "advocate", name: "Devil's Advocate", role: "Validation & risk", tagline: "Audits numbers and timing" },
];

function initialForm() {
  const date = new Date();
  date.setDate(date.getDate() + 75);
  return { event_type: "", event_date: date.toISOString().slice(0, 10), total_budget: "", guest_count: "" };
}

export default function App() {
  const [form, setForm] = useState(initialForm);
  const [stress, setStress] = useState(false);
  const [health, setHealth] = useState(null);
  const [run, setRun] = useState({
    started: false,
    running: false,
    event: null,
    mode: null,
    note: null,
    stages: {},
    handoffs: [],
    plan: null,
    stressTest: null,
    error: null,
  });

  useEffect(() => {
    fetchHealth().then(setHealth);
  }, []);

  const handleEvent = useCallback((event) => {
    setRun((prev) => {
      switch (event.type) {
        case "run_started":
          return {
            ...prev,
            started: true,
            running: true,
            event: event.event,
            mode: event.mode,
            note: event.note,
            stages: {},
            handoffs: [],
            plan: null,
            stressTest: null,
            error: null,
          };
        case "agent_status":
          return {
            ...prev,
            stages: {
              ...prev.stages,
              [event.agent]: { ...(prev.stages[event.agent] ?? {}), status: event.status, message: event.message },
            },
          };
        case "agent_result":
          return {
            ...prev,
            stages: {
              ...prev.stages,
              [event.agent]: {
                ...(prev.stages[event.agent] ?? {}),
                status: "done",
                round: event.round,
                result: event.payload,
              },
            },
          };
        case "handoff":
          return { ...prev, handoffs: [...prev.handoffs, event] };
        case "stress_test":
          return { ...prev, stressTest: event };
        case "plan_complete":
          return { ...prev, running: false, plan: event.plan, event: event.plan.event };
        case "error":
          return { ...prev, running: false, error: event.message };
        default:
          return prev;
      }
    });
  }, []);

  const submit = useCallback(async (override) => {
    const values = override ?? form;
    const payload = {
      event_type: String(values.event_type).trim(),
      event_date: values.event_date,
      total_budget: Number(values.total_budget),
      guest_count: Number(values.guest_count),
      stress_test: stress,
    };
    setRun((prev) => ({ ...prev, running: true, error: null }));
    try {
      await streamPlan(payload, handleEvent);
    } catch (streamError) {
      try {
        const plan = await fetchPlan(payload);
        handleEvent({ type: "run_started", event: plan.event, mode: plan.mode, note: "Streaming failed, so the plan loaded in one response." });
        handleEvent({ type: "plan_complete", plan });
      } catch (error) {
        setRun((prev) => ({
          ...prev,
          running: false,
          error: `${error.message || streamError.message}. Is the API running on port 8000?`,
        }));
      }
    }
  }, [form, stress, handleEvent]);

  const runDemo = useCallback(() => {
    const demo = {
      event_type: "Birthday party",
      event_date: (() => {
        const date = new Date();
        date.setDate(date.getDate() + 75);
        return date.toISOString().slice(0, 10);
      })(),
      total_budget: "8000",
      guest_count: "45",
    };
    setForm(demo);
    submit(demo);
  }, [submit]);

  const reset = useCallback(() => {
    setRun({
      started: false,
      running: false,
      event: null,
      mode: null,
      note: null,
      stages: {},
      handoffs: [],
      plan: null,
      stressTest: null,
      error: null,
    });
  }, []);

  const workhorse = run.plan?.workhorse ?? run.stages?.workhorse?.result ?? null;
  const advocate = run.plan?.advocate ?? run.stages?.advocate?.result ?? null;
  const mastermind = run.plan?.mastermind ?? run.stages?.mastermind?.result ?? null;
  const hasResults = Boolean(workhorse || mastermind);

  const modeLabel = useMemo(() => {
    if (run.mode === "ai") return "Live AI";
    if (run.mode === "fallback") return "Fallback demo";
    if (run.mode === "demo") return "Demo engine";
    return health?.mode === "ai" ? "Live AI ready" : "Demo mode";
  }, [run.mode, health]);

  return (
    <div className="min-h-screen grid-bg">
      <header className="sticky top-0 z-30 border-b border-white/5 bg-ink-950/80 backdrop-blur">
        <div className="mx-auto flex max-w-[1180px] items-center justify-between px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-1">
              <span className="h-2.5 w-2.5 rounded-full bg-mind-400" />
              <span className="h-2.5 w-2.5 rounded-full bg-horse-400" />
              <span className="h-2.5 w-2.5 rounded-full bg-devil-400" />
            </div>
            <div className="leading-tight">
              <p className="font-mono text-[11px] font-semibold tracking-[0.24em] text-white">AGENT TRIO</p>
              <p className="text-[10px] text-zinc-500">AI Event Planner</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <span
              className={cx(
                "hidden rounded-full px-2.5 py-1 font-mono text-[10px] uppercase tracking-wider ring-1 sm:inline-flex",
                run.mode === "ai" || (!run.mode && health?.mode === "ai")
                  ? "bg-emerald-400/10 text-emerald-300 ring-emerald-400/25"
                  : "bg-white/5 text-zinc-400 ring-white/10",
              )}
            >
              {modeLabel}
            </span>
            <a
              href="#how"
              className="rounded-lg px-2.5 py-1.5 text-[11.5px] text-zinc-400 transition hover:text-white"
            >
              How it works
            </a>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-[1180px] px-4 pb-20 pt-8 sm:px-6 sm:pt-12">
        <section className="mb-8 max-w-3xl">
          <span className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/[0.03] px-3 py-1 font-mono text-[10px] uppercase tracking-[0.16em] text-zinc-400">
            <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-mind-400" />
            Multi-agent orchestration · PromptWars × Syntax Squad
          </span>
          <h1 className="mt-4 text-3xl font-semibold leading-[1.1] tracking-tight text-white sm:text-[2.6rem]">
            Three agents plan the event.
            <br />
            <span className="text-zinc-500">One of them tries to break it.</span>
          </h1>
          <p className="mt-3 max-w-2xl text-[13.5px] leading-6 text-zinc-400">
            Mastermind splits the work. Workhorse builds the schedule, budget and checklist. Devil&apos;s Advocate
            audits the numbers and sends the plan back until it holds up.
          </p>
        </section>

        <div className="grid gap-5 lg:grid-cols-[340px_minmax(0,1fr)]">
          <div className="min-w-0 space-y-3 lg:sticky lg:top-20 lg:self-start">
            <EventForm
              value={form}
              onChange={setForm}
              onSubmit={() => submit()}
              onDemo={runDemo}
              stress={stress}
              onStressToggle={setStress}
              running={run.running}
              onReset={reset}
              hasPlan={hasResults}
            />

            {run.note && (
              <p
                className={cx(
                  "rounded-xl border px-3 py-2.5 text-[11px] leading-4",
                  run.mode === "ai"
                    ? "border-emerald-400/20 bg-emerald-400/[0.04] text-emerald-200/80"
                    : "border-mind-400/20 bg-mind-400/[0.04] text-mind-300/80",
                )}
              >
                {run.note}
              </p>
            )}
            {run.error && (
              <p className="rounded-xl border border-rose-400/25 bg-rose-500/[0.06] px-3 py-2.5 text-[11px] leading-4 text-rose-200">
                {run.error}
              </p>
            )}
            {run.plan?.notes?.length > 0 && (
              <ul className="space-y-1 rounded-xl border border-white/5 bg-white/[0.02] px-3 py-2 text-[10.5px] text-zinc-500">
                {run.plan.notes.map((note) => (
                  <li key={note}>· {note}</li>
                ))}
              </ul>
            )}

            <div id="how" className="rounded-2xl border border-white/5 bg-white/[0.02] p-4">
              <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-zinc-500">The loop</p>
              <ol className="mt-2 space-y-1.5 text-[11px] leading-4 text-zinc-500">
                <li>1 · Decompose and assign</li>
                <li>2 · Build schedule, budget, checklist</li>
                <li>3 · Audit totals and timing</li>
                <li>4 · Correct and re-check</li>
              </ol>
            </div>
          </div>

          <div className="min-w-0 space-y-5">
            {!run.started ? (
              <section className="rounded-2xl border border-white/10 bg-ink-900/40 p-5">
                <p className="font-mono text-[10px] uppercase tracking-[0.22em] text-zinc-500">Meet the trio</p>
                <div className="mt-3 grid gap-3 sm:grid-cols-3">
                  {DEFAULT_AGENTS.map((agent, index) => (
                    <div key={agent.id} className="rounded-xl border border-white/5 bg-white/[0.02] p-3">
                      <span
                        className={cx(
                          "font-mono text-[10px]",
                          index === 0 ? "text-mind-400" : index === 1 ? "text-horse-400" : "text-devil-400",
                        )}
                      >
                        0{index + 1}
                      </span>
                      <p className="mt-1 text-[13px] font-medium text-zinc-200">{agent.name}</p>
                      <p className="mt-0.5 text-[11px] leading-4 text-zinc-500">{agent.tagline}</p>
                    </div>
                  ))}
                </div>
                <div className="mt-4 rounded-xl border border-dashed border-white/10 p-5 text-center">
                  <p className="text-[12.5px] text-zinc-400">Fill the brief and run the trio.</p>
                  <p className="mt-1 text-[11px] text-zinc-600">
                    Status, reasoning, handoffs and the audited dashboard appear here.
                  </p>
                </div>
              </section>
            ) : (
              <>
                {run.stressTest?.injected?.length > 0 && !run.plan && (
                  <div className="pop-in rounded-xl border border-devil-400/25 bg-devil-400/[0.05] p-3">
                    <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-devil-400">
                      Stress test · faults injected
                    </p>
                    <ul className="mt-1 space-y-1">
                      {run.stressTest.injected.map((fault) => (
                        <li key={fault.fault} className="text-[11px] leading-4 text-zinc-400">
                          <span className="font-mono text-[10px] uppercase tracking-wider text-zinc-300">
                            {fault.label}
                          </span>{" "}
                          {fault.detail}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
                <AgentPipeline
                  agents={run.plan?.agents ?? DEFAULT_AGENTS}
                  stages={run.stages}
                  handoffs={run.handoffs}
                  running={run.running}
                />
                {hasResults && (
                  <ResultsPanel
                    plan={run.plan}
                    event={run.event}
                    workhorse={workhorse}
                    advocate={advocate}
                  />
                )}
                {run.running && !hasResults && (
                  <div className="flex items-center gap-3 rounded-2xl border border-white/5 bg-white/[0.02] px-4 py-6">
                    <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/10 border-t-mind-400" />
                    <p className="text-[12px] text-zinc-400">
                      The trio is working. Each agent reports here as soon as it finishes.
                    </p>
                  </div>
                )}
              </>
            )}
          </div>
        </div>

        <footer className="mt-12 flex flex-wrap items-center justify-between gap-2 border-t border-white/5 pt-4 font-mono text-[10px] uppercase tracking-[0.14em] text-zinc-600">
          <span>FastAPI · React · Tailwind</span>
          <span>Three agents, one audited plan</span>
        </footer>
      </main>
    </div>
  );
}
