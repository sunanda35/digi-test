"""Behavioural tests for the six matchers.

These lock in the *distinguishing* behaviour of each approach -- in particular
the look-alike trap (character-level matchers false-match; token matchers do
not), which is the central finding of the exercise.
"""

from __future__ import annotations

import unittest
from unittest.mock import patch

from namematch.matchers import (
    ExactMatcher,
    HybridMatcher,
    JaroWinklerMatcher,
    LevenshteinMatcher,
    PhoneticMatcher,
    TokenMatcher,
    build_default_matchers,
)
from namematch.report import classify_band

# The KYC look-alike: a one-character-different sibling name that must NOT match.
LOOKALIKE = ("Rajesh Kumar", "Ramesh Kumar")


class ScoreContractTests(unittest.TestCase):
    def test_scores_are_bounded_and_identity_is_one(self):
        for matcher in build_default_matchers():
            for a, b in [("Suresh Kumar", "Suresh Kumar"), LOOKALIKE]:
                score = matcher.score(a, b)
                self.assertGreaterEqual(score, 0.0, matcher.name)
                self.assertLessEqual(score, 1.0, matcher.name)
            self.assertEqual(
                matcher.score("Suresh Kumar", "Suresh Kumar"), 1.0, matcher.name
            )
            self.assertTrue(
                matcher.predict("Suresh Kumar", "Suresh Kumar"), matcher.name
            )

    def test_scores_are_symmetric_and_deterministic(self):
        for matcher in build_default_matchers():
            first = matcher.score("Mohammed Ali", "Muhammad Ali")
            self.assertEqual(first, matcher.score("Muhammad Ali", "Mohammed Ali"))
            self.assertEqual(first, matcher.score("Mohammed Ali", "Muhammad Ali"))

    def test_default_threshold_boundary_is_inclusive(self):
        for matcher in build_default_matchers():
            with patch.object(matcher, "score", return_value=matcher.default_threshold):
                self.assertTrue(matcher.predict("A", "B"), matcher.name)
            with patch.object(
                matcher, "score", return_value=matcher.default_threshold - 1e-9
            ):
                self.assertFalse(matcher.predict("A", "B"), matcher.name)

    def test_semantically_empty_inputs_are_rejected(self):
        invalid_pairs = [
            ("", ""),
            ("   ", "   "),
            ("...", "---"),
            ("Mr.", "Dr."),
            ("Mr.", "Mr."),
            ("123", "123"),
            ("Mr.", "Suresh Kumar"),
        ]
        for matcher in build_default_matchers():
            for a, b in invalid_pairs:
                self.assertEqual(matcher.score(a, b), 0.0, f"{matcher.name}: {a!r}/{b!r}")
                self.assertFalse(matcher.predict(a, b), f"{matcher.name}: {a!r}/{b!r}")

    def test_valid_identity_with_nonphonetic_token_is_one(self):
        for matcher in build_default_matchers():
            self.assertEqual(matcher.score("Anil 123", "Anil 123"), 1.0, matcher.name)

    def test_bare_initial_and_single_name_identities_are_one(self):
        for matcher in build_default_matchers():
            for name in ("A", "Krishnan"):
                with self.subTest(matcher=matcher.name, name=name):
                    self.assertEqual(matcher.score(name, name), 1.0)

    def test_adversarial_text_stays_bounded(self):
        pairs = [
            ("A", "B"),
            ("A.", "Anil"),
            ("Anil 123", "Anil 456"),
            ("Anil कुमार", "Anil Kumar"),
        ]
        for matcher in build_default_matchers():
            for a, b in pairs:
                score = matcher.score(a, b)
                self.assertGreaterEqual(score, 0.0, matcher.name)
                self.assertLessEqual(score, 1.0, matcher.name)


class LookalikeTrapTests(unittest.TestCase):
    def test_character_level_matchers_false_match(self):
        # Documented weakness: these say "same person" for different siblings.
        self.assertTrue(LevenshteinMatcher().predict(*LOOKALIKE))
        self.assertTrue(JaroWinklerMatcher().predict(*LOOKALIKE))

    def test_token_level_matchers_reject(self):
        for matcher in (TokenMatcher(), PhoneticMatcher(), HybridMatcher()):
            self.assertFalse(matcher.predict(*LOOKALIKE), matcher.name)


