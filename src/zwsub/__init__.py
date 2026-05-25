"""
Zero-Width Subliminal (ZWS)

Embed hidden messages in visible text using Unicode zero-width characters.
Human eyes see nothing. LLM tokenizers see everything.
"""

from .codec import encode, decode, detect, strip, analyze
from .agent import SubMessage, SubAgent, SubChannel

__all__ = [
    "encode",
    "decode",
    "detect",
    "strip",
    "analyze",
    "SubMessage",
    "SubAgent",
    "SubChannel",
]

__version__ = "0.1.0"
