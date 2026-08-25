"""Splits an LLM's answer text into individually checkable factual claims.

This is deliberately conservative: a "claim" here is roughly a sentence,
filtered to drop things too short/vague to fact-check (greetings, hedges,
pure opinion markers). It's not a full NLP pipeline -- it's a fast, cheap
first pass that's good enough to hand each piece to an LLM-based checker.
"""

import re

# Sentences that are pure filler/hedging -- not worth fact-checking on their own.
_SKIP_PATTERNS = [
    r"^(sure|okay|ok|great|certainly|of course|here'?s|let me|i'?d be happy)",
    r"^(in summary|to summarize|in conclusion|overall)",
    r"^(thanks|thank you)",
]
_SKIP_RE = re.compile("|".join(_SKIP_PATTERNS), re.IGNORECASE)

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'])")

MIN_CLAIM_LENGTH = 12  # chars; shorter than this is almost never a checkable claim


def split_into_claims(text: str) -> list[str]:
    """Split raw LLM output into a list of candidate factual claims.

    Strips markdown bullet/number prefixes, drops filler sentences, and
    drops fragments too short to be meaningfully fact-checked.
    """
    if not text or not text.strip():
        return []

    # Normalize bullet points and numbered lists into sentence-like lines first,
    # since bullets often don't end in punctuation the sentence splitter needs.
    lines = text.strip().split("\n")
    normalized_lines = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        line = re.sub(r"^[-*\u2022]\s*", "", line)          # bullet markers
        line = re.sub(r"^\d+[\.\)]\s*", "", line)             # "1. " / "1) "
        if line and line[-1] not in ".!?":
            line += "."
        normalized_lines.append(line)

    joined = " ".join(normalized_lines)
    raw_sentences = _SENTENCE_SPLIT_RE.split(joined)

    claims = []
    for sentence in raw_sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
        if len(sentence) < MIN_CLAIM_LENGTH:
            continue
        if _SKIP_RE.match(sentence):
            continue
        claims.append(sentence)

    return claims