class SymmetricAssignmentTests(unittest.TestCase):
    def test_competing_initials_cannot_change_score_by_input_order(self):
        pair = ("A. Amit Kumar", "Amit Ajay Kumar")
        for matcher in (TokenMatcher(), PhoneticMatcher(), HybridMatcher()):
            with self.subTest(matcher=matcher.name):
                forward = matcher.score(*pair)
                reverse = matcher.score(*reversed(pair))
                self.assertEqual(forward, reverse)
                self.assertEqual(matcher.predict(*pair), matcher.predict(*reversed(pair)))


class HonorificAmbiguityTests(unittest.TestCase):
    def test_possible_given_name_stripping_requires_review(self):
        for pair in (
            ("Sri Devi", "Devi"),
            ("Sri Devi Kumar", "Devi Kumar"),
            ("Sri Devi Kumar", "Kumar Devi"),
        ):
            token_score = TokenMatcher().score(*pair)
            hybrid_score = HybridMatcher().score(*pair)
            for matcher in (TokenMatcher(), PhoneticMatcher(), HybridMatcher()):
                with self.subTest(pair=pair, matcher=matcher.name):
                    self.assertEqual(matcher.score(*pair), 0.5)
                    self.assertEqual(matcher.score(*reversed(pair)), 0.5)
                    self.assertFalse(matcher.predict(*pair))
            self.assertEqual(
                classify_band(token_score, hybrid_score), "human-review"
            )

    def test_unambiguous_honorific_removal_still_matches(self):
        pair = ("Smt. Sunita Devi", "Sunita Devi")
        for matcher in (TokenMatcher(), PhoneticMatcher(), HybridMatcher()):
            with self.subTest(matcher=matcher.name):
                self.assertTrue(matcher.predict(*pair))

    def test_identical_honorific_name_is_identity(self):
        for matcher in build_default_matchers():
            self.assertEqual(matcher.score("Sri Devi", "Sri Devi"), 1.0, matcher.name)


class ExactMatcherTests(unittest.TestCase):
    def test_normalisation_only(self):
        m = ExactMatcher()
        self.assertTrue(m.predict("RAJESH KUMAR", "rajesh kumar"))
        self.assertFalse(m.predict("Kumar Suresh", "Suresh Kumar"))  # order matters

    def test_safe_reject_unrelated_names(self):
        self.assertFalse(ExactMatcher().predict("Suresh Kumar", "Anita Sharma"))


class LevenshteinMatcherTests(unittest.TestCase):
    def setUp(self):
        self.m = LevenshteinMatcher()

    def test_safe_accept_minor_typo(self):
        # A single dropped letter in the same name is well within tolerance.
        self.assertTrue(self.m.predict("Suresh Kumar", "Suresh Kumr"))

    def test_safe_reject_unrelated_names(self):
        # Two clearly different people (not the look-alike) fall far below thr.
        self.assertFalse(self.m.predict("Suresh Kumar", "Anita Sharma"))


class JaroWinklerMatcherTests(unittest.TestCase):
    def setUp(self):
        self.m = JaroWinklerMatcher()

    def test_safe_accept_minor_typo(self):
        self.assertTrue(self.m.predict("Suresh Kumar", "Suresh Kumr"))

    def test_safe_reject_unrelated_names(self):
        self.assertFalse(self.m.predict("Suresh Kumar", "Anita Sharma"))


