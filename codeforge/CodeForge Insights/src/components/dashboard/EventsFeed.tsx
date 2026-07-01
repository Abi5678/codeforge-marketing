import { useEffect, useRef } from "react";
import type { EventItem } from "@/lib/api";
import { relativeTime } from "@/lib/format";

function stageTone(stage?: string): string {
  if (!stage) return "bg-card";
  if (/won|paid|build/i.test(stage)) return "bg-quaternary";
  if (/lost|fail/i.test(stage)) return "bg-destructive text-destructive-foreground";
  if (/reply|converse|negotiate/i.test(stage)) return "bg-accent text-accent-foreground";
  if (/contact|outreach/i.test(stage)) return "bg-tertiary";
  return "bg-secondary/60";
}

function summarize(payload?: Record<string, unknown>): string {
  if (!payload) return "";
  const parts: string[] = [];
  for (const k of ["lead_id", "company", "price_usd", "stage"]) {
    if (payload[k] !== undefined) parts.push(`${k}=${String(payload[k])}`);
  }
  const s = parts.join(" · ");
  return s.length > 90 ? s.slice(0, 90) + "…" : s;
}

export function EventsFeed({ events }: { events: EventItem[] | null }) {
  const scrollRef = useRef<HTMLDivElement>(null);
  const userScrolledRef = useRef(false);

  useEffect(() => {
    const el = scrollRef.current;
    if (!el || userScrolledRef.current) return;
    el.scrollTop = 0;
  }, [events]);

  return (
    <section className="sticker flex h-full flex-col p-5">
      <div className="mb-4 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="inline-block h-3 w-3 rounded-sm border-2 border-ink bg-secondary" />
          <h2 className="font-display text-sm font-extrabold uppercase tracking-wider">
            Recent Events
          </h2>
        </div>
        <span className="rounded-full border-2 border-ink bg-card px-2 py-0.5 font-mono text-[10px] font-bold">
          {events?.length ?? 0}
        </span>
      </div>

      <div
        ref={scrollRef}
        onScroll={(e) => {
          userScrolledRef.current = (e.target as HTMLDivElement).scrollTop > 20;
        }}
        className="max-h-[560px] flex-1 space-y-2 overflow-y-auto pr-1"
      >
        {!events && (
          <div className="rounded-xl border-2 border-dashed border-ink/40 p-5 text-sm text-muted-foreground">
            Loading…
          </div>
        )}
        {events && events.length === 0 && (
          <div className="rounded-xl border-2 border-dashed border-ink/40 p-8 text-center text-sm text-muted-foreground">
            No events yet
          </div>
        )}
        {events?.map((e, i) => (
          <div
            key={i}
            className="rounded-xl border-2 border-ink bg-card p-3 text-xs shadow-pop-sm"
          >
            <div className="flex items-center justify-between gap-2">
              <span
                className={`inline-block rounded-full border-2 border-ink px-2 py-0.5 text-[10px] font-extrabold uppercase tracking-wider ${stageTone(
                  e.stage,
                )}`}
              >
                {e.stage ?? "—"}
              </span>
              <span className="font-mono text-[10px] text-muted-foreground">
                {relativeTime(e.ts ?? e.timestamp)}
              </span>
            </div>
            <div className="mt-2 truncate font-semibold">
              {e.action ?? "—"}
              {e.lead_id && (
                <span className="ml-2 rounded-md border-2 border-ink bg-tertiary/40 px-1.5 py-0.5 font-mono text-[10px]">
                  #{e.lead_id}
                </span>
              )}
            </div>
            {summarize(e.payload) && (
              <div className="mt-1 truncate font-mono text-[11px] text-muted-foreground">
                {summarize(e.payload)}
              </div>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}
