import { useEffect, useRef, useState } from "react";
import { TrendingUp, TrendingDown } from "lucide-react";
import type { PnL } from "@/lib/api";
import { currency } from "@/lib/format";

function useCountUp(target: number, duration = 500) {
  const [value, setValue] = useState(target);
  const fromRef = useRef(target);
  useEffect(() => {
    const start = performance.now();
    const from = fromRef.current;
    let raf = 0;
    const tick = (t: number) => {
      const p = Math.min(1, (t - start) / duration);
      const eased = 1 - Math.pow(1 - p, 3);
      setValue(from + (target - from) * eased);
      if (p < 1) raf = requestAnimationFrame(tick);
      else fromRef.current = target;
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [target, duration]);
  return value;
}

function SectionHeader({ title, swatch }: { title: string; swatch: string }) {
  return (
    <div className="flex items-center gap-2">
      <span
        className="inline-block h-3 w-3 rounded-sm border-2 border-ink"
        style={{ background: swatch }}
      />
      <h2 className="font-display text-sm font-extrabold uppercase tracking-wider">
        {title}
      </h2>
    </div>
  );
}

export function PnLPanel({ data }: { data: PnL | null }) {
  const earned = useCountUp(data?.earned ?? 0);
  const spent = useCountUp(data?.spent ?? 0);
  const net = useCountUp(data?.net ?? 0);
  const positive = (data?.net ?? 0) >= 0;

  return (
    <section className="sticker p-5 md:p-6">
      <div className="mb-5 flex items-center justify-between">
        <SectionHeader title="Profit & Loss" swatch="var(--color-quaternary)" />
        {data?.mode && (
          <span
            className={`rounded-full border-2 border-ink px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-widest ${
              data.mode === "live"
                ? "bg-quaternary text-ink"
                : "bg-tertiary text-ink"
            }`}
          >
            {data.mode} money
          </span>
        )}
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-[1fr_1fr_1.6fr]">
        <Stat label="Earned" value={currency(earned)} tone="mint" />
        <Stat label="Spent" value={currency(spent)} tone="pink" />

        {/* HERO Net P&L — biggest, brightest, impossible to miss */}
        <div
          className={`relative overflow-hidden rounded-2xl border-2 border-ink p-5 ${
            positive ? "bg-quaternary" : "bg-destructive"
          } text-ink shadow-pop-lg`}
        >
          {/* decorative confetti */}
          <span className="pointer-events-none absolute -right-4 -top-4 h-16 w-16 rounded-full border-2 border-ink bg-tertiary" />
          <span className="pointer-events-none absolute right-10 bottom-3 h-3 w-3 rotate-12 border-2 border-ink bg-card" />

          <div className="relative flex items-center justify-between">
            <span className="font-display text-xs font-extrabold uppercase tracking-widest">
              Net {positive ? "Profit" : "Loss"}
            </span>
            <span className="rounded-full border-2 border-ink bg-card p-1.5">
              {positive ? (
                <TrendingUp className="h-4 w-4" strokeWidth={2.5} />
              ) : (
                <TrendingDown className="h-4 w-4" strokeWidth={2.5} />
              )}
            </span>
          </div>
          <div className="relative mt-2 font-display text-5xl font-extrabold tabular-nums md:text-6xl">
            {currency(net, true)}
          </div>
          <div className="relative mt-1 text-xs font-semibold">
            {positive ? "in the green ✨" : "in the red"} · the only number that matters
          </div>
        </div>
      </div>
    </section>
  );
}

function Stat({
  label,
  value,
  tone,
}: {
  label: string;
  value: string;
  tone: "mint" | "pink";
}) {
  const bg = tone === "mint" ? "bg-quaternary/30" : "bg-secondary/25";
  return (
    <div className={`rounded-2xl border-2 border-ink p-4 ${bg}`}>
      <div className="font-display text-[11px] font-extrabold uppercase tracking-widest text-muted-foreground">
        {label}
      </div>
      <div className="mt-1.5 font-display text-3xl font-bold tabular-nums">
        {value}
      </div>
    </div>
  );
}
