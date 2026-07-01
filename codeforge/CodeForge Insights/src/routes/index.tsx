import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useRef, useState } from "react";
import { Sparkles } from "lucide-react";
import { usePoll } from "@/lib/usePoll";
import type { BuiltApp, EventItem, Funnel as FunnelT, Lead, PnL } from "@/lib/api";
import { StatusBar } from "@/components/dashboard/StatusBar";
import { PnLPanel } from "@/components/dashboard/PnLPanel";
import { Funnel } from "@/components/dashboard/Funnel";
import { EventsFeed } from "@/components/dashboard/EventsFeed";
import { LeadsTable } from "@/components/dashboard/LeadsTable";
import { BuiltGallery } from "@/components/dashboard/BuiltGallery";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "CodeForge Agency · Live Dashboard" },
      {
        name: "description",
        content:
          "Real-time monitoring dashboard for the CodeForge autonomous AI software development agency.",
      },
      { property: "og:title", content: "CodeForge Agency · Live Dashboard" },
      {
        property: "og:description",
        content: "Funnel, P&L, events, leads and built apps — live.",
      },
    ],
  }),
  component: Dashboard,
});

function useTheme() {
  const [theme, setTheme] = useState<"dark" | "light">("light");
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    const stored = (localStorage.getItem("cf-theme") as "dark" | "light" | null) ?? "light";
    setTheme(stored);
    setMounted(true);
  }, []);

  useEffect(() => {
    if (!mounted) return;
    const root = document.documentElement;
    root.classList.toggle("dark", theme === "dark");
    localStorage.setItem("cf-theme", theme);
  }, [theme, mounted]);

  return {
    theme,
    mounted,
    toggle: () => setTheme((t) => (t === "dark" ? "light" : "dark")),
  };
}

function Dashboard() {
  const { theme, mounted, toggle } = useTheme();

  const health = usePoll<{ status: string }>("/health");
  const funnel = usePoll<FunnelT>("/api/funnel");
  const pnl = usePoll<PnL>("/api/pnl");
  const events = usePoll<EventItem[]>("/api/events?limit=20");
  const leads = usePoll<Lead[]>("/api/leads");
  const built = usePoll<BuiltApp[]>("/api/built");

  const failsRef = useRef(0);
  if (health.error) failsRef.current += 1;
  else if (health.data) failsRef.current = 0;

  const healthy = !!health.data && !health.error;
  const lastUpdated =
    [health, funnel, pnl, events, leads, built]
      .map((p) => p.lastUpdated?.getTime() ?? 0)
      .reduce((a, b) => Math.max(a, b), 0) || null;

  const stale =
    lastUpdated && Date.now() - lastUpdated > 15_000 ? new Date(lastUpdated) : null;

  const refreshAll = () => {
    health.refresh();
    funnel.refresh();
    pnl.refresh();
    events.refresh();
    leads.refresh();
    built.refresh();
  };

  const anyError = health.error || funnel.error || pnl.error;

  return (
    <div className="min-h-screen text-foreground">
      <StatusBar
        healthy={healthy}
        healthError={health.error?.message}
        lastUpdated={lastUpdated ? new Date(lastUpdated) : null}
        mode={pnl.data?.mode}
        onRefresh={refreshAll}
        theme={theme}
        onToggleTheme={toggle}
        showThemeToggle={mounted}
        consecutiveFails={failsRef.current}
      />

      {/* Hero header with confetti decoration */}
      <header className="relative mx-auto max-w-7xl px-6 pt-10 pb-6">
        {/* confetti shapes */}
        <span className="pointer-events-none absolute left-2 top-8 h-16 w-16 rotate-12 rounded-full border-2 border-ink bg-tertiary/70" />
        <span className="pointer-events-none absolute right-32 top-6 h-6 w-6 rotate-45 border-2 border-ink bg-secondary" />
        <span className="pointer-events-none absolute right-6 bottom-2 hidden h-10 w-10 rounded-full border-2 border-ink bg-quaternary md:block" />

        <div className="relative flex flex-wrap items-end justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full border-2 border-ink bg-card px-3 py-1 font-display text-[11px] font-extrabold uppercase tracking-widest shadow-pop-sm">
              <Sparkles className="h-3.5 w-3.5 text-accent" strokeWidth={2.5} />
              CodeForge Agency
            </div>
            <h1 className="mt-3 font-display text-4xl font-extrabold tracking-tight md:text-5xl">
              Live Operations <span className="relative inline-block">
                Dashboard
                <svg
                  className="absolute -bottom-2 left-0 w-full"
                  viewBox="0 0 200 12"
                  preserveAspectRatio="none"
                  aria-hidden
                >
                  <path
                    d="M2 8 Q 50 1 100 8 T 198 8"
                    fill="none"
                    stroke="var(--color-secondary)"
                    strokeWidth="4"
                    strokeLinecap="round"
                  />
                </svg>
              </span>
            </h1>
          </div>
          <div className="rounded-2xl border-2 border-ink bg-card px-4 py-2 text-right text-[11px] shadow-pop-sm">
            <div className="font-mono font-bold">
              {import.meta.env.VITE_API_URL ?? "http://localhost:8000"}
            </div>
            <div className="font-display font-bold uppercase tracking-wider text-muted-foreground">
              Polling every 5s
            </div>
          </div>
        </div>

        {stale && (
          <div className="relative mt-4 rounded-2xl border-2 border-ink bg-tertiary/40 px-4 py-2.5 text-xs font-semibold shadow-pop-sm">
            ⏱ Data may be stale — last successful update at{" "}
            <span className="font-mono font-bold">{stale.toLocaleTimeString()}</span>
          </div>
        )}
      </header>

      {anyError && !health.data && (
        <div className="mx-auto mt-2 max-w-7xl px-6">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border-2 border-ink bg-destructive px-5 py-4 text-sm text-destructive-foreground shadow-pop-lg">
            <div>
              <div className="font-display text-base font-extrabold">
                Cannot reach API
              </div>
              <div className="text-xs opacity-90">
                {anyError.message}. Verify the backend is running at the configured VITE_API_URL.
              </div>
            </div>
            <button onClick={refreshAll} className="btn-candy bg-card text-ink">
              Retry
            </button>
          </div>
        </div>
      )}

      <main className="mx-auto grid max-w-7xl grid-cols-1 gap-5 px-6 pb-12 lg:grid-cols-3">
        <div className="lg:col-span-3">
          <PnLPanel data={pnl.data} />
        </div>

        <div className="lg:col-span-2">
          <Funnel data={funnel.data} />
        </div>

        <div className="lg:col-span-1 lg:row-span-2">
          <EventsFeed events={events.data} />
        </div>

        <div className="lg:col-span-2">
          <LeadsTable leads={leads.data} />
        </div>

        <div className="lg:col-span-3">
          <BuiltGallery apps={built.data} />
        </div>
      </main>

      <footer className="mx-auto max-w-7xl border-t-2 border-dashed border-ink/40 px-6 py-5 text-center font-display text-[11px] font-bold uppercase tracking-widest text-muted-foreground">
        CodeForge Agency · real-time ops · auto-refresh 5s ✨
      </footer>
    </div>
  );
}