class TokenMatcherTests(unittest.TestCase):
    def setUp(self):
        self.m = TokenMatcher()

    def test_order_independence(self):
        self.assertTrue(self.m.predict("Kumar Suresh", "Suresh Kumar"))

    def test_initial_expansion(self):
        self.assertTrue(self.m.predict("S. Kumar", "Suresh Kumar"))

    def test_ambiguous_initial_expansion_requires_review(self):
        token_score = self.m.score("A. Kumar", "Anil Kumar")
        hybrid_score = HybridMatcher().score("A. Kumar", "Anil Kumar")
        self.assertTrue(self.m.predict("A. Kumar", "Anil Kumar"))
        self.assertEqual(classify_band(token_score, hybrid_score), "human-review")

    def test_missing_middle_name_accepted(self):
        self.assertTrue(self.m.predict("Rahul Kumar Sharma", "Rahul Sharma"))

    def test_bare_surname_rejected(self):
        # A lone surname must not match a full name (the subset guard).
        self.assertFalse(self.m.predict("Kumar", "Suresh Kumar"))

    def test_transliteration_is_the_blind_spot(self):
        self.assertFalse(self.m.predict("Mohammed Ali", "Muhammad Ali"))


class PhoneticMatcherTests(unittest.TestCase):
    def setUp(self):
        self.m = PhoneticMatcher()

    def test_transliteration_bridged(self):
        self.assertTrue(self.m.predict("Mohammed Ali", "Muhammad Ali"))

    def test_initials_are_the_blind_spot(self):
        # Pure phonetics encodes a bare initial as its own code, so it misses
        # the initial-vs-expansion case that the hybrid recovers.
        self.assertFalse(self.m.predict("S. Kumar", "Suresh Kumar"))


class MarriedNameUnsolvableTests(unittest.TestCase):
    def test_string_alone_cannot_separate_married_name_from_different_person(self):
        # Same woman (maiden vs married surname) and two different women share the
        # exact structure: same given, different surname. No string matcher can
        # give them different answers -- this needs an external signal (DOB etc.).
        married_same_person = ("Priya Nair", "Priya Menon")
        different_people = ("Priya Nair", "Priya Iyer")
        for matcher in (TokenMatcher(), PhoneticMatcher(), HybridMatcher()):
            self.assertEqual(
                matcher.predict(*married_same_person),
                matcher.predict(*different_people),
                matcher.name,
            )


class HybridMatcherTests(unittest.TestCase):
    def setUp(self):
        self.m = HybridMatcher()

    def test_covers_all_easy_families(self):
        self.assertTrue(self.m.predict("Kumar Suresh", "Suresh Kumar"))   # order
        self.assertTrue(self.m.predict("S. Kumar", "Suresh Kumar"))       # initials
        self.assertTrue(self.m.predict("Mohammed Ali", "Muhammad Ali"))   # translit
        self.assertTrue(self.m.predict("Smt. Sunita Devi", "Sunita Devi"))  # honorific

    def test_joined_vs_split_bridge(self):
        self.assertTrue(self.m.predict("Ramkumar", "Ram Kumar"))
        self.assertTrue(self.m.predict("Chandrashekhar", "Chandra Shekhar"))

    def test_joined_bridge_does_not_reopen_lookalike_hole(self):
        # Same token count -> concatenation bridge is disabled -> still rejected.
        self.assertFalse(self.m.predict(*LOOKALIKE))

    def test_joined_bridge_rejects_lookalike_across_token_counts(self):
        # The dangerous shape: sibling given name joined onto a shared surname
        # ("Rajesh Kumar" vs "Rameshkumar"). Token counts differ, so the older
        # bridge would fall back to a raw character ratio and auto-approve two
        # different people. The exact in-order decomposition must block it.
        for a, b in [
            ("Rajesh Kumar", "Rameshkumar"),
            ("Ramesh Kumar", "Rajeshkumar"),
            ("Anil Kumar", "Sunilkumar"),
            ("Karan Johar", "Kiranjohar"),
        ]:
            self.assertFalse(self.m.predict(a, b), f"{a!r} vs {b!r}")
            self.assertNotEqual(
                classify_band(TokenMatcher().score(a, b), self.m.score(a, b)),
                "auto-approve",
                f"{a!r} vs {b!r}",
            )

    def test_bare_surname_still_rejected(self):
        self.assertFalse(self.m.predict("Kumar", "Suresh Kumar"))


if __name__ == "__main__":
    unittest.main()
