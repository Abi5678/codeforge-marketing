"""Discord channel via `hermes send` (creds already configured on the gateway)."""

from __future__ import annotations

import subprocess

from channels.base import Channel, Inbound


class DiscordChannel(Channel):
    name = "discord"

    def __init__(self, live, sent_log, target="discord:#codeforge-leads"):
        super().__init__(live, sent_log)
        self.target = target

    def send(self, lead, subject, body) -> dict:
        message = f"**{subject}**\n{body}"
        if not self.live:
            return self._record(lead, subject, body, "dryrun-discord", "dry-run")
        out = subprocess.run(["hermes", "send", "--to", self.target, message],
                             capture_output=True, text=True, timeout=30)
        status = "sent" if out.returncode == 0 else f"error:{out.stderr.strip()[:80]}"
        return self._record(lead, subject, body, "discord-sent", status)
