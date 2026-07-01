export function currency(n: number, sign = false): string {
  const abs = Math.abs(n).toLocaleString("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  });
  if (!sign) return abs;
  return n >= 0 ? `+${abs}` : `-${abs}`;
}

export function relativeTime(input: string | number | undefined | null): string {
  if (!input) return "—";
  const d = typeof input === "number" ? new Date(input * (input < 1e12 ? 1000 : 1)) : new Date(input);
  if (isNaN(d.getTime())) return String(input);
  const diff = (Date.now() - d.getTime()) / 1000;
  if (diff < 60) return `${Math.floor(diff)}s ago`;
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return d.toLocaleString();
}
