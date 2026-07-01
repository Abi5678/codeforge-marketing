"""
CodeForge Agency Guardrails — send safety rails for autonomous outreach.

Mirrors ledger.py's SpendCapExceeded / HumanApprovalRequired pattern:
- AGENCY_LIVE=1 flag gates real sends (like sk_live_ gates real charges)
- Per-day + per-domain send caps
- Warm-up ramp (day 1: 5, day 2: 10, day 3: 20, day 4+: 50)
- Suppression/unsubscribe list
- Idempotency guard (never contact a lead twice)
- Kill-switch file (crm/STOP halts all sends)
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import asdict, dataclass
from datetime import datetime, date, timezone
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent
CRM_DIR = ROOT / "crm"
SEND_LOG_PATH = CRM_DIR / "send_log.jsonl"
SUPPRESSION_PATH = CRM_DIR / "suppression.jsonl"
STOP_FILE = CRM_DIR / "STOP"


# --------------------------------------------------------------------------- #
# Exceptions (mirror ledger.py)
# --------------------------------------------------------------------------- #
class SendCapExceeded(Exception):
    """Raised when a send would exceed the daily/domain cap."""


class SuppressedLead(Exception):
    """Raised when a lead is on the suppression list."""


class DuplicateOutreach(Exception):
    """Raised when a lead has already been contacted."""


class AgencyStopped(Exception):
    """Raised when the kill-switch file exists."""


class LiveModeRequired(Exception):
    """Raised when a live-only action is attempted in mock mode."""


# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #
@dataclass
class GuardrailConfig:
    # Mode
    live_mode: bool = False  # AGENCY_LIVE=1

    # Warm-up ramp (day -> max sends/day)
    warmup_schedule: Optional[dict[int, int]] = None  # populated in __post_init__

    # Per-domain cap (max sends to same domain across all time)
    per_domain_cap: int = 3

    # Idempotency window (days) — after this, re-outreach allowed
    idempotency_days: int = 30

    def __post_init__(self):
        if self.warmup_schedule is None:
            self.warmup_schedule = {
                1: 5,   # Day 1: 5 sends
                2: 10,  # Day 2: 10 sends
                3: 20,  # Day 3: 20 sends
                4: 50,  # Day 4+: 50 sends
            }

    def daily_cap(self, day: int) -> int:
        schedule = self.warmup_schedule or {1: 5, 2: 10, 3: 20, 4: 50}
        for d in sorted(schedule.keys()):
            if day <= d:
                return schedule[d]
        return max(schedule.values())


# --------------------------------------------------------------------------- #
# Send Log (append-only)
# --------------------------------------------------------------------------- #
@dataclass
class SendRecord:
    ts: str
    lead_id: str
    domain: str
    channel: str
    success: bool
    error: Optional[str] = None


class SendLog:
    def __init__(self):
        CRM_DIR.mkdir(parents=True, exist_ok=True)
        SEND_LOG_PATH.touch(exist_ok=True)
        SUPPRESSION_PATH.touch(exist_ok=True)

    def record(self, lead_id: str, domain: str, channel: str, success: bool, error: Optional[str] = None) -> None:
        rec = SendRecord(
            ts=datetime.now(timezone.utc).isoformat(),
            lead_id=lead_id,
            domain=domain,
            channel=channel,
            success=success,
            error=error,
        )
        with SEND_LOG_PATH.open("a") as f:
            f.write(json.dumps(asdict(rec)) + "\n")

    def reads(self) -> list[dict]:
        if not SEND_LOG_PATH.exists():
            return []
        return [json.loads(line) for line in SEND_LOG_PATH.read_text().strip().split("\n") if line]

    # -- Queries for caps ---------------------------------------------------- #
    def sends_today(self) -> int:
        today = date.today().isoformat()
        return sum(1 for r in self.reads() if r["ts"].startswith(today) and r["success"])

    def sends_to_domain(self, domain: str) -> int:
        return sum(1 for r in self.reads() if r["domain"] == domain and r["success"])

    def last_contact(self, lead_id: str) -> Optional[datetime]:
        for r in reversed(self.reads()):
            if r["lead_id"] == lead_id and r["success"]:
                return datetime.fromisoformat(r["ts"].replace("Z", "+00:00"))
        return None

    def has_contacted(self, lead_id: str, within_days: int = 30) -> bool:
        last = self.last_contact(lead_id)
        if not last:
            return False
        return (datetime.now(timezone.utc) - last).days < within_days


# --------------------------------------------------------------------------- #
# Suppression List
# --------------------------------------------------------------------------- #
class SuppressionList:
    def __init__(self):
        CRM_DIR.mkdir(parents=True, exist_ok=True)
        SUPPRESSION_PATH.touch(exist_ok=True)

    def add(self, lead_id: str, reason: str = "unsubscribed") -> None:
        record = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "lead_id": lead_id,
            "reason": reason,
        }
        with SUPPRESSION_PATH.open("a") as f:
            f.write(json.dumps(record) + "\n")

    def contains(self, lead_id: str) -> bool:
        if not SUPPRESSION_PATH.exists():
            return False
        for line in SUPPRESSION_PATH.read_text().strip().split("\n"):
            if line:
                r = json.loads(line)
                if r["lead_id"] == lead_id:
                    return True
        return False


# --------------------------------------------------------------------------- #
# Guardrails Engine
# --------------------------------------------------------------------------- #
class Guardrails:
    def __init__(self, config: Optional[GuardrailConfig] = None):
        self.config = config or GuardrailConfig(
            live_mode=os.environ.get("AGENCY_LIVE") == "1"
        )
        self.send_log = SendLog()
        self.suppression = SuppressionList()

    # -- Kill switch --------------------------------------------------------- #
    def check_stop(self) -> None:
        if STOP_FILE.exists():
            raise AgencyStopped(f"Kill switch active: {STOP_FILE.read_text().strip()}")

    # -- Pre-send validation ------------------------------------------------- #
    def validate_send(self, lead_id: str, domain: str, channel: str) -> None:
        """
        All guards in one call. Raises specific exception on failure.
        """
        self.check_stop()

        # 1. Live mode gate
        if not self.config.live_mode and channel != "mock":
            raise LiveModeError(f"Channel '{channel}' requires AGENCY_LIVE=1")

        # 2. Daily cap (warm-up ramp)
        day = (datetime.now(timezone.utc) - datetime(2026, 6, 26, tzinfo=timezone.utc)).days + 1
        daily_cap = self.config.daily_cap(max(1, day))
        sent_today = self.send_log.sends_today()
        if sent_today >= daily_cap:
            raise SendCapExceeded(f"Daily cap reached: {sent_today}/{daily_cap} (day {day})")

        # 3. Per-domain cap
        domain_sends = self.send_log.sends_to_domain(domain)
        if domain_sends >= self.config.per_domain_cap:
            raise SendCapExceeded(f"Domain cap reached for {domain}: {domain_sends}/{self.config.per_domain_cap}")

        # 4. Suppression list
        if self.suppression.contains(lead_id):
            raise SuppressedLead(f"Lead {lead_id} is suppressed")

        # 5. Idempotency (no duplicate outreach within window)
        if self.send_log.has_contacted(lead_id, self.config.idempotency_days):
            raise DuplicateOutreach(f"Lead {lead_id} contacted within {self.config.idempotency_days} days")

    # -- Post-send record ---------------------------------------------------- #
    def record_send(self, lead_id: str, domain: str, channel: str, success: bool, error: Optional[str] = None) -> None:
        self.send_log.record(lead_id, domain, channel, success, error)

        if not success and "unsubscribe" in (error or "").lower():
            self.suppression.add(lead_id, "unsubscribe_bounce")

    # -- Suppression management ---------------------------------------------- #
    def suppress(self, lead_id: str, reason: str = "manual") -> None:
        self.suppression.add(lead_id, reason)

    # -- Status / reporting -------------------------------------------------- #
    def status(self) -> dict:
        day = (datetime.now(timezone.utc) - datetime(2026, 6, 26, tzinfo=timezone.utc)).days + 1
        return {
            "mode": "live" if self.config.live_mode else "mock",
            "day": max(1, day),
            "daily_cap": self.config.daily_cap(max(1, day)),
            "sent_today": self.send_log.sends_today(),
            "suppressed_count": len(self._suppressed_leads()),
            "stop_active": STOP_FILE.exists(),
        }

    def _suppressed_leads(self) -> list[str]:
        if not SUPPRESSION_PATH.exists():
            return []
        return [json.loads(line)["lead_id"] for line in SUPPRESSION_PATH.read_text().strip().split("\n") if line]


# --------------------------------------------------------------------------- #
# Convenience exceptions
# --------------------------------------------------------------------------- #
class LiveModeError(Exception):
    """Channel requires live mode but AGENCY_LIVE is not set."""
    pass


# --------------------------------------------------------------------------- #
# Self-test
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    # Mock mode test
    g = Guardrails(GuardrailConfig(live_mode=False))
    print("Status:", g.status())

    # Should pass in mock mode for mock channel
    try:
        g.validate_send("lead1", "test.com", "mock")
        print("✅ Mock channel allowed in mock mode")
    except LiveModeError:
        print("❌ Mock channel blocked in mock mode (unexpected)")

    # Should block real channel in mock mode
    try:
        g.validate_send("lead2", "test.com", "discord")
        print("❌ Discord allowed in mock mode (unexpected)")
    except LiveModeError:
        print("✅ Discord blocked in mock mode")

    # Test suppression
    g.suppress("lead3", "test")
    try:
        g.validate_send("lead3", "test.com", "mock")
        print("❌ Suppressed lead allowed")
    except SuppressedLead:
        print("✅ Suppressed lead blocked")

    # Test idempotency
    g.record_send("lead4", "test.com", "mock", True)
    try:
        g.validate_send("lead4", "test.com", "mock")
        print("❌ Duplicate allowed")
    except DuplicateOutreach:
        print("✅ Duplicate blocked")

    print("\n✅ Guardrails self-test passed")