import type { Funnel as FunnelData } from "@/lib/api";

const STEPS: {
  key: keyof FunnelData;
  label: string;
  color: string;
}[] = [
  { key: "prospected", label: "Prospected", color: "var(--color-accent)" },
  { key: "contacted", label: "Contacted", color: "var(--color-secondary)" },
  { key: "replied", label: "Replied", color: "var(--color-tertiary)" },
  { key: "won", label: "Won", color: "var(--color-quaternary)" },
  { key: "built", label: "Built", color: "var(--color-accent)" },
];

export function Funnel({ data }: { data: FunnelData | null }) {
  const counts = STEPS.map((s) => (data?.[s.key] as number) ?? 0);
  const max = Math.max(...counts, 1);

  return (
    <section className="sticker p-5 md:p-6">
      <div className="mb-5 flex items-center gap-2">
        <span className="inline-block h-3 w-3 rounded-sm border-2 border-ink bg-accent" />
        <h2 className="font-display text-sm font-extrabold uppercase tracking-wider">
          Conversion Funnel
        </h2>
      </div>

      <div className="space-y-3">
        {STEPS.map((s, i) => {
          const count = counts[i];
          const widthPct = (count / max) * 100;
          const prev = counts[i - 1];
          const conv = i > 0 && prev > 0 ? Math.round((count / prev) * 100) : null;
          return (
            <div key={s.key} className="flex items-center gap-3">
              <div className="w-24 shrink-0 font-display text-[11px] font-extrabold uppercase tracking-wider">
                {s.label}
              </div>

              <div className="relative h-9 flex-1 overflow-hidden rounded-full border-2 border-ink bg-card">
                <div
                  className="h-full border-r-2 border-ink transition-[width] duration-500 ease-[cubic-bezier(0.34,1.56,0.64,1)]"
                  style={{
                    width: `${Math.max(widthPct, 4)}%`,
                    background: s.color,
                  }}
                />
                <div className="absolute inset-0 flex items-center px-3">
                  <span className="font-mono text-sm font-bold tabular-nums text-ink mix-blend-difference invert">
                    {count.toLocaleString()}
                  </span>
                </div>
              </div>

              <div className="w-16 shrink-0 text-right">
                {conv !== null ? (
                  <span
                    className={`inline-block rounded-full border-2 border-ink px-2 py-0.5 font-mono text-[11px] font-bold tabular-nums ${
                      conv >= 50
                        ? "bg-quaternary"
                        : conv >= 20
                          ? "bg-tertiary"
                          : "bg-secondary/60"
                    }`}
                  >
                    {conv}%
                  </span>
                ) : (
                  <span className="text-xs text-muted-foreground">—</span>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
