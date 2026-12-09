export const usd = (value, digits = 0) =>
  new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(Number(value) || 0);

export const cx = (...parts) => parts.filter(Boolean).join(" ");

export const compact = (value) =>
  new Intl.NumberFormat("en-US", { notation: "compact", maximumFractionDigits: 1 }).format(
    Number(value) || 0,
  );

export const dayLabel = (iso) => {
  if (!iso) return "";
  const date = new Date(`${iso}T12:00:00`);
  return date.toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric" });
};

export const severityStyle = {
  critical: "text-rose-200 bg-rose-500/15 ring-rose-400/30",
  high: "text-orange-200 bg-orange-500/15 ring-orange-400/30",
  medium: "text-amber-200 bg-amber-500/10 ring-amber-400/25",
  low: "text-sky-200 bg-sky-500/10 ring-sky-400/25",
};
