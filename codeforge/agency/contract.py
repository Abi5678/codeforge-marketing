"""
CodeForge Contract Generator — Nemotron-drafted NDA + Statement of Work.
Produces plain-text contracts stored in crm/contracts/{lead_id}.txt
"""
from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

CONTRACTS_DIR = Path(__file__).resolve().parent / "crm" / "contracts"


def _now_date() -> str:
    return datetime.now(timezone.utc).strftime("%B %d, %Y")


NDA_TEMPLATE = """MUTUAL NON-DISCLOSURE AGREEMENT

Date: {date}

Between:
  CodeForge AI Agency ("Agency")
  and
  {company} ("{client_name}")
  {contact_name}, {contact_title}

1. CONFIDENTIAL INFORMATION
   Both parties may share proprietary business information, technical specifications,
   pricing, and project details. All such information is deemed confidential.

2. OBLIGATIONS
   Each party agrees to: (a) hold the other's Confidential Information in strict
   confidence; (b) not disclose it to third parties without prior written consent;
   (c) use it solely for evaluating or executing the engagement described herein.

3. EXCLUSIONS
   Obligations do not apply to information that: (a) is or becomes public through
   no breach of this agreement; (b) was known prior to disclosure; (c) is required
   by law to be disclosed.

4. TERM
   This agreement is effective for 2 years from the date above.

5. GOVERNING LAW
   This agreement is governed by the laws of the jurisdiction of the Agency.

SIGNATURES
  Agency: CodeForge AI Agency          Date: {date}
  Client: {contact_name} ({company})   Date: ___________
"""

SOW_TEMPLATE = """STATEMENT OF WORK

Date: {date}
Project: {project_name}
Client: {company} — {contact_name} ({contact_title})

1. SCOPE
{scope}

2. DELIVERABLES
   - Architecture document (Oracle agent output)
   - Production-ready codebase with test suite (Vulcan agent output)
   - Security & latency audit report (Aegis agent output)
   - Deployment package + CI/CD pipeline

3. TIMELINE
   - Week 1–2:   Architecture review & approval
   - Week 3–8:   Development sprints (Vulcan)
   - Week 9–10:  QA gate & security hardening (Aegis)
   - Week 11–12: Client review, revisions, final delivery

4. PRICING & PAYMENT
   Total:        ${price_usd:,.0f}
   Advance (30%): ${advance:,.0f} — due upon signing, before work begins
   Final (70%):   ${final:,.0f}   — due upon client approval of deliverables

5. REVISION POLICY
   Client may request up to 2 rounds of revisions within 30 days of delivery.
   Additional revisions billed at $250/hour.

6. INTELLECTUAL PROPERTY
   Upon receipt of final payment, all deliverables become the sole property of {company}.
   Agency retains the right to describe the project in portfolio materials (anonymised).

7. CONFIDENTIALITY
   Both parties are bound by the Mutual NDA dated {date}.

SIGNATURES
  Agency: CodeForge AI Agency          Date: {date}
  Client: {contact_name} ({company})   Date: ___________
"""


def generate_nda(lead: dict) -> str:
    return NDA_TEMPLATE.format(
        date=_now_date(),
        company=lead.get("company", "Client"),
        client_name=lead.get("company", "Client"),
        contact_name=lead.get("contact_name", "Authorized Representative"),
        contact_title=lead.get("contact_title", ""),
    )


def generate_sow(lead: dict, deal: dict, analysis: dict) -> str:
    price = deal.get("price_usd") or analysis.get("estimated_price_usd") or 18500
    scope_lines = analysis.get("gaps", [])
    scope = "\n".join(f"   - {g}" for g in scope_lines) if scope_lines else f"   {analysis.get('automation_opportunity', 'Custom software MVP')}"
    return SOW_TEMPLATE.format(
        date=_now_date(),
        project_name=f"{lead.get('company', 'Client')} MVP",
        company=lead.get("company", "Client"),
        contact_name=lead.get("contact_name", "Authorized Representative"),
        contact_title=lead.get("contact_title", ""),
        scope=scope,
        price_usd=price,
        advance=price * 0.30,
        final=price * 0.70,
    )


def save_contract(lead_id: str, nda: str, sow: str) -> Path:
    CONTRACTS_DIR.mkdir(parents=True, exist_ok=True)
    path = CONTRACTS_DIR / f"{lead_id}.txt"
    path.write_text(f"{nda}\n\n{'='*60}\n\n{sow}")
    return path


def load_contract(lead_id: str) -> Optional[str]:
    path = CONTRACTS_DIR / f"{lead_id}.txt"
    return path.read_text() if path.exists() else None
