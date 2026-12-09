import { cx, usd } from "../lib/format.js";

export const AGENT_STYLE = {
  mastermind: {
    text: "text-mind-400",
    border: "border-mind-400/30",
    chip: "bg-mind-400/10 text-mind-400",
    dot: "bg-mind-400",
    glow: "shadow-[0_0_40px_-18px_rgba(245,193,75,0.9)]",
  },
  workhorse: {
    text: "text-horse-400",
    border: "border-horse-400/30",
    chip: "bg-horse-400/10 text-horse-400",
    dot: "bg-horse-400",
    glow: "shadow-[0_0_40px_-18px_rgba(79,216,200,0.9)]",
  },
  advocate: {
    text: "text-devil-400",
    border: "border-devil-400/30",
    chip: "bg-devil-400/10 text-devil-400",
    dot: "bg-devil-400",
    glow: "shadow-[0_0_40px_-18px_rgba(251,132,132,0.9)]",
  },
};

const STATUS_COPY = {
  idle: "Standby",
  working: "Working",
  done: "Complete",
  error: "Error",
};

function StatusPill({ status }) {
  const active = status === "working";
  const done = status === "done";
  return (
    <span
      className={cx(
        "inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider ring-1",
        active && "bg-mind-400/10 text-mind-400 ring-mind-400/30",
        done && "bg-emerald-400/10 text-emerald-300 ring-emerald-400/25",
        status === "error" && "bg-rose-500/10 text-rose-300 ring-rose-400/30",
        (!active && !done && status !== "error") && "bg-white/5 text-zinc-500 ring-white/10",
      )}
    >
      <span className="relative flex h-1.5 w-1.5">
        {active && <span className={cx("absolute inline-flex h-full w-full animate-ping rounded-full opacity-70", done ? "bg-emerald-400" : "bg-mind-400")} />}
        <span
          className={cx(
            "relative inline-flex h-1.5 w-1.5 rounded-full",
            done ? "bg-emerald-400" : active ? "bg-mind-400" : status === "error" ? "bg-rose-400" : "bg-zinc-600",
          )}
        />
      </span>
      {STATUS_COPY[status] ?? "Standby"}
    </span>
  );
}

function Metabar({ agent, result }) {
  if (!result) return null;
  if (agent === "mastermind") {
    return (
      <div className="flex flex-wrap gap-1.5">
        {result.tasks?.slice(0, 4).map((task) => (
          <span key={task.id} className="rounded bg-white/5 px-1.5 py-0.5 font-mono text-[10px] text-zinc-400">
            {task.id} · {task.owner}
          </span>
        ))}
        {(result.tasks?.length ?? 0) > 4 && (
          <span className="font-mono text-[10px] text-zinc-600">+{result.tasks.length - 4} more</span>
        )}
      </div>
    );
  }
  if (agent === "workhorse") {
    const total = (result.budget ?? []).reduce((sum, line) => sum + Number(line.amount || 0), 0);
    return (
      <div className="grid grid-cols-3 gap-1 text-center">
        {[
          ["Spend", usd(total)],
          ["Blocks", result.schedule?.length ?? 0],
          ["Tasks", result.checklist?.length ?? 0],
        ].map(([label, value]) => (
          <div key={label} className="rounded bg-white/[0.03] py-1">
            <p className="font-mono text-[10px] text-zinc-600">{label}</p>
            <p className="font-mono text-[11px] text-zinc-300">{value}</p>
          </div>
        ))}
      </div>
    );
  }
  const issues = result.issues ?? [];
  const open = issues.filter((issue) => issue.status !== "resolved").length;
  return (
    <div className="flex items-center justify-between rounded bg-white/[0.03] px-2 py-1">
      <span className="font-mono text-[10px] uppercase tracking-wider text-zinc-500">
        {issues.length} issue{issues.length === 1 ? "" : "s"}
      </span>
      <span className={cx("font-mono text-[10px]", open ? "text-devil-400" : "text-emerald-300")}>
        {open ? `${open} open` : "all clear"}
      </span>
    </div>
  );
}

function Details({ agent, result }) {
  if (!result) return null;
  const rows =
    agent === "mastermind"
      ? (result.tasks ?? []).slice(0, 3).map((task) => task.title)
      : agent === "advocate"
        ? (result.issues ?? []).slice(0, 3).map((issue) => `${issue.status === "resolved" ? "✓" : "!"} ${issue.title}`)
        : (result.checklist ?? []).slice(0, 3).map((item) => item.task);

  if (rows.length === 0) return null;
  return (
    <ul className="space-y-1 border-t border-white/5 pt-2">
      {rows.map((row) => (
        <li key={row} className="line-clamp-1 text-[11px] leading-4 text-zinc-500">
          {row}
        </li>
      ))}
    </ul>
  );
}

