"""The name matchers: three families (character, token, phonetic) plus a hybrid."""

from __future__ import annotations

from typing import Callable, Protocol, runtime_checkable

from .algorithms import jaro_winkler_similarity, levenshtein_ratio, soundex
from .normalize import normalize, tokenize

__all__ = [
    "Matcher",
    "ExactMatcher",
    "LevenshteinMatcher",
    "JaroWinklerMatcher",
    "TokenMatcher",
    "PhoneticMatcher",
    "HybridMatcher",
    "build_default_matchers",
]


@runtime_checkable
class Matcher(Protocol):
    name: str
    default_threshold: float

    def score(self, a: str, b: str) -> float: ...

    def predict(self, a: str, b: str, threshold: float | None = None) -> bool: ...


class _BaseMatcher:
    name: str = "base"
    default_threshold: float = 0.5

    def score(self, a: str, b: str) -> float:
        raise NotImplementedError

    def predict(self, a: str, b: str, threshold: float | None = None) -> bool:
        cut_off = self.default_threshold if threshold is None else threshold
        return self.score(a, b) >= cut_off


class ExactMatcher(_BaseMatcher):
    name = "exact"
    default_threshold = 1.0

    def score(self, a: str, b: str) -> float:
        return 1.0 if normalize(a) == normalize(b) else 0.0


class LevenshteinMatcher(_BaseMatcher):
    name = "levenshtein"
    default_threshold = 0.85

    def score(self, a: str, b: str) -> float:
        return levenshtein_ratio(normalize(a), normalize(b))


class JaroWinklerMatcher(_BaseMatcher):
    name = "jaro_winkler"
    default_threshold = 0.90

    def score(self, a: str, b: str) -> float:
        return jaro_winkler_similarity(normalize(a), normalize(b))


def _coverage_f1(
    tokens_a: list[str],
    tokens_b: list[str],
    similarity: Callable[[str, str], float],
) -> float:
    # Order-independent token match, scored as the harmonic mean of the two
    # directional coverages: a missing middle name stays high (~0.8) while a
    # lone surname against a full name stays low (~0.67).
    if not tokens_a or not tokens_b:
        return 0.0

    used_b: set[int] = set()
    matched = 0.0
    for token_a in tokens_a:
        best_score, best_index = 0.0, -1
        for index, token_b in enumerate(tokens_b):
            if index in used_b:
                continue
            pair_score = similarity(token_a, token_b)
            if pair_score > best_score:
                best_score, best_index = pair_score, index
        if best_index >= 0 and best_score > 0.0:
            used_b.add(best_index)
            matched += best_score

    precision = matched / len(tokens_a)
    recall = matched / len(tokens_b)
    if precision + recall == 0.0:
        return 0.0
    return 2.0 * precision * recall / (precision + recall)


def _initial_of(short: str, long: str) -> bool:
    return len(short) == 1 and long.startswith(short)


def _exact_or_initial(a: str, b: str) -> float:
    if a == b:
        return 1.0
    if _initial_of(a, b) or _initial_of(b, a):
        return 0.9
    return 0.0


def _phonetic(a: str, b: str) -> float:
    code_a = soundex(a)
    return 1.0 if code_a and code_a == soundex(b) else 0.0


def _hybrid(a: str, b: str) -> float:
    if a == b:
        return 1.0
    if _initial_of(a, b) or _initial_of(b, a):
        return 0.9
    if len(a) == 1 or len(b) == 1:
        return 0.0
    code_a = soundex(a)
    return 0.95 if code_a and code_a == soundex(b) else 0.0


def _concatenation_ratio(tokens_a: list[str], tokens_b: list[str]) -> float:
    # Bridges "Ram Kumar" <-> "Ramkumar". Fires only on differing token counts,
    # so it cannot re-open the same-length look-alike hole (Rajesh/Ramesh).
    if len(tokens_a) == len(tokens_b):
        return 0.0
    return levenshtein_ratio("".join(tokens_a), "".join(tokens_b))


class TokenMatcher(_BaseMatcher):
    name = "token"
    default_threshold = 0.75

    def score(self, a: str, b: str) -> float:
        return _coverage_f1(tokenize(a), tokenize(b), _exact_or_initial)


class PhoneticMatcher(_BaseMatcher):
    name = "phonetic"
    default_threshold = 0.80

    def score(self, a: str, b: str) -> float:
        return _coverage_f1(tokenize(a), tokenize(b), _phonetic)


class HybridMatcher(_BaseMatcher):
    name = "hybrid"
    default_threshold = 0.80

    def score(self, a: str, b: str) -> float:
        tokens_a, tokens_b = tokenize(a), tokenize(b)
        return max(
            _coverage_f1(tokens_a, tokens_b, _hybrid),
            _concatenation_ratio(tokens_a, tokens_b),
        )


def build_default_matchers() -> list[Matcher]:
    return [
        ExactMatcher(),
        LevenshteinMatcher(),
        JaroWinklerMatcher(),
        TokenMatcher(),
        PhoneticMatcher(),
        HybridMatcher(),
    ]
