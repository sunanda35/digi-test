# Name Matching Across Identity Documents

Decide whether two extracted name **strings** refer to the same person, tuned
for the noise in Indian KYC documents (PAN, Aadhaar, Passport, Voter ID, …).
OCR/extraction is out of scope — this starts from clean strings.

> Design rationale, the metric justification, the per-category diagnosis and the
> final recommendation live in **[NOTES.md](NOTES.md)**. This is the 60-second map.

## Run it

Zero dependencies — Python ≥ 3.9 standard library only. Nothing to install.

```bash
python3 -m unittest discover -s tests -v   # 101 tests  (make test)
python3 run.py                             # comparison + diagnosis  (make report)
```

`run.py` prints the results table, a **per-category × per-algorithm accuracy
diagnosis**, the **production banding** (with projected manual-review load), and
the recommendation. It writes `out/predictions.csv` (per-pair score + decision
for every algorithm) and `out/metrics.csv`.

## Layout

```
namematch/
  algorithms.py   Levenshtein, Jaro, Jaro-Winkler, Soundex — from scratch
  normalize.py    casing / accents / punctuation / honorifics / relational tokens
  matchers.py     6 matchers, one interface (exact → hybrid)
  dataset.py      load + strictly validate the labelled pairs
  evaluation.py   confusion matrix, precision/recall/F1/F0.5, threshold search
  report.py       score everything, diagnose, band, recommend, write artefacts
data/
  name_pairs.csv  150 hand-labelled pairs, each tagged with the phenomenon it tests
tests/            101 unit + integration tests (stdlib unittest)
```

## What the result says

`hybrid` wins on the precision-weighted metric (**F0.5 = 0.909**). Its seven
classifier false positives, including the deliberately added ambiguous-initial
negative, are all kept out of the production auto-approve band. Character-level
matchers are unsafe (Jaro-Winkler makes 26 false positives). The diagnosis shows
*why*: phonetics solves
transliteration, token structure solves initials/ordering, and married-name
changes have **0.00 category accuracy** at the default thresholds. Their hybrid
score is 0.50, which the precision-first production band routes to human review.
Details in
**[NOTES.md](NOTES.md)**.
