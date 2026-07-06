"""Dataset integrity and end-to-end pipeline invariants.

These tests guard the two things a reviewer most needs to trust: that the
labelled dataset is well-formed and large enough, and that the headline
conclusion (hybrid wins, token is perfectly precise) is reproducible rather
than a one-off print.
"""

import unittest

from namematch.dataset import load_dataset
from namematch.evaluation import evaluate
from namematch.matchers import build_default_matchers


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

    def test_every_row_has_a_rationale(self):
        for pair in self.pairs:
            self.assertTrue(pair.category, pair.id)
            self.assertTrue(pair.notes, pair.id)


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

    def test_token_matcher_makes_no_false_positives(self):
        # A structural design invariant: token matching never accepts different
        # people on this dataset (perfect precision), which is what justifies
        # using it as the high-confidence auto-approve stage in production.
        self.assertEqual(self._metrics("token").confusion.false_positive, 0)

    def test_hybrid_is_the_primary_metric_winner(self):
        hybrid = self._metrics("hybrid").f_beta
        for name in self.matchers:
            if name != "hybrid":
                self.assertGreaterEqual(hybrid, self._metrics(name).f_beta, name)

    def test_hybrid_beats_character_level_on_precision(self):
        self.assertGreater(
            self._metrics("hybrid").precision, self._metrics("jaro_winkler").precision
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
