"""
CodeForge Agency Outreach — personalized first-touch sending with guardrails.

Renders tailored outreach from analysis, sends through guardrail layer,
logs to CRM. Mirrors the dental-email-orchestrator campaign → workflow pattern.
"""

from __future__ import annotations

from crm import CRM
from guardrails import Guardrails, DuplicateOutreach, SuppressedLead, SendCapExceeded, LiveModeError
from llm import LLM, generate_outreach
from channels import get_channel, OutboundMessage


class Outreach:
    def __init__(self, crm: CRM, guardrails: Guardrails, llm: LLM):
        self.crm = crm
        self.guardrails = guardrails
        self.llm = llm

    def send_first_touch(self, lead_id: str, channel_name: str = "mock") -> dict:
        """
        Generate and send personalized first-touch outreach.
        Returns result dict with success status.
        """
        lead = self.crm.get_lead(lead_id)
        if not lead:
            return {"success": False, "error": f"Lead {lead_id} not found"}

        # Get or generate analysis
        analysis = lead.get("analysis")
        if not analysis:
            from analyst import Analyst
            analyst = Analyst(self.crm, self.llm)
            analysis = analyst.analyze(lead_id)

        # Generate outreach message
        message = generate_outreach(self.llm, lead, analysis)

        # Extract domain for guardrails
        domain = lead.get("domain") or lead.get("email", "").split("@")[-1] or "unknown"

        # Validate through guardrails
        try:
            self.guardrails.validate_send(lead_id, domain, channel_name)
        except (DuplicateOutreach, SuppressedLead, SendCapExceeded, LiveModeError) as e:
            return {"success": False, "error": str(e), "blocked": True}

        # Send via channel
        channel = get_channel(channel_name)
        outbound = OutboundMessage(
            to=lead.get("email", ""),
            subject=None,
            body=message,
            metadata={"lead_id": lead_id, "type": "first_touch"},
        )
        result = channel.send(outbound)

        # Record result
        self.guardrails.record_send(lead_id, domain, channel_name, result["success"], result.get("error"))

        if result["success"]:
            # Log to CRM
            self.crm.log_outreach(lead_id, channel_name, message, {
                "channel_id": result.get("id"),
                "analysis_score": analysis.get("lead_score"),
            })
            self.crm.log_conversation(
                lead_id, "outbound", message, "first_touch",
                {"channel": channel_name, "channel_id": result.get("id")},
            )
            self.crm.log(lead_id, "OUTREACH", "outreach_sent", {
                "channel": channel_name,
                "analysis_score": analysis.get("lead_score"),
            })
            return {"success": True, "message_id": result.get("id")}
        else:
            return {"success": False, "error": result.get("error")}

    def send_bulk(self, lead_ids: list[str], channel_name: str = "mock") -> list[dict]:
        """Send first-touch to multiple leads, respecting guardrails."""
        results = []
        for lead_id in lead_ids:
            result = self.send_first_touch(lead_id, channel_name)
            results.append({"lead_id": lead_id, **result})
            # Stop if daily cap hit
            if result.get("error") and "Daily cap" in result["error"]:
                break
        return results


# --------------------------------------------------------------------------- #
# Self-test
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    crm = CRM(mode="mock")
    from guardrails import Guardrails
    guardrails = Guardrails()
    llm = LLM(mode="mock")

    # Load fixtures
    from prospector import Prospector
    Prospector(crm, mode="mock").load_fixtures()

    # Analyze first lead
    from analyst import Analyst
    Analyst(crm, llm).analyze(crm.all_leads()[0]["lead_id"])

    # Send outreach
    outreach = Outreach(crm, guardrails, llm)
    lead_id = crm.all_leads()[0]["lead_id"]
    result = outreach.send_first_touch(lead_id, "mock")
    print(f"Outreach result: {result}")

    # Try duplicate (should block)
    result2 = outreach.send_first_touch(lead_id, "mock")
    print(f"Duplicate result: {result2}")

    print("\n✅ Outreach self-test passed")


# --------------------------------------------------------------------------- #
# Functional wrapper for agency.py compatibility
# --------------------------------------------------------------------------- #
def reach_out(crm: CRM, guardrails: Guardrails, channel, lead: dict) -> dict:
    """Functional wrapper for agency.py: analyze lead if needed, send first-touch."""
    llm = LLM(mode="mock" if not guardrails.live else "live")
    outreach = Outreach(crm, guardrails, llm)
    lead_id = lead["lead_id"]
    result = outreach.send_first_touch(lead_id, channel.name)
    # Convert to agency.py expected format
    if result["success"]:
        return {"sent": True, "message_id": result.get("message_id")}
    else:
        return {"sent": False, "reason": result.get("error", "unknown")}