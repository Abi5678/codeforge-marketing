import { useState } from "react";
import { CheckCircle2, XCircle, X, Folder } from "lucide-react";
import type { BuiltApp } from "@/lib/api";
import { currency, relativeTime } from "@/lib/format";

const SHADOW_ROTATION = [
  "shadow-pop-yellow",
  "shadow-pop-pink",
  "shadow-pop-mint",
  "shadow-pop-violet",
];

export function BuiltGallery({ apps }: { apps: BuiltApp[] | null }) {
  const [open, setOpen] = useState<BuiltApp | null>(null);

  return (
    <section className="sticker p-5 md:p-6">
      <div className="mb-5 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="inline-block h-3 w-3 rounded-sm border-2 border-ink bg-quaternary" />
          <h2 className="font-display text-sm font-extrabold uppercase tracking-wider">
            Built Apps
          </h2>
          <span className="rounded-full border-2 border-ink bg-card px-2 py-0.5 font-mono text-[10px] font-bold">
            {apps?.length ?? 0}
          </span>
        </div>
      </div>

      {!apps && <div className="text-sm text-muted-foreground">Loading…</div>}
      {apps && apps.length === 0 && (
        <div className="rounded-xl border-2 border-dashed border-ink/40 p-10 text-center text-sm text-muted-foreground">
          No builds yet — the agents are warming up 🛠️
        </div>
      )}

      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {apps?.map((a, i) => {
          const tests = a.tests_passed ?? 0;
          const passing = tests > 0;
          const shadow = SHADOW_ROTATION[i % SHADOW_ROTATION.length];
          return (
            <button
              key={i}
              onClick={() => setOpen(a)}
              className={`group relative flex flex-col gap-2 rounded-2xl border-2 border-ink bg-card p-4 text-left transition-transform duration-300 ease-[cubic-bezier(0.34,1.56,0.64,1)] hover:-translate-x-[2px] hover:-translate-y-[2px] hover:rotate-[-1deg] ${shadow}`}
            >
              {/* floating lead-id sticker */}
              <span className="absolute -right-2 -top-2 rounded-full border-2 border-ink bg-accent px-2 py-0.5 font-mono text-[10px] font-bold text-accent-foreground">
                #{a.lead_id}
              </span>

              <div className="font-display text-2xl font-extrabold tabular-nums">
                {currency(a.price_usd ?? 0)}
              </div>

              <div
                className={`inline-flex items-center gap-1.5 self-start rounded-full border-2 border-ink px-2 py-0.5 text-[10px] font-extrabold uppercase tracking-wider ${
                  passing ? "bg-quaternary" : "bg-destructive text-destructive-foreground"
                }`}
              >
                {passing ? (
                  <CheckCircle2 className="h-3 w-3" strokeWidth={2.5} />
                ) : (
                  <XCircle className="h-3 w-3" strokeWidth={2.5} />
                )}
                {tests} test{tests === 1 ? "" : "s"}
              </div>

              <div
                className="flex items-center gap-1.5 truncate font-mono text-[11px] text-muted-foreground"
                title={a.app_dir}
              >
                <Folder className="h-3 w-3 shrink-0" strokeWidth={2.5} />
                <span className="truncate">{a.app_dir ?? "—"}</span>
              </div>

              <div className="mt-1 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                {relativeTime(a.ts)}
              </div>
            </button>
          );
        })}
      </div>

      {open && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-ink/40 p-4 backdrop-blur-sm"
          onClick={() => setOpen(null)}
        >
          <div
            onClick={(e) => e.stopPropagation()}
            className="max-h-[80vh] w-full max-w-2xl overflow-hidden rounded-2xl border-2 border-ink bg-card shadow-pop-lg"
          >
            <div className="flex items-center justify-between border-b-2 border-ink bg-tertiary px-5 py-3">
              <h3 className="font-display text-sm font-extrabold uppercase tracking-widest">
                Build · <span className="font-mono">#{open.lead_id}</span>
              </h3>
              <button
                onClick={() => setOpen(null)}
                className="rounded-full border-2 border-ink bg-card p-1.5 shadow-pop-sm hover:bg-secondary"
              >
                <X className="h-3.5 w-3.5" strokeWidth={2.5} />
              </button>
            </div>
            <pre className="max-h-[70vh] overflow-auto bg-muted p-5 font-mono text-xs">
              {JSON.stringify(open, null, 2)}
            </pre>
          </div>
        </div>
      )}
    </section>
  );
}
