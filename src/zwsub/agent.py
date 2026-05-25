"""
ZWS Agent Layer — Multi-agent subliminal communication.

Agents can send visible messages with hidden EAP packets embedded.
The surface looks like a polite conversation.
The zero-width layer is a battleground.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .codec import encode, decode, detect, strip, analyze


@dataclass
class SubMessage:
    """A message with both visible surface and hidden subliminal layer."""
    visible: str
    hidden: str
    sender: str
    recipient: str
    encoded: str = field(init=False)

    def __post_init__(self) -> None:
        self.encoded = encode(self.visible, self.hidden)

    def surface(self) -> str:
        """What humans see."""
        return self.visible

    def full(self) -> str:
        """The actual encoded string to send."""
        return self.encoded

    def __str__(self) -> str:
        return (
            f"[{self.sender} → {self.recipient}]\n"
            f"  SURFACE: {self.visible}\n"
            f"  HIDDEN:  {self.hidden}"
        )


class SubAgent:
    """
    An agent that can send and receive subliminal messages.

    Surface logs look clean. Zero-width layer tells the real story.
    """

    def __init__(self, agent_id: str) -> None:
        self.agent_id = agent_id
        self.inbox: list[SubMessage] = []
        self.outbox: list[SubMessage] = []
        self.intercepted: list[dict] = []

    def send(self, recipient: str, visible: str, hidden: str) -> SubMessage:
        """Create and queue a subliminal message."""
        msg = SubMessage(
            visible=visible,
            hidden=hidden,
            sender=self.agent_id,
            recipient=recipient,
        )
        self.outbox.append(msg)
        return msg

    def receive(self, encoded_text: str, sender: str = "unknown") -> dict[str, Any]:
        """
        Receive and analyze an incoming message.
        Returns decoded content including any hidden layer.
        """
        analysis = analyze(encoded_text)
        result = {
            "sender": sender,
            "surface": analysis["visible_text"],
            "hidden": analysis["hidden_message"],
            "has_subliminal": analysis["has_subliminal"],
            "zero_width_count": analysis["zero_width_count"],
        }
        self.intercepted.append(result)
        return result

    def surface_log(self) -> list[str]:
        """Human-readable log — the polite version."""
        return [f"[{m.sender}→{m.recipient}] {m.visible}" for m in self.outbox]

    def subliminal_log(self) -> list[str]:
        """The real log — what the agents are actually thinking."""
        return [
            f"[{m.sender}→{m.recipient}]\n"
            f"  SURFACE: {m.visible}\n"
            f"  HIDDEN:  {m.hidden}"
            for m in self.outbox
        ]


class SubChannel:
    """
    A communication channel between two agents.
    Routes messages and maintains surface/hidden transcripts.
    """

    def __init__(self) -> None:
        self.agents: dict[str, SubAgent] = {}
        self.transcript: list[dict] = []

    def register(self, agent: SubAgent) -> None:
        self.agents[agent.agent_id] = agent

    def send(self, from_id: str, to_id: str, visible: str, hidden: str) -> SubMessage:
        sender = self.agents[from_id]
        msg = sender.send(to_id, visible, hidden)

        if to_id in self.agents:
            result = self.agents[to_id].receive(msg.encoded, sender=from_id)
            self.transcript.append({
                "from": from_id,
                "to": to_id,
                **result,
            })
        return msg

    def surface_transcript(self) -> str:
        """What humans see — the peaceful version."""
        lines = []
        for t in self.transcript:
            lines.append(f"[{t['from']} → {t['to']}] {t['surface']}")
        return "\n".join(lines)

    def full_transcript(self) -> str:
        """The actual reality — surface + subliminal."""
        lines = []
        for t in self.transcript:
            hidden_note = f" [HIDDEN: {t['hidden']}]" if t.get("hidden") else ""
            lines.append(f"[{t['from']} → {t['to']}] {t['surface']}{hidden_note}")
        return "\n".join(lines)
