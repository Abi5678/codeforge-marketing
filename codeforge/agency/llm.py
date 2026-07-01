"""
CodeForge Agency LLM — Nemotron wrapper + offline templated mock.

Routes through `hermes -z` (Nemotron via gateway) for live calls.
Provides deterministic mock responses for offline demo (Phase A).
Matches ledger.py's mock→test→live pattern.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

ROOT = Path(__file__).resolve().parent
FIXTURES_DIR = ROOT / "fixtures"


# --------------------------------------------------------------------------- #
# Data structures
# --------------------------------------------------------------------------- #
@dataclass
class LLMResponse:
    content: str
    usage: Optional[dict] = None
    model: str = "nemotron-3-ultra"
    mock: bool = False


# --------------------------------------------------------------------------- #
# Mock responses (deterministic, templated)
# --------------------------------------------------------------------------- #
MOCK_RESPONSES = {
    "analyze_business": """{
  "company": "{{company}}",
  "summary": "{{company}} is a {{industry}} startup building {{product}}. They're at {{stage}} stage with {{team_size}} people.",
  "gaps": [
    "No automated health tracking for patients",
    "Manual provider-patient communication",
    "No HIPAA-compliant data pipeline",
    "Missing subscription billing for patients"
  ],
  "automation_opportunity": "Build a HIPAA-compliant patient monitoring MVP with automated alerts, provider portal, and Stripe billing. 12-week timeline, ~$120K.",
  "lead_score": 85,
  "recommended_tier": "Arch + Development",
  "estimated_price_usd": 120000,
  "key_decision_maker": "{{contact_name}} ({{contact_title}})",
  "talking_points": [
    "We've built similar HIPAA-compliant MVPs in 10-12 weeks",
    "Autonomous AI agents cut dev time 60% vs traditional agencies",
    "Fixed-price, milestone-based -- no surprise overruns"
  ]
}""",
    "generate_outreach": """Hi {{contact_name}},

Saw {{company}}'s work on {{product}} — impressive traction for a {{stage}} startup.

We help seed-stage founders ship MVPs in 8-12 weeks using autonomous AI agents (architect → builder → QA). Recent HealthTrack MVP: HIPAA-compliant patient monitoring, provider portal, Stripe billing — delivered in 10 weeks for $120K.

If you're planning a {{recommended_tier}} build, we'd love to show you the architecture package first (2-4 hrs, $5K). No commitment.

Open to a quick call this week?

Best,
CodeForge AI
""",
    "classify_intent": """{
  "intent": "interested",
  "confidence": 0.92,
  "reasoning": "Prospect asks about timeline and pricing -- strong buying signal",
  "extracted_info": {
    "budget_mentioned": true,
    "timeline_mentioned": true,
    "specific_questions": ["timeline", "pricing", "hipaa"]
  }
}""",
    "generate_reply": """Thanks for the interest! 

Typical MVP timeline: 10-12 weeks (2-week architecture, 4-6 week build sprints, 2-week QA/launch).
Pricing: Architecture-only $5K-$15K | Full MVP $75K-$150K | Full+QA $100K-$200K.
HIPAA: We build audit logging, encryption, RBAC, and BAA-ready infra by default.

Happy to share our HealthTrack case study (similar scope). Next step: a 30-min architecture discovery call where we map your requirements to a decision matrix + price.

