import { useMemo, useState } from "react";
import AuditPanel from "./AuditPanel.jsx";
import { cx, severityStyle, usd } from "../lib/format.js";

const TABS = [
  { id: "schedule", label: "Schedule" },
  { id: "budget", label: "Budget" },
  { id: "checklist", label: "Checklist" },
  { id: "risks", label: "Risk report" },
];

const SEGMENTS = [
  "bg-mind-400",
  "bg-horse-400",
  "bg-devil-400",
  "bg-sky-400",
  "bg-violet-400",
  "bg-emerald-400",
  "bg-amber-300",
  "bg-rose-300",
  "bg-teal-300",
  "bg-indigo-300",
];

function Guardian({ label, value, sub, tone = "default" }) {
  return (
    <div className="min-w-0 rounded-xl border border-white/10 bg-ink-900/60 p-3">
      <p className="font-mono text-[9px] uppercase leading-3 tracking-[0.1em] text-zinc-600">{label}</p>
      <p
        className={cx(
          "mt-0.5 font-mono text-[17px] font-semibold leading-6",
          tone === "good" ? "text-emerald-300" : tone === "warn" ? "text-mind-400" : tone === "bad" ? "text-rose-300" : "text-zinc-100",
        )}
      >
        {value}
      </p>
      {sub && <p className="mt-0.5 text-[10px] leading-3.5 text-zinc-500">{sub}</p>}
    </div>
  );
}

