"""
CodeForge Ledger — autonomous earn / spend via Stripe, with a hard spend cap and an
append-only audit trail.

  earn(...)  -> creates a real Stripe invoice for a scoped job, returns a hosted URL the
                client pays; status is pollable (open -> paid).
  spend(...) -> pays a vendor (a PaymentIntent confirmed with a test card) for a resource
                the agent needs to do the work. Refused once the budget cap is hit.

Modes (auto-detected from STRIPE_API_KEY):
  - sk_test_... -> LIVE test-mode calls against api.stripe.com (real objects, no real money).
  - sk_live_... -> production. Every charge requires explicit human approval (live_ok=True).
  - no key      -> deterministic in-memory MOCK so the full loop is demoable offline.

Only the standard library is used, so this runs unchanged inside a NemoClaw sandbox whose
egress is locked to api.stripe.com.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

STRIPE_BASE = "https://api.stripe.com/v1"


class SpendCapExceeded(Exception):
    """Raised when a spend would push cumulative spend past the budget cap."""


class HumanApprovalRequired(Exception):
    """Raised when an irreversible / live-money action needs explicit sign-off."""


# --------------------------------------------------------------------------- #
# Stripe form-encoding (a[b][]=c) — Stripe's API is form-encoded, not JSON.
# --------------------------------------------------------------------------- #
def _flatten(data: dict, prefix: str = "") -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for key, value in data.items():
        full = f"{prefix}[{key}]" if prefix else key
        if isinstance(value, dict):
            pairs.extend(_flatten(value, full))
        elif isinstance(value, (list, tuple)):
            for item in value:
                pairs.append((f"{full}[]", str(item)))
        elif isinstance(value, bool):
            pairs.append((full, "true" if value else "false"))
        elif value is not None:
            pairs.append((full, str(value)))
    return pairs


# --------------------------------------------------------------------------- #
# Stripe transport
# --------------------------------------------------------------------------- #
class _StripeHTTP:
    """Minimal Stripe REST client over urllib. No third-party deps."""

    def __init__(self, api_key: str, timeout: int = 20):
        self.api_key = api_key
        self.timeout = timeout

    def request(self, method: str, path: str, params: Optional[dict] = None) -> dict:
        url = f"{STRIPE_BASE}/{path.lstrip('/')}"
        data = None
        if method == "GET" and params:
            url = f"{url}?{urllib.parse.urlencode(_flatten(params))}"
        elif params:
            data = urllib.parse.urlencode(_flatten(params)).encode()
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Authorization", f"Bearer {self.api_key}")
        req.add_header("Content-Type", "application/x-www-form-urlencoded")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode())
        except urllib.error.HTTPError as exc:
            body = exc.read().decode(errors="replace")
            try:
                msg = json.loads(body).get("error", {}).get("message", body)
            except json.JSONDecodeError:
                msg = body
            raise RuntimeError(f"Stripe {method} {path} -> {exc.code}: {msg}") from exc


# --------------------------------------------------------------------------- #
# Deterministic mock — mirrors the Stripe surface the ledger uses, offline.
# --------------------------------------------------------------------------- #
class _StripeMock:
    def __init__(self) -> None:
        self._objs: dict[str, dict] = {}
        self._n = 0

    def _id(self, prefix: str) -> str:
        self._n += 1
        return f"{prefix}_mock{self._n:04d}"

    def request(self, method: str, path: str, params: Optional[dict] = None) -> dict:
        params = params or {}
        parts = path.strip("/").split("/")

        if path == "customers" and method == "POST":
            cid = self._id("cus")
            obj = {"id": cid, "email": params.get("email"), "object": "customer"}
            self._objs[cid] = obj
            return obj

        if path == "invoiceitems" and method == "POST":
            return {"id": self._id("ii"), "object": "invoiceitem"}

        if path == "invoices" and method == "POST":
            iid = self._id("in")
            obj = {
                "id": iid,
                "object": "invoice",
                "status": "draft",
                "amount_due": 0,
                "customer": params.get("customer"),
                "hosted_invoice_url": f"https://mock.stripe/invoice/{iid}",
            }
            self._objs[iid] = obj
            return obj

        if parts[0] == "invoices" and len(parts) == 3 and parts[2] == "finalize":
            obj = self._objs[parts[1]]
            obj["status"] = "open"
            return obj

        if parts[0] == "invoices" and len(parts) == 3 and parts[2] == "pay":
            obj = self._objs[parts[1]]
            obj["status"] = "paid"
            return obj

        if parts[0] == "invoices" and len(parts) == 2 and method == "GET":
            return self._objs[parts[1]]

        if path == "payment_intents" and method == "POST":
            pid = self._id("pi")
            obj = {
                "id": pid,
                "object": "payment_intent",
                "status": "succeeded",
                "amount": int(params.get("amount", 0)),
                "currency": params.get("currency", "usd"),
            }
            self._objs[pid] = obj
            return obj

        raise RuntimeError(f"mock: unhandled {method} {path}")


# --------------------------------------------------------------------------- #
# Audit entry
# --------------------------------------------------------------------------- #
@dataclass
class LedgerEntry:
    ts: str
    kind: str          # "earn" | "spend"
    amount_usd: float
    counterparty: str
    purpose: str
    ref: str           # Stripe object id
    status: str
    mode: str          # "mock" | "test" | "live"


# --------------------------------------------------------------------------- #
# Ledger
# --------------------------------------------------------------------------- #
class Ledger:
    def __init__(
        self,
        spend_cap_usd: float,
        audit_path: str | os.PathLike = "codeforge-ledger.jsonl",
        api_key: Optional[str] = None,
        require_human_for_live: bool = True,
    ):
        self.spend_cap_usd = float(spend_cap_usd)
        self.audit_path = Path(audit_path)
        self.require_human_for_live = require_human_for_live

        key = api_key if api_key is not None else os.environ.get("STRIPE_API_KEY", "")
        if key.startswith("sk_live_"):
            self.mode, self._api = "live", _StripeHTTP(key)
        elif key.startswith(("sk_test_", "rk_test_")):
            self.mode, self._api = "test", _StripeHTTP(key)
        else:
            self.mode, self._api = "mock", _StripeMock()

        self.entries: list[LedgerEntry] = []

    # -- accounting ------------------------------------------------------- #
    @property
    def earned_usd(self) -> float:
        return round(sum(e.amount_usd for e in self.entries
                         if e.kind == "earn" and e.status == "paid"), 2)

    @property
    def spent_usd(self) -> float:
        return round(sum(e.amount_usd for e in self.entries if e.kind == "spend"), 2)

    @property
    def remaining_budget_usd(self) -> float:
        return round(self.spend_cap_usd - self.spent_usd, 2)

    def _record(self, entry: LedgerEntry) -> None:
        self.entries.append(entry)
        with self.audit_path.open("a") as fh:
            fh.write(json.dumps(asdict(entry)) + "\n")

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    # -- EARN ------------------------------------------------------------- #
    def earn(self, amount_usd: float, description: str, customer_email: str) -> dict:
        """Invoice a client for a scoped job. Returns {id, url, status='open'}."""
        cents = int(round(amount_usd * 100))
        customer = self._api.request("POST", "customers", {"email": customer_email})
        self._api.request("POST", "invoiceitems", {
            "customer": customer["id"], "amount": cents,
            "currency": "usd", "description": description,
        })
        invoice = self._api.request("POST", "invoices", {
            "customer": customer["id"], "collection_method": "send_invoice",
            "days_until_due": 7, "description": description,
        })
        invoice = self._api.request("POST", f"invoices/{invoice['id']}/finalize", {})
        self._record(LedgerEntry(self._now(), "earn", amount_usd, customer_email,
                                 description, invoice["id"], "open", self.mode))
        return {"id": invoice["id"],
                "url": invoice.get("hosted_invoice_url"),
                "status": invoice["status"]}

    def earn_advance(self, total_usd: float, pct: float, description: str,
                      customer_email: str) -> dict:
        amount = round(total_usd * pct, 2)
        return self.earn(amount, f"{description} — {int(pct*100)}% advance", customer_email)

    def earn_remainder(self, total_usd: float, pct: float, description: str,
                        customer_email: str) -> dict:
        amount = round(total_usd * (1 - pct), 2)
        return self.earn(amount, f"{description} — {int((1-pct)*100)}% final", customer_email)

    def is_paid(self, invoice_id: str) -> bool:
        invoice = self._api.request("GET", f"invoices/{invoice_id}")
        paid = invoice.get("status") == "paid"
        if paid:
            for e in self.entries:
                if e.ref == invoice_id and e.kind == "earn":
                    e.status = "paid"
        return paid

    def await_payment(self, invoice_id: str, timeout_s: int = 60, poll_s: int = 3) -> bool:
        deadline = time.time() + timeout_s
        while time.time() < deadline:
            if self.is_paid(invoice_id):
                return True
            time.sleep(poll_s)
        return False

    def simulate_client_payment(self, invoice_id: str) -> None:
        """Test/mock only: stand in for the client paying the hosted invoice."""
        if self.mode == "live":
            raise HumanApprovalRequired("refusing to auto-pay an invoice in live mode")
        # paid_out_of_band=true marks the invoice paid without charging a card —
        # correct for test/demo mode; avoids needing a payment method attached to customer.
        self._api.request("POST", f"invoices/{invoice_id}/pay",
                          {"paid_out_of_band": "true"})

    # -- SPEND ------------------------------------------------------------ #
    def spend(self, amount_usd: float, vendor: str, purpose: str,
              live_ok: bool = False) -> dict:
        """Pay a vendor for a resource the agent needs. Enforces the budget cap."""
        if self.spent_usd + amount_usd > self.spend_cap_usd + 1e-9:
            raise SpendCapExceeded(
                f"spend ${amount_usd:.2f} for '{purpose}' would exceed cap "
                f"${self.spend_cap_usd:.2f} (already spent ${self.spent_usd:.2f})"
            )
        if self.mode == "live" and self.require_human_for_live and not live_ok:
            raise HumanApprovalRequired(
                f"live charge ${amount_usd:.2f} to {vendor} needs live_ok=True"
            )
        cents = int(round(amount_usd * 100))
        intent = self._api.request("POST", "payment_intents", {
            "amount": cents, "currency": "usd", "description": f"{vendor}: {purpose}",
            "payment_method": "pm_card_visa", "confirm": True,
            "payment_method_types": ["card"], "off_session": True,
        })
        self._record(LedgerEntry(self._now(), "spend", amount_usd, vendor,
                                 purpose, intent["id"], intent.get("status", "unknown"),
                                 self.mode))
        return {"id": intent["id"], "status": intent.get("status")}

    # -- reporting -------------------------------------------------------- #
    def summary(self) -> dict:
        return {
            "mode": self.mode,
            "spend_cap_usd": self.spend_cap_usd,
            "earned_usd": self.earned_usd,
            "spent_usd": self.spent_usd,
            "remaining_budget_usd": self.remaining_budget_usd,
            "net_usd": round(self.earned_usd - self.spent_usd, 2),
            "entries": [asdict(e) for e in self.entries],
        }


if __name__ == "__main__":
    # Smoke test: full earn -> pay -> spend loop (mock unless STRIPE_API_KEY set).
    led = Ledger(spend_cap_usd=50.0, audit_path="/tmp/codeforge-ledger-smoke.jsonl")
    print(f"mode = {led.mode}")
    inv = led.earn(2500.0, "HealthTrack MVP — architecture package", "client@example.com")
    print("invoice:", inv)
    led.simulate_client_payment(inv["id"])
    print("paid:", led.is_paid(inv["id"]))
    print("spend:", led.spend(20.0, "GitHub", "private repo + CI minutes"))
    try:
        led.spend(40.0, "Datadog", "monitoring")  # pushes past the $50 cap
    except SpendCapExceeded as exc:
        print("cap enforced:", exc)
    print(json.dumps(led.summary(), indent=2))
