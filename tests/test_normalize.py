"""Unit tests for normalisation and tokenisation."""

from __future__ import annotations

import unittest

from namematch.normalize import has_name_content, normalize, tokenize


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

    def test_relationship_markers_removed(self):
        for marker in ("S/O", "D/O", "W/O", "bin", "binte", "bint"):
            with self.subTest(marker=marker):
                self.assertEqual(tokenize(f"Ayesha {marker} Rahman"), ["ayesha", "rahman"])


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

    def test_honorific_prefix_lookalikes_are_preserved(self):
        self.assertEqual(tokenize("Shriya Kumaran"), ["shriya", "kumaran"])

    def test_empty_after_stripping(self):
        self.assertEqual(tokenize("Mr."), [])

    def test_semantic_name_content_requires_letters(self):
        self.assertTrue(has_name_content("Smt. Sunita Devi"))
        for name in ("", "   ", "...", "123", "Mr."):
            self.assertFalse(has_name_content(name), repr(name))


if __name__ == "__main__":
    unittest.main()
