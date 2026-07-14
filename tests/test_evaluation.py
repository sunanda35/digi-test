"""Unit tests for the metrics and threshold search."""

from __future__ import annotations

import csv
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from namematch.dataset import DEFAULT_DATASET_PATH
from namematch.evaluation import best_threshold, evaluate, f_beta
from namematch.report import build_report, classify_band, metric_weighting


class FBetaTests(unittest.TestCase):
    def test_balanced_is_f1(self):
        self.assertAlmostEqual(f_beta(0.5, 0.5, 1.0), 0.5)

    def test_precision_weighting(self):
        # beta<1 pulls the score toward the higher precision.
        self.assertAlmostEqual(f_beta(1.0, 0.5, 0.5), 0.8333, places=4)

    def test_zero_guard(self):
        self.assertEqual(f_beta(0.0, 0.0, 0.5), 0.0)

    def test_weighting_label_tracks_beta(self):
        self.assertEqual(metric_weighting(0.5), "precision-weighted")
        self.assertEqual(metric_weighting(1.0), "balanced")
        self.assertEqual(metric_weighting(2.0), "recall-weighted")


class EvaluateTests(unittest.TestCase):
    def test_confusion_matrix_is_independent(self):
        predictions = [True, True, False, False]
        labels = [True, False, True, False]
        m = evaluate(predictions, labels, threshold=0.5, beta=0.5)
        c = m.confusion
        self.assertEqual(
            (c.true_positive, c.false_positive, c.false_negative, c.true_negative),
            (1, 1, 1, 1),
        )
        self.assertEqual(c.total, 4)

    def test_length_mismatch_raises(self):
        with self.assertRaises(ValueError):
            evaluate([True], [True, False], threshold=0.5)

    def test_empty_inputs_produce_zero_rates(self):
        metrics = evaluate([], [], threshold=0.5)
        self.assertEqual(metrics.confusion.total, 0)
        self.assertEqual(metrics.precision, 0.0)
        self.assertEqual(metrics.recall, 0.0)
        self.assertEqual(metrics.f1, 0.0)
        self.assertEqual(metrics.f_beta, 0.0)
        self.assertEqual(metrics.accuracy, 0.0)

    def test_precision_is_independent(self):
        metrics = evaluate([True, True], [True, False], threshold=0.5)
        self.assertEqual(metrics.precision, 0.5)

    def test_recall_is_independent(self):
        metrics = evaluate([True, False], [True, True], threshold=0.5)
        self.assertEqual(metrics.recall, 0.5)

    def test_f_scores_are_independent(self):
        metrics = evaluate([True, True, False], [True, False, True], threshold=0.5)
        self.assertAlmostEqual(metrics.f1, 0.5)
        self.assertAlmostEqual(metrics.f_beta, 0.5)

    def test_accuracy_is_independent(self):
        metrics = evaluate([True, False, False], [True, True, False], threshold=0.5)
        self.assertAlmostEqual(metrics.accuracy, 2 / 3)

    def test_one_class_inputs_are_defined(self):
        positive = evaluate([True, False], [True, True], threshold=0.5)
        negative = evaluate([False, False], [False, False], threshold=0.5)
        self.assertEqual(positive.precision, 1.0)
        self.assertEqual(negative.precision, 0.0)
        self.assertEqual(negative.recall, 0.0)


class BestThresholdTests(unittest.TestCase):
    def test_finds_perfect_separator(self):
        scores = [0.9, 0.8, 0.4, 0.1]
        labels = [True, True, False, False]
        best = best_threshold(scores, labels, beta=0.5)
        self.assertAlmostEqual(best.f_beta, 1.0)
        self.assertAlmostEqual(best.precision, 1.0)
        self.assertAlmostEqual(best.recall, 1.0)


class ProductionBandTests(unittest.TestCase):
    def test_exact_token_evidence_auto_approves(self):
        self.assertEqual(classify_band(1.0, 0.0), "auto-approve")

    def test_low_hybrid_evidence_auto_rejects(self):
        self.assertEqual(classify_band(0.9, 0.49), "auto-reject")

    def test_reject_boundary_requires_review(self):
        self.assertEqual(classify_band(0.9, 0.5), "human-review")

    def test_ambiguous_initial_evidence_requires_review(self):
        self.assertEqual(classify_band(0.95, 0.95), "human-review")


class ReportRenderingTests(unittest.TestCase):
    def test_beta_one_does_not_duplicate_f1_columns(self):
        with TemporaryDirectory() as directory:
            outdir = Path(directory)
            report = build_report(DEFAULT_DATASET_PATH, outdir, 1.0, 100_000)
            table_header = next(
                line for line in report.splitlines() if line.startswith("matcher")
            )
            self.assertEqual(table_header.split().count("F1"), 1)
            with (outdir / "metrics.csv").open(newline="", encoding="utf-8") as handle:
                csv_header = next(csv.reader(handle))
            self.assertEqual(csv_header.count("f1"), 1)


if __name__ == "__main__":
    unittest.main()
