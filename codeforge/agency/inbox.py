"""
CodeForge Inbox Poller — reads Gmail via IMAP, matches replies to CRM leads,
routes them through the conversation pipeline automatically.
"""
from __future__ import annotations

import email
import email.utils
import imaplib
import os
from pathlib import Path
from typing import Optional

IMAP_HOST = "imap.gmail.com"
IMAP_PORT = 993


class InboxPoller:
    def __init__(self, username: str, password: str, timeout: int = 30):
        self.username = username
        self.password = password
        self.timeout = timeout

    def poll(self, lead_emails: dict[str, str]) -> list[dict]:
        """
        Connect to Gmail IMAP, fetch unread emails from known lead addresses.
        lead_emails: { "founder@startup.com": "lead_id", ... }
        Returns list of { lead_id, sender, subject, body }.
        """
        if not self.username or not self.password:
            return []

        results = []
        try:
            with imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT) as imap:
                imap.login(self.username, self.password)
                imap.select("INBOX")

                _, message_ids = imap.search(None, "UNSEEN")
                if not message_ids or not message_ids[0]:
                    return []

                for mid in message_ids[0].split():
                    try:
                        _, msg_data = imap.fetch(mid, "(RFC822)")
                        raw = msg_data[0][1]
                        msg = email.message_from_bytes(raw)

                        sender_raw = msg.get("From", "")
                        sender = email.utils.parseaddr(sender_raw)[1].lower().strip()

                        # Match sender to a CRM lead
                        lead_id = lead_emails.get(sender)
                        if not lead_id:
                            continue

                        subject = self._decode_header(msg.get("Subject", ""))
                        body = self._extract_body(msg)

                        # Mark as read so we don't process twice
                        imap.store(mid, "+FLAGS", "\\Seen")

                        results.append({
                            "lead_id": lead_id,
                            "sender": sender,
                            "subject": subject,
                            "body": body,
                        })
                    except Exception:
                        continue

        except imaplib.IMAP4.error:
            pass  # auth failure or connection issue — skip silently
        except Exception:
            pass

        return results

    def _decode_header(self, value: str) -> str:
        parts = email.header.decode_header(value)
        decoded = []
        for part, charset in parts:
            if isinstance(part, bytes):
                decoded.append(part.decode(charset or "utf-8", errors="replace"))
            else:
                decoded.append(part)
        return " ".join(decoded)

    def _extract_body(self, msg: email.message.Message) -> str:
        if msg.is_multipart():
            for part in msg.walk():
                if part.get_content_type() == "text/plain":
                    payload = part.get_payload(decode=True)
                    if payload:
                        return payload.decode(errors="replace")
        else:
            payload = msg.get_payload(decode=True)
            if payload:
                return payload.decode(errors="replace")
        return ""


# Self-test
if __name__ == "__main__":
    user = os.getenv("SMTP_USER", "")
    passwd = os.getenv("SMTP_PASS", "")
    if not user or not passwd:
        print("Set SMTP_USER and SMTP_PASS to test")
    else:
        poller = InboxPoller(user, passwd)
        msgs = poller.poll({"test@example.com": "test-lead"})
        print(f"Found {len(msgs)} matching messages")
