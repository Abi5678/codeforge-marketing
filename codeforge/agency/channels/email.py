"""
Email channel. Live sending uses the Gmail MCP (create_draft + send) once OAuth is
finished; an SMTP env fallback is supported. Until then this stays in dry-run and logs
the fully-rendered message, so the funnel is exercised without touching real inboxes.
"""

from __future__ import annotations

import os
import smtplib
from email.message import EmailMessage

from channels.base import Channel, Inbound


class EmailChannel(Channel):
    name = "email"

    def send(self, lead, subject, body) -> dict:
        to_addr = lead.data.get("email", "")
        if not self.live or not to_addr:
            return self._record(lead, subject, body, "dryrun-email", "dry-run")

        host = os.environ.get("SMTP_HOST")
        if host:  # SMTP fallback path
            try:
                msg = EmailMessage()
                msg["From"] = os.environ["SMTP_FROM"]
                msg["To"] = to_addr
                msg["Subject"] = subject
                msg.set_content(body)
                with smtplib.SMTP(host, int(os.environ.get("SMTP_PORT", 587))) as s:
                    s.starttls()
                    s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"])
                    s.send_message(msg)
                return self._record(lead, subject, body, "smtp-sent", "sent")
            except Exception as exc:
                return self._record(lead, subject, body, "smtp", f"error:{str(exc)[:80]}")

        # No SMTP configured -> the agent loop should route through the Gmail MCP
        # (create_draft/send). Recorded as 'pending-gmail-mcp' so it's visible, not lost.
        return self._record(lead, subject, body, "gmail-mcp", "pending-gmail-mcp")
