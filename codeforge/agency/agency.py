"""
CodeForge Agency — full autonomous business loop.

Offline/default path:
  fixtures -> analysis -> mock outreach -> canned replies -> bounded negotiation
  -> existing CodeForgeRun builds/tests/QA-gates/spends with mock Stripe.

Live path stays key/flag gated by the underlying modules.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

# make the codeforge build engine (ledger/orchestrator/app_generator) importable
CODEFORGE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODEFORGE))

# Load .env from codeforge root (simple parser, no third-party deps)
_env_file = CODEFORGE / ".env"
if _env_file.exists():
    for _line in _env_file.read_text().splitlines():
        _line = _line.strip()
        if _line and not _line.startswith("#") and "=" in _line:
            _k, _, _v = _line.partition("=")
            os.environ.setdefault(_k.strip(), _v.strip())

from analyst import Analyst
from conversations import Conversations
from crm import CRM
from guardrails import Guardrails
from llm import LLM
from negotiation import negotiate
from outreach import Outreach
from prospector import Prospector

from ledger import Ledger              # noqa: E402  (from codeforge/)
from orchestrator import CodeForgeRun  # noqa: E402


class Agency:
    def __init__(
        self,
        root: str | Path,
        channel: str = "mock",
        spend_cap_usd: float = 200.0,
        deploy_ok: bool = False,
    ):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.channel_name = channel
        self.deploy_ok = deploy_ok
        self.crm = CRM(mode="live" if os.environ.get("AGENCY_LIVE") == "1" else "mock")
        self.rails = Guardrails()
        self.llm = LLM(mode="live" if os.environ.get("AGENCY_LIVE") == "1" else "mock")
        self.prospector = Prospector(self.crm, mode="live" if os.environ.get("FIRECRAWL_API_KEY") else "mock")
        self.analyst = Analyst(self.crm, self.llm)
        self.outreach = Outreach(self.crm, self.rails, self.llm)
        self.conversations = Conversations(self.crm, self.rails, self.llm)
        self.ledger = Ledger(
            spend_cap_usd=spend_cap_usd,
            audit_path=str(self.root / "crm" / "ledger.jsonl"),
        )
        (self.root / "crm").mkdir(parents=True, exist_ok=True)
        self.log = print

    # ------------------------------------------------------------------ #
    # Demo step methods (for interactive session-driven demo)
    # ------------------------------------------------------------------ #
    def demo_prospect_and_outreach(self, lead_data: dict | None = None) -> dict:
        """Seed a demo lead, analyze, send cold email via SMTP."""
        if lead_data is None:
            fixtures_path = Path(__file__).resolve().parent / "fixtures" / "leads.json"
            leads = json.loads(fixtures_path.read_text()).get("leads", [])
            lead_data = leads[0] if leads else {}

        lead_id = self.crm.upsert_lead(lead_data)
        self.crm.log(lead_id, "PROSPECT", "created", {"source": "demo"})
        self.log(f"DEMO: Seeded lead {lead_data.get('company', lead_id)}")

        analysis = self.analyst.analyze(lead_id)
        self.log(f"DEMO: Analyzed (score={analysis.get('lead_score')})")

        result = self.outreach.send_first_touch(lead_id, self.channel_name)
        self.log(f"DEMO: Outreach {'sent' if result.get('success') else 'failed'}: {result}")
        return {"lead_id": lead_id, "analysis": analysis, "outreach": result}

    def demo_process_reply(self, reply_body: str, lead_id: str = "gmail.com") -> dict:
        """Process an inbound reply: classify, generate selling reply, send."""
        from channels import InboundMessage, EmailChannel
        from datetime import datetime, timezone

        reply = InboundMessage(
            from_=lead_id,
            body=reply_body,
            timestamp=datetime.now(timezone.utc).isoformat(),
            thread_id=lead_id,
            metadata={"source": "demo"},
        )
        if self.channel_name == "email":
            EmailChannel.inject_replies([reply])
            results = self.conversations.poll_and_process("email")
        else:
            result = self.conversations.process_reply(reply, self.channel_name)
            results = [result]

        self.log(f"DEMO: Processed reply -> {results}")
        return results[0] if results else {}

    def demo_negotiate_and_advance(self, lead_id: str = "gmail.com",
                                    price_usd: float = 40000.0) -> dict:
        """Close deal, create 30% advance invoice."""
        lead = self.crm.get_lead(lead_id)
        if not lead:
            return {"error": "Lead not found"}

        deal = negotiate(self.crm, lead)
        if deal:
            price_usd = deal.price_usd
        self.log(f"DEMO: Deal closed at ${price_usd:,.0f}")

        advance = self.ledger.earn_advance(
            price_usd, 0.3,
            f"{lead.get('company', lead_id)} MVP",
            lead.get("email", ""),
        )
        if self.ledger.mode != "live":
            self.ledger.simulate_client_payment(advance["id"])
        self.log(f"DEMO: Advance invoice {advance['id']} -> ${price_usd * 0.3:,.0f}")
        return {"deal_price": price_usd, "advance": advance, "lead_id": lead_id}

    def demo_build_and_deliver(self, lead_id: str = "gmail.com",
                                price_usd: float = 40000.0) -> dict:
        """Scope → send architecture draft → build → QA."""
        lead = self.crm.get_lead(lead_id) or {"lead_id": lead_id}
        deal_info = {"price_usd": price_usd, "company": lead.get("company", lead_id)}

        workdir = self.root / "builds" / lead_id
        run = CodeForgeRun(
            {
                "name": f"{lead.get('company', lead_id)} MVP",
                "client_email": lead.get("email", ""),
                "resource": "items",
                "requirements": {
                    "team_size": 3, "timeline_weeks": 8, "budget_usd": price_usd,
                    "domain_complexity": "medium", "expected_users": 10000,
                    "traffic_pattern": "steady", "has_devops_team": False,
                },
                "infra": [
                    ("GitHub", "private repo + CI minutes", 21.0),
                    ("Render", "staging web service (1 mo)", 7.0),
                ],
            },
            self.ledger, workdir, log=self.log, deploy_ok=self.deploy_ok,
        )
        decision = run.scope()
        self._send_architecture_draft(lead, deal_info, decision)
        build = run.build()
        run.qa_gate(build["app_dir"])
        run.provision_and_deploy()
        run.state = "DONE"

        self.crm.emit(lead_id, "built", {
            "price_usd": price_usd,
            "app_dir": build["app_dir"],
            "tests_passed": build["tests_passed"],
        })
        self.log(f"DEMO: Built {lead.get('company', lead_id)} MVP")
        return run.report

    def _send_architecture_draft(self, lead: dict, deal: dict, decision: dict) -> dict:
        """Format Oracle scope output as email and send via SMTP."""
        from channels import get_channel, OutboundMessage

        body = f"""Hi {lead.get('contact_name', 'there')},

Here's the architecture draft for {deal.get('company', 'your')} MVP:

Architecture Pattern: {decision.get('pattern', 'TBD')}
Architecture Score: {decision.get('score', 'N/A')}/100
Estimated Price: ${decision.get('price_usd', 0):,}

Ranked Alternatives:
"""
        for i, alt in enumerate(decision.get("ranked", []), 1):
            body += f"  {i}. {alt['pattern']} — score {alt['score']}/100\n"

        body += f"""
Next Steps:
1. Review the architecture above
2. Share any feedback or questions
3. Once approved, we begin the build phase

Looking forward to your thoughts!

Best,
CodeForge AI
"""
        channel = get_channel(self.channel_name)
        msg = OutboundMessage(
            to=lead.get("email", ""),
            subject=f"Architecture Draft — {deal.get('company', '')} MVP",
            body=body,
            metadata={"lead_id": lead.get("lead_id"), "type": "architecture_draft"},
        )
        result = channel.send(msg)
        self.crm.log_conversation(
            lead.get("lead_id", ""),
            "outbound", body, "architecture_draft",
            {"channel": self.channel_name, "decision": decision.get("pattern")},
        )
        self.crm.emit(lead.get("lead_id", ""), "architecture_sent", {
            "pattern": decision.get("pattern"),
            "score": decision.get("score"),
        })
        self.log(f"DEMO: Architecture draft sent to {lead.get('email')}")
        return result

    def demo_final_invoice(self, lead_id: str = "gmail.com",
                            price_usd: float = 40000.0) -> dict:
        """Create 70% final invoice after client approves."""
        lead = self.crm.get_lead(lead_id) or {}
        final = self.ledger.earn_remainder(
            price_usd, 0.3,
            f"{lead.get('company', lead_id)} MVP",
            lead.get("email", ""),
        )
        if self.ledger.mode != "live":
            self.ledger.simulate_client_payment(final["id"])
        self.log(f"DEMO: Final invoice {final['id']} -> ${price_usd * 0.7:,.0f}")
        return {"final": final}

    def _build(self, lead: dict, deal) -> dict:
        job = {
            "name": f"{deal.company} MVP",
            "client_email": deal.client_email or f"founder@{lead.get('domain', 'client.example')}",
            "resource": deal.resource or "items",
            "requirements": {
                "team_size": 3,
                "timeline_weeks": 8,
                "budget_usd": deal.price_usd,
                "domain_complexity": "medium",
                "expected_users": 10000,
                "traffic_pattern": "steady",
                "has_devops_team": False,
            },
            "infra": [
                ("GitHub", "private repo + CI minutes", 21.0),
                ("Render", "staging web service (1 mo)", 7.0),
            ],
        }
        workdir = self.root / "builds" / lead["lead_id"]
        run = CodeForgeRun(job, self.ledger, workdir, log=self.log, deploy_ok=self.deploy_ok)
        run.scope()
        run.invoice_and_collect(deal.price_usd)
        build = run.build()
        run.qa_gate(build["app_dir"])
        run.provision_and_deploy()
        run.state = "DONE"
        self.crm.emit(
            lead["lead_id"],
            "built",
            {
                "price_usd": deal.price_usd,
                "app_dir": build["app_dir"],
                "tests_passed": build["tests_passed"],
            },
        )
        return run.report

    def run(self, limit: int | None = None) -> dict:
        self.log(
            f"\n=== CodeForge Agency (channel={self.channel_name}, "
            f"sends={self.rails.status()['mode']}, money={self.ledger.mode}) ==="
        )

        if self.prospector.mode == "mock":
            # Load only the demo slice so reply processing cannot accidentally close
            # uncontacted fixture leads from previous or broader fixture data.
            fixtures_path = Path(__file__).resolve().parent / "fixtures" / "leads.json"
            fixture_leads = json.loads(fixtures_path.read_text()).get("leads", [])
            if limit:
                fixture_leads = fixture_leads[:limit]
            for lead in fixture_leads:
                lead_id = self.crm.upsert_lead(lead)
                self.crm.log(lead_id, "PROSPECT", "created", {"source": "fixture"})
        else:
            self.prospector.discover_and_enrich(
                [
                    "site:wellfound.com startup seed stage hiring",
                    "site:producthunt.com/products new product 2024 2025",
                    "site:ycombinator.com/companies seed startup MVP",
                ],
                max_per_query=limit or 5,
            )

        leads = self.crm.all_leads()
        if limit:
            leads = leads[:limit]
        contacted_ids: set[str] = set()
        self.log(f"PROSPECT  -> {len(leads)} leads")

        for lead in leads:
            lead_id = lead["lead_id"]
            analysis = self.analyst.analyze(lead_id)
            result = self.outreach.send_first_touch(lead_id, self.channel_name)
            if result.get("success"):
                contacted_ids.add(lead_id)
            tag = "contacted" if result.get("success") else f"skipped ({result.get('error')})"
            self.log(
                f"  {lead.get('company', lead_id):18} analyzed "
                f"(score {analysis.get('lead_score')}) -> {tag}"
            )

        convo_raw = self.conversations.poll_and_process(self.channel_name)
        convo = []
        for item in convo_raw:
            if item.get("lead_id") not in contacted_ids:
                continue
            intent = item.get("intent")
            convo.append(
                {
                    "lead": item.get("lead_id"),
                    "intent": intent,
                    "negotiable": item.get("success") and intent in {"interested", "objection"},
                }
            )
        self.log(f"CONVERSE  -> {len(convo)} replies ({sum(c['negotiable'] for c in convo)} negotiable)")

        built = []
        for c in convo:
            if not c["negotiable"]:
                continue
            lead = self.crm.get_lead(c["lead"])
            if not lead:
                continue
            deal = negotiate(self.crm, lead)
            if not deal:
                self.log(f"  {lead.get('company', lead['lead_id']):18} NEGOTIATE -> walked (below floor)")
                continue
            self.log(
                f"  {lead.get('company', lead['lead_id']):18} NEGOTIATE -> WON "
                f"${deal.price_usd:,} in {deal.rounds} round(s) -> building"
            )
            report = self._build(lead, deal)
            built.append(
                {
                    "lead": lead["lead_id"],
                    "price": deal.price_usd,
                    "tests": report["phases"]["build"]["tests_passed"],
                    "app_dir": report["phases"]["build"]["app_dir"],
                }
            )

        summary = {
            "prospected": len(leads),
            "replies": convo,
            "built": built,
            "pipeline": self.crm.sync_kanban(),
            "ledger": self.ledger.summary(),
        }
        return summary


    # ------------------------------------------------------------------ #
    # Autonomous daily cycle                                               #
    # ------------------------------------------------------------------ #

    DISCOVERY_QUERIES = [
        "site:wellfound.com/company seed stage B2B SaaS founding team hiring engineer",
        "site:producthunt.com/posts launched 2025 SaaS software tool founder",
        "site:ycombinator.com/companies 2024 2025 seed B2B software MVP",
        "indiehackers.com founder building SaaS MVP looking for developer",
        "site:reddit.com/r/startups seed round raised looking to build MVP software",
    ]

    def run_autonomous_cycle(self) -> dict:
        """
        Full autonomous business cycle — called by the scheduler.
        Steps: prospect → analyze → outreach → poll inbox → reply →
               generate contract → advance invoice → build → final invoice.
        """
        from datetime import datetime, timezone
        from inbox import InboxPoller
        from contract import generate_nda, generate_sow, save_contract, load_contract

        ts = datetime.now(timezone.utc).isoformat()
        report: dict = {"ts": ts, "steps": {}}

        # 1. DISCOVER new leads via Firecrawl
        try:
            if self.prospector.mode == "live":
                new_leads = self.prospector.discover_and_enrich(
                    self.DISCOVERY_QUERIES, max_per_query=5
                )
            else:
                new_leads = 0
            report["steps"]["prospect"] = {"new_leads": new_leads, "mode": self.prospector.mode}
        except Exception as exc:
            report["steps"]["prospect"] = {"error": str(exc)}

        # 2. ANALYZE + OUTREACH — send cold email to new / unsent leads
        outreach_sent = 0
        try:
            for lead in self.crm.all_leads():
                state = self.crm.materialize(lead["lead_id"])
                if state["stage"] in ("PROSPECT", "ANALYZE"):
                    try:
                        self.analyst.analyze(lead["lead_id"])
                        self.outreach.send_first_touch(lead["lead_id"], self.channel_name)
                        outreach_sent += 1
                    except Exception:
                        pass
            report["steps"]["outreach"] = {"sent": outreach_sent}
        except Exception as exc:
            report["steps"]["outreach"] = {"error": str(exc)}

        # 3. POLL INBOX — read Gmail for replies from leads
        inbox_processed = 0
        try:
            smtp_user = os.getenv("SMTP_USER", "")
            smtp_pass = os.getenv("SMTP_PASS", "")
            all_leads = self.crm.all_leads()
            lead_email_map = {
                l["email"].lower(): l["lead_id"]
                for l in all_leads if l.get("email")
            }
            poller = InboxPoller(smtp_user, smtp_pass)
            messages = poller.poll(lead_email_map)
            for msg in messages:
                try:
                    lead_id = msg["lead_id"]
                    body = msg["body"]
                    # Log inbound + classify + auto-reply
                    self.crm.log_conversation(lead_id, body, direction="inbound")
                    intent = self.conversations.classify_intent(lead_id, body)
                    if intent.get("intent") != "unsubscribe":
                        history = self.crm.conversation_history(lead_id)
                        reply = self.conversations.generate_reply(lead_id, body, intent, history)
                        self.outreach.send_reply(lead_id, reply, self.channel_name)
                    inbox_processed += 1
                except Exception:
                    pass
            report["steps"]["inbox"] = {"messages": len(messages), "processed": inbox_processed}
        except Exception as exc:
            report["steps"]["inbox"] = {"error": str(exc)}

        # 4. CONTRACT — generate NDA + SoW for leads in NEGOTIATE stage
        contracts_sent = 0
        try:
            for lead in self.crm.all_leads():
                state = self.crm.materialize(lead["lead_id"])
                if state["stage"] == "NEGOTIATE":
                    lead_id = lead["lead_id"]
                    if load_contract(lead_id):
                        continue  # already sent
                    analysis = state.get("analysis", {})
                    deal_info = state.get("deal", {})
                    nda = generate_nda(lead)
                    sow = generate_sow(lead, deal_info, analysis)
                    contract_path = save_contract(lead_id, nda, sow)
                    # Email the contract
                    subject = f"CodeForge Agency — NDA + Statement of Work for {lead.get('company', lead_id)}"
                    body = f"Hi {lead.get('contact_name', 'there')},\n\nPlease find attached our NDA and Statement of Work.\n\n{nda}\n\n{'='*60}\n\n{sow}\n\nBest,\nCodeForge AI Agency"
                    from channels import EmailChannel
                    ch = EmailChannel()
                    ch.send_raw(lead.get("email", ""), subject, body)
                    self.crm.log(lead_id, "NEGOTIATE", "contract_sent", {"path": str(contract_path)})
                    contracts_sent += 1
            report["steps"]["contracts"] = {"sent": contracts_sent}
        except Exception as exc:
            report["steps"]["contracts"] = {"error": str(exc)}

        # 5. BUILD — trigger Oracle→Vulcan→Aegis for CLOSED_WON leads with no active build
        builds_started = 0
        try:
            import threading
            builds_dir = self.root / "builds"
            for lead in self.crm.all_leads():
                state = self.crm.materialize(lead["lead_id"])
                if state["stage"] != "CLOSED_WON":
                    continue
                lead_id = lead["lead_id"]
                progress_path = builds_dir / lead_id / "agent-progress.json"
                if progress_path.exists():
                    prog = json.loads(progress_path.read_text())
                    if prog.get("oracle", {}).get("state") not in ("idle", "error", ""):
                        continue  # already running or done
                analysis = state.get("analysis", {})
                price = analysis.get("estimated_price_usd", 18500)
                run = CodeForgeRun(
                    lead_id=lead_id,
                    price_usd=price,
                    workdir=str(builds_dir / lead_id),
                    ledger=self.ledger,
                )
                threading.Thread(target=run.execute, daemon=True).start()
                builds_started += 1
            report["steps"]["builds"] = {"started": builds_started}
        except Exception as exc:
            report["steps"]["builds"] = {"error": str(exc)}

        report["ledger"] = self.ledger.summary()
        return report


if __name__ == "__main__":
    root = os.environ.get("AGENCY_ROOT", "/tmp/codeforge-agency")
    channel = os.environ.get("AGENCY_CHANNEL", "mock")
    limit = int(os.environ.get("AGENCY_LIMIT", "1"))
    agency = Agency(root, channel=channel)
    summary = agency.run(limit=limit)
    Path(root, "agency-summary.json").write_text(json.dumps(summary, indent=2, default=str))
    print("\n=== FUNNEL ===")
    print(json.dumps({"prospected": summary["prospected"], "built": len(summary["built"])}, indent=2))
    led = summary["ledger"]
    print(
        f"\nP&L: earned ${led['earned_usd']:,} | spent ${led['spent_usd']} | "
        f"net ${led['net_usd']:,}  (money mode: {led['mode']})"
    )
    print(f"deals built: {len(summary['built'])}")
    for b in summary["built"]:
        print(f"artifact: {b['app_dir']}")
