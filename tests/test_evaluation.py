"""Unit tests for the metrics and threshold search."""

import unittest

from namematch.evaluation import best_threshold, evaluate, f_beta


class FBetaTests(unittest.TestCase):
    def test_balanced_is_f1(self):
        self.assertAlmostEqual(f_beta(0.5, 0.5, 1.0), 0.5)

    def test_precision_weighting(self):
        # beta<1 pulls the score toward the higher precision.
        self.assertAlmostEqual(f_beta(1.0, 0.5, 0.5), 0.8333, places=4)

    def test_zero_guard(self):
        self.assertEqual(f_beta(0.0, 0.0, 0.5), 0.0)


class EvaluateTests(unittest.TestCase):
    def test_confusion_and_rates(self):
        predictions = [True, True, False, False]
        labels = [True, False, True, False]
        m = evaluate(predictions, labels, threshold=0.5, beta=0.5)
        c = m.confusion
        self.assertEqual(
            (c.true_positive, c.false_positive, c.false_negative, c.true_negative),
            (1, 1, 1, 1),
        )
        self.assertEqual(c.total, 4)
        self.assertAlmostEqual(m.precision, 0.5)
        self.assertAlmostEqual(m.recall, 0.5)
        self.assertAlmostEqual(m.f1, 0.5)
        self.assertAlmostEqual(m.accuracy, 0.5)

    def test_length_mismatch_raises(self):
        with self.assertRaises(ValueError):
            evaluate([True], [True, False], threshold=0.5)


class BestThresholdTests(unittest.TestCase):
    def test_finds_perfect_separator(self):
        scores = [0.9, 0.8, 0.4, 0.1]
        labels = [True, True, False, False]
        best = best_threshold(scores, labels, beta=0.5)
        self.assertAlmostEqual(best.f_beta, 1.0)
        self.assertAlmostEqual(best.precision, 1.0)
        self.assertAlmostEqual(best.recall, 1.0)


if __name__ == "__main__":
    unittest.main()
