import { useMemo, useState } from "react";
import { ArrowUpDown, Filter } from "lucide-react";
import type { Lead } from "@/lib/api";

type SortKey = keyof Lead;

const COLUMNS: { key: SortKey; label: string; align?: "right" }[] = [
  { key: "lead_id", label: "Lead ID" },
  { key: "company", label: "Company" },
  { key: "score", label: "Score", align: "right" },
  { key: "stage", label: "Stage" },
  { key: "last_action", label: "Last Action" },
  { key: "outreach_count", label: "Outreach", align: "right" },
];

function stageTone(stage?: string): string {
  if (!stage) return "bg-card";
  if (/won/i.test(stage)) return "bg-quaternary";
  if (/lost/i.test(stage)) return "bg-destructive text-destructive-foreground";
  if (/negotiate|converse|reply/i.test(stage))
    return "bg-accent text-accent-foreground";
  if (/outreach|contact/i.test(stage)) return "bg-tertiary";
  return "bg-secondary/60";
}

export function LeadsTable({ leads }: { leads: Lead[] | null }) {
  const [sortKey, setSortKey] = useState<SortKey>("score");
  const [asc, setAsc] = useState(false);
  const [stageFilter, setStageFilter] = useState<string>("ALL");

  const stages = useMemo(() => {
    const set = new Set<string>();
    leads?.forEach((l) => l.stage && set.add(l.stage));
    return ["ALL", ...Array.from(set).sort()];
  }, [leads]);

  const rows = useMemo(() => {
    const filtered = (leads ?? []).filter(
      (l) => stageFilter === "ALL" || l.stage === stageFilter,
    );
    return [...filtered].sort((a, b) => {
      const av = a[sortKey];
      const bv = b[sortKey];
      if (av == null) return 1;
      if (bv == null) return -1;
      if (typeof av === "number" && typeof bv === "number") return asc ? av - bv : bv - av;
      return asc
        ? String(av).localeCompare(String(bv))
        : String(bv).localeCompare(String(av));
    });
  }, [leads, sortKey, asc, stageFilter]);

  const toggleSort = (key: SortKey) => {
    if (sortKey === key) setAsc(!asc);
    else {
      setSortKey(key);
      setAsc(false);
    }
  };

  return (
    <section className="sticker p-5 md:p-6">
      <div className="mb-4 flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <span className="inline-block h-3 w-3 rounded-sm border-2 border-ink bg-tertiary" />
          <h2 className="font-display text-sm font-extrabold uppercase tracking-wider">
            Leads
          </h2>
          <span className="rounded-full border-2 border-ink bg-card px-2 py-0.5 font-mono text-[10px] font-bold">
            {rows.length}
          </span>
        </div>
        <label className="flex items-center gap-2 rounded-full border-2 border-ink bg-card px-3 py-1 text-xs shadow-pop-sm">
          <Filter className="h-3.5 w-3.5" strokeWidth={2.5} />
          <select
            value={stageFilter}
            onChange={(e) => setStageFilter(e.target.value)}
            className="bg-transparent font-display text-xs font-bold uppercase tracking-wider outline-none"
          >
            {stages.map((s) => (
              <option key={s} value={s} className="bg-card text-foreground">
                {s}
              </option>
            ))}
          </select>
        </label>
      </div>

      <div className="overflow-x-auto rounded-xl border-2 border-ink">
        <table className="w-full text-sm">
          <thead className="bg-muted">
            <tr className="border-b-2 border-ink text-left">
              {COLUMNS.map((c) => (
                <th
                  key={c.key}
                  className={`px-4 py-2.5 ${c.align === "right" ? "text-right" : ""}`}
                >
                  <button
                    onClick={() => toggleSort(c.key)}
                    className={`inline-flex items-center gap-1 font-display text-[10px] font-extrabold uppercase tracking-widest hover:text-accent ${
                      sortKey === c.key ? "text-accent" : ""
                    }`}
                  >
                    {c.label}
                    <ArrowUpDown className="h-3 w-3" strokeWidth={2.5} />
                  </button>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="bg-card">
            {!leads && (
              <tr>
                <td colSpan={COLUMNS.length} className="px-4 py-8 text-center text-muted-foreground">
                  Loading…
                </td>
              </tr>
            )}
            {leads && rows.length === 0 && (
              <tr>
                <td colSpan={COLUMNS.length} className="px-4 py-8 text-center text-muted-foreground">
                  No leads
                </td>
              </tr>
            )}
            {rows.map((l, i) => (
              <tr
                key={l.lead_id ?? i}
                className="border-b border-dashed border-ink/20 last:border-0 hover:bg-tertiary/10"
              >
                <td className="px-4 py-2.5 font-mono text-xs">{l.lead_id}</td>
                <td className="px-4 py-2.5 font-semibold">{l.company ?? "—"}</td>
                <td className="px-4 py-2.5 text-right font-mono font-bold tabular-nums">
                  {l.score ?? "—"}
                </td>
                <td className="px-4 py-2.5">
                  <span
                    className={`inline-block rounded-full border-2 border-ink px-2 py-0.5 text-[10px] font-extrabold uppercase tracking-wider ${stageTone(
                      l.stage,
                    )}`}
                  >
                    {l.stage ?? "—"}
                  </span>
                </td>
                <td className="px-4 py-2.5 text-muted-foreground">
                  {l.last_action ?? "—"}
                </td>
                <td className="px-4 py-2.5 text-right font-mono font-bold tabular-nums">
                  {l.outreach_count ?? 0}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
