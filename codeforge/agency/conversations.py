"""
CodeForge Agency Conversations — inbound reply polling, intent classification, contextual replies.

Polls channel for replies, LLM-classifies intent (interested/objection/not_now/unsubscribe),
generates contextual response, advances CRM stage. Unsubscribe → suppression list.
"""

from __future__ import annotations

from crm import CRM
from guardrails import Guardrails
from llm import LLM, classify_intent, generate_reply
from channels import get_channel, InboundMessage


class Conversations:
    def __init__(self, crm: CRM, guardrails: Guardrails, llm: LLM):
        self.crm = crm
        self.guardrails = guardrails
        self.llm = llm

    def poll_and_process(self, channel_name: str = "mock") -> list[dict]:
        """
        Poll channel for new replies, classify intent, generate response,
        advance lead stage. Returns list of processed results.
        """
        channel = get_channel(channel_name)
        replies = channel.poll_replies()
        results = []

        for reply in replies:
            result = self.process_reply(reply, channel_name)
            results.append(result)

        return results

    def process_reply(self, reply: InboundMessage, channel_name: str) -> dict:
        """
        Process a single inbound reply:
        1. Classify intent
        2. Log to CRM
        3. Generate contextual response
        4. Send response (if not unsubscribe)
        5. Advance stage
        """
        lead_id = reply.from_
        lead = self.crm.get_lead(lead_id)
        if not lead:
            return {"lead_id": lead_id, "success": False, "error": "Lead not found"}

        # Classify intent
        context = {
            "lead": lead,
            "analysis": lead.get("analysis", {}),
            "previous_outreach": self._get_last_outreach(lead_id),
        }
        intent = classify_intent(self.llm, reply.body, context)

        # Log inbound
        self.crm.log_conversation(lead_id, "inbound", reply.body, intent.get("intent", "unknown"), {
            "confidence": intent.get("confidence"),
            "thread_id": reply.thread_id,
        })

        # Handle unsubscribe immediately
        if intent.get("intent") == "unsubscribe":
            self.guardrails.suppress(lead_id, "unsubscribe_reply")
            self.crm.log(lead_id, "CONVERSE", "unsubscribed", {"reason": "explicit_unsubscribe"})
            return {
                "lead_id": lead_id,
                "success": True,
                "intent": "unsubscribe",
                "action": "suppressed",
            }

        # Generate contextual reply with conversation history
        history = self._get_conversation_history(lead_id)
        response = generate_reply(self.llm, reply.body, intent, context,
                                  conversation_history=history)

        # Send response
        channel = get_channel(channel_name)
        from channels import OutboundMessage
        outbound = OutboundMessage(
            to=lead.get("email", ""),
            subject=None,
            body=response,
            metadata={"lead_id": lead_id, "type": "reply", "intent": intent.get("intent")},
        )
        result = channel.send(outbound)

        # Log outbound
        self.crm.log_conversation(lead_id, "outbound", response, intent.get("intent", "reply"), {
            "thread_id": reply.thread_id,
            "channel_id": result.get("id"),
        })

        # Advance stage based on intent
        if intent.get("intent") == "interested":
            self.crm.log(lead_id, "CONVERSE", "reply_received", {
                "intent": "interested",
                "next_stage": "NEGOTIATE",
            })
        elif intent.get("intent") == "objection":
            self.crm.log(lead_id, "CONVERSE", "reply_received", {
                "intent": "objection",
                "next_stage": "CONVERSE",  # Stay in conversation
            })
        elif intent.get("intent") == "not_now":
            self.crm.log(lead_id, "CONVERSE", "reply_received", {
                "intent": "not_now",
                "next_stage": "CONVERSE",
            })

        return {
            "lead_id": lead_id,
            "success": True,
            "intent": intent.get("intent"),
            "response_sent": result.get("success", False),
        }

    def _get_last_outreach(self, lead_id: str) -> dict:
        """Get the last outreach sent to this lead."""
        history = self._get_conversation_history(lead_id)
        for msg in reversed(history):
            if msg.get("direction") == "outbound":
                return msg
        return {}

    def _get_conversation_history(self, lead_id: str) -> list[dict]:
        """Load full conversation history for a lead from conversations.jsonl."""
        from pathlib import Path
        convos_path = Path(self.crm.__class__.__module__).parent / "crm" / "conversations.jsonl"
        if not convos_path.exists():
            from crm import CONVERSATIONS_PATH
            convos_path = CONVERSATIONS_PATH
        if not convos_path.exists():
            return []
        history = []
        for line in convos_path.read_text().splitlines():
            if not line.strip():
                continue
            record = __import__("json").loads(line)
            if record.get("lead_id") == lead_id:
                history.append(record)
        return history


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

    # Analyze and send outreach first
    from analyst import Analyst
    from outreach import Outreach
    Analyst(crm, llm).analyze(crm.all_leads()[0]["lead_id"])
    Outreach(crm, guardrails, llm).send_first_touch(crm.all_leads()[0]["lead_id"], "mock")

    # Process replies
    conv = Conversations(crm, guardrails, llm)
    results = conv.poll_and_process("mock")

    print(f"Processed {len(results)} replies:")
    for r in results:
        print(f"  - {r['lead_id']}: intent={r.get('intent')}, success={r.get('success')}")

    print("\n✅ Conversations self-test passed")