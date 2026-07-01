"""
LinkedIn channel — BEST-EFFORT / OPTIONAL.

LinkedIn has no outreach API and automating DMs/connections violates their User Agreement
and gets accounts restricted. This channel therefore stays dry-run by default and only
attempts real delivery behind an explicit LINKEDIN_ALLOW_TOS_RISK=1 acknowledgement (which
would drive a browser/Apify flow). Discord and Email are the dependable channels.
"""

from __future__ import annotations

import os

from channels.base import Channel


class LinkedInChannel(Channel):
    name = "linkedin"

    def send(self, lead, subject, body) -> dict:
        acknowledged = os.environ.get("LINKEDIN_ALLOW_TOS_RISK") == "1"
        if not self.live or not acknowledged:
            status = "dry-run" if not self.live else "blocked:tos-risk-not-acknowledged"
            return self._record(lead, subject, body, "dryrun-linkedin", status)
        # A real implementation would drive Apify / browser automation here; intentionally
        # not enabled, since it is fragile and against LinkedIn's terms.
        return self._record(lead, subject, body, "linkedin", "unsupported:use-discord-or-email")
