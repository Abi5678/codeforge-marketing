"""
NEGOTIATE — convert interest into agreed, profitable terms, within bounds.

A bounded policy, never an open-ended haggle:
  * list price and a hard FLOOR (cost + minimum margin) that is never crossed
  * a fixed discount ladder (the only quotes the agent may offer)
  * a max number of rounds, after which it walks away rather than loop forever

The counterparty is simulated offline (MockClient, willingness derived from the analysis
fit score); in live mode the client's messages come from the conversation thread. Outcome
is a Deal (-> WON) or a walk-away (-> LOST). Both are logged.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Optional

from crm import CRM

LIST_PRICE = 40000
FLOOR = 30000                          # cost + minimum margin; never go below
LADDER = [40000, 36000, 33000, 30000]  # the only quotes allowed; bottom == FLOOR
MAX_ROUNDS = len(LADDER)


@dataclass
class Deal:
    client_email: str
    company: str
    scope: str
    resource: str
    price_usd: int
    rounds: int


class MockClient:
    """Simulated buyer: accepts the first quote at or below its (hidden) budget."""
    def __init__(self, budget: int):
        self.budget = budget

    def responds_to(self, quote: int) -> bool:
        return quote <= self.budget


def _budget_from(lead: dict) -> int:
    score = int(lead.get("analysis", {}).get("score", 60))
    # higher fit -> more willing to pay; clamped so it never implies below-floor demand here
    return int(LIST_PRICE * (0.55 + min(score, 100) / 250))


def negotiate(crm: CRM, lead: dict, client: Optional[MockClient] = None) -> Optional[Deal]:
    crm.emit(lead["lead_id"], "negotiating", {"list_price": LIST_PRICE, "floor": FLOOR})
    client = client or MockClient(_budget_from(lead))

    agreed: Optional[int] = None
    rounds = 0
    for quote in LADDER:
        rounds += 1
        if client.responds_to(quote):
            agreed = quote
            break  # accepted at the highest quote within budget

    if agreed is None or agreed < FLOOR:
        crm.emit(lead["lead_id"], "lost", {"reason": "below floor after max rounds", "rounds": rounds})
        return None

    deal = Deal(
        client_email=lead.get("email", ""),
        company=lead.get("company", lead["lead_id"]),
        scope=lead.get("analysis", {}).get("recommended_build", "monolith MVP"),
        resource=lead.get("resource", "items"),
        price_usd=agreed,
        rounds=rounds,
    )
    crm.emit(lead["lead_id"], "won", {"deal": asdict(deal)})
    return deal
