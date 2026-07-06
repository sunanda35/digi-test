"""String-similarity primitives, hand-rolled so the project has zero dependencies."""

from __future__ import annotations

__all__ = [
    "levenshtein_distance",
    "levenshtein_ratio",
    "jaro_similarity",
    "jaro_winkler_similarity",
    "soundex",
]


def levenshtein_distance(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    if len(a) < len(b):
        a, b = b, a

    previous = list(range(len(b) + 1))
    for i, char_a in enumerate(a, start=1):
        current = [i]
        for j, char_b in enumerate(b, start=1):
            cost = 0 if char_a == char_b else 1
            current.append(
                min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost)
            )
        previous = current
    return previous[-1]


def levenshtein_ratio(a: str, b: str) -> float:
    if not a and not b:
        return 1.0
    return 1.0 - levenshtein_distance(a, b) / max(len(a), len(b))


def jaro_similarity(a: str, b: str) -> float:
    if a == b:
        return 1.0
    if not a or not b:
        return 0.0

    len_a, len_b = len(a), len(b)
    window = max(0, max(len_a, len_b) // 2 - 1)
    a_matched = [False] * len_a
    b_matched = [False] * len_b

    matches = 0
    for i in range(len_a):
        for j in range(max(0, i - window), min(i + window + 1, len_b)):
            if b_matched[j] or a[i] != b[j]:
                continue
            a_matched[i] = b_matched[j] = True
            matches += 1
            break
    if matches == 0:
        return 0.0

    transpositions = 0
    k = 0
    for i in range(len_a):
        if not a_matched[i]:
            continue
        while not b_matched[k]:
            k += 1
        if a[i] != b[k]:
            transpositions += 1
        k += 1
    transpositions //= 2

    m = matches
    return (m / len_a + m / len_b + (m - transpositions) / m) / 3.0


def jaro_winkler_similarity(
    a: str, b: str, prefix_weight: float = 0.1, max_prefix: int = 4
) -> float:
    jaro = jaro_similarity(a, b)
    prefix = 0
    for char_a, char_b in zip(a, b):
        if char_a != char_b:
            break
        prefix += 1
        if prefix == max_prefix:
            break
    return jaro + prefix * prefix_weight * (1.0 - jaro)


_SOUNDEX_CODES = {
    "B": "1", "F": "1", "P": "1", "V": "1",
    "C": "2", "G": "2", "J": "2", "K": "2", "Q": "2", "S": "2", "X": "2", "Z": "2",
    "D": "3", "T": "3",
    "L": "4",
    "M": "5", "N": "5",
    "R": "6",
}


def soundex(token: str) -> str:
    letters = [ch for ch in token.upper() if ch.isascii() and ch.isalpha()]
    if not letters:
        return ""

    encoded = letters[0]
    previous_code = _SOUNDEX_CODES.get(letters[0], "")
    for char in letters[1:]:
        code = _SOUNDEX_CODES.get(char, "")
        if code:
            if code != previous_code:
                encoded += code
            previous_code = code
        elif char not in ("H", "W"):
            # H and W are transparent; vowels break a run of equal codes.
            previous_code = ""
        if len(encoded) >= 4:
            break
    return (encoded + "000")[:4]
