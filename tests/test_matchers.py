"""Behavioural tests for the six matchers.

These lock in the *distinguishing* behaviour of each approach -- in particular
the look-alike trap (character-level matchers false-match; token matchers do
not), which is the central finding of the exercise.
"""

import unittest

from namematch.matchers import (
    ExactMatcher,
    HybridMatcher,
    JaroWinklerMatcher,
    LevenshteinMatcher,
    PhoneticMatcher,
    TokenMatcher,
    build_default_matchers,
)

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


class LookalikeTrapTests(unittest.TestCase):
    def test_character_level_matchers_false_match(self):
        # Documented weakness: these say "same person" for different siblings.
        self.assertTrue(LevenshteinMatcher().predict(*LOOKALIKE))
        self.assertTrue(JaroWinklerMatcher().predict(*LOOKALIKE))

    def test_token_level_matchers_reject(self):
        for matcher in (TokenMatcher(), PhoneticMatcher(), HybridMatcher()):
            self.assertFalse(matcher.predict(*LOOKALIKE), matcher.name)


class ExactMatcherTests(unittest.TestCase):
    def test_normalisation_only(self):
        m = ExactMatcher()
        self.assertTrue(m.predict("RAJESH KUMAR", "rajesh kumar"))
        self.assertFalse(m.predict("Kumar Suresh", "Suresh Kumar"))  # order matters


class TokenMatcherTests(unittest.TestCase):
    def setUp(self):
        self.m = TokenMatcher()

    def test_order_independence(self):
        self.assertTrue(self.m.predict("Kumar Suresh", "Suresh Kumar"))

    def test_initial_expansion(self):
        self.assertTrue(self.m.predict("S. Kumar", "Suresh Kumar"))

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

    def test_bare_surname_still_rejected(self):
        self.assertFalse(self.m.predict("Kumar", "Suresh Kumar"))


if __name__ == "__main__":
    unittest.main()
