import { RefreshCw, Sun, Moon } from "lucide-react";

type Props = {
  healthy: boolean;
  healthError?: string;
  lastUpdated: Date | null;
  mode?: "live" | "mock";
  onRefresh: () => void;
  theme: "dark" | "light";
  onToggleTheme: () => void;
  consecutiveFails: number;
  showThemeToggle?: boolean;
};

export function StatusBar({
  healthy,
  healthError,
  lastUpdated,
  mode,
  onRefresh,
  theme,
  onToggleTheme,
  consecutiveFails,
  showThemeToggle = true,
}: Props) {
  return (
    <div className="sticky top-0 z-40 flex flex-wrap items-center justify-between gap-3 border-b-2 border-ink bg-background/90 px-5 py-2.5 text-xs backdrop-blur">
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2">
          <span
            className={`status-dot-pulse inline-block h-2.5 w-2.5 rounded-full ${
              healthy
                ? "bg-quaternary text-quaternary"
                : "bg-destructive text-destructive"
            }`}
          />
          <span className="font-display font-bold uppercase tracking-wider">
            {healthy ? "API healthy" : "API down"}
          </span>
          {!healthy && healthError && (
            <span className="hidden truncate font-mono text-muted-foreground sm:inline">
              · {healthError}
            </span>
          )}
          {!healthy && consecutiveFails >= 2 && (
            <button
              onClick={onRefresh}
              className="ml-1 rounded-full border-2 border-ink bg-tertiary px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wider shadow-pop-sm hover:-translate-y-[1px] hover:-translate-x-[1px]"
            >
              Retry
            </button>
          )}
        </div>

        <div className="hidden h-4 w-0.5 bg-ink md:block" />

        <div className="hidden items-center gap-1.5 md:flex">
          <span className="uppercase tracking-wider text-muted-foreground">
            Last update
          </span>
          <span className="font-mono font-semibold">
            {lastUpdated ? lastUpdated.toLocaleTimeString() : "—"}
          </span>
        </div>
      </div>

      <div className="flex items-center gap-2">
        {mode && (
          <span
            className={`rounded-full border-2 border-ink px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-widest ${
              mode === "live"
                ? "bg-quaternary text-ink"
                : "bg-tertiary text-ink"
            }`}
          >
            {mode} money
          </span>
        )}
        <button
          onClick={onRefresh}
          title="Refresh (auto every 5s)"
          className="wiggle-hover rounded-full border-2 border-ink bg-card p-1.5 shadow-pop-sm hover:bg-tertiary"
        >
          <RefreshCw className="h-3.5 w-3.5" strokeWidth={2.5} />
        </button>
        <button
          onClick={onToggleTheme}
          title="Toggle theme"
          className="rounded-full border-2 border-ink bg-card p-1.5 shadow-pop-sm hover:bg-secondary"
        >
          {showThemeToggle ? (
            theme === "dark" ? (
              <Sun className="h-3.5 w-3.5" strokeWidth={2.5} />
            ) : (
              <Moon className="h-3.5 w-3.5" strokeWidth={2.5} />
            )
          ) : (
            <span className="block h-3.5 w-3.5" />
          )}
        </button>
      </div>
    </div>
  );
}
