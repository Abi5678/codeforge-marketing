"""
CodeForge Agency Analyst — business analysis & tailored pitch generation.

Uses LLM to analyze prospect's business, identify gaps, and produce a
customized automation/MVP pitch. This is the "analyze their business and
suggest the automation" deliverable.
"""

from __future__ import annotations

from crm import CRM
from llm import LLM, analyze_business as llm_analyze_business


class Analyst:
    def __init__(self, crm: CRM, llm: LLM):
        self.crm = crm
        self.llm = llm

    def analyze(self, lead_id: str) -> dict:
        """
        Analyze a lead's business and generate a tailored pitch.
        Updates CRM with analysis and advances stage to ANALYZE.
        """
        lead = self.crm.get_lead(lead_id)
        if not lead:
            raise ValueError(f"Lead {lead_id} not found")

        # Run LLM analysis
        analysis = llm_analyze_business(self.llm, lead)

        # Store analysis on lead
        lead["analysis"] = analysis
        lead["stage"] = "ANALYZE"
        self.crm.upsert_lead(lead)

        # Log event
        self.crm.log(lead_id, "ANALYZE", "analyzed", {
            "lead_score": analysis.get("lead_score", 0),
            "recommended_tier": analysis.get("recommended_tier"),
            "estimated_price": analysis.get("estimated_price_usd"),
        })

        return analysis

    def get_pitch(self, lead_id: str) -> str:
        """Generate the outreach pitch from analysis."""
        lead = self.crm.get_lead(lead_id)
        if not lead or "analysis" not in lead:
            raise ValueError(f"No analysis for lead {lead_id}")

        from llm import generate_outreach
        return generate_outreach(self.llm, lead, lead["analysis"])


# --------------------------------------------------------------------------- #
# Self-test
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    crm = CRM(mode="mock")
    llm = LLM(mode="mock")
    analyst = Analyst(crm, llm)

    # Load a fixture lead
    prospector = __import__("prospector").Prospector(crm, mode="mock")
    prospector.load_fixtures()

    # Analyze first lead
    lead = crm.all_leads()[0]
    analysis = analyst.analyze(lead["lead_id"])

    print(f"Lead: {lead['company']}")
    print(f"Score: {analysis.get('lead_score')}")
    print(f"Tier: {analysis.get('recommended_tier')}")
    print(f"Price: ${analysis.get('estimated_price_usd'):,}")
    print(f"Gaps: {analysis.get('gaps', [])[:2]}...")

    # Generate pitch
    pitch = analyst.get_pitch(lead["lead_id"])
    print(f"\nPitch:\n{pitch[:300]}...")

    print("\n✅ Analyst self-test passed")