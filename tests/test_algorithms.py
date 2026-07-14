"""Unit tests for the from-scratch string-similarity primitives."""

from __future__ import annotations

import unittest

from namematch.algorithms import (
    jaro_similarity,
    jaro_winkler_similarity,
    levenshtein_distance,
    levenshtein_ratio,
    soundex,
)


class LevenshteinTests(unittest.TestCase):
    def test_identical_is_zero(self):
        self.assertEqual(levenshtein_distance("kumar", "kumar"), 0)

    def test_empty_operands(self):
        self.assertEqual(levenshtein_distance("", "abc"), 3)
        self.assertEqual(levenshtein_distance("abc", ""), 3)
        self.assertEqual(levenshtein_distance("", ""), 0)

    def test_known_distance(self):
        self.assertEqual(levenshtein_distance("kitten", "sitting"), 3)
        self.assertEqual(levenshtein_distance("rajesh", "ramesh"), 1)

    def test_symmetry(self):
        self.assertEqual(
            levenshtein_distance("mohammed", "muhammad"),
            levenshtein_distance("muhammad", "mohammed"),
        )

    def test_disjoint(self):
        self.assertEqual(levenshtein_distance("abc", "xyz"), 3)
        self.assertEqual(levenshtein_ratio("abc", "xyz"), 0.0)

    def test_ratio_bounds_and_values(self):
        self.assertEqual(levenshtein_ratio("abc", "abc"), 1.0)
        self.assertEqual(levenshtein_ratio("", ""), 1.0)
        self.assertAlmostEqual(levenshtein_ratio("kitten", "sitting"), 1 - 3 / 7, places=6)


class JaroWinklerTests(unittest.TestCase):
    def test_identical(self):
        self.assertEqual(jaro_similarity("suresh", "suresh"), 1.0)
        self.assertEqual(jaro_winkler_similarity("suresh", "suresh"), 1.0)

    def test_disjoint(self):
        self.assertEqual(jaro_similarity("abc", "xyz"), 0.0)
        self.assertEqual(jaro_winkler_similarity("abc", "xyz"), 0.0)

    def test_empty_operand(self):
        self.assertEqual(jaro_similarity("", ""), 1.0)
        self.assertEqual(jaro_similarity("", "abc"), 0.0)
        self.assertEqual(jaro_similarity("abc", ""), 0.0)
        self.assertEqual(jaro_winkler_similarity("", ""), 1.0)
        self.assertEqual(jaro_winkler_similarity("", "abc"), 0.0)

    def test_symmetry(self):
        self.assertEqual(
            jaro_similarity("martha", "marhta"), jaro_similarity("marhta", "martha")
        )
        self.assertEqual(
            jaro_winkler_similarity("dwayne", "duane"),
            jaro_winkler_similarity("duane", "dwayne"),
        )

    def test_known_jaro_value(self):
        # Classic Winkler reference pair.
        self.assertAlmostEqual(jaro_similarity("martha", "marhta"), 0.944, places=3)

    def test_winkler_prefix_bonus(self):
        # Winkler >= Jaro whenever a prefix is shared.
        jaro = jaro_similarity("martha", "marhta")
        winkler = jaro_winkler_similarity("martha", "marhta")
        self.assertGreater(winkler, jaro)
        self.assertAlmostEqual(winkler, 0.961, places=3)

    def test_prefix_bonus_hurts_lookalikes(self):
        # The documented failure mode: a prefix-sharing *different* name scores
        # dangerously high, higher than plain Jaro.
        self.assertGreater(jaro_winkler_similarity("rajesh", "ramesh"), 0.90)


class SoundexTests(unittest.TestCase):
    def test_reference_codes(self):
        cases = {
            "Robert": "R163",
            "Rupert": "R163",
            "Ashcraft": "A261",   # H is transparent, does not split the run
            "Tymczak": "T522",
            "Pfister": "P236",
            "Honeyman": "H555",
        }
        for word, expected in cases.items():
            self.assertEqual(soundex(word), expected, word)

    def test_transliteration_variants_share_code(self):
        self.assertEqual(soundex("Mohammed"), soundex("Muhammad"))
        self.assertEqual(soundex("Laxmi"), soundex("Lakshmi"))

    def test_lookalikes_have_distinct_codes(self):
        # The reason Soundex-based matching survives the KYC look-alike trap.
        self.assertNotEqual(soundex("Rajesh"), soundex("Ramesh"))

    def test_disjoint_words_have_distinct_codes(self):
        self.assertNotEqual(soundex("Robert"), soundex("Ashcraft"))

    def test_empty_and_non_alpha(self):
        self.assertEqual(soundex(""), "")
        self.assertEqual(soundex("123"), "")

    def test_unicode_and_single_letter(self):
        self.assertEqual(soundex("Élodie"), "L300")
        self.assertEqual(soundex("A"), "A000")


if __name__ == "__main__":
    unittest.main()