export default function AgentPipeline({ agents = [], stages = {}, handoffs = [], running }) {
  const route = ["mastermind"];
  handoffs.forEach((handoff) => {
    const target = handoff.to === "advocate" ? "advocate" : handoff.to;
    if (route[route.length - 1] !== target) route.push(target);
  });
  const names = { mastermind: "Mastermind", workhorse: "Workhorse", advocate: "Devil's Advocate" };

  return (
    <section className="space-y-3">
      <div className="flex items-end justify-between">
        <div>
          <p className="font-mono text-[10px] uppercase tracking-[0.22em] text-zinc-500">Orchestration</p>
          <h2 className="mt-1 text-lg font-semibold text-white">Three agents, one plan</h2>
        </div>
        <span className="font-mono text-[10px] uppercase tracking-wider text-zinc-600">
          {running ? "live run" : "run log"}
        </span>
      </div>

      {handoffs.length > 0 && (
        <div className="flex flex-wrap items-center gap-1.5 rounded-lg border border-white/5 bg-white/[0.02] px-3 py-2">
          {route.map((step, index) => (
            <span key={`${step}-${index}`} className="flex items-center gap-1.5">
              {index > 0 && <span className="font-mono text-[10px] text-zinc-600">→</span>}
              <span
                className={cx(
                  "rounded-full px-2 py-0.5 font-mono text-[9.5px] uppercase tracking-wider",
                  step === "mastermind" && "bg-mind-400/10 text-mind-400",
                  step === "workhorse" && "bg-horse-400/10 text-horse-400",
                  step === "advocate" && "bg-devil-400/10 text-devil-400",
                )}
              >
                {names[step] ?? step}
              </span>
            </span>
          ))}
        </div>
      )}

      <div className="grid gap-3 sm:grid-cols-3">
        {agents.map((agent, index) => {
          const style = AGENT_STYLE[agent.id] ?? AGENT_STYLE.mastermind;
          const stage = stages[agent.id] ?? { status: "idle" };
          const active = stage.status === "working";
          return (
            <article
              key={agent.id}
              className={cx(
                "relative flex flex-col overflow-hidden rounded-xl border bg-ink-900/70 p-4 transition",
                active ? cx(style.border, style.glow) : "border-white/10",
              )}
            >
              {active && (
                <span className="absolute inset-x-0 top-0 h-px overflow-hidden">
                  <span className={cx("flow-line relative block h-px w-full", "bg-white/5")} />
                </span>
              )}
              <div className="flex items-center justify-between">
                <span className={cx("flex h-7 w-7 items-center justify-center rounded-md font-mono text-[11px] font-semibold", style.chip)}>
                  {String(index + 1).padStart(2, "0")}
                </span>
                <StatusPill status={stage.status} />
              </div>
              <h3 className={cx("mt-3 text-sm font-semibold", style.text)}>{agent.name}</h3>
              <p className="font-mono text-[10px] uppercase tracking-wider text-zinc-600">{agent.role}</p>

              <p className="mt-2.5 min-h-[3.5rem] text-[11.5px] leading-[1.45] text-zinc-400">
                {stage.result?.summary ?? stage.message ?? agent.tagline}
              </p>

              <div className="mt-auto space-y-2 pt-2">
                <Metabar agent={agent.id} result={stage.result} />
                <Details agent={agent.id} result={stage.result} />
                {stage.round === 2 && (
                  <p className="font-mono text-[10px] text-emerald-300/80">revision pass 2</p>
                )}
              </div>
            </article>
          );
        })}
      </div>

      {handoffs.length > 0 && (
        <div className="rounded-xl border border-white/5 bg-white/[0.02] p-3">
          <p className="mb-2 font-mono text-[10px] uppercase tracking-[0.2em] text-zinc-600">Handoffs</p>
          <ul className="space-y-1.5">
            {handoffs.slice(-4).map((handoff, index) => (
              <li key={`${handoff.from}-${index}`} className="fade-up flex gap-2 text-[11.5px] leading-4 text-zinc-400">
                <span className="shrink-0 font-mono text-[10px] uppercase tracking-wider text-zinc-600">
                  {handoff.from} → {handoff.to}
                </span>
                <span className="text-zinc-400">{handoff.message}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
