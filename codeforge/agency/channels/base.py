"""
Channel abstraction. A channel sends an outbound message and polls for inbound replies.
Every channel honours dry-run: when not live, it logs the message and returns a mock id
instead of touching a real inbox.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class Inbound:
    lead_id: str
    text: str


class Channel:
    name = "base"

    def __init__(self, live: bool, sent_log):
        self.live = live
        self.sent_log = sent_log  # callable(record: dict) -> None

    def send(self, lead, subject: str, body: str) -> dict:
        raise NotImplementedError

    def poll_replies(self, leads) -> list[Inbound]:
        return []

    def _record(self, lead, subject, body, msg_id, status) -> dict:
        rec = {"channel": self.name, "lead_id": lead.id,
               "to": lead.data.get("email") or lead.data.get("domain"),
               "subject": subject, "body": body, "msg_id": msg_id, "status": status,
               "mode": "live" if self.live else "dry-run"}
        self.sent_log(rec)
        return rec
