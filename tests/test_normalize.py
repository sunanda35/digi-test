"""Unit tests for normalisation and tokenisation."""

import unittest

from namematch.normalize import normalize, tokenize


class NormalizeTests(unittest.TestCase):
    def test_case_and_whitespace(self):
        self.assertEqual(normalize("  RAJESH   Kumar "), "rajesh kumar")

    def test_accents_folded(self):
        self.assertEqual(normalize("José Fernández"), "jose fernandez")

    def test_dots_and_hyphens_become_spaces(self):
        self.assertEqual(normalize("A.R. Rahman"), "a r rahman")
        self.assertEqual(normalize("Jean-Paul"), "jean paul")

    def test_apostrophe_removed(self):
        self.assertEqual(normalize("D'Souza"), "dsouza")

    def test_relationship_marker_removed(self):
        self.assertEqual(normalize("Sunita W/O Ramesh"), "sunita ramesh")


class TokenizeTests(unittest.TestCase):
    def test_honorifics_stripped(self):
        self.assertEqual(tokenize("Smt. Sunita Devi"), ["sunita", "devi"])
        self.assertEqual(
            tokenize("Dr. A. P. J. Abdul Kalam"),
            ["a", "p", "j", "abdul", "kalam"],
        )

    def test_md_is_not_treated_as_honorific(self):
        # "Md" is short for Mohammed in Indian names, not a doctor title.
        self.assertIn("md", tokenize("Md. Yusuf Khan"))

    def test_empty_after_stripping(self):
        self.assertEqual(tokenize("Mr."), [])


if __name__ == "__main__":
    unittest.main()
