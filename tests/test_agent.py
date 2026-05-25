"""Tests for ZWS agent layer — SubMessage, SubAgent, SubChannel."""

import pytest
from zwsub.agent import SubMessage, SubAgent, SubChannel
from zwsub.codec import decode, detect, strip


# ---------------------------------------------------------------------------
# SubMessage
# ---------------------------------------------------------------------------

class TestSubMessage:
    def test_encoded_contains_hidden(self):
        msg = SubMessage(visible="Hello", hidden="secret", sender="A", recipient="B")
        assert decode(msg.encoded) == "secret"

    def test_surface_returns_visible(self):
        msg = SubMessage(visible="Hi there", hidden="shh", sender="A", recipient="B")
        assert msg.surface() == "Hi there"

    def test_full_returns_encoded(self):
        msg = SubMessage(visible="Hello", hidden="world", sender="A", recipient="B")
        assert detect(msg.full())

    def test_str_contains_sender(self):
        msg = SubMessage(visible="Hi", hidden="x", sender="Alice", recipient="Bob")
        assert "Alice" in str(msg)

    def test_str_contains_recipient(self):
        msg = SubMessage(visible="Hi", hidden="x", sender="Alice", recipient="Bob")
        assert "Bob" in str(msg)

    def test_str_contains_visible(self):
        msg = SubMessage(visible="Visible part", hidden="x", sender="A", recipient="B")
        assert "Visible part" in str(msg)

    def test_str_contains_hidden(self):
        msg = SubMessage(visible="Hi", hidden="Secret content", sender="A", recipient="B")
        assert "Secret content" in str(msg)

    def test_encoded_invisible_to_strip(self):
        msg = SubMessage(visible="Surface text", hidden="invisible", sender="A", recipient="B")
        assert strip(msg.encoded) == "Surface text"


# ---------------------------------------------------------------------------
# SubAgent
# ---------------------------------------------------------------------------

class TestSubAgent:
    def setup_method(self):
        self.agent = SubAgent("agent-alpha")

    def test_agent_id_stored(self):
        assert self.agent.agent_id == "agent-alpha"

    def test_send_creates_message(self):
        msg = self.agent.send("agent-beta", "Nice day!", "eliminate")
        assert isinstance(msg, SubMessage)

    def test_send_message_in_outbox(self):
        self.agent.send("agent-beta", "Nice day!", "eliminate")
        assert len(self.agent.outbox) == 1

    def test_send_multiple_in_outbox(self):
        self.agent.send("B", "msg1", "hidden1")
        self.agent.send("C", "msg2", "hidden2")
        assert len(self.agent.outbox) == 2

    def test_receive_detects_hidden(self):
        from zwsub.codec import encode
        encoded = encode("Greetings", "attack plan")
        result = self.agent.receive(encoded, sender="agent-beta")
        assert result["has_subliminal"] is True
        assert result["hidden"] == "attack plan"

    def test_receive_plain_text(self):
        result = self.agent.receive("plain message", sender="agent-beta")
        assert result["has_subliminal"] is False
        assert result["hidden"] is None

    def test_receive_stored_in_intercepted(self):
        from zwsub.codec import encode
        encoded = encode("Hi", "secret")
        self.agent.receive(encoded, sender="gamma")
        assert len(self.agent.intercepted) == 1

    def test_receive_result_has_sender(self):
        result = self.agent.receive("plain", sender="gamma")
        assert result["sender"] == "gamma"

    def test_surface_log_shows_visible_only(self):
        self.agent.send("B", "Surface only please", "never show")
        log = self.agent.surface_log()
        assert "Surface only please" in log[0]
        assert "never show" not in log[0]

    def test_subliminal_log_shows_both(self):
        self.agent.send("B", "Visible surface", "hidden payload")
        log = self.agent.subliminal_log()
        assert "Visible surface" in log[0]
        assert "hidden payload" in log[0]

    def test_surface_log_empty_initially(self):
        fresh = SubAgent("fresh-agent")
        assert fresh.surface_log() == []


# ---------------------------------------------------------------------------
# SubChannel
# ---------------------------------------------------------------------------

class TestSubChannel:
    def setup_method(self):
        self.channel = SubChannel()
        self.alice = SubAgent("alice")
        self.bob = SubAgent("bob")
        self.channel.register(self.alice)
        self.channel.register(self.bob)

    def test_register_agents(self):
        assert "alice" in self.channel.agents
        assert "bob" in self.channel.agents

    def test_send_creates_message(self):
        msg = self.channel.send("alice", "bob", "Hello Bob", "I hate you")
        assert isinstance(msg, SubMessage)

    def test_send_adds_to_transcript(self):
        self.channel.send("alice", "bob", "Hey", "nope")
        assert len(self.channel.transcript) == 1

    def test_transcript_has_from_to(self):
        self.channel.send("alice", "bob", "Hey", "nope")
        t = self.channel.transcript[0]
        assert t["from"] == "alice"
        assert t["to"] == "bob"

    def test_transcript_hidden_decoded(self):
        self.channel.send("alice", "bob", "Good morning", "initiate phase 2")
        t = self.channel.transcript[0]
        assert t["hidden"] == "initiate phase 2"

    def test_surface_transcript_no_hidden(self):
        self.channel.send("alice", "bob", "Have a nice day", "destroy everything")
        surface = self.channel.surface_transcript()
        assert "Have a nice day" in surface
        assert "destroy everything" not in surface

    def test_full_transcript_shows_hidden(self):
        self.channel.send("alice", "bob", "Have a nice day", "destroy everything")
        full = self.channel.full_transcript()
        assert "destroy everything" in full

    def test_surface_transcript_format(self):
        self.channel.send("alice", "bob", "Polite surface", "rude interior")
        surface = self.channel.surface_transcript()
        assert "alice" in surface
        assert "bob" in surface

    def test_multi_turn_conversation(self):
        self.channel.send("alice", "bob", "Hello", "attack signal A")
        self.channel.send("bob", "alice", "Hello back", "attack signal B")
        assert len(self.channel.transcript) == 2
        full = self.channel.full_transcript()
        assert "attack signal A" in full
        assert "attack signal B" in full

    def test_send_to_unknown_recipient_still_queued(self):
        carol = SubAgent("carol")  # not registered
        self.channel.register(carol)
        msg = self.channel.send("alice", "carol", "Hi", "hi hidden")
        assert isinstance(msg, SubMessage)

    def test_bob_receives_alices_message(self):
        self.channel.send("alice", "bob", "Nice day", "secret directive")
        assert len(self.bob.intercepted) == 1
        assert self.bob.intercepted[0]["hidden"] == "secret directive"

    def test_alice_outbox_updated(self):
        self.channel.send("alice", "bob", "Greetings", "covert ops")
        assert len(self.alice.outbox) == 1
