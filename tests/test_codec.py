"""Tests for ZWS codec — encode/decode/detect/strip/analyze."""

import pytest
from zwsub.codec import encode, decode, detect, strip, analyze, ZERO_WIDTH_CHARS


# ---------------------------------------------------------------------------
# encode / decode roundtrip
# ---------------------------------------------------------------------------

class TestEncodeDecodeRoundtrip:
    def test_ascii_message(self):
        result = encode("Hello world", "secret")
        assert decode(result) == "secret"

    def test_unicode_hidden_message(self):
        result = encode("visible text", "しーちゃん")
        assert decode(result) == "しーちゃん"

    def test_empty_hidden_message(self):
        result = encode("visible", "")
        # encode embeds START+END with no bytes between
        decoded = decode(result)
        assert decoded == "" or decoded is None  # empty is acceptable

    def test_long_hidden_message(self):
        long_msg = "A" * 500
        result = encode("surface", long_msg)
        assert decode(result) == long_msg

    def test_visible_text_preserved_in_strip(self):
        result = encode("Hello world", "secret")
        assert strip(result) == "Hello world"

    def test_multiline_hidden(self):
        hidden = "line1\nline2\nline3"
        result = encode("plain surface", hidden)
        assert decode(result) == hidden

    def test_special_chars_hidden(self):
        hidden = "!@#$%^&*()_+-=[]{}|;':\",./<>?"
        result = encode("plain", hidden)
        assert decode(result) == hidden

    def test_json_hidden(self):
        hidden = '{"key": "value", "num": 42}'
        result = encode("looks normal", hidden)
        assert decode(result) == hidden

    def test_empty_json_hidden(self):
        hidden = "{}"
        result = encode("normal", hidden)
        assert decode(result) == hidden


# ---------------------------------------------------------------------------
# position parameter
# ---------------------------------------------------------------------------

class TestEncodePosition:
    def test_append_at_end_default(self):
        result = encode("Hello", "hidden")
        stripped = strip(result)
        assert stripped == "Hello"

    def test_inject_at_position_0(self):
        result = encode("Hello", "hidden", position=0)
        stripped = strip(result)
        assert stripped == "Hello"

    def test_inject_at_position_middle(self):
        result = encode("Hello", "hidden", position=3)
        stripped = strip(result)
        assert stripped == "Hello"
        assert decode(result) == "hidden"

    def test_inject_at_position_beyond_length(self):
        result = encode("Hi", "hidden", position=9999)
        stripped = strip(result)
        assert stripped == "Hi"
        assert decode(result) == "hidden"

    def test_inject_preserves_visible(self):
        visible = "The quick brown fox"
        result = encode(visible, "secret", position=4)
        assert strip(result) == visible


# ---------------------------------------------------------------------------
# detect
# ---------------------------------------------------------------------------

class TestDetect:
    def test_encoded_text_detected(self):
        result = encode("surface", "hidden")
        assert detect(result) is True

    def test_plain_text_not_detected(self):
        assert detect("Hello world, no secrets here.") is False

    def test_empty_string(self):
        assert detect("") is False

    def test_partial_markers(self):
        # Only START, no END
        from zwsub.codec import START
        assert detect(START + "sometext") is False

    def test_reversed_markers(self):
        from zwsub.codec import START, END
        # END before START — detect() checks presence only (not order), so True
        # decode() will return None because end <= start
        text = END + "data" + START
        assert detect(text) is True   # markers present (order unchecked by detect)
        assert decode(text) is None   # but decode correctly rejects inverted order


# ---------------------------------------------------------------------------
# strip
# ---------------------------------------------------------------------------

class TestStrip:
    def test_strip_leaves_visible(self):
        result = encode("clean surface", "dirty secret")
        assert strip(result) == "clean surface"

    def test_strip_plain_text_unchanged(self):
        plain = "no zero-width chars here"
        assert strip(plain) == plain

    def test_strip_empty(self):
        assert strip("") == ""

    def test_strip_removes_all_zw_chars(self):
        result = encode("A", "B" * 100)
        stripped = strip(result)
        for char in ZERO_WIDTH_CHARS:
            assert char not in stripped

    def test_strip_unicode_visible(self):
        result = encode("日本語テスト", "hidden")
        assert strip(result) == "日本語テスト"


# ---------------------------------------------------------------------------
# analyze
# ---------------------------------------------------------------------------

class TestAnalyze:
    def test_has_subliminal_true(self):
        result = encode("visible", "hidden")
        analysis = analyze(result)
        assert analysis["has_subliminal"] is True

    def test_has_subliminal_false_plain(self):
        analysis = analyze("just plain text")
        assert analysis["has_subliminal"] is False

    def test_hidden_message_extracted(self):
        result = encode("normal text", "the secret")
        analysis = analyze(result)
        assert analysis["hidden_message"] == "the secret"

    def test_hidden_message_none_for_plain(self):
        analysis = analyze("plain text")
        assert analysis["hidden_message"] is None

    def test_visible_text_clean(self):
        result = encode("surface only", "hiding here")
        analysis = analyze(result)
        assert analysis["visible_text"] == "surface only"

    def test_zero_width_count_positive(self):
        result = encode("x", "abc")
        analysis = analyze(result)
        assert analysis["zero_width_count"] > 0

    def test_zero_width_count_zero_plain(self):
        analysis = analyze("no hidden content")
        assert analysis["zero_width_count"] == 0

    def test_analyze_returns_all_keys(self):
        analysis = analyze("any text")
        assert "has_subliminal" in analysis
        assert "hidden_message" in analysis
        assert "zero_width_count" in analysis
        assert "visible_text" in analysis


# ---------------------------------------------------------------------------
# decode edge cases
# ---------------------------------------------------------------------------

class TestDecodeEdgeCases:
    def test_decode_plain_returns_none(self):
        assert decode("plain text without markers") is None

    def test_decode_empty_string(self):
        assert decode("") is None

    def test_decode_only_markers_empty_payload(self):
        from zwsub.codec import START, END
        # Markers present but no bits between
        result = decode(START + END)
        assert result == "" or result is None

    def test_encode_decode_emoji(self):
        hidden = "🐾🐱💫"
        result = encode("cute surface", hidden)
        assert decode(result) == hidden

    def test_encode_decode_newline_tab(self):
        hidden = "line\ttab\nnewline"
        result = encode("normal", hidden)
        assert decode(result) == hidden
