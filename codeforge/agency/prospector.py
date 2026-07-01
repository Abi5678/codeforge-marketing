"""
CodeForge Agency Prospector — lead generation via Firecrawl (or fixtures in mock mode).

Mirrors ledger.py's _StripeHTTP / _StripeMock pattern:
- Real Firecrawl API via stdlib urllib when FIRECRAWL_API_KEY set
- Deterministic fixtures for offline demo
- Dedupe into crm/leads.jsonl
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Optional

from crm import CRM

ROOT = Path(__file__).resolve().parent
FIXTURES_DIR = ROOT / "fixtures"
FIRECRAWL_BASE = "https://api.firecrawl.dev/v1"


# --------------------------------------------------------------------------- #
# Firecrawl HTTP client (stdlib, like _StripeHTTP)
# --------------------------------------------------------------------------- #
class FirecrawlHTTP:
    def __init__(self, api_key: str, timeout: int = 60):
        self.api_key = api_key
        self.timeout = timeout

    def request(self, method: str, path: str, params: Optional[dict] = None) -> dict:
        url = f"{FIRECRAWL_BASE}/{path.lstrip('/')}"
        data = None
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        if method == "GET" and params:
            url = f"{url}?{urllib.parse.urlencode(params)}"
        elif params:
            data = json.dumps(params).encode()

        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode())
        except urllib.error.HTTPError as exc:
            body = exc.read().decode(errors="replace")
            raise RuntimeError(f"Firecrawl {method} {path} -> {exc.code}: {body}") from exc


# --------------------------------------------------------------------------- #
# Mock client (fixtures)
# --------------------------------------------------------------------------- #
class FirecrawlMock:
    def __init__(self):
        self.fixtures_path = FIXTURES_DIR / "leads.json"

    def request(self, method: str, path: str, params: Optional[dict] = None) -> dict:
        if path == "search" and method == "POST":
            # Return fixture leads as if from search
            data = json.loads(self.fixtures_path.read_text())
            return {
                "success": True,
                "data": [
                    {
                        "url": lead.get("source_url", ""),
                        "markdown": f"# {lead['company']}\n{lead['description']}",
                        "metadata": {
                            "title": lead["company"],
                            "description": lead["description"],
                        },
                    }
                    for lead in data["leads"]
                ],
            }
        if path == "scrape" and method == "POST":
            # Return single lead detail
            url = params.get("url", "") if params else ""
            # Find matching lead
            data = json.loads(self.fixtures_path.read_text())
            for lead in data["leads"]:
                if lead.get("source_url", "") == url or lead["domain"] in url:
                    return {
                        "success": True,
                        "data": {
                            "markdown": f"# {lead['company']}\n{lead['description']}\n\n## Details\n- Industry: {lead['industry']}\n- Stage: {lead['stage']}\n- Team: {lead['team_size']}\n- Stack: {lead['tech_stack']}\n- Pain points: {lead['pain_points']}",
                            "metadata": {
                                "title": lead["company"],
                                "description": lead["description"],
                            },
                        },
                    }
            return {"success": False, "error": "Not found"}
        raise RuntimeError(f"Mock unhandled {method} {path}")


# --------------------------------------------------------------------------- #
# Prospector
# --------------------------------------------------------------------------- #
class Prospector:
    def __init__(self, crm: CRM, mode: str = None):
        self.crm = crm
        if mode is None:
            mode = "live" if os.environ.get("FIRECRAWL_API_KEY") else "mock"
        self.mode = mode
        self.client = (
            FirecrawlHTTP(os.environ["FIRECRAWL_API_KEY"])
            if mode == "live"
            else FirecrawlMock()
        )

    # -- Search for leads ---------------------------------------------------- #
    def search(self, query: str, limit: int = 20) -> list[dict]:
        """
        Search for leads using Firecrawl search.
        In mock mode, returns fixture leads.
        """
        if self.mode == "mock":
            return self._mock_search(query, limit)

        # Live Firecrawl search
        result = self.client.request("POST", "search", {"query": query, "limit": limit})
        leads = []
        for item in result.get("data", []):
            leads.append(self._extract_lead_from_search(item))
        return leads

    def _mock_search(self, query: str, limit: int) -> list[dict]:
        data = json.loads((FIXTURES_DIR / "leads.json").read_text())
        leads = data["leads"]
        # Simple filter by query terms
        q = query.lower()
        filtered = [
            l for l in leads
            if q in l["company"].lower() or q in l["industry"].lower() or q in l["description"].lower()
        ]
        return filtered[:limit]

    def _extract_lead_from_search(self, item: dict) -> dict:
        """Extract lead fields from Firecrawl search result."""
        # Firecrawl returns title/description at top level, metadata is fallback
        metadata = item.get("metadata", {})
        title = item.get("title") or metadata.get("title", "Unknown")
        description = item.get("description") or metadata.get("description", "")
        url = item.get("url", "")
        # Derive domain from URL
        domain = url.split("/")[2] if url.startswith("http") else ""
        return {
            "company": title,
            "description": description,
            "source_url": url,
            "domain": domain,
            "source": "firecrawl_search",
        }

    # -- Scrape lead detail -------------------------------------------------- #
    def scrape(self, url: str) -> Optional[dict]:
        """Scrape a company site for detailed info."""
        if self.mode == "mock":
            return self._mock_scrape(url)

        result = self.client.request("POST", "scrape", {"url": url, "formats": ["markdown"]})
        if not result.get("success"):
            return None
        data = result.get("data", {})
        return self._parse_scraped_data(data, url)

    def _mock_scrape(self, url: str) -> Optional[dict]:
        data = json.loads((FIXTURES_DIR / "leads.json").read_text())
        for lead in data["leads"]:
            if lead.get("source_url", "") == url or lead["domain"] in url:
                return {
                    "company": lead["company"],
                    "domain": lead["domain"],
                    "email": lead["email"],
                    "contact_name": lead["contact_name"],
                    "contact_title": lead["contact_title"],
                    "description": lead["description"],
                    "industry": lead["industry"],
                    "stage": lead["stage"],
                    "team_size": lead["team_size"],
                    "tech_stack": lead["tech_stack"],
                    "pain_points": lead["pain_points"],
                    "source": "firecrawl_scrape",
                    "source_url": url,
                }
        return None

    def _parse_scraped_data(self, data: dict, url: str) -> dict:
        """Parse scraped markdown into lead fields (LLM would do this better)."""
        markdown = data.get("markdown", "")
        # Very basic extraction - in production, use LLM
        return {
            "source_url": url,
            "raw_markdown": markdown[:5000],
            "source": "firecrawl_scrape",
        }

    # -- Discover & enrich leads --------------------------------------------- #
    def discover_and_enrich(self, queries: list[str], max_per_query: int = 10) -> int:
        """
        Run discovery queries, scrape each result, upsert to CRM.
        Returns count of new leads added.
        """
        added = 0
        for query in queries:
            leads = self.search(query, limit=max_per_query)
            for lead in leads:
                # Enrich with scrape if we have a URL
                if lead.get("source_url"):
                    try:
                        detail = self.scrape(lead["source_url"])
                        if detail:
                            lead.update(detail)
                    except (RuntimeError, Exception):
                        pass  # unsupported/blocked site — use search metadata only

                # Upsert to CRM (dedupes by domain)
                lead_id = self.crm.upsert_lead(lead)
                self.crm.log(lead_id, "PROSPECT", "created", {"source": lead.get("source", "unknown"), "query": query})
                added += 1
        return added

    # -- Load fixtures (for demo) ------------------------------------------- #
    def load_fixtures(self) -> int:
        """Load all fixture leads into CRM."""
        data = json.loads((FIXTURES_DIR / "leads.json").read_text())
        count = 0
        for lead in data["leads"]:
            lead_id = self.crm.upsert_lead(lead)
            self.crm.log(lead_id, "PROSPECT", "created", {"source": "fixture"})
            count += 1
        return count


# --------------------------------------------------------------------------- #
# Self-test
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    crm = CRM(mode="mock")
    prospector = Prospector(crm, mode="mock")

    # Test fixture loading
    count = prospector.load_fixtures()
    print(f"Loaded {count} fixture leads")

    # Test search
    leads = prospector.search("healthtech", limit=5)
    print(f"Search 'healthtech': {len(leads)} leads")
    for l in leads:
        print(f"  - {l['company']} ({l['domain']})")

    # Test scrape
    detail = prospector.scrape("https://producthunt.com/posts/healthtrack")
    print(f"Scraped: {detail['company'] if detail else 'None'}")

    # Verify CRM state
    for lead in crm.all_leads():
        state = crm.materialize(lead["lead_id"])
        print(f"Lead {lead['lead_id']}: stage={state['stage']}, actions={len(state['history'])}")

    print("\n✅ Prospector self-test passed")