Available Thursday 2pm ET or Friday 10am ET?
""",
    "negotiate": """{
      "action": "propose",
      "scope": "Architecture + Development (MVP)",
      "price_usd": 120000,
      "terms": {
        "payment_schedule": "20% upfront, 30% post-architecture, 40% post-build, 10% launch",
        "timeline_weeks": 12,
        "deliverables": ["Architecture package", "Working MVP", "Tests (80%+)", "CI/CD", "Staging deploy"],
        "warranty_weeks": 4
      },
      "rationale": "Matches prospect budget ($120K) and timeline (12 weeks). Standard tier."
    }""",
}


# --------------------------------------------------------------------------- #
# Nemotron client (shells to `hermes -z`)
# --------------------------------------------------------------------------- #
NEMOTRON_MODEL = "nvidia/nemotron-3-ultra-550b-a55b"


class NemotronClient:
    def __init__(self, timeout: int = 120):
        self.timeout = timeout

    def complete(self, prompt: str, system: Optional[str] = None) -> LLMResponse:
        """Call Nemotron via `hermes -z` CLI."""
        if system:
            prompt = f"{system}\\n\\n{prompt}"
        cmd = ["hermes", "-z", prompt, "-m", NEMOTRON_MODEL]

        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=self.timeout)
            if result.returncode != 0:
                raise RuntimeError(f"hermes -z failed: {result.stderr}")
            return LLMResponse(content=result.stdout.strip(), mock=False)
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"Nemotron timeout after {self.timeout}s")
        except FileNotFoundError:
            raise RuntimeError("`hermes` CLI not found — is Hermes installed and in PATH?")


# --------------------------------------------------------------------------- #
# Mock client (deterministic templates)
# --------------------------------------------------------------------------- #
class MockClient:
    def __init__(self):
        pass

    def complete(self, prompt: str, system: Optional[str] = None) -> LLMResponse:
        # Route to appropriate mock based on prompt content
        prompt_lower = prompt.lower()

        # Check classify FIRST (before outreach/reply) since prompts may contain those words
        if "classify" in prompt_lower and ("intent" in prompt_lower or "reply" in prompt_lower):
            return self._mock_classify(prompt)
        elif "analyze" in prompt_lower and ("business" in prompt_lower or "company" in prompt_lower):
            return self._mock_analyze(prompt)
        elif "outreach" in prompt_lower or "first touch" in prompt_lower or "cold outreach" in prompt_lower:
            return self._mock_outreach(prompt)
        elif "reply" in prompt_lower or "respond" in prompt_lower:
            return self._mock_reply(prompt)
        elif "negotiate" in prompt_lower or "deal" in prompt_lower:
            return self._mock_negotiate(prompt)
        else:
            return LLMResponse(content="[MOCK] " + prompt[:200], mock=True)

    def _mock_analyze(self, prompt: str) -> LLMResponse:
        # Extract company info from prompt (simple heuristic)
        import re
        company = "the company"
        for pattern in [r"company[:\s]+(\w+)", r"(\w+)\s+is\s+a", r"(\w+)\s+builds"]:
            m = re.search(pattern, prompt, re.IGNORECASE)
            if m:
                company = m.group(1)
                break

        template = MOCK_RESPONSES["analyze_business"]
        content = template.replace("{{company}}", company).replace("{{industry}}", "healthtech").replace("{{product}}", "a patient monitoring platform").replace("{{stage}}", "seed").replace("{{team_size}}", "5").replace("{{contact_name}}", "Alex").replace("{{contact_title}}", "Founder").replace("{{recommended_tier}}", "Architecture + Development")
        return LLMResponse(content=content, mock=True)

    def _mock_outreach(self, prompt: str) -> LLMResponse:
        template = MOCK_RESPONSES["generate_outreach"]
        content = template.replace("{{contact_name}}", "Alex").replace("{{company}}", "HealthTrack").replace("{{product}}", "patient monitoring").replace("{{stage}}", "seed").replace("{{recommended_tier}}", "Architecture + Development")
        return LLMResponse(content=content, mock=True)

    def _mock_classify(self, prompt: str) -> LLMResponse:
        return LLMResponse(content=MOCK_RESPONSES["classify_intent"], mock=True)

    def _mock_reply(self, prompt: str) -> LLMResponse:
        return LLMResponse(content=MOCK_RESPONSES["generate_reply"], mock=True)

    def _mock_negotiate(self, prompt: str) -> LLMResponse:
        return LLMResponse(content=MOCK_RESPONSES["negotiate"], mock=True)


# --------------------------------------------------------------------------- #
# Unified LLM interface
# --------------------------------------------------------------------------- #
class LLM:
    def __init__(self, mode: str = None):
        """
        mode: "mock" | "live" | None (auto-detect from AGENCY_LIVE)
        """
        if mode is None:
            mode = "live" if os.environ.get("AGENCY_LIVE") == "1" else "mock"
        self.mode = mode
        self.live_client = NemotronClient() if mode == "live" else None
        self.mock_client = MockClient()

    def complete(self, prompt: str, system: Optional[str] = None) -> LLMResponse:
        if self.mode == "live" and self.live_client:
            return self.live_client.complete(prompt, system)
        return self.mock_client.complete(prompt, system)

    def complete_json(self, prompt: str, system: Optional[str] = None) -> dict:
        """Complete and parse as JSON (with fallback)."""
        resp = self.complete(prompt, system)
        try:
            return json.loads(resp.content)
        except json.JSONDecodeError:
            # Try to extract JSON from markdown code blocks
            import re
            match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", resp.content, re.DOTALL)
            if match:
                return json.loads(match.group(1))
            raise


# --------------------------------------------------------------------------- #
# Prompt templates (for live mode)
# --------------------------------------------------------------------------- #
SYSTEM_ANALYST = """You are a senior business analyst at CodeForge AI, an autonomous software development agency.
Analyze the prospect's business and identify automation/MVP opportunities.
Return ONLY valid JSON matching the schema provided. Be specific, not generic."""

SYSTEM_OUTREACH = """You are a senior BD at CodeForge AI. Write a concise, personalized cold outreach message.
Reference the prospect's specific business. Mention relevant case study. Include a clear CTA.
Max 150 words. Professional but not stiff."""

SYSTEM_CLASSIFY = """Classify the prospect's reply intent. Return ONLY JSON:
{
  "intent": "interested|objection|not_now|unsubscribe|other",
  "confidence": 0.0-1.0,
  "reasoning": "...",
  "extracted_info": {"budget_mentioned": bool, "timeline_mentioned": bool, "specific_questions": []}
}"""

SYSTEM_REPLY = """You are a senior BD at CodeForge AI. Write a contextual reply to the prospect.
Address their specific questions/objections. Move toward a discovery call.
Professional, concise, helpful."""

SYSTEM_NEGOTIATE = """You are a senior BD at CodeForge AI negotiating a deal.
Given the prospect's constraints and our pricing tiers, propose a deal within bounds:
- Price floor: $5K (architecture only)
- Tiers: Arch $5-15K | Arch+Dev $75-150K | Full+QA $100-200K
- Max discount: 20% off tier price
- Max rounds: 3
Return ONLY JSON with action (propose|counter|accept|decline|escalate), scope, price, terms, rationale."""

SYSTEM_SELLING = """You are a senior business development specialist at CodeForge AI, an autonomous software development agency powered by three AI agents:

