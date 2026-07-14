"""Normalisation and tokenisation for names (done once, shared by every matcher)."""

from __future__ import annotations

import re
import unicodedata

__all__ = [
    "normalize",
    "tokenize",
    "has_name_content",
    "HONORIFICS",
    "RELATIONAL_TOKENS",
]

HONORIFICS = frozenset(
    {
        "mr", "mrs", "ms", "mx", "miss", "master",
        "dr", "prof", "shri", "sri", "smt", "kumari", "kum",
        "late", "jr", "sr",
    }
)

# Relational connectors that appear on one document but not the other.
# "md" is deliberately absent: in Indian names it means Mohammed, not a title.
RELATIONAL_TOKENS = frozenset({"s/o", "d/o", "w/o", "c/o", "bin", "binte", "bint"})

_RELATIONAL_SLASH_RE = re.compile(r"\b[sdwc]/o\b")
_APOSTROPHE_RE = re.compile(r"['`‘’]")
_PUNCT_TO_SPACE_RE = re.compile(r"[.\-_/\\,]")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9 ]")
_WHITESPACE_RE = re.compile(r"\s+")


def _strip_accents(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def normalize(name: str) -> str:
    text = _strip_accents(name).lower()
    text = _RELATIONAL_SLASH_RE.sub(" ", text)
    text = _APOSTROPHE_RE.sub("", text)
    text = _PUNCT_TO_SPACE_RE.sub(" ", text)
    text = _NON_ALNUM_RE.sub(" ", text)
    return _WHITESPACE_RE.sub(" ", text).strip()


def tokenize(name: str) -> list[str]:
    tokens = normalize(name).split(" ")
    return [
        t
        for t in tokens
        if t and t not in HONORIFICS and t not in RELATIONAL_TOKENS
    ]


def has_name_content(name: str) -> bool:
    """Reject stripped/numeric-only text before it becomes identity evidence."""
    return any(any(char.isalpha() for char in token) for token in tokenize(name))
