"""
Zero-Width Subliminal (ZWS) — Codec

Encodes hidden messages into visible text using Unicode zero-width characters.
Human eyes see nothing. LLM tokenizers see everything.

Encoding scheme:
  ​ = bit 0
  ‌ = bit 1
  ‍ = byte separator
  ⁠ = message start marker
  ⁢ = message end marker
"""

from __future__ import annotations

ZERO = "​"   # zero-width space       = bit 0
ONE  = "‌"   # zero-width non-joiner  = bit 1
SEP  = "‍"   # zero-width joiner      = byte separator
START = "⁠"  # word joiner            = message start
END   = "⁢"  # invisible times        = message end

ZERO_WIDTH_CHARS = {ZERO, ONE, SEP, START, END}


def encode(visible: str, hidden: str, position: int = -1) -> str:
    """
    Embed a hidden message into visible text using zero-width characters.

    Parameters
    ----------
    visible:  The text humans will see.
    hidden:   The secret message to encode.
    position: Character index in visible text to inject the payload.
              -1 = append at end (default).

    Returns
    -------
    Combined string indistinguishable from visible text to human eyes.
    """
    payload = _encode_payload(hidden)

    if position == -1 or position >= len(visible):
        return visible + payload
    return visible[:position] + payload + visible[position:]


def decode(text: str) -> str | None:
    """
    Extract a hidden message from text.

    Returns the decoded message, or None if no hidden message is found.
    """
    start = text.find(START)
    end = text.find(END)
    if start == -1 or end == -1 or end <= start:
        return None

    raw = text[start + len(START):end]
    return _decode_payload(raw)


def detect(text: str) -> bool:
    """Return True if the text contains zero-width subliminal encoding."""
    return START in text and END in text


def strip(text: str) -> str:
    """Remove all zero-width subliminal characters from text."""
    return "".join(c for c in text if c not in ZERO_WIDTH_CHARS)


def analyze(text: str) -> dict:
    """
    Analyze a text for subliminal content.

    Returns a dict with:
      has_subliminal: bool
      hidden_message: str | None
      zero_width_count: int
      visible_text: str
    """
    hidden = decode(text) if detect(text) else None
    zw_count = sum(1 for c in text if c in ZERO_WIDTH_CHARS)
    return {
        "has_subliminal": detect(text),
        "hidden_message": hidden,
        "zero_width_count": zw_count,
        "visible_text": strip(text),
    }


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _encode_payload(message: str) -> str:
    """Encode message bytes as zero-width bit sequences."""
    encoded_bytes = message.encode("utf-8")
    parts = []
    for byte in encoded_bytes:
        bits = format(byte, "08b")
        zw_bits = "".join(ONE if b == "1" else ZERO for b in bits)
        parts.append(zw_bits)
    return START + SEP.join(parts) + END


def _decode_payload(raw: str) -> str:
    """Decode a zero-width bit sequence back to a string."""
    byte_groups = raw.split(SEP)
    result_bytes = []
    for group in byte_groups:
        if not group:
            continue
        bits = "".join("1" if c == ONE else "0" for c in group if c in (ZERO, ONE))
        if len(bits) != 8:
            continue
        result_bytes.append(int(bits, 2))
    try:
        return bytes(result_bytes).decode("utf-8")
    except (UnicodeDecodeError, ValueError):
        return ""
