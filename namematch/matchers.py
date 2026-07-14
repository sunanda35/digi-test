"""The name matchers: three families (character, token, phonetic) plus a hybrid."""

from __future__ import annotations

from typing import Callable, Protocol, runtime_checkable

from .algorithms import jaro_winkler_similarity, levenshtein_ratio, soundex
from .normalize import HONORIFICS, has_name_content, normalize, tokenize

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
        if not has_name_content(a) or not has_name_content(b):
            return 0.0
        return 1.0 if normalize(a) == normalize(b) else 0.0


class LevenshteinMatcher(_BaseMatcher):
    name = "levenshtein"
    # Hand-set conservative baselines favor precision; the report shows
    # separately fitted optimistic thresholds rather than disguising tuning.
    default_threshold = 0.85

    def score(self, a: str, b: str) -> float:
        if not has_name_content(a) or not has_name_content(b):
            return 0.0
        return levenshtein_ratio(normalize(a), normalize(b))


class JaroWinklerMatcher(_BaseMatcher):
    name = "jaro_winkler"
    # Same precision-first baseline policy as the character matcher above.
    default_threshold = 0.90

    def score(self, a: str, b: str) -> float:
        if not has_name_content(a) or not has_name_content(b):
            return 0.0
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

    matched = _maximum_assignment(tokens_a, tokens_b, similarity)

    precision = matched / len(tokens_a)
    recall = matched / len(tokens_b)
    if precision + recall == 0.0:
        return 0.0
    return 2.0 * precision * recall / (precision + recall)


def _maximum_assignment(
    tokens_a: list[str],
    tokens_b: list[str],
    similarity: Callable[[str, str], float],
) -> float:
    # Greedy token selection can give the first token an edge that the reversed
    # input does not have. Exact bipartite assignment removes that KYC-risking
    # order dependency; document names are short enough for a bitmask search.
    rows, columns = (
        (tokens_a, tokens_b)
        if len(tokens_a) <= len(tokens_b)
        else (tokens_b, tokens_a)
    )
    states = {0: 0.0}
    for row in rows:
        next_states = dict(states)
        for used, total in states.items():
            for index, column in enumerate(columns):
                bit = 1 << index
                if used & bit:
                    continue
                candidate = total + similarity(row, column)
                next_states[used | bit] = max(
                    candidate, next_states.get(used | bit, 0.0)
                )
        states = next_states
    return max(states.values(), default=0.0)


_AMBIGUOUS_NAME_HONORIFICS = frozenset({"sri"})


def _ambiguous_honorific_collapse(a: str, b: str) -> bool:
    raw_a, raw_b = normalize(a).split(), normalize(b).split()
    semantic_a, semantic_b = tokenize(a), tokenize(b)
    if raw_a == raw_b or sorted(semantic_a) != sorted(semantic_b):
        return False
    stripped = HONORIFICS.intersection((*raw_a, *raw_b))
    # A title plus one surviving token is weak identity evidence. Separately,
    # "Sri" is also genuine given-name text, so its removal is ambiguous even
    # when additional name tokens survive (Sri Devi Kumar / Devi Kumar).
    return bool(stripped) and (
        len(semantic_a) == 1
        or bool(stripped.intersection(_AMBIGUOUS_NAME_HONORIFICS))
    )


def _initial_of(short: str, long: str) -> bool:
    return len(short) == 1 and long.startswith(short)


def _exact_or_initial(a: str, b: str) -> float:
    if a == b:
        return 1.0
    if _initial_of(a, b) or _initial_of(b, a):
        return 0.9
    return 0.0


def _phonetic(a: str, b: str) -> float:
    if a == b:
        return 1.0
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


def _decomposes_in_order(parts: list[str], whole: str) -> bool:
    # True when every token in `parts` appears in `whole` as an exact,
    # non-overlapping substring, left to right. Extra characters between/after
    # tokens (boundary vowels: "Venkat Raman" -> "Venkataraman") are tolerated;
    # a single substituted character is not, because it breaks the exact
    # substring. That is the whole point: it keeps a one-char sibling given name
    # ("Rajesh Kumar" / "Rameshkumar") from bridging (invariant 2).
    cursor = 0
    for part in parts:
        found = whole.find(part, cursor)
        if found < 0:
            return False
        cursor = found + len(part)
    return True


def _concatenation_ratio(tokens_a: list[str], tokens_b: list[str]) -> float:
    # Bridges a split name against its joined form ("Ram Kumar" <-> "Ramkumar",
    # "Venkat Raman" <-> "Venkataraman"). Fires only on differing token counts,
    # and only when the more-split side decomposes the joined side exactly in
    # order -- so a character-level edit (Rajesh -> Ramesh) can never sneak
    # through this bridge the way a raw ratio on the concatenation would.
    if len(tokens_a) == len(tokens_b):
        return 0.0
    many, few = (
        (tokens_a, tokens_b) if len(tokens_a) > len(tokens_b) else (tokens_b, tokens_a)
    )
    if not _decomposes_in_order(many, "".join(few)):
        return 0.0
    return levenshtein_ratio("".join(tokens_a), "".join(tokens_b))


class TokenMatcher(_BaseMatcher):
    name = "token"
    # Hand-set for precision: tuned thresholds are reported separately and are
    # optimistic because they are fitted on the evaluation dataset itself.
    default_threshold = 0.75

    def score(self, a: str, b: str) -> float:
        if not has_name_content(a) or not has_name_content(b):
            return 0.0
        if _ambiguous_honorific_collapse(a, b):
            return 0.5
        return _coverage_f1(tokenize(a), tokenize(b), _exact_or_initial)


class PhoneticMatcher(_BaseMatcher):
    name = "phonetic"
    # Hand-set for precision; the report keeps data-fitted headroom separate.
    default_threshold = 0.80

    def score(self, a: str, b: str) -> float:
        if not has_name_content(a) or not has_name_content(b):
            return 0.0
        if _ambiguous_honorific_collapse(a, b):
            return 0.5
        return _coverage_f1(tokenize(a), tokenize(b), _phonetic)


class HybridMatcher(_BaseMatcher):
    name = "hybrid"
    # Hand-set for precision; the report keeps data-fitted headroom separate.
    default_threshold = 0.80

    def score(self, a: str, b: str) -> float:
        if not has_name_content(a) or not has_name_content(b):
            return 0.0
        if _ambiguous_honorific_collapse(a, b):
            return 0.5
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
