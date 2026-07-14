"""Dataset integrity and end-to-end pipeline invariants.

These tests guard the two things a reviewer most needs to trust: that the
labelled dataset is well-formed and large enough, and that the headline
conclusion (hybrid wins while the production band makes no false approvals) is
reproducible rather than a one-off print.
"""

from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from namematch.dataset import load_dataset
from namematch.evaluation import evaluate
from namematch.matchers import build_default_matchers
from namematch.report import classify_band, run_matchers


_HEADER = "id,name_a,name_b,label,category,notes\n"


class DatasetIntegrityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs = load_dataset()

    def test_meets_size_requirement(self):
        self.assertGreaterEqual(len(self.pairs), 100)

    def test_has_both_classes_and_hard_negatives(self):
        categories = {p.category for p in self.pairs}
        self.assertTrue(any(p.is_match for p in self.pairs))
        self.assertTrue(any(not p.is_match for p in self.pairs))
        # The exercise explicitly asks for deceptively-close negatives.
        self.assertTrue(any(c.startswith("hard_negative") for c in categories))

    def test_positive_ratio_in_range(self):
        # Base rate must stay adversarial-but-balanced: too few positives and
        # precision is untested, too many and the hard negatives thin out.
        ratio = sum(p.is_match for p in self.pairs) / len(self.pairs)
        self.assertGreaterEqual(ratio, 0.35)
        self.assertLessEqual(ratio, 0.75)

    def test_every_hard_negative_family_present(self):
        # Each family probes a distinct failure mode; losing one silently
        # narrows the adversarial coverage the safety story rests on.
        required = {
            "hard_negative_initials",
            "hard_negative_honorific_collision",
            "hard_negative_one_char",
            "hard_negative_phonetic_collision",
            "hard_negative_shared_given",
            "hard_negative_shared_surname",
            "hard_negative_transposition",
        }
        self.assertTrue(required.issubset({p.category for p in self.pairs}))

    def test_every_row_has_a_rationale(self):
        for pair in self.pairs:
            self.assertTrue(pair.category, pair.id)
            self.assertTrue(pair.notes, pair.id)


