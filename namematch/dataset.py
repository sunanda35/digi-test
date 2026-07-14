"""Loading and strict validation of the labelled name-pair dataset."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from .normalize import has_name_content

__all__ = ["NamePair", "load_dataset", "DEFAULT_DATASET_PATH"]

DEFAULT_DATASET_PATH = Path(__file__).resolve().parent.parent / "data" / "name_pairs.csv"

_REQUIRED_COLUMNS = {"id", "name_a", "name_b", "label", "category", "notes"}
_VALID_LABELS = {"match", "non_match"}


@dataclass(frozen=True)
class NamePair:
    id: str
    name_a: str
    name_b: str
    is_match: bool
    category: str
    notes: str


def load_dataset(path: Path | str = DEFAULT_DATASET_PATH) -> list[NamePair]:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {path}")

    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError(f"{path}: no rows")
        missing = _REQUIRED_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path}: missing column(s) {sorted(missing)}")

        pairs: list[NamePair] = []
        seen: set[str] = set()
        for line_number, row in enumerate(reader, start=2):
            pair_id = (row["id"] or "").strip()
            label = (row["label"] or "").strip().lower()
            name_a = (row["name_a"] or "").strip()
            name_b = (row["name_b"] or "").strip()
            if not pair_id:
                raise ValueError(f"{path}:{line_number}: empty id")
            if pair_id in seen:
                raise ValueError(f"{path}:{line_number}: duplicate id {pair_id!r}")
            if label not in _VALID_LABELS:
                raise ValueError(f"{path}:{line_number}: invalid label {label!r}")
            if not name_a or not name_b:
                raise ValueError(f"{path}:{line_number}: blank name_a/name_b")
            if not has_name_content(name_a) or not has_name_content(name_b):
                raise ValueError(
                    f"{path}:{line_number}: name has no semantic alphabetic content"
                )
            seen.add(pair_id)
            pairs.append(
                NamePair(
                    id=pair_id,
                    name_a=name_a,
                    name_b=name_b,
                    is_match=(label == "match"),
                    category=(row["category"] or "").strip(),
                    notes=(row["notes"] or "").strip(),
                )
            )

    if not pairs:
        raise ValueError(f"{path}: no rows")
    return pairs
