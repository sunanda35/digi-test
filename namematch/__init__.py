"""Name matching across identity documents, tuned for Indian KYC noise."""

from __future__ import annotations

from .dataset import NamePair, load_dataset
from .evaluation import ConfusionMatrix, Metrics, best_threshold, evaluate
from .matchers import Matcher, build_default_matchers

__all__ = [
    "NamePair",
    "load_dataset",
    "ConfusionMatrix",
    "Metrics",
    "evaluate",
    "best_threshold",
    "Matcher",
    "build_default_matchers",
]

__version__ = "1.0.0"