function Schedule({ schedule, corrections, validation }) {
  const adjusted = useMemo(() => {
    const map = new Map();
    corrections
      .filter((item) => item.category === "schedule" && item.target)
      .forEach((item) => map.set(item.target, item));
    return map;
  }, [corrections]);
  const scheduleFixes = corrections.filter((item) => item.category === "schedule");

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center gap-x-3 gap-y-1 rounded-lg border border-white/5 bg-white/[0.02] px-3 py-2 font-mono text-[10px] uppercase tracking-wider text-zinc-500">
        <span>{schedule.length} blocks</span>
        <span>{validation?.schedule?.conflicts ?? 0} conflicts</span>
        <span>setup buffer {validation?.schedule?.setup_buffer_minutes ?? "—"} min</span>
        <span>needs {validation?.schedule?.required_setup_minutes ?? "—"} min setup</span>
      </div>

      {scheduleFixes.length > 0 && (
        <div className="mb-3 rounded-lg border border-mind-400/20 bg-mind-400/[0.04] px-3 py-2">
          <p className="font-mono text-[9.5px] uppercase tracking-[0.16em] text-mind-400">
            Timeline corrections after validation
          </p>
          <ul className="mt-1 space-y-0.5">
            {scheduleFixes.map((item) => (
              <li key={item.action} className="text-[11px] leading-4 text-zinc-400">
                {item.action}
                {item.before && item.after && (
                  <span className="ml-1 font-mono text-[10px] text-zinc-600">
                    ({item.before} → {item.after})
                  </span>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}

      <ol className="relative space-y-2 border-l border-white/10 pl-4">
        {schedule.map((block, index) => {
          const fix = adjusted.get(block.title);
          return (
            <li key={`${block.start}-${index}`} className="fade-up relative" style={{ animationDelay: `${index * 25}ms` }}>
              <span className="absolute -left-[21px] top-3.5 h-2 w-2 rounded-full bg-ink-600 ring-4 ring-ink-950" />
              <div className="flex items-start gap-3 rounded-lg border border-white/5 bg-white/[0.02] p-3 transition hover:border-white/10 hover:bg-white/[0.04]">
                <div className="w-14 shrink-0">
                  <p className="font-mono text-xs text-zinc-200">{block.start}</p>
                  <p className="font-mono text-[10px] text-zinc-600">{block.end}</p>
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <p className="text-[13px] font-medium text-zinc-100">{block.title}</p>
                    {fix && (
                      <span className="rounded bg-mind-400/10 px-1.5 py-0.5 font-mono text-[9px] uppercase tracking-wider text-mind-400">
                        adjusted
                      </span>
                    )}
                  </div>
                  <p className="mt-0.5 font-mono text-[10px] uppercase tracking-wider text-zinc-500">
                    {block.owner} · {block.duration_minutes} min
                  </p>
                </div>
              </div>
            </li>
          );
        })}
      </ol>
    </div>
  );
}

function Budget({ budget, guardian }) {
  const total = budget.reduce((sum, line) => sum + Number(line.amount || 0), 0);
  const max = Math.max(...budget.map((line) => Number(line.amount || 0)), 1);
  const balanced = guardian ? guardian.balanced : Math.abs(total - (guardian?.target ?? total)) < 1;

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-white/5 bg-white/[0.02] px-3 py-2">
        <span className="font-mono text-[11px] text-zinc-400">
          Allocated {usd(total)}{" "}
          <span className="text-zinc-600">/ envelope {usd(guardian?.target ?? total)}</span>
        </span>
        <span
          className={cx(
            "rounded-full px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider ring-1",
            balanced
              ? "bg-emerald-400/10 text-emerald-300 ring-emerald-400/25"
              : "bg-rose-500/10 text-rose-300 ring-rose-400/30",
          )}
        >
          {balanced ? "Within budget" : `Over by ${usd(total - (guardian?.target ?? total))}`}
        </span>
      </div>

      <div className="mb-3 flex h-2.5 w-full overflow-hidden rounded-full bg-white/5">
        {budget.map((line, index) => (
          <div
            key={line.category}
            className={cx(SEGMENTS[index % SEGMENTS.length], "h-full opacity-80 first:rounded-l-full last:rounded-r-full")}
            style={{ width: `${(Number(line.amount || 0) / Math.max(total, 1)) * 100}%` }}
            title={`${line.category}: ${usd(line.amount)}`}
          />
        ))}
      </div>

      <ul className="divide-y divide-white/5 overflow-hidden rounded-lg border border-white/5">
        {budget.map((line, index) => (
          <li key={line.category} className="bg-white/[0.015] px-3 py-2.5">
            <div className="flex items-baseline justify-between gap-3">
              <p className="flex min-w-0 items-center gap-2 text-[13px] text-zinc-200">
                <span className={cx("h-1.5 w-1.5 shrink-0 rounded-full", SEGMENTS[index % SEGMENTS.length])} />
                <span className="truncate">{line.category}</span>
                {String(line.category).toLowerCase().includes("conting") && (
                  <span className="shrink-0 rounded bg-emerald-400/10 px-1.5 py-0.5 font-mono text-[9px] uppercase tracking-wider text-emerald-300">
                    reserve
                  </span>
                )}
              </p>
              <p className="shrink-0 font-mono text-xs text-zinc-100">{usd(line.amount)}</p>
            </div>
            <div className="mt-1.5 flex items-center gap-2">
              <div className="h-1 flex-1 overflow-hidden rounded-full bg-white/5">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-mind-500/70 to-mind-400 transition-[width] duration-700"
                  style={{ width: `${Math.max(3, (Number(line.amount || 0) / max) * 100)}%` }}
                />
              </div>
              <span className="w-9 text-right font-mono text-[10px] text-zinc-500">
                {Number(line.share || 0).toFixed(1)}%
              </span>
            </div>
            {line.notes && <p className="mt-1 line-clamp-1 text-[10.5px] text-zinc-600">{line.notes}</p>}
          </li>
        ))}
      </ul>

      <div className="mt-2 flex items-center justify-between rounded-lg bg-white/[0.03] px-3 py-2">
        <span className="font-mono text-[11px] uppercase tracking-wider text-zinc-500">Total allocated</span>
        <span className="font-mono text-sm font-semibold text-mind-400">{usd(total)}</span>
      </div>
      <p className="mt-2 text-[10.5px] leading-4 text-zinc-600">
        All amounts are planning estimates generated from category shares. They are not live market quotes.
      </p>
    </div>
  );
}

function Checklist({ checklist }) {
  const [checked, setChecked] = useState({});
  const phases = useMemo(() => {
    const order = ["10 weeks out", "8 weeks out", "6 weeks out", "4 weeks out", "3 weeks out", "1 week out", "Day of", "After"];
    const grouped = new Map();
    checklist.forEach((item, index) => {
      const list = grouped.get(item.phase) ?? [];
      list.push({ ...item, index });
      grouped.set(item.phase, list);
    });
    return [...grouped.entries()].sort((a, b) => {
      const ai = order.indexOf(a[0]);
      const bi = order.indexOf(b[0]);
      return (ai === -1 ? 99 : ai) - (bi === -1 ? 99 : bi);
    });
  }, [checklist]);

  const total = checklist.length;
  const done = Object.values(checked).filter(Boolean).length;
  const pct = total ? Math.round((done / total) * 100) : 0;

  return (
    <div>
      <div className="mb-4 flex items-center gap-3">
        <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-white/5">
          <div
            className="h-full rounded-full bg-gradient-to-r from-horse-500 to-horse-400 transition-[width] duration-500"
            style={{ width: `${pct}%` }}
          />
        </div>
        <span className="font-mono text-[10px] text-zinc-500">
          {done}/{total} done
        </span>
      </div>
      <div className="space-y-4">
        {phases.map(([phase, items]) => (
          <div key={phase}>
            <p className="mb-1.5 font-mono text-[10px] uppercase tracking-[0.18em] text-zinc-500">{phase}</p>
            <ul className="space-y-1">
              {items.map((item) => (
                <li key={item.index}>
                  <label className="flex cursor-pointer items-start gap-2.5 rounded-md px-2 py-1.5 transition hover:bg-white/[0.03]">
                    <input
                      type="checkbox"
                      checked={Boolean(checked[item.index])}
                      onChange={(event) =>
                        setChecked((prev) => ({ ...prev, [item.index]: event.target.checked }))
                      }
                      className="mt-0.5 h-3.5 w-3.5 shrink-0 appearance-none rounded border border-white/20 bg-transparent transition checked:border-horse-400 checked:bg-horse-400/80 focus:outline-none"
                    />
                    <span
                      className={cx(
                        "text-[12.5px] leading-5",
                        checked[item.index] ? "text-zinc-500 line-through" : "text-zinc-300",
                      )}
                    >
                      {item.task}
                      <span className="ml-2 font-mono text-[9.5px] uppercase tracking-wider text-zinc-600">
                        {item.owner}
                      </span>
                    </span>
                  </label>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </div>
  );
}

function Risks({ audit, risks }) {
  const open = (audit ?? []).filter((row) => row.status === "open");
  return (
    <div className="space-y-5">
      {open.length > 0 && (
        <div>
          <p className="mb-2 font-mono text-[10px] uppercase tracking-[0.18em] text-rose-300">
            Open issues ({open.length})
          </p>
          <ul className="space-y-2">
            {open.map((issue) => (
              <li key={`${issue.id}-${issue.title}`} className="rounded-lg border border-devil-400/25 bg-devil-400/[0.06] p-3">
                <div className="flex flex-wrap items-center gap-2">
                  <span
                    className={cx(
                      "rounded px-1.5 py-0.5 font-mono text-[9.5px] uppercase tracking-wider ring-1",
                      severityStyle[issue.severity] ?? severityStyle.medium,
                    )}
                  >
                    {issue.severity}
                  </span>
                  <p className="text-[13px] font-medium text-zinc-100">{issue.title}</p>
                </div>
                <p className="mt-1 text-[11.5px] leading-[1.5] text-zinc-500">{issue.detail}</p>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div>
        <p className="mb-2 font-mono text-[10px] uppercase tracking-[0.18em] text-zinc-500">Risk register</p>
        <div className="grid gap-2 sm:grid-cols-2">
          {risks.map((risk) => (
            <div key={risk.title} className="rounded-lg border border-white/5 bg-white/[0.02] p-3">
              <div className="flex items-start justify-between gap-2">
                <p className="text-[12.5px] font-medium text-zinc-200">{risk.title}</p>
                <span
                  className={cx(
                    "shrink-0 rounded px-1.5 py-0.5 font-mono text-[9.5px] uppercase tracking-wider ring-1",
                    severityStyle[risk.severity] ?? severityStyle.medium,
                  )}
                >
                  {risk.severity}
                </span>
              </div>
              <p className="mt-1 text-[11px] leading-[1.45] text-zinc-500">{risk.impact}</p>
              <p className="mt-1.5 text-[11px] leading-[1.45] text-zinc-400">
                <span className="font-mono text-[9.5px] uppercase tracking-wider text-zinc-600">Mitigate · </span>
                {risk.mitigation}
              </p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export default function ResultsPanel({ plan, event, workhorse, advocate }) {
  const [tab, setTab] = useState("schedule");
  const schedule = workhorse?.schedule ?? [];
  const budget = workhorse?.budget ?? [];
  const checklist = workhorse?.checklist ?? [];
  const risks = plan?.risks ?? [];
  const validation = plan?.validation;
  const guardian = validation?.budget;
  const audit = plan?.audit ?? [];
  const corrections = plan?.corrections ?? [];
  const total = budget.reduce((sum, line) => sum + Number(line.amount || 0), 0);

  const counts = {
    schedule: schedule.length,
    budget: budget.length,
    checklist: checklist.length,
    risks: risks.length + audit.filter((row) => row.status === "open").length,
  };

  return (
    <section className="overflow-hidden rounded-2xl border border-white/10 bg-ink-900/60 backdrop-blur">
      <div className="border-b border-white/5 p-4 sm:p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.22em] text-zinc-500">Final dashboard</p>
            <h2 className="mt-1 text-xl font-semibold text-white">{event?.event_type}</h2>
            <p className="mt-0.5 font-mono text-[11px] text-zinc-500">
              {event?.event_date_label} · {event?.guest_count} guests · {usd(event?.total_budget)} envelope
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {plan?.stress_test?.enabled && (
              <span className="rounded-full bg-devil-400/10 px-2.5 py-1 font-mono text-[10px] uppercase tracking-wider text-devil-400 ring-1 ring-devil-400/30">
                stress test
              </span>
            )}
            {plan?.mode && (
              <span
                className={cx(
                  "rounded-full px-2.5 py-1 font-mono text-[10px] uppercase tracking-wider ring-1",
                  plan.mode === "ai"
                    ? "bg-emerald-400/10 text-emerald-300 ring-emerald-400/25"
                    : "bg-mind-400/10 text-mind-400 ring-mind-400/25",
                )}
              >
                {plan.mode === "ai" ? `live ai · ${plan.model}` : plan.mode === "fallback" ? "fallback demo" : "demo engine"}
              </span>
            )}
            {plan?.meta?.duration_ms != null && (
              <span className="font-mono text-[10px] text-zinc-600">{(plan.meta.duration_ms / 1000).toFixed(1)}s</span>
            )}
          </div>
        </div>

        <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-4">
          <Guardian
            label="Total allocated"
            value={usd(guardian?.allocated ?? total)}
            sub={`of ${usd(guardian?.target ?? event?.total_budget)} envelope`}
            tone={guardian?.within_budget === false ? "bad" : "default"}
          />
          <Guardian
            label="Remaining balance"
            value={usd(guardian?.remaining ?? 0)}
            sub={guardian?.remaining > 0.5 ? "not yet assigned" : "fully allocated"}
            tone={(guardian?.remaining ?? 0) > 0.5 ? "warn" : "good"}
          />
          <Guardian
            label="Cost per guest"
            value={usd(guardian?.per_guest ?? 0)}
            sub={`envelope ${usd(guardian?.budget_per_guest ?? 0)} per guest`}
          />
          <Guardian
            label="Contingency"
            value={usd(guardian?.contingency ?? 0)}
            sub={`${Number(guardian?.contingency_pct ?? 0).toFixed(1)}% reserve`}
            tone="good"
          />
        </div>

        <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 font-mono text-[10px] uppercase tracking-wider text-zinc-600">
          <span>{schedule.length} agenda blocks</span>
          <span>{plan?.meta?.rounds ?? 1} review round{(plan?.meta?.rounds ?? 1) > 1 ? "s" : ""}</span>
          <span>{corrections.length} corrections</span>
          <span>{checklist.length} checklist items</span>
          <span className="text-zinc-500">prices are estimates</span>
        </div>
      </div>

      <div className="space-y-4 border-b border-white/5 bg-black/10 p-4 sm:p-5">
        <AuditPanel
          audit={audit}
          verdict={advocate?.verdict ?? plan?.advocate?.verdict}
          stress={plan?.stress_test}
          validation={validation}
          corrections={corrections}
        />
      </div>

      <div className="flex gap-1 overflow-x-auto border-b border-white/5 px-3 pt-2 scrollbar-thin">
        {TABS.map((item) => (
          <button
            key={item.id}
            type="button"
            onClick={() => setTab(item.id)}
            className={cx(
              "relative whitespace-nowrap rounded-t-md px-3 py-2 text-[12.5px] transition",
              tab === item.id ? "text-white" : "text-zinc-500 hover:text-zinc-300",
            )}
          >
            {item.label}
            <span className="ml-1.5 rounded bg-white/5 px-1 py-0.5 font-mono text-[9.5px] text-zinc-500">
              {counts[item.id]}
            </span>
            {tab === item.id && <span className="absolute inset-x-2 -bottom-px h-0.5 rounded-full bg-mind-400" />}
          </button>
        ))}
      </div>

      <div className="max-h-[560px] overflow-y-auto p-4 scrollbar-thin sm:p-5">
        {tab === "schedule" && <Schedule schedule={schedule} corrections={corrections} validation={validation} />}
        {tab === "budget" && <Budget budget={budget} guardian={guardian} />}
        {tab === "checklist" && <Checklist checklist={checklist} />}
        {tab === "risks" && <Risks audit={audit} risks={risks} />}
      </div>
    </section>
  );
}