class DatasetValidationTests(unittest.TestCase):
    def _write(self, directory, content):
        path = Path(directory) / "pairs.csv"
        path.write_text(content, encoding="utf-8")
        return path

    def test_missing_file_raises_with_path(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "missing.csv"
            with self.assertRaisesRegex(FileNotFoundError, str(path)):
                load_dataset(path)

    def test_missing_columns_raise_with_path(self):
        with TemporaryDirectory() as directory:
            path = self._write(directory, "id,name_a\n1,Suresh\n")
            with self.assertRaisesRegex(ValueError, rf"{path}: missing column"):
                load_dataset(path)

    def test_empty_file_raises_with_path(self):
        with TemporaryDirectory() as directory:
            path = self._write(directory, "")
            with self.assertRaisesRegex(ValueError, rf"{path}: no rows"):
                load_dataset(path)

    def test_empty_id_raises_with_line(self):
        with TemporaryDirectory() as directory:
            path = self._write(directory, _HEADER + ",A,B,match,test,note\n")
            with self.assertRaisesRegex(ValueError, rf"{path}:2: empty id"):
                load_dataset(path)

    def test_duplicate_id_raises_with_line(self):
        with TemporaryDirectory() as directory:
            rows = "1,A B,A B,match,test,note\n1,C D,C D,match,test,note\n"
            path = self._write(directory, _HEADER + rows)
            with self.assertRaisesRegex(ValueError, rf"{path}:3: duplicate id"):
                load_dataset(path)

    def test_invalid_label_raises_with_line(self):
        with TemporaryDirectory() as directory:
            path = self._write(directory, _HEADER + "1,A B,A B,maybe,test,note\n")
            with self.assertRaisesRegex(ValueError, rf"{path}:2: invalid label"):
                load_dataset(path)

    def test_blank_name_raises_with_line(self):
        with TemporaryDirectory() as directory:
            path = self._write(directory, _HEADER + "1,,A B,match,test,note\n")
            with self.assertRaisesRegex(ValueError, rf"{path}:2: blank name"):
                load_dataset(path)

    def test_semantically_empty_name_raises_with_line(self):
        with TemporaryDirectory() as directory:
            for row in (
                "1,Mr.,Suresh Kumar,match,test,note\n",
                "1,Suresh Kumar,Dr.,match,test,note\n",
            ):
                with self.subTest(row=row):
                    path = self._write(directory, _HEADER + row)
                    with self.assertRaisesRegex(
                        ValueError, rf"{path}:2: name has no semantic"
                    ):
                        load_dataset(path)


class PipelineInvariantTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs = load_dataset()
        cls.labels = [p.is_match for p in cls.pairs]
        cls.matchers = {m.name: m for m in build_default_matchers()}

    def _metrics(self, name):
        matcher = self.matchers[name]
        predictions = [
            matcher.score(p.name_a, p.name_b) >= matcher.default_threshold
            for p in self.pairs
        ]
        return evaluate(predictions, self.labels, matcher.default_threshold, beta=0.5)

    def test_token_initial_collision_is_not_auto_approved(self):
        pair = next(pair for pair in self.pairs if pair.id == "n056")
        token = self.matchers["token"]
        hybrid = self.matchers["hybrid"]
        self.assertTrue(token.predict(pair.name_a, pair.name_b))
        self.assertEqual(
            classify_band(
                token.score(pair.name_a, pair.name_b),
                hybrid.score(pair.name_a, pair.name_b),
            ),
            "human-review",
        )

    def test_hybrid_is_the_primary_metric_winner(self):
        hybrid = self._metrics("hybrid").f_beta
        for name in self.matchers:
            if name != "hybrid":
                self.assertGreaterEqual(hybrid, self._metrics(name).f_beta, name)

    def test_hybrid_beats_character_level_on_precision(self):
        self.assertGreater(
            self._metrics("hybrid").precision, self._metrics("jaro_winkler").precision
        )

    def test_hybrid_false_positive_baseline_is_capped(self):
        # Absolute guard, not just a relative "hybrid wins": the documented
        # hybrid baseline (NOTES.md, 7 false positives) must not silently rot
        # as the dataset or matcher evolves.
        self.assertEqual(self._metrics("hybrid").confusion.false_positive, 7)

    def test_production_band_has_no_false_approvals(self):
        results = {
            result.matcher_name: result
            for result in run_matchers(list(self.matchers.values()), self.pairs, beta=0.5)
        }
        for index, pair in enumerate(self.pairs):
            if pair.is_match:
                continue
            band = classify_band(
                results["token"].scores[index], results["hybrid"].scores[index]
            )
            self.assertNotEqual(band, "auto-approve", pair.id)

    def test_production_dataset_exercises_every_band(self):
        results = {
            result.matcher_name: result
            for result in run_matchers(list(self.matchers.values()), self.pairs, beta=0.5)
        }
        bands = {
            classify_band(results["token"].scores[index], results["hybrid"].scores[index])
            for index in range(len(self.pairs))
        }
        self.assertEqual(bands, {"auto-approve", "human-review", "auto-reject"})

    def test_married_name_shapes_go_to_review(self):
        token = self.matchers["token"]
        hybrid = self.matchers["hybrid"]
        married = [p for p in self.pairs if p.category == "married_name_change"]
        self.assertTrue(married)
        for pair in married:
            self.assertEqual(
                classify_band(
                    token.score(pair.name_a, pair.name_b),
                    hybrid.score(pair.name_a, pair.name_b),
                ),
                "human-review",
                pair.id,
            )

    def test_married_name_change_is_unsolvable_for_every_matcher(self):
        # The documented ceiling: no string matcher recovers a married-name change.
        married = [
            p for p in self.pairs if p.category == "married_name_change"
        ]
        self.assertTrue(married)
        for matcher in self.matchers.values():
            recovered = sum(
                1
                for p in married
                if matcher.score(p.name_a, p.name_b) >= matcher.default_threshold
            )
            self.assertEqual(recovered, 0, matcher.name)


if __name__ == "__main__":
    unittest.main()
