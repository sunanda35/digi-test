"""Run every matcher over the dataset: comparison table, per-category diagnosis,
production banding, and a deterministic recommendation.

Usage: python -m namematch.report [--data PATH] [--outdir DIR] [--beta FLOAT]
                                  [--daily-volume N]
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from pathlib import Path

from .dataset import DEFAULT_DATASET_PATH, NamePair, load_dataset
from .evaluation import Metrics, best_threshold, evaluate
from .matchers import Matcher, build_default_matchers

__all__ = [
    "APPROVE_TOKEN_SCORE",
    "REJECT_BAND",
    "MatcherResult",
    "metric_weighting",
    "classify_band",
    "run_matchers",
    "build_report",
    "main",
]

# Production band edges on the hybrid score (see NOTES.md).
APPROVE_TOKEN_SCORE = 1.0
REJECT_BAND = 0.50


@dataclass(frozen=True)
class MatcherResult:
    matcher_name: str
    default_threshold: float
    scores: list[float]
    predictions: list[bool]
    default_metrics: Metrics
    tuned_metrics: Metrics


def run_matchers(
    matchers: list[Matcher], pairs: list[NamePair], beta: float
) -> list[MatcherResult]:
    labels = [pair.is_match for pair in pairs]
    results = []
    for matcher in matchers:
        scores = [matcher.score(p.name_a, p.name_b) for p in pairs]
        predictions = [s >= matcher.default_threshold for s in scores]
        results.append(
            MatcherResult(
                matcher_name=matcher.name,
                default_threshold=matcher.default_threshold,
                scores=scores,
                predictions=predictions,
                default_metrics=evaluate(
                    predictions, labels, matcher.default_threshold, beta=beta
                ),
                tuned_metrics=best_threshold(scores, labels, beta=beta),
            )
        )
    return results


def _format_table(results: list[MatcherResult], beta: float) -> str:
    ranked = sorted(results, key=lambda r: r.default_metrics.f_beta, reverse=True)
    beta_label = f"F{beta:g}"
    selected_header = "" if beta == 1.0 else f" {beta_label:>6}"
    header = (
        f"{'matcher':<13} {'thr':>5} {'TP':>3} {'FP':>3} {'FN':>3} {'TN':>3} "
        f"{'precision':>9} {'recall':>7} {'F1':>6}"
        f"{selected_header} {'accuracy':>8}"
    )
    lines = [header, "-" * len(header)]
    for r in ranked:
        m, c = r.default_metrics, r.default_metrics.confusion
        selected_value = "" if beta == 1.0 else f" {m.f_beta:>6.3f}"
        lines.append(
            f"{r.matcher_name:<13} {r.default_threshold:>5.2f} "
            f"{c.true_positive:>3} {c.false_positive:>3} "
            f"{c.false_negative:>3} {c.true_negative:>3} "
            f"{m.precision:>9.3f} {m.recall:>7.3f} {m.f1:>6.3f}"
            f"{selected_value} {m.accuracy:>8.3f}"
        )
    return "\n".join(lines)


def _format_tuned_table(results: list[MatcherResult], beta: float) -> str:
    beta_label = f"F{beta:g}"
    header = f"{'matcher':<13} {'best_thr':>8} {'precision':>9} {'recall':>7} {beta_label:>6}"
    lines = [header, "-" * len(header)]
    for r in sorted(results, key=lambda x: x.tuned_metrics.f_beta, reverse=True):
        m = r.tuned_metrics
        lines.append(
            f"{r.matcher_name:<13} {m.threshold:>8.3f} "
            f"{m.precision:>9.3f} {m.recall:>7.3f} {m.f_beta:>6.3f}"
        )
    return "\n".join(lines)


def metric_weighting(beta: float) -> str:
    if beta < 1.0:
        return "precision-weighted"
    if beta > 1.0:
        return "recall-weighted"
    return "balanced"


_SHORT_NAMES = {
    "exact": "exact",
    "levenshtein": "lev",
    "jaro_winkler": "jw",
    "token": "token",
    "phonetic": "phon",
    "hybrid": "hybrid",
}


def _format_category_breakdown(
    pairs: list[NamePair], results: list[MatcherResult]
) -> str:
    categories = sorted({p.category for p in pairs})
    order = [r.matcher_name for r in results]

    header = f"{'category':<32} {'n':>3} " + " ".join(
        f"{_SHORT_NAMES[name]:>6}" for name in order
    )
    lines = [header, "-" * len(header)]
    for category in categories:
        indices = [i for i, p in enumerate(pairs) if p.category == category]
        cells = []
        for r in results:
            correct = sum(
                1 for i in indices if r.predictions[i] == pairs[i].is_match
            )
            cells.append(f"{correct / len(indices):>6.2f}")
        lines.append(f"{category:<32} {len(indices):>3} " + " ".join(cells))
    return "\n".join(lines)


def classify_band(token_score: float, hybrid_score: float) -> str:
    """Reserve automatic approval for exact structural evidence, not fuzziness."""
    if token_score >= APPROVE_TOKEN_SCORE:
        return "auto-approve"
    if hybrid_score < REJECT_BAND:
        return "auto-reject"
    return "human-review"


def _band_counts(
    pairs: list[NamePair], token: MatcherResult, hybrid: MatcherResult
) -> tuple[int, int, int, int, int]:
    approve = reject = review = 0
    approve_wrong = reject_wrong = 0
    for i, pair in enumerate(pairs):
        band = classify_band(token.scores[i], hybrid.scores[i])
        if band == "auto-approve":
            approve += 1
            if not pair.is_match:
                approve_wrong += 1
        elif band == "auto-reject":
            reject += 1
            if pair.is_match:
                reject_wrong += 1
        else:
            review += 1
    return approve, reject, review, approve_wrong, reject_wrong


def _band_analysis(
    pairs: list[NamePair], results: list[MatcherResult], daily_volume: int
) -> str:
    by_name = {r.matcher_name: r for r in results}
    approve, reject, review, approve_wrong, reject_wrong = _band_counts(
        pairs, by_name["token"], by_name["hybrid"]
    )

    total = len(pairs)

    def pct(n: int) -> float:
        return 100.0 * n / total

    review_daily = round(daily_volume * review / total)
    return "\n".join(
        [
            f"Two-stage gate: auto-approve only if token = {APPROVE_TOKEN_SCORE:.2f}; "
            f"auto-reject if hybrid < {REJECT_BAND:.2f}; else human review.",
            "",
            f"  auto-approve : {approve:>3} ({pct(approve):4.1f}%)  "
            f"of which wrong (false approvals): {approve_wrong}",
            f"  human-review : {review:>3} ({pct(review):4.1f}%)  "
            "the hard/ambiguous band goes to a person",
            f"  auto-reject  : {reject:>3} ({pct(reject):4.1f}%)  "
            f"of which wrong (missed matches): {reject_wrong}",
            "",
            f"  At {daily_volume:,} verifications/day, the review band is "
            f"~{review_daily:,} manual reviews/day.",
            "  Loosening either edge cuts review load but can raise false approvals"
            " or missed matches.",
        ]
    )


def _recommendation(results: list[MatcherResult], beta: float) -> str:
    ranked = sorted(
        results,
        key=lambda r: (r.default_metrics.f_beta, r.default_metrics.precision),
        reverse=True,
    )
    winner = ranked[0]
    m, c = winner.default_metrics, winner.default_metrics.confusion
    beta_label = f"F{beta:g}"
    return "\n".join(
        [
            "RECOMMENDATION",
            f"  Ship '{winner.matcher_name}' (threshold {winner.default_threshold:.2f}) "
            f"-- top on the {metric_weighting(beta)} metric "
            f"{beta_label}={m.f_beta:.3f} "
            f"(precision={m.precision:.3f}, recall={m.recall:.3f}),",
            f"  with {c.false_positive} false positive(s) and "
            f"{c.false_negative} false negative(s). In production, band it as above "
            "rather than shipping a single yes/no.",
        ]
    )


def _write_predictions(
    path: Path, pairs: list[NamePair], results: list[MatcherResult]
) -> None:
    fieldnames = ["id", "name_a", "name_b", "label", "category"]
    for r in results:
        fieldnames += [f"{r.matcher_name}_score", f"{r.matcher_name}_pred"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for i, pair in enumerate(pairs):
            row = {
                "id": pair.id,
                "name_a": pair.name_a,
                "name_b": pair.name_b,
                "label": "match" if pair.is_match else "non_match",
                "category": pair.category,
            }
            for r in results:
                row[f"{r.matcher_name}_score"] = f"{r.scores[i]:.4f}"
                row[f"{r.matcher_name}_pred"] = (
                    "match" if r.predictions[i] else "non_match"
                )
            writer.writerow(row)


def _write_metrics(path: Path, results, beta: float) -> None:
    fieldnames = [
        "matcher", "threshold", "TP", "FP", "FN", "TN",
        "precision", "recall", "f1",
    ]
    if beta != 1.0:
        fieldnames.append(f"f{beta:g}")
    fieldnames.append("accuracy")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for r in results:
            m, c = r.default_metrics, r.default_metrics.confusion
            row = {
                "matcher": r.matcher_name,
                "threshold": f"{r.default_threshold:.2f}",
                "TP": c.true_positive,
                "FP": c.false_positive,
                "FN": c.false_negative,
                "TN": c.true_negative,
                "precision": f"{m.precision:.4f}",
                "recall": f"{m.recall:.4f}",
                "f1": f"{m.f1:.4f}",
                "accuracy": f"{m.accuracy:.4f}",
            }
            if beta != 1.0:
                row[f"f{beta:g}"] = f"{m.f_beta:.4f}"
            writer.writerow(row)


def build_report(data_path: Path, outdir: Path, beta: float, daily_volume: int) -> str:
    pairs = load_dataset(data_path)
    results = run_matchers(build_default_matchers(), pairs, beta)

    outdir.mkdir(parents=True, exist_ok=True)
    _write_predictions(outdir / "predictions.csv", pairs, results)
    _write_metrics(outdir / "metrics.csv", results, beta)

    match_count = sum(1 for p in pairs if p.is_match)
    divider = "=" * 78
    return "\n".join(
        [
            divider,
            "NAME MATCHING ACROSS IDENTITY DOCUMENTS -- ALGORITHM COMPARISON",
            divider,
            "",
            f"Dataset: {data_path}",
            f"  {len(pairs)} pairs  |  {match_count} match  |  "
            f"{len(pairs) - match_count} non_match  |  "
            f"{len({p.category for p in pairs})} categories",
            "",
            f"Primary metric: F{beta:g} ({metric_weighting(beta)}). "
            "Positive class = 'match'.",
            "FP = different people accepted as same (security risk).  "
            "FN = same person sent to review (friction).",
            "",
            "1) RESULTS @ default thresholds, ranked by primary metric:",
            "",
            _format_table(results, beta),
            "",
            "2) Best achievable per matcher (threshold tuned on this data; optimistic):",
            "",
            _format_tuned_table(results, beta),
            "",
            "3) DIAGNOSIS -- accuracy per category (rows) x matcher (cols):",
            "",
            _format_category_breakdown(pairs, results),
            "",
            "4) PRODUCTION BANDING:",
            "",
            _band_analysis(pairs, results, daily_volume),
            "",
            _recommendation(results, beta),
            "",
            f"Artefacts: {outdir}/predictions.csv, {outdir}/metrics.csv",
            divider,
        ]
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compare name-matching algorithms over a labelled dataset."
    )
    parser.add_argument("--data", type=Path, default=DEFAULT_DATASET_PATH)
    parser.add_argument("--outdir", type=Path, default=Path("out"))
    parser.add_argument("--beta", type=float, default=0.5)
    parser.add_argument(
        "--daily-volume",
        type=int,
        default=100_000,
        help="Verifications/day, used to project the manual-review load.",
    )
    args = parser.parse_args(argv)
    print(build_report(args.data, args.outdir, args.beta, args.daily_volume))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
