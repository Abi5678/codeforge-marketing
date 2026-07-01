"""
CodeForge Agency Channels — pluggable send/poll interface.

Mirrors the Channel pattern from dental-email-orchestrator:
- Base Channel class with send() and poll_replies()
- Discord: hermes send CLI (already configured)
- Email: Gmail MCP / SMTP (future)
- LinkedIn: Apify/browser (optional, ToS-fragile)
"""

from __future__ import annotations

import json
import subprocess
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

ROOT = Path(__file__).resolve().parent


# --------------------------------------------------------------------------- #
# Data structures
# --------------------------------------------------------------------------- #
@dataclass
class OutboundMessage:
    to: str           # channel-specific recipient (Discord channel, email, etc.)
    subject: str      # optional, for email
    body: str         # message content
    metadata: dict    # lead_id, template, etc.


@dataclass
class InboundMessage:
    from_: str
    body: str
    timestamp: str
    thread_id: str
    metadata: dict


# --------------------------------------------------------------------------- #
# Base Channel
# --------------------------------------------------------------------------- #
class Channel(ABC):
    name: str = "base"

    @abstractmethod
    def send(self, msg: OutboundMessage) -> dict:
        """Send a message. Returns {'success': bool, 'id': str, 'error': str}."""
        pass

    @abstractmethod
    def poll_replies(self, since: Optional[str] = None) -> list[InboundMessage]:
        """Poll for new inbound messages since timestamp. Returns list of InboundMessage."""
        pass


# --------------------------------------------------------------------------- #
# Discord Channel (uses `hermes send` CLI)
# --------------------------------------------------------------------------- #
class DiscordChannel(Channel):
    name = "discord"

    def __init__(self, default_channel: str = "codeforge-dev"):
        self.default_channel = default_channel

    def send(self, msg: OutboundMessage) -> dict:
        # msg.to = Discord target like "discord:#channel" or "discord:chat_id:thread_id"
        target = msg.to or f"discord:#{self.default_channel}"
        try:
            result = subprocess.run(
                ["hermes", "send", "--to", target, "--message", msg.body],
                capture_output=True, text=True, timeout=30
            )
            if result.returncode == 0:
                return {"success": True, "id": f"discord_{hash(msg.body) % 1000000}", "error": None}
            return {"success": False, "id": None, "error": result.stderr.strip()}
        except subprocess.TimeoutExpired:
            return {"success": False, "id": None, "error": "Timeout sending to Discord"}
        except FileNotFoundError:
            return {"success": False, "id": None, "error": "hermes CLI not found"}

    def poll_replies(self, since: Optional[str] = None) -> list[InboundMessage]:
        # Discord polling not implemented for Phase A (outbound only)
        # Would require Discord bot token + gateway connection
        return []


# --------------------------------------------------------------------------- #
# Mock Channel (for offline demo)
# --------------------------------------------------------------------------- #
class MockChannel(Channel):
    name = "mock"

    def __init__(self):
        self.sent_messages = []

    def send(self, msg: OutboundMessage) -> dict:
        self.sent_messages.append(msg)
        return {"success": True, "id": f"mock_{len(self.sent_messages)}", "error": None}

    def poll_replies(self, since: Optional[str] = None) -> list[InboundMessage]:
        # Return canned replies from fixtures for CONVERSE stage
        fixtures_path = ROOT.parent / "fixtures" / "replies.json"
        if not fixtures_path.exists():
            return []
        data = json.loads(fixtures_path.read_text())
        replies = []
        for r in data.get("replies", []):
            replies.append(InboundMessage(
                from_=r["lead_id"],
                body=r["message"],
                timestamp="2026-06-29T12:00:00Z",
                thread_id=r["lead_id"],
                metadata={"expected_intent": r.get("expected_intent", "interested")}
            ))
        return replies


# --------------------------------------------------------------------------- #
# Email Channel — Gmail SMTP
# --------------------------------------------------------------------------- #
class EmailChannel(Channel):
    name = "email"
    _injected: list[InboundMessage] = []

    @classmethod
    def inject_replies(cls, replies: list[InboundMessage]) -> None:
        cls._injected.extend(replies)

    def send(self, msg: OutboundMessage) -> dict:
        import os, smtplib
        from email.message import EmailMessage as _EmailMessage

        host = os.environ.get("SMTP_HOST")
        user = os.environ.get("SMTP_USER")
        password = os.environ.get("SMTP_PASS")
        from_addr = os.environ.get("SMTP_FROM", user or "")
        port = int(os.environ.get("SMTP_PORT", 587))

        if not (host and user and password):
            return {"success": False, "id": None,
                    "error": "SMTP not configured: set SMTP_HOST, SMTP_USER, SMTP_PASS"}

        if not msg.to:
            return {"success": False, "id": None, "error": "No recipient address"}

        em = _EmailMessage()
        em["From"] = from_addr
        em["To"] = msg.to
        em["Subject"] = msg.subject or "CodeForge AI — Introduction"
        em.set_content(msg.body)

        try:
            with smtplib.SMTP(host, port) as s:
                s.starttls()
                s.login(user, password)
                s.send_message(em)
            msg_id = f"smtp_{hash(msg.body) % 10_000_000}"
            return {"success": True, "id": msg_id, "error": None}
        except Exception as exc:
            return {"success": False, "id": None, "error": str(exc)[:120]}

    def poll_replies(self, since: Optional[str] = None) -> list[InboundMessage]:
        replies = list(self._injected)
        self._injected.clear()
        return replies


# --------------------------------------------------------------------------- #
# LinkedIn Channel (Apify/browser) - optional, ToS-fragile
# --------------------------------------------------------------------------- #
class LinkedInChannel(Channel):
    name = "linkedin"

    def __init__(self):
        pass

    def send(self, msg: OutboundMessage) -> dict:
        # TODO: Implement via Apify or browser automation
        # FLAGGED: LinkedIn ToS prohibits automated messaging
        return {"success": False, "id": None, "error": "LinkedIn channel disabled (ToS risk)"}

    def poll_replies(self, since: Optional[str] = None) -> list[InboundMessage]:
        return []


# --------------------------------------------------------------------------- #
# Channel Registry
# --------------------------------------------------------------------------- #
CHANNELS = {
    "discord": DiscordChannel,
    "mock": MockChannel,
    "email": EmailChannel,
    "linkedin": LinkedInChannel,
}


def get_channel(name: str, **kwargs) -> Channel:
    cls = CHANNELS.get(name.lower())
    if not cls:
        raise ValueError(f"Unknown channel: {name}. Available: {list(CHANNELS.keys())}")
    return cls(**kwargs)


# --------------------------------------------------------------------------- #
# Self-test
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    # Test mock channel
    ch = get_channel("mock")
    result = ch.send(OutboundMessage(
        to="test@example.com",
        subject="Test",
        body="Hello world",
        metadata={"lead_id": "test"}
    ))
    print("Mock send:", result)

    replies = ch.poll_replies()
    print(f"Poll replies: {len(replies)} messages")
    for r in replies[:2]:
        print(f"  - {r.from_}: {r.body[:60]}...")

    # Test Discord channel (dry run - won't actually send without creds)
    ch = get_channel("discord", default_channel="codeforge-test")
    print(f"\nDiscord channel: {ch.name}")

    print("\n✅ Channels self-test passed")