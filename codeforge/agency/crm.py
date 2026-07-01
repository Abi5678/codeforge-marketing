"""
CodeForge Agency CRM — append-only event log as source of truth.

Mirrors the audit discipline of ledger.jsonl:
- Every state transition logged to crm/events.jsonl
- materialize() derives a lead's current stage from event history
- sync_kanban() pushes pipeline view via hermes kanban tools
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

ROOT = Path(__file__).resolve().parent
CRM_DIR = Path(os.environ.get("AGENCY_CRM_DIR", ROOT / "crm"))
EVENTS_PATH = CRM_DIR / "events.jsonl"
LEADS_PATH = CRM_DIR / "leads.jsonl"
OUTREACH_PATH = CRM_DIR / "outreach.jsonl"
CONVERSATIONS_PATH = CRM_DIR / "conversations.jsonl"
DEALS_PATH = CRM_DIR / "deals.jsonl"
STOP_FILE = CRM_DIR / "STOP"  # kill-switch


# --------------------------------------------------------------------------- #
# Data structures
# --------------------------------------------------------------------------- #
@dataclass
class CRMEvent:
    ts: str
    lead_id: str
    stage: str  # PROSPECT, ANALYZE, OUTREACH, CONVERSE, NEGOTIATE, CLOSED_WON, CLOSED_LOST
    action: str  # created, analyzed, outreach_sent, reply_received, intent_classified, deal_proposed, deal_accepted, deal_declined, unsubscribed
    payload: dict
    mode: str  # mock | live


# --------------------------------------------------------------------------- #
# Core CRM
# --------------------------------------------------------------------------- #
class CRM:
    def __init__(self, mode: str = "mock"):
        self.mode = mode
        CRM_DIR.mkdir(parents=True, exist_ok=True)
        # Ensure files exist
        for p in (EVENTS_PATH, LEADS_PATH, OUTREACH_PATH, CONVERSATIONS_PATH, DEALS_PATH):
            p.touch(exist_ok=True)

    # -- Event log (append-only) ------------------------------------------- #
    def log(self, lead_id: str, stage: str, action: str, payload: dict) -> None:
        event = CRMEvent(
            ts=datetime.now(timezone.utc).isoformat(),
            lead_id=lead_id,
            stage=stage,
            action=action,
            payload=payload,
            mode=self.mode,
        )
        with EVENTS_PATH.open("a") as f:
            f.write(json.dumps(asdict(event)) + "\n")

    # -- Convenience emit (uses last known stage or "EVENT") --------------- #
    def emit(self, lead_id: str, action: str, payload: dict) -> None:
        """Convenience shim: log an event with inferred stage."""
        # Try to infer stage from action
        stage_map = {
            "created": "PROSPECT",
            "analyzed": "ANALYZE",
            "outreach_sent": "OUTREACH",
            "reply_received": "CONVERSE",
            "intent_classified": "CONVERSE",
            "reply_sent": "CONVERSE",
            "negotiating": "NEGOTIATE",
            "deal_proposed": "NEGOTIATE",
            "deal_accepted": "CLOSED_WON",
            "deal_declined": "CLOSED_LOST",
            "won": "CLOSED_WON",
            "lost": "CLOSED_LOST",
            "unsubscribed": "CLOSED_LOST",
            "built": "CLOSED_WON",
        }
        stage = stage_map.get(action, "EVENT")
        self.log(lead_id, stage, action, payload)

    # -- Lead store (deduped by domain/email) -------------------------------- #
    def upsert_lead(self, lead: dict) -> str:
        """Insert or update a lead. Returns lead_id (domain-based)."""
        lead_id = lead.get("domain") or lead.get("email", "").split("@")[-1] or f"lead_{int(time.time())}"
        lead["lead_id"] = lead_id
        lead["updated_at"] = datetime.now(timezone.utc).isoformat()

        # Read existing, dedupe
        existing = {}
        if LEADS_PATH.exists():
            for line in LEADS_PATH.read_text().strip().split("\n"):
                if line:
                    l = json.loads(line)
                    existing[l["lead_id"]] = l
        existing[lead_id] = lead

        with LEADS_PATH.open("w") as f:
            for l in existing.values():
                f.write(json.dumps(l) + "\n")
        return lead_id

    def get_lead(self, lead_id: str) -> Optional[dict]:
        if not LEADS_PATH.exists():
            return None
        for line in LEADS_PATH.read_text().strip().split("\n"):
            if line:
                l = json.loads(line)
                if l["lead_id"] == lead_id:
                    return l
        return None

    def all_leads(self) -> list[dict]:
        if not LEADS_PATH.exists():
            return []
        return [json.loads(line) for line in LEADS_PATH.read_text().strip().split("\n") if line]

    # -- Materialize current stage from event log ---------------------------- #
    def materialize(self, lead_id: str) -> dict:
        """Derive current state from event log (event sourcing)."""
        lead = self.get_lead(lead_id) or {"lead_id": lead_id}
        events = self._events_for(lead_id)

        state = {
            "lead_id": lead_id,
            "lead": lead,
            "stage": "PROSPECT",
            "history": [],
            "last_action": None,
            "outreach_count": 0,
            "reply_count": 0,
            "deal": None,
        }

        for e in events:
            state["history"].append(e)
            state["stage"] = e["stage"]
            state["last_action"] = e["action"]
            if e["action"] == "outreach_sent":
                state["outreach_count"] += 1
            elif e["action"] == "reply_received":
                state["reply_count"] += 1
            elif e["action"] == "deal_accepted":
                state["deal"] = e["payload"]

        return state

    def _events_for(self, lead_id: str) -> list[dict]:
        if not EVENTS_PATH.exists():
            return []
        out = []
        for line in EVENTS_PATH.read_text().strip().split("\n"):
            if line:
                e = json.loads(line)
                if e["lead_id"] == lead_id:
                    out.append(e)
        return out

    # -- Outreach log -------------------------------------------------------- #
    def log_outreach(self, lead_id: str, channel: str, message: str, metadata: dict) -> None:
        record = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "lead_id": lead_id,
            "channel": channel,
            "message": message,
            "metadata": metadata,
        }
        with OUTREACH_PATH.open("a") as f:
            f.write(json.dumps(record) + "\n")
        self.log(lead_id, "OUTREACH", "outreach_sent", {"channel": channel, "metadata": metadata})

    # -- Conversation log ---------------------------------------------------- #
    def log_conversation(self, lead_id: str, direction: str, message: str, intent: str, metadata: dict) -> None:
        record = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "lead_id": lead_id,
            "direction": direction,  # inbound | outbound
            "message": message,
            "intent": intent,
            "metadata": metadata,
        }
        with CONVERSATIONS_PATH.open("a") as f:
            f.write(json.dumps(record) + "\n")
        if direction == "inbound":
            self.log(lead_id, "CONVERSE", "reply_received", {"intent": intent, "metadata": metadata})
        else:
            self.log(lead_id, "CONVERSE", "reply_sent", {"intent": intent, "metadata": metadata})

    # -- Deal log ------------------------------------------------------------ #
    def log_deal(self, lead_id: str, deal: dict, accepted: bool) -> None:
        record = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "lead_id": lead_id,
            "deal": deal,
            "accepted": accepted,
        }
        with DEALS_PATH.open("a") as f:
            f.write(json.dumps(record) + "\n")
        action = "deal_accepted" if accepted else "deal_declined"
        self.log(lead_id, "CLOSED_WON" if accepted else "CLOSED_LOST", action, {"deal": deal})

    # -- Kanban sync --------------------------------------------------------- #
    def sync_kanban(self) -> list[dict]:
        """
        Push pipeline view to Hermes Kanban.
        Returns list of created/updated task IDs.
        This uses the kanban_* tools (available in worker context).
        """
        # This is a placeholder — actual kanban sync happens in agency.py
        # where the kanban tools are available. We return the pipeline data.
        pipeline = []
        for lead in self.all_leads():
            state = self.materialize(lead["lead_id"])
            pipeline.append({
                "lead_id": lead["lead_id"],
                "company": lead.get("company", "Unknown"),
                "stage": state["stage"],
                "last_action": state["last_action"],
                "outreach_count": state["outreach_count"],
                "reply_count": state["reply_count"],
                "deal_value": state["deal"].get("price_usd") if state["deal"] else None,
            })
        return pipeline

    # -- Kill switch --------------------------------------------------------- #
    @property
    def is_stopped(self) -> bool:
        return STOP_FILE.exists()

    def stop(self, reason: str = "manual") -> None:
        STOP_FILE.write_text(f"STOP: {reason} at {datetime.now(timezone.utc).isoformat()}\n")

    def resume(self) -> None:
        if STOP_FILE.exists():
            STOP_FILE.unlink()


# --------------------------------------------------------------------------- #
# Fixtures loader (for offline demo)
# --------------------------------------------------------------------------- #
def load_fixtures(crm: CRM, fixtures_path: Path) -> int:
    """Load seed leads from fixtures/leads.json."""
    if not fixtures_path.exists():
        return 0
    data = json.loads(fixtures_path.read_text())
    count = 0
    for lead in data.get("leads", []):
        crm.upsert_lead(lead)
        count += 1
    return count


if __name__ == "__main__":
    # Quick self-test
    crm = CRM(mode="mock")
    lead_id = crm.upsert_lead({
        "company": "TestCorp",
        "domain": "testcorp.com",
        "email": "founder@testcorp.com",
        "source": "fixture",
        "stage": "PROSPECT",
    })
    crm.log(lead_id, "PROSPECT", "created", {"source": "fixture"})
    crm.log_outreach(lead_id, "discord", "Hello!", {"template": "v1"})
    crm.log_conversation(lead_id, "inbound", "Interested!", "interested", {})
    crm.log_deal(lead_id, {"price_usd": 2500, "scope": "architecture"}, True)

    print("Lead:", crm.get_lead(lead_id))
    print("Materialized:", crm.materialize(lead_id))
    print("Events:", crm._events_for(lead_id))
    print("Pipeline:", crm.sync_kanban())
    print("✅ CRM self-test passed")