#!/usr/bin/env python3
import importlib.util
import json
import os
import re
import smtplib
import sys
import threading
import time
from datetime import datetime, timezone
from email.mime.text import MIMEText
from http import HTTPStatus
from urllib.parse import urlparse, parse_qs
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

AGENCY_DIR = Path(__file__).resolve().parent
CODEFORGE_DIR = AGENCY_DIR.parent


def _load_module(name: str, file_path: Path):
    """Load a Python file as a module by explicit path, bypassing package shadowing."""
    spec = importlib.util.spec_from_file_location(name, str(file_path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod
ROOT = Path(os.getenv("AGENCY_ROOT", "/tmp/codeforge-agency"))
CRM_DIR = AGENCY_DIR / "crm"
LEDGER_PATH = CRM_DIR / "ledger.jsonl"   # fixed: was ROOT/"crm"/"ledger.jsonl"
EVENTS_PATH = CRM_DIR / "events.jsonl"
LEADS_PATH = CRM_DIR / "leads.jsonl"
CONVERSATIONS_PATH = CRM_DIR / "conversations.jsonl"
DEALS_PATH = CRM_DIR / "deals.jsonl"
BUILDS_DIR = ROOT / "builds"
FIXTURES_PATH = AGENCY_DIR / "fixtures" / "leads.json"

# Make agency + codeforge importable inside handler threads
for _p in (str(AGENCY_DIR), str(CODEFORGE_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# Load .env so SMTP / NVIDIA keys are available
_env_file = CODEFORGE_DIR / ".env"
if _env_file.exists():
    for _line in _env_file.read_text().splitlines():
        _line = _line.strip()
        if _line and not _line.startswith("#") and "=" in _line:
            _k, _, _v = _line.partition("=")
            os.environ.setdefault(_k.strip(), _v.strip())


# ── helpers ──────────────────────────────────────────────────────────────────

def _read_jsonl(p: Path):
    if not p.exists():
        return []
    try:
        return [json.loads(line) for line in p.read_text().splitlines() if line.strip()]
    except Exception:
        return []


def _append_jsonl(p: Path, record: dict):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a") as f:
        f.write(json.dumps(record, default=str) + "\n")


def _write_jsonl(p: Path, records: list):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(json.dumps(r, default=str) for r in records) + "\n")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _send_email(to: str, subject: str, body: str) -> dict:
    host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER", "")
    password = os.getenv("SMTP_PASS", "")
    from_addr = os.getenv("SMTP_FROM", user)
    if not user or not password or not to:
        return {"success": False, "error": "SMTP not configured or no recipient"}
    try:
        msg = MIMEText(body, "plain")
        msg["Subject"] = subject or "CodeForge Agency"
        msg["From"] = from_addr
        msg["To"] = to
        with smtplib.SMTP(host, port) as smtp:
            smtp.starttls()
            smtp.login(user, password)
            smtp.sendmail(from_addr, [to], msg.as_string())
        return {"success": True, "id": f"smtp_{int(time.time())}"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def _llm(system: str, prompt: str) -> str:
    nvidia_key = os.getenv("NVIDIA_API_KEY", "")
    if not nvidia_key:
        return "[LLM unavailable — no NVIDIA_API_KEY]"
    try:
        from openai import OpenAI as _OAI
        client = _OAI(base_url="https://integrate.api.nvidia.com/v1", api_key=nvidia_key)
        completion = client.chat.completions.create(
            model="nvidia/nemotron-3-ultra-550b-a55b",
            messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            max_tokens=2048,
        )
        return completion.choices[0].message.content or ""
    except Exception as e:
        return f"[LLM error: {e}]"


def _parse_json(text: str) -> dict:
    """Parse JSON from LLM response, with regex fallback."""
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r'\{.*\}', text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group())
            except Exception:
                pass
        return {}


# ── HTTP handler ──────────────────────────────────────────────────────────────

class Handler(BaseHTTPRequestHandler):
    def _json(self, data, status=HTTPStatus.OK):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps(data, default=str).encode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        try:
            if path == "/health":
                self._json({"status": "ok"})

            elif path == "/api/funnel":
                leads = _read_jsonl(LEADS_PATH)
                lead_ids = {l.get("lead_id") for l in leads if l.get("lead_id")}
                events = _read_jsonl(EVENTS_PATH)
                counts = {}
                for e in events:
                    stage = e.get("stage", "UNKNOWN")
                    lid = e.get("lead_id", "")
                    key = (stage, lid)
                    if key not in counts:
                        counts[key] = True
                stage_counts = {}
                for (stage, _) in counts:
                    stage_counts[stage] = stage_counts.get(stage, 0) + 1
                counts = stage_counts
                built_leads = {e.get("lead_id") for e in events if e.get("action") == "built"}
                def pct(n, d):
                    return round(100 * n / d, 1) if d else 0.0
                data = {
                    "prospected": len(lead_ids),
                    "contacted": counts.get("OUTREACH", 0),
                    "replied": sum(1 for e in events if e.get("action") == "reply_received"),
                    "won": counts.get("CLOSED_WON", 0),
                    "built": len(built_leads),
                    "conversion": {
                        "prospected_to_contacted": pct(counts.get("OUTREACH", 0), len(lead_ids)),
                        "contacted_to_replied": pct(sum(1 for e in events if e.get("action") == "reply_received"), counts.get("OUTREACH", 0)),
                        "replied_to_won": pct(counts.get("CLOSED_WON", 0), sum(1 for e in events if e.get("action") == "reply_received")),
                        "won_to_built": pct(len(built_leads), counts.get("CLOSED_WON", 0)),
                    },
                }
                self._json(data)

            elif path == "/api/pnl":
                earned = spent = 0.0
                for line in _read_jsonl(LEDGER_PATH):
                    if line.get("kind") == "earn":
                        earned += float(line.get("amount_usd", 0))
                    elif line.get("kind") == "spend":
                        spent += float(line.get("amount_usd", 0))
                mode = "live" if os.getenv("AGENCY_LIVE") == "1" else "mock"
                self._json({"earned": earned, "spent": spent, "net": earned - spent, "mode": mode})

            elif path == "/api/events":
                limit = int(query.get("limit", [20])[0])
                events = _read_jsonl(EVENTS_PATH)
                data = list(reversed(events))[:limit]
                self._json(data)

            elif path == "/api/leads":
                self._json(_read_jsonl(LEADS_PATH))

            elif path == "/api/built":
                events = _read_jsonl(EVENTS_PATH)
                built = [e for e in events if e.get("action") == "built"]
                result = []
                for e in built:
                    payload = e.get("payload", {})
                    result.append({
                        "lead_id": e.get("lead_id"),
                        "price_usd": payload.get("price_usd"),
                        "app_dir": payload.get("app_dir"),
                        "tests_passed": payload.get("tests_passed"),
                        "ts": e.get("ts"),
                    })
                self._json(result)

            elif path == "/api/conversations":
                lead_id = query.get("lead_id", [None])[0]
                convos = _read_jsonl(CONVERSATIONS_PATH)
                if lead_id:
                    convos = [c for c in convos if c.get("lead_id") == lead_id]
                self._json(convos)

            elif path == "/api/deals":
                events_all = _read_jsonl(EVENTS_PATH)
                ledger_entries = _read_jsonl(LEDGER_PATH)
                leads_all = _read_jsonl(LEADS_PATH)
                leads_map = {l.get("lead_id"): l for l in leads_all}
                result = []
                seen_leads = set()
                for e in events_all:
                    if e.get("stage") == "CLOSED_WON" and e.get("action") == "won":
                        lead_id = e.get("lead_id")
                        if lead_id in seen_leads:
                            continue
                        seen_leads.add(lead_id)
                        deal = e.get("payload", {}).get("deal", {})
                        lead = leads_map.get(lead_id, {})
                        email = lead.get("email") or deal.get("client_email", "")
                        invoices = [x for x in ledger_entries
                                    if x.get("kind") == "earn" and x.get("counterparty") == email]
                        advance = invoices[0] if invoices else None
                        final = invoices[1] if len(invoices) > 1 else None
                        result.append({
                            "lead_id": lead_id,
                            "company": deal.get("company") or lead.get("company") or lead_id,
                            "price_usd": deal.get("price_usd"),
                            "scope": deal.get("scope"),
                            "ts": e.get("ts"),
                            "deal": deal,
                            "advance": advance,
                            "final": final,
                        })
                self._json(result)

            elif path.startswith("/api/lead/"):
                lead_id = path.split("/api/lead/")[1]
                leads = _read_jsonl(LEADS_PATH)
                lead = next((l for l in leads if l.get("lead_id") == lead_id), None)
                if not lead:
                    self._json({"error": "Lead not found"}, HTTPStatus.NOT_FOUND)
                    return
                events = [e for e in _read_jsonl(EVENTS_PATH) if e.get("lead_id") == lead_id]
                convos = [c for c in _read_jsonl(CONVERSATIONS_PATH) if c.get("lead_id") == lead_id]
                deals = [d for d in _read_jsonl(DEALS_PATH) if d.get("lead_id") == lead_id]
                analysis = {}
                for e in events:
                    if e.get("action") == "analyzed":
                        analysis = e.get("payload", {})
                # Use lead's embedded analysis if event-based one is empty
                if not analysis and lead.get("analysis"):
                    analysis = lead["analysis"]
                stage = events[-1].get("stage", "PROSPECT") if events else "PROSPECT"
                self._json({
                    "lead": lead,
                    "stage": stage,
                    "analysis": analysis,
                    "conversation": convos,
                    "deals": deals,
                    "events": events,
                })

            elif path == "/api/agent-progress":
                lead_id = query.get("lead_id", [None])[0]
                progress_file = None
                if lead_id:
                    progress_file = BUILDS_DIR / lead_id / "agent-progress.json"
                else:
                    if BUILDS_DIR.exists():
                        for d in sorted(BUILDS_DIR.iterdir(), reverse=True):
                            pf = d / "agent-progress.json"
                            if pf.exists():
                                progress_file = pf
                                break
                if progress_file and progress_file.exists():
                    self._json(json.loads(progress_file.read_text()))
                else:
                    self._json({
                        "oracle": {"state": "idle", "progress": 0, "result": {}},
                        "vulcan": {"state": "idle", "progress": 0, "result": {}},
                        "aegis": {"state": "idle", "progress": 0, "result": {}},
                    })

            else:
                self._json({"error": "not found"}, HTTPStatus.NOT_FOUND)

        except Exception as e:
            self._json({"error": str(e)}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length) if content_length else b""
        data = json.loads(body) if body else {}

        try:
            # ── LLM proxy ─────────────────────────────────────────────────
            if path == "/api/llm/complete":
                prompt = data.get("prompt", "")
                system = data.get("system", "You are a helpful AI agent in a software development team.")
                self._json({"content": _llm(system, prompt)})

            # ── Add new lead ───────────────────────────────────────────────
            elif path == "/api/leads":
                company = data.get("company", "").strip()
                email = data.get("email", "").strip()
                if not company or not email:
                    self._json({"error": "company and email are required"}, HTTPStatus.BAD_REQUEST)
                    return
                lead_id = email.split("@")[-1] if "@" in email else email
                lead = {
                    "company": company,
                    "domain": lead_id,
                    "email": email,
                    "contact_name": data.get("contact_name", "Founder"),
                    "contact_title": data.get("contact_title", "Founder"),
                    "description": data.get("description", ""),
                    "industry": data.get("industry", "SaaS"),
                    "stage": "pre-seed",
                    "team_size": data.get("team_size", "2-10"),
                    "tech_stack": data.get("tech_stack", ""),
                    "pain_points": data.get("pain_points", ""),
                    "source": data.get("source", "manual"),
                    "source_url": data.get("website", ""),
                    "lead_id": lead_id,
                    "updated_at": _now(),
                }
                existing = [l for l in _read_jsonl(LEADS_PATH) if l.get("lead_id") != lead_id]
                existing.append(lead)
                _write_jsonl(LEADS_PATH, existing)
                _append_jsonl(EVENTS_PATH, {
                    "ts": _now(), "lead_id": lead_id, "stage": "PROSPECT",
                    "action": "created", "payload": {"source": "manual"}, "mode": "live",
                })
                # Analyze with LLM
                analysis_text = _llm(
                    "You are a B2B sales analyst. Return only valid JSON.",
                    f"""Analyze this B2B lead for a software development agency:
Company: {company}, Email: {email}
Industry: {data.get('industry', 'SaaS')}
Description: {data.get('description', '')}

Return JSON: {{"lead_score": 0-100, "recommended_tier": "Starter|Growth|Enterprise",
"estimated_price_usd": number, "gaps": ["gap1","gap2"], "automation_opportunity": "string",
"talking_points": ["point1"], "summary": "string"}}"""
                )
                analysis = _parse_json(analysis_text)
                lead["analysis"] = analysis
                lead["updated_at"] = _now()
                existing2 = [l for l in _read_jsonl(LEADS_PATH) if l.get("lead_id") != lead_id]
                existing2.append(lead)
                _write_jsonl(LEADS_PATH, existing2)
                _append_jsonl(EVENTS_PATH, {
                    "ts": _now(), "lead_id": lead_id, "stage": "ANALYZE",
                    "action": "analyzed", "payload": {
                        "lead_score": analysis.get("lead_score"),
                        "recommended_tier": analysis.get("recommended_tier"),
                        "estimated_price": analysis.get("estimated_price_usd"),
                    }, "mode": "live",
                })
                self._json({"lead_id": lead_id, "stage": "PROSPECT", "analysis": analysis})

            # ── Lead-specific actions ──────────────────────────────────────
            elif path.startswith("/api/leads/"):
                parts = path.split("/")
                # ['', 'api', 'leads', lead_id, action]
                if len(parts) < 5:
                    self._json({"error": "invalid path"}, HTTPStatus.NOT_FOUND)
                    return
                lead_id = parts[3]
                action = parts[4]
                leads = _read_jsonl(LEADS_PATH)
                lead = next((l for l in leads if l.get("lead_id") == lead_id), None)
                if not lead:
                    self._json({"error": f"Lead not found: {lead_id}"}, HTTPStatus.NOT_FOUND)
                    return

                if action == "outreach":
                    analysis = lead.get("analysis", {})
                    email_text = _llm(
                        "You are a B2B sales expert. Write concise, personalized cold outreach emails.",
                        f"""Write a cold outreach email from CodeForge Agency (autonomous AI dev agency) to:
Company: {lead.get('company')}, Contact: {lead.get('contact_name')} ({lead.get('contact_title')})
Industry: {lead.get('industry')}, Lead score: {analysis.get('lead_score', 'N/A')}
Recommended tier: {analysis.get('recommended_tier', 'Starter')}
Description: {lead.get('description', '')}

Put subject line first, blank line, then body. Max 180 words."""
                    )
                    lines = email_text.strip().split("\n")
                    subject = lines[0].replace("Subject:", "").strip()
                    body_text = "\n".join(lines[2:]) if len(lines) > 2 else email_text
                    result = _send_email(lead.get("email", ""), subject, body_text)
                    _append_jsonl(CONVERSATIONS_PATH, {
                        "ts": _now(), "lead_id": lead_id, "direction": "outbound",
                        "message": body_text, "intent": "first_touch",
                        "metadata": {"subject": subject, "channel_id": result.get("id")},
                    })
                    _append_jsonl(EVENTS_PATH, {
                        "ts": _now(), "lead_id": lead_id, "stage": "OUTREACH",
                        "action": "outreach_sent",
                        "payload": {"channel": "email", "success": result.get("success")},
                        "mode": "live",
                    })
                    self._json({"status": "sent" if result.get("success") else "failed",
                                "lead_id": lead_id, "result": result})

                elif action == "process-reply":
                    inbound = data.get("text", "")
                    if not inbound:
                        self._json({"error": "text is required"}, HTTPStatus.BAD_REQUEST)
                        return
                    history = [c for c in _read_jsonl(CONVERSATIONS_PATH)
                               if c.get("lead_id") == lead_id]
                    history_text = "\n".join(
                        f"{c.get('direction','?').upper()}: {c.get('message','')[:200]}"
                        for c in history[-5:]
                    )
                    intent_data = _parse_json(_llm(
                        "You are a B2B sales expert classifying email intent. Return only valid JSON.",
                        f"""Classify intent of this inbound reply:
Lead: {lead.get('company')} ({lead.get('industry')})
History: {history_text}
Message: {inbound}
Return JSON: {{"intent":"interested|objection|not_now|unsubscribe|other","confidence":0.0-1.0,"reasoning":"string"}}"""
                    ))
                    draft = _llm(
                        "You are a B2B sales expert. Write concise email replies that move deals forward.",
                        f"""Reply to this B2B prospect from CodeForge Agency:
Lead: {lead.get('company')} ({lead.get('contact_name','there')}), Intent: {intent_data.get('intent','interested')}
Tier: {lead.get('analysis',{}).get('recommended_tier','Starter')}, Price: ${lead.get('analysis',{}).get('estimated_price_usd',18500):,}
Their message: {inbound}
Write a concise, helpful reply (max 120 words). No subject line."""
                    )
                    self._json({
                        "intent": intent_data.get("intent", "interested"),
                        "confidence": intent_data.get("confidence", 0.8),
                        "reasoning": intent_data.get("reasoning", ""),
                        "draft_reply": draft,
                    })

                elif action == "send-reply":
                    inbound = data.get("inbound_text", "")
                    reply_text = data.get("reply_text", "")
                    if not reply_text:
                        self._json({"error": "reply_text is required"}, HTTPStatus.BAD_REQUEST)
                        return
                    if inbound:
                        _append_jsonl(CONVERSATIONS_PATH, {
                            "ts": _now(), "lead_id": lead_id, "direction": "inbound",
                            "message": inbound, "intent": data.get("intent", "interested"),
                            "metadata": {},
                        })
                        _append_jsonl(EVENTS_PATH, {
                            "ts": _now(), "lead_id": lead_id, "stage": "CONVERSE",
                            "action": "reply_received",
                            "payload": {"intent": data.get("intent", "interested")},
                            "mode": "live",
                        })
                    result = _send_email(
                        lead.get("email", ""),
                        f"Re: {lead.get('company', '')} — CodeForge Agency",
                        reply_text,
                    )
                    _append_jsonl(CONVERSATIONS_PATH, {
                        "ts": _now(), "lead_id": lead_id, "direction": "outbound",
                        "message": reply_text, "intent": "reply",
                        "metadata": {"channel_id": result.get("id"), "success": result.get("success")},
                    })
                    _append_jsonl(EVENTS_PATH, {
                        "ts": _now(), "lead_id": lead_id, "stage": "CONVERSE",
                        "action": "reply_sent",
                        "payload": {"success": result.get("success")},
                        "mode": "live",
                    })
                    self._json({"status": "sent" if result.get("success") else "failed",
                                "result": result})

                elif action == "close":
                    outcome = data.get("outcome", "won")
                    price_usd = float(data.get("price_usd", 18500))
                    stage_name = "CLOSED_WON" if outcome == "won" else "CLOSED_LOST"
                    deal = {
                        "price_usd": price_usd,
                        "company": lead.get("company", lead_id),
                        "client_email": lead.get("email", ""),
                        "scope": f"{lead.get('analysis', {}).get('recommended_tier', 'Starter')} MVP",
                        "rounds": 1,
                    }
                    _append_jsonl(EVENTS_PATH, {
                        "ts": _now(), "lead_id": lead_id, "stage": stage_name,
                        "action": outcome, "payload": {"deal": deal}, "mode": "live",
                    })
                    resp = {"status": "closed", "outcome": outcome}
                    if outcome == "won":
                        advance = {
                            "ts": _now(),
                            "id": f"inv_{lead_id}_{int(time.time())}_adv",
                            "kind": "earn",
                            "amount_usd": round(price_usd * 0.3, 2),
                            "description": f"{lead.get('company', lead_id)} MVP — 30% advance",
                            "counterparty": lead.get("email", ""),
                            "status": "paid",
                        }
                        _append_jsonl(LEDGER_PATH, advance)
                        resp["deal"] = deal
                        resp["advance"] = advance
                    self._json(resp)

                elif action == "build":
                    price_usd = float(data.get("price_usd", 18500))
                    lid = lead_id  # capture for closure

                    def _run_build():
                        try:
                            agency_mod = _load_module("_agency_module", AGENCY_DIR / "agency.py")
                            Agency = agency_mod.Agency
                            channel = "email" if os.getenv("AGENCY_LIVE") == "1" else "mock"
                            ag = Agency(ROOT, channel=channel)
                            ag.demo_build_and_deliver(lid, price_usd=price_usd)
                        except Exception as exc:
                            prog = BUILDS_DIR / lid / "agent-progress.json"
                            prog.parent.mkdir(parents=True, exist_ok=True)
                            prog.write_text(json.dumps({
                                "oracle": {"state": "error", "progress": 0,
                                           "result": {"error": str(exc)}},
                                "vulcan": {"state": "idle", "progress": 0, "result": {}},
                                "aegis": {"state": "idle", "progress": 0, "result": {}},
                            }))

                    threading.Thread(target=_run_build, daemon=True).start()
                    self._json({"status": "started", "lead_id": lead_id})

                else:
                    self._json({"error": f"Unknown action: {action}"}, HTTPStatus.NOT_FOUND)

            # ── Prospect: autonomous Firecrawl lead discovery ──────────────
            elif path == "/api/prospect":
                query = data.get("query", "startup seed stage MVP development")
                max_leads = int(data.get("max_leads", 5))

                def _run_prospect():
                    try:
                        agency_mod = _load_module("_agency_module_p", AGENCY_DIR / "agency.py")
                        Agency = agency_mod.Agency
                        channel = "email" if os.getenv("AGENCY_LIVE") == "1" else "mock"
                        ag = Agency(ROOT, channel=channel)
                        # Override queries with the user's query
                        ag.prospector.discover_and_enrich([query], max_per_query=max_leads)
                    except Exception as exc:
                        print(f"[prospect] error: {exc}")

                firecrawl_key = os.getenv("FIRECRAWL_API_KEY", "")
                threading.Thread(target=_run_prospect, daemon=True).start()
                self._json({
                    "status": "started",
                    "mode": "live" if firecrawl_key else "mock",
                    "query": query,
                    "max_leads": max_leads,
                })

            # ── Run one autonomous cycle immediately ───────────────────────
            elif path == "/api/run-cycle":
                def _run_cycle():
                    try:
                        agency_mod = _load_module("_agency_cycle", AGENCY_DIR / "agency.py")
                        Agency = agency_mod.Agency
                        channel = "email" if os.getenv("AGENCY_LIVE") == "1" else "mock"
                        ag = Agency(ROOT, channel=channel)
                        result = ag.run_autonomous_cycle()
                        _SCHEDULER_STATE["last_run"] = _now()
                        _SCHEDULER_STATE["last_result"] = result
                        history = _SCHEDULER_STATE.setdefault("history", [])
                        history.insert(0, {"ts": _now(), "result": result})
                        if len(history) > 20:
                            _SCHEDULER_STATE["history"] = history[:20]
                    except Exception as exc:
                        _SCHEDULER_STATE["last_error"] = str(exc)
                threading.Thread(target=_run_cycle, daemon=True).start()
                self._json({"status": "started", "ts": _now()})

            # ── Scheduler config GET is handled in do_GET; POST to configure ─
            elif path == "/api/scheduler/configure":
                interval_hours = float(data.get("interval_hours", _SCHEDULER_STATE["interval_hours"]))
                enabled = bool(data.get("enabled", _SCHEDULER_STATE["enabled"]))
                _SCHEDULER_STATE["interval_hours"] = interval_hours
                _SCHEDULER_STATE["enabled"] = enabled
                self._json({"status": "updated", "config": {
                    "interval_hours": interval_hours,
                    "enabled": enabled,
                }})

            # ── Demo reset ─────────────────────────────────────────────────
            elif path == "/api/demo/reset":
                import shutil
                for p in [EVENTS_PATH, CONVERSATIONS_PATH, LEDGER_PATH, DEALS_PATH]:
                    if p.exists():
                        p.unlink()
                if BUILDS_DIR.exists():
                    shutil.rmtree(BUILDS_DIR, ignore_errors=True)
                if FIXTURES_PATH.exists():
                    fixture_leads = json.loads(FIXTURES_PATH.read_text()).get("leads", [])
                    rows = []
                    for fl in fixture_leads:
                        em = fl.get("email", "")
                        fl["lead_id"] = em.split("@")[-1] if "@" in em else fl.get("domain", "unknown")
                        fl["updated_at"] = _now()
                        rows.append(fl)
                    _write_jsonl(LEADS_PATH, rows)
                self._json({"status": "reset"})

            else:
                self._json({"error": "not found"}, HTTPStatus.NOT_FOUND)

        except Exception as e:
            self._json({"error": str(e)}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def log_message(self, format, *args):
        return


# ── Autonomous scheduler ─────────────────────────────────────────────────────

_SCHEDULER_STATE: dict = {
    "enabled": False,
    "interval_hours": float(os.getenv("CYCLE_INTERVAL_HOURS", "24")),
    "last_run": None,
    "next_run": None,
    "last_result": None,
    "last_error": None,
    "history": [],
}


def _scheduler_loop():
    """Background thread: run autonomous cycle on schedule."""
    import math
    while True:
        if _SCHEDULER_STATE["enabled"]:
            interval_s = _SCHEDULER_STATE["interval_hours"] * 3600
            last = _SCHEDULER_STATE.get("last_run")
            if last:
                elapsed = time.time() - time.mktime(
                    time.strptime(last[:19], "%Y-%m-%dT%H:%M:%S")
                )
                wait = max(0, interval_s - elapsed)
            else:
                wait = 0  # run immediately on first enable

            if wait <= 0:
                try:
                    agency_mod = _load_module("_agency_sched", AGENCY_DIR / "agency.py")
                    Agency = agency_mod.Agency
                    channel = "email" if os.getenv("AGENCY_LIVE") == "1" else "mock"
                    ag = Agency(ROOT, channel=channel)
                    result = ag.run_autonomous_cycle()
                    _SCHEDULER_STATE["last_run"] = _now()
                    _SCHEDULER_STATE["last_error"] = None
                    _SCHEDULER_STATE["last_result"] = result
                    history = _SCHEDULER_STATE.setdefault("history", [])
                    history.insert(0, {"ts": _now(), "result": result})
                    if len(history) > 20:
                        _SCHEDULER_STATE["history"] = history[:20]
                except Exception as exc:
                    _SCHEDULER_STATE["last_error"] = str(exc)
                # Update next_run
                _SCHEDULER_STATE["next_run"] = _now()  # rough; frontend can compute from interval
                time.sleep(interval_s)
            else:
                time.sleep(min(60, wait))
        else:
            time.sleep(30)


# Add /api/scheduler to do_GET
_orig_do_get = Handler.do_GET

def _patched_do_get(self):
    parsed = urlparse(self.path)
    if parsed.path == "/api/scheduler":
        self._json({
            **_SCHEDULER_STATE,
            "history": _SCHEDULER_STATE.get("history", [])[:10],
        })
        return
    _orig_do_get(self)

Handler.do_GET = _patched_do_get


if __name__ == "__main__":
    # Start background scheduler thread
    threading.Thread(target=_scheduler_loop, daemon=True).start()

    port = int(os.getenv("API_PORT", "8000"))
    server = ThreadingHTTPServer(("", port), Handler)
    print(f"Serving API on http://0.0.0.0:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
