"""
Funnel + P&L report — reads the CRM event log and shared ledger, no live calls.

    python3.12 report.py [AGENCY_ROOT]   # default /tmp/codeforge-agency
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

CRM_DIR = Path(__file__).resolve().parent / "crm"
STAGE_ORDER = ["PROSPECT", "ANALYZE", "OUTREACH", "CONVERSE", "NEGOTIATE", "CLOSED_WON", "CLOSED_LOST"]


def _read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def report(root: str | Path = "/tmp/codeforge-agency") -> str:
    root = Path(root)
    events = _read_jsonl(CRM_DIR / "events.jsonl")
    leads = _read_jsonl(CRM_DIR / "leads.jsonl")
    counts = Counter(e.get("stage", "UNKNOWN") for e in events)

    lead_ids = {l.get("lead_id") for l in leads if l.get("lead_id")}
    contacted = {e["lead_id"] for e in events if e.get("action") == "outreach_sent"}
    replied = {e["lead_id"] for e in events if e.get("action") == "reply_received"}
    won = {e["lead_id"] for e in events if e.get("action") == "won"}
    built = {e["lead_id"] for e in events if e.get("action") == "built"}

    lines = ["FUNNEL", "------"]
    for stage in STAGE_ORDER:
        bar = "█" * counts.get(stage, 0)
        lines.append(f"  {stage:13} {counts.get(stage, 0):2}  {bar}")

    def pct(n: int, d: int) -> str:
        return f"{(100 * n / d):.0f}%" if d else "—"

    lines += [
        "",
        "CONVERSION",
        "----------",
        f"  prospected -> contacted : {pct(len(contacted), len(lead_ids))}",
        f"  contacted  -> replied   : {pct(len(replied), len(contacted))}",
        f"  replied    -> won       : {pct(len(won), len(replied))}",
        f"  won        -> built     : {pct(len(built), len(won))}",
    ]

    ledger_path = root / "crm" / "ledger.jsonl"
    earned = spent = 0.0
    for line in _read_jsonl(ledger_path):
        if line.get("kind") == "earn":
            earned += float(line.get("amount_usd", 0))
        elif line.get("kind") == "spend":
            spent += float(line.get("amount_usd", 0))

    lines += [
        "",
        "P&L",
        "---",
        f"  earned : ${earned:,.0f}",
        f"  spent  : ${spent:,.2f}",
        f"  net    : ${earned - spent:,.2f}",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    print(report(sys.argv[1] if len(sys.argv) > 1 else "/tmp/codeforge-agency"))
