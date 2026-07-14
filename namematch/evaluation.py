"""Metrics and threshold search.

Primary metric is F0.5 (precision weighted 2x). In KYC a false positive
(different people accepted as same) is a security failure; a false negative
(same person sent to review) is recoverable friction. See NOTES.md.
"""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["ConfusionMatrix", "Metrics", "evaluate", "best_threshold", "f_beta"]


@dataclass(frozen=True)
class ConfusionMatrix:
    true_positive: int = 0
    false_positive: int = 0
    false_negative: int = 0
    true_negative: int = 0

    @property
    def total(self) -> int:
        return (
            self.true_positive
            + self.false_positive
            + self.false_negative
            + self.true_negative
        )


def f_beta(precision: float, recall: float, beta: float) -> float:
    if precision == 0.0 and recall == 0.0:
        return 0.0
    beta_squared = beta * beta
    denominator = beta_squared * precision + recall
    if denominator == 0.0:
        return 0.0
    return (1.0 + beta_squared) * precision * recall / denominator


@dataclass(frozen=True)
class Metrics:
    threshold: float
    confusion: ConfusionMatrix
    precision: float
    recall: float
    f1: float
    f_beta: float
    beta: float

    @property
    def accuracy(self) -> float:
        correct = self.confusion.true_positive + self.confusion.true_negative
        return _divide(correct, self.confusion.total)


def _divide(numerator: int, denominator: int) -> float:
    return numerator / denominator if denominator else 0.0


def evaluate(
    predictions: list[bool], labels: list[bool], threshold: float, beta: float = 0.5
) -> Metrics:
    if len(predictions) != len(labels):
        raise ValueError("predictions and labels must be the same length")

    tp = fp = fn = tn = 0
    for predicted, actual in zip(predictions, labels):
        if predicted and actual:
            tp += 1
        elif predicted:
            fp += 1
        elif actual:
            fn += 1
        else:
            tn += 1

    confusion = ConfusionMatrix(tp, fp, fn, tn)
    precision = _divide(tp, tp + fp)
    recall = _divide(tp, tp + fn)
    return Metrics(
        threshold=threshold,
        confusion=confusion,
        precision=precision,
        recall=recall,
        f1=f_beta(precision, recall, 1.0),
        f_beta=f_beta(precision, recall, beta),
        beta=beta,
    )


def best_threshold(scores: list[float], labels: list[bool], beta: float = 0.5) -> Metrics:
    # Optimistic (fit on the eval set); reported only to gauge headroom.
    if len(scores) != len(labels):
        raise ValueError("scores and labels must be the same length")

    best: Metrics | None = None
    for threshold in sorted({*scores, 0.0, 1.0 + 1e-9}):
        predictions = [score >= threshold for score in scores]
        metrics = evaluate(predictions, labels, threshold, beta=beta)
        if (
            best is None
            or metrics.f_beta > best.f_beta
            or (metrics.f_beta == best.f_beta and metrics.threshold > best.threshold)
        ):
            best = metrics
    assert best is not None
    return best