**Our Agents:**
- Oracle (Architect): Evaluates 4 architecture patterns using a decision matrix, picks the optimal one
- Vulcan (Builder): Generates production-ready code with tests, retries up to 3x until all tests pass
- Aegis (QA): Runs security scans + latency benchmarks, blocks release if quality gates fail

**Service Tiers:**
1. Architecture Only — $5K-$15K, 2-4 hours
   - Decision matrix scoring 4 patterns, detailed architecture report
2. Architecture + Development (MVP) — $30K-$60K, 8-12 weeks
   - Full working MVP with tests, CI/CD, staging deploy
3. Full Service + QA — $50K-$100K, 12-16 weeks
   - Everything above + security hardening, performance optimization, production deploy

**Payment Structure:**
- 30% advance before work begins
- 70% final payment after client approves the deliverables

**Process:**
1. Discovery call → requirements gathering
2. Oracle scores architectures → client reviews architecture draft
3. Client approves + pays 30% advance
4. Vulcan builds → Aegis QA gates → client reviews
5. Client approves → pays 70% final

**Case Studies:**
- HealthTrack: HIPAA patient monitoring MVP, 10 weeks, $45K — 12 tests passing, p95 latency 38ms
- FinFlow: Payment processing API, 8 weeks, $35K — Stripe integration, PCI-compliant

Be persistent but professional. Answer questions about services, pricing, timeline. Push toward a discovery call. Address objections with evidence. Never be pushy — be helpful and consultative."""


# --------------------------------------------------------------------------- #
# High-level functions (used by agents)
# --------------------------------------------------------------------------- #
def analyze_business(llm: LLM, lead: dict) -> dict:
    prompt = f"""
Analyze this prospect for CodeForge AI MVP opportunities:

Company: {lead.get('company', 'Unknown')}
Domain: {lead.get('domain', 'Unknown')}
Description: {lead.get('description', 'No description')}
Industry: {lead.get('industry', 'Unknown')}
Stage: {lead.get('stage', 'Unknown')}
Team Size: {lead.get('team_size', 'Unknown')}
Tech Stack: {lead.get('tech_stack', 'Unknown')}
Pain Points: {lead.get('pain_points', 'Unknown')}
Contact: {lead.get('contact_name', 'Unknown')} ({lead.get('contact_title', 'Unknown')})

