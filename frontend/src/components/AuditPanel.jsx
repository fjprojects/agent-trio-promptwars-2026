import { cx, severityStyle, usd } from "../lib/format.js";

const STATUS_STYLE = {
  resolved: "bg-emerald-400/10 text-emerald-300 ring-emerald-400/25",
  cleared: "bg-emerald-400/10 text-emerald-300 ring-emerald-400/25",
  open: "bg-rose-500/15 text-rose-200 ring-rose-400/30",
};

const STATUS_LABEL = {
  resolved: "Fixed & verified",
  cleared: "Cleared on re-audit",
  open: "Still open",
};

const FAULT_STYLE = {
  budget_overrun: "text-rose-300",
  schedule_conflict: "text-mind-400",
  missing_task: "text-sky-300",
};

export default function AuditPanel({ audit = [], verdict, stress, validation, corrections = [] }) {
  const open = audit.filter((row) => row.status === "open").length;
  const closed = audit.length - open;
  const approved = verdict === "approved";
  const budget = validation?.budget;
  const schedule = validation?.schedule;

  return (
    <section className="overflow-hidden rounded-2xl border border-white/10 bg-ink-900/60">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/5 px-4 py-3">
        <div>
          <p className="font-mono text-[10px] uppercase tracking-[0.22em] text-zinc-500">Audit &amp; repair log</p>
          <h3 className="mt-0.5 text-[15px] font-semibold text-white">
            What the Devil&apos;s Advocate found
          </h3>
        </div>
        <div className="flex items-center gap-2">
          <span className="rounded-full bg-white/5 px-2 py-0.5 font-mono text-[10px] text-zinc-400">
            {audit.length} detected
          </span>
          <span className="rounded-full bg-emerald-400/10 px-2 py-0.5 font-mono text-[10px] text-emerald-300">
            {closed} closed
          </span>
          <span
            className={cx(
              "rounded-full px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider ring-1",
              approved
                ? "bg-emerald-400/10 text-emerald-300 ring-emerald-400/25"
                : "bg-rose-500/15 text-rose-200 ring-rose-400/30",
            )}
          >
            {approved ? "approved" : `${open} open`}
          </span>
        </div>
      </div>

      {stress?.enabled && stress.injected?.length > 0 && (
        <div className="border-b border-devil-400/20 bg-devil-400/[0.05] px-4 py-3">
          <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-devil-400">
            Stress test · {stress.injected.length} faults injected on purpose
          </p>
          <ul className="mt-1.5 space-y-1">
            {stress.injected.map((fault) => (
              <li key={fault.fault} className="text-[11px] leading-4 text-zinc-400">
                <span className={cx("font-mono text-[10px] uppercase tracking-wider", FAULT_STYLE[fault.fault])}>
                  {fault.label}
                </span>{" "}
                {fault.detail}
              </li>
            ))}
          </ul>
        </div>
      )}

      {audit.length === 0 ? (
        <p className="px-4 py-5 text-[12px] text-zinc-400">
          The draft passed every check on the first audit. No corrections were needed.
        </p>
      ) : (
        <ul className="divide-y divide-white/5">
          {audit.map((row) => (
            <li key={`${row.id}-${row.title}`} className="px-4 py-3">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="font-mono text-[10px] text-zinc-600">{row.id}</span>
                <span
                  className={cx(
                    "rounded px-1.5 py-0.5 font-mono text-[9px] uppercase tracking-wider ring-1",
                    severityStyle[row.severity] ?? severityStyle.medium,
                  )}
                >
                  {row.severity}
                </span>
                <span className="font-mono text-[9px] uppercase tracking-wider text-zinc-600">{row.category}</span>
                <p className="text-[12.5px] font-medium text-zinc-100">{row.title}</p>
                <span
                  className={cx(
                    "ml-auto rounded-full px-2 py-0.5 font-mono text-[9px] uppercase tracking-wider ring-1",
                    STATUS_STYLE[row.status] ?? STATUS_STYLE.open,
                  )}
                >
                  {STATUS_LABEL[row.status] ?? row.status}
                </span>
              </div>
              {row.detail && <p className="mt-1 text-[11px] leading-[1.45] text-zinc-500">{row.detail}</p>}
              {row.correction && (
                <div className="mt-1.5 rounded-md border border-white/5 bg-white/[0.025] px-2 py-1.5">
                  <p className="font-mono text-[9px] uppercase tracking-[0.14em] text-zinc-600">Correction</p>
                  <p className="mt-0.5 text-[11.5px] leading-[1.45] text-zinc-300">{row.correction}</p>
                  {(row.before || row.after) && (
                    <p className="mt-1 font-mono text-[10px] leading-4 text-zinc-500">
                      {row.before && row.after ? (
                        <>
                          {row.before} <span className="text-zinc-600">→</span> {row.after}
                        </>
                      ) : (
                        <>{row.after ? `After: ${row.after}` : `Before: ${row.before}`}</>
                      )}
                    </p>
                  )}
                </div>
              )}
              <p className="mt-1 font-mono text-[9.5px] uppercase tracking-wider text-zinc-600">{row.verification}</p>
            </li>
          ))}
        </ul>
      )}

      {validation && (
        <div className="flex flex-wrap items-center gap-x-4 gap-y-1 border-t border-white/5 bg-black/20 px-4 py-2.5 font-mono text-[10px] uppercase tracking-wider text-zinc-500">
          <span className="text-emerald-300/90">Final validation</span>
          <span>
            budget {usd(budget?.allocated)} / {usd(budget?.target)}
          </span>
          <span>{usd(budget?.contingency)} reserve</span>
          <span>setup buffer {schedule?.setup_buffer_minutes ?? "—"} min</span>
          <span>{open === 0 ? "no open issues" : `${open} open`}</span>
          <span>{corrections.length} corrections applied</span>
        </div>
      )}
    </section>
  );
}
