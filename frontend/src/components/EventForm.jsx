import { useMemo, useState } from "react";
import { cx, dayLabel, usd } from "../lib/format.js";

const FIELD =
  "w-full min-w-0 rounded-lg border border-white/10 bg-ink-950/70 px-3 py-2.5 text-sm text-zinc-100 placeholder:text-zinc-600 outline-none transition focus:border-mind-400/60 focus:ring-4 focus:ring-mind-400/10";

const QUICK = [
  { label: "Wedding", event_type: "Rooftop wedding", budget: 45000, guests: 120, inDays: 96 },
  { label: "Conference", event_type: "AI product conference", budget: 78000, guests: 260, inDays: 64 },
  { label: "Launch", event_type: "Product launch party", budget: 26000, guests: 90, inDays: 38 },
];

function isoInDays(days) {
  const date = new Date();
  date.setDate(date.getDate() + Number(days));
  return date.toISOString().slice(0, 10);
}

const SUGGESTIONS = [
  "Wedding",
  "Product launch party",
  "Tech conference",
  "Corporate gala",
  "Birthday party",
  "Team offsite",
];

export default function EventForm({
  value,
  onChange,
  onSubmit,
  onDemo,
  running,
  onReset,
  hasPlan,
  stress,
  onStressToggle,
}) {
  const [showSuggestions, setShowSuggestions] = useState(false);
  const minDate = useMemo(() => new Date().toISOString().slice(0, 10), []);
  const errors = useMemo(() => {
    const list = [];
    if (!value.event_type.trim()) list.push("Add an event type.");
    if (!value.event_date) list.push("Pick a date.");
    if (!(Number(value.total_budget) > 0)) list.push("Budget must be above zero.");
    if (!(Number(value.guest_count) > 0)) list.push("Guest count must be above zero.");
    return list;
  }, [value]);

  const set = (key) => (event) => onChange({ ...value, [key]: event.target.value });

  const applyQuick = (preset) => {
    onChange({
      event_type: preset.event_type,
      event_date: isoInDays(preset.inDays),
      total_budget: String(preset.budget),
      guest_count: String(preset.guests),
    });
    setShowSuggestions(false);
  };

  return (
    <section className="rounded-2xl border border-white/10 bg-ink-900/70 p-5 shadow-[0_20px_60px_-30px_rgba(0,0,0,0.9)] backdrop-blur">
      <div className="flex items-center justify-between">
        <div>
          <p className="font-mono text-[10px] uppercase tracking-[0.22em] text-zinc-500">Event brief</p>
          <h2 className="mt-1 text-lg font-semibold text-white">What are we planning?</h2>
        </div>
        <span className="whitespace-nowrap rounded-full bg-white/5 px-2.5 py-1 font-mono text-[10px] uppercase tracking-widest text-zinc-400">
          Step 1
        </span>
      </div>

      <button
        type="button"
        onClick={onDemo}
        disabled={running}
        className="mt-4 flex w-full items-center gap-3 rounded-xl border border-horse-400/25 bg-horse-400/[0.06] px-3 py-2.5 text-left transition hover:border-horse-400/50 hover:bg-horse-400/10 disabled:opacity-50"
      >
        <span className="flex h-7 w-7 items-center justify-center rounded-full bg-horse-400/15 font-mono text-[11px] text-horse-400">
          1×
        </span>
        <span className="min-w-0">
          <span className="block text-[12px] font-medium text-zinc-100">Run the sample birthday event</span>
          <span className="block text-[10.5px] text-zinc-500">45 guests · $8,000 · fills the form and starts the trio</span>
        </span>
      </button>

      <form
        className="mt-5 space-y-4"
        onSubmit={(event) => {
          event.preventDefault();
          if (errors.length === 0 && !running) onSubmit();
        }}
      >
        <div className="relative">
          <label htmlFor="event_type" className="mb-1.5 block font-mono text-[10px] uppercase tracking-[0.18em] text-zinc-500">
            Event type
          </label>
          <input
            id="event_type"
            className={FIELD}
            placeholder="Rooftop wedding, hackathon, gala…"
            value={value.event_type}
            onChange={set("event_type")}
            onFocus={() => setShowSuggestions(true)}
            onBlur={() => window.setTimeout(() => setShowSuggestions(false), 120)}
            autoComplete="off"
          />
          {showSuggestions && (
            <div className="absolute z-20 mt-1 w-full overflow-hidden rounded-lg border border-white/10 bg-ink-850 shadow-xl">
              {SUGGESTIONS.filter((item) =>
                item.toLowerCase().includes(value.event_type.trim().toLowerCase()),
              )
                .slice(0, 5)
                .map((item) => (
                  <button
                    key={item}
                    type="button"
                    onMouseDown={(event) => event.preventDefault()}
                    onClick={() => {
                      onChange({ ...value, event_type: item });
                      setShowSuggestions(false);
                    }}
                    className="block w-full px-3 py-2 text-left text-sm text-zinc-300 hover:bg-white/5 hover:text-white"
                  >
                    {item}
                  </button>
                ))}
            </div>
          )}
        </div>

        <div>
          <label htmlFor="event_date" className="mb-1.5 block font-mono text-[10px] uppercase tracking-[0.18em] text-zinc-500">
            Event date
          </label>
          <input
            id="event_date"
            type="date"
            min={minDate}
            className={FIELD}
            value={value.event_date}
            onChange={set("event_date")}
          />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <div>
            <label htmlFor="total_budget" className="mb-1.5 block font-mono text-[10px] uppercase tracking-[0.18em] text-zinc-500">
              Total budget
            </label>
            <div className="relative">
              <span className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-sm text-zinc-500">$</span>
              <input
                id="total_budget"
                type="number"
                min="1"
                step="any"
                className={cx(FIELD, "pl-7 font-mono")}
                placeholder="45000"
                value={value.total_budget}
                onChange={set("total_budget")}
              />
            </div>
          </div>
          <div>
            <label htmlFor="guest_count" className="mb-1.5 block font-mono text-[10px] uppercase tracking-[0.18em] text-zinc-500">
              Guests
            </label>
            <input
              id="guest_count"
              type="number"
              min="1"
              step="1"
              className={cx(FIELD, "font-mono")}
              placeholder="120"
              value={value.guest_count}
              onChange={set("guest_count")}
            />
          </div>
        </div>

        {Number(value.total_budget) > 0 && Number(value.guest_count) > 0 && (
          <p className="rounded-lg bg-white/[0.03] px-3 py-2 font-mono text-[11px] text-zinc-400">
            {usd(Number(value.total_budget) / Number(value.guest_count), 0)} per guest
            {value.event_date ? ` · ${dayLabel(value.event_date)}` : ""}
          </p>
        )}

        <label className="flex cursor-pointer items-start gap-3 rounded-lg border border-white/10 bg-white/[0.02] p-3 transition hover:border-white/20">
          <input
            type="checkbox"
            checked={Boolean(stress)}
            onChange={(event) => onStressToggle(event.target.checked)}
            className="peer sr-only"
          />
          <span className="relative mt-0.5 inline-flex h-4 w-7 shrink-0 items-center rounded-full bg-white/10 transition after:absolute after:left-0.5 after:h-3 after:w-3 after:rounded-full after:bg-zinc-400 after:transition peer-checked:bg-devil-400/60 peer-checked:after:translate-x-3 peer-checked:after:bg-white" />
          <span className="min-w-0">
            <span className="block text-[11.5px] font-medium text-zinc-200">Stress test</span>
            <span className="mt-0.5 block text-[10.5px] leading-4 text-zinc-500">
              Inject a budget overrun, a schedule conflict and a missing task. Watch the agents detect and fix them.
            </span>
          </span>
        </label>

        <button
          type="submit"
          disabled={running || errors.length > 0}
          className="group relative w-full overflow-hidden rounded-lg bg-mind-400 px-4 py-3 text-sm font-semibold text-ink-950 transition hover:bg-mind-400/90 disabled:cursor-not-allowed disabled:bg-white/10 disabled:text-zinc-500"
        >
          {running ? (
            <span className="flex items-center justify-center gap-2">
              <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-ink-950/30 border-t-ink-950" />
              Agents working…
            </span>
          ) : (
            <span className="flex items-center justify-center gap-2">
              {hasPlan ? "Re-plan this event" : "Run the agent trio"}
              <span aria-hidden className="transition group-hover:translate-x-0.5">→</span>
            </span>
          )}
        </button>

        {errors.length > 0 && (
          <p className="text-center text-[11px] text-zinc-500">{errors[0]}</p>
        )}
      </form>

      <div className="mt-5 border-t border-white/5 pt-4">
        <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-zinc-500">Try a demo brief</p>
        <div className="mt-2 flex flex-wrap gap-2">
          {QUICK.map((preset) => (
            <button
              key={preset.label}
              type="button"
              onClick={() => applyQuick(preset)}
              className="rounded-full border border-white/10 bg-white/[0.03] px-3 py-1.5 text-xs text-zinc-300 transition hover:border-mind-400/40 hover:text-white"
            >
              {preset.label}
            </button>
          ))}
        </div>
      </div>

      {hasPlan && (
        <button
          type="button"
          onClick={onReset}
          className="mt-4 w-full rounded-lg border border-white/10 py-2 text-xs text-zinc-400 transition hover:border-white/20 hover:text-white"
        >
          Clear dashboard
        </button>
      )}
    </section>
  );
}