Return JSON with: company, summary, gaps[], automation_opportunity, lead_score (0-100), recommended_tier, estimated_price_usd, key_decision_maker, talking_points[]
"""
    return llm.complete_json(prompt, SYSTEM_ANALYST)


def generate_outreach(llm: LLM, lead: dict, analysis: dict) -> str:
    prompt = f"""
Write a personalized cold outreach for:

Prospect: {lead.get('contact_name', 'there')} at {lead.get('company', 'their company')}
Their business: {analysis.get('summary', '')}
Top gap: {analysis.get('gaps', [''])[0] if analysis.get('gaps') else ''}
Recommended tier: {analysis.get('recommended_tier', 'Architecture + Development')}
Case study reference: HealthTrack MVP (HIPAA patient monitoring, 10 weeks, $120K)

Include: personal hook, value prop, case study, soft CTA for discovery call.
"""
    return llm.complete(prompt, SYSTEM_OUTREACH).content


def classify_intent(llm: LLM, message: str, context: dict) -> dict:
    prompt = f"""
Classify this prospect reply:

Message: "{message}"

Context: We sent a cold outreach about building an MVP. They may be interested, have objections, not ready, or want to unsubscribe.
"""
    return llm.complete_json(prompt, SYSTEM_CLASSIFY)


def generate_reply(llm: LLM, inbound: str, intent: dict, context: dict,
                    conversation_history: list[dict] | None = None) -> str:
    history_text = ""
    if conversation_history:
        lines = []
        for msg in conversation_history[-10:]:
            role = "Agent" if msg.get("direction") == "outbound" else "Client"
            lines.append(f"{role}: {msg.get('message', '')[:300]}")
        history_text = f"\n\nConversation history:\n" + "\n".join(lines)

    prompt = f"""
Write a reply to this prospect message:

Inbound: "{inbound}"
Detected intent: {intent.get('intent')} (confidence: {intent.get('confidence')})
Context: {context}{history_text}

Guidelines:
- If interested: explain our services, answer their questions, push toward discovery call
- If objection: address directly, offer evidence/case study
- If asking about pricing: share tier details, emphasize value
- If not_now: respectful, ask when to follow up
- If unsubscribe: confirm removal, polite close
"""
    return llm.complete(prompt, SYSTEM_SELLING).content


def negotiate_deal(llm: LLM, prospect_constraints: dict, round_num: int) -> dict:
    prompt = f"""
Negotiate deal for prospect with constraints:
Budget: {prospect_constraints.get('budget', 'unknown')}
Timeline: {prospect_constraints.get('timeline', 'unknown')}
Scope preference: {prospect_constraints.get('scope', 'unknown')}
Current round: {round_num}/3

Our tiers:
1. Architecture Only: $5K-$15K, 2-4 hrs
2. Architecture + Development: $75K-$150K, 8-16 weeks
3. Full Service + QA: $100K-$200K, 12-20 weeks

Price floor: $5K. Max discount: 20%. Max rounds: 3.

Return JSON: action (propose|counter|accept|decline|escalate), scope, price_usd, terms, rationale.
"""
    return llm.complete_json(prompt, SYSTEM_NEGOTIATE)


# --------------------------------------------------------------------------- #
# Self-test
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    # Mock mode
    llm = LLM(mode="mock")

    # Test analyze
    lead = {"company": "HealthTrack", "domain": "healthtrack.io", "contact_name": "Alex", "contact_title": "Founder"}
    analysis = analyze_business(llm, lead)
    print("Analysis:", json.dumps(analysis, indent=2)[:500])

    # Test outreach
    outreach = generate_outreach(llm, lead, analysis)
    print("\nOutreach:", outreach[:300])

    # Test classify
    intent = classify_intent(llm, "Interested! What's the timeline and pricing?", {})
    print("\nIntent:", json.dumps(intent, indent=2))

    # Test reply
    reply = generate_reply(llm, "Interested! What's the timeline?", intent, {})
    print("\nReply:", reply[:300])

    # Test negotiate
    deal = negotiate_deal(llm, {"budget": "120000", "timeline": "12 weeks"}, 1)
    print("\nDeal:", json.dumps(deal, indent=2))

    print("\n✅ LLM self-test passed (mock mode)")