# NOTES

My working notes for the name-matching exercise — decisions, the metric, the
diagnosis, and where it breaks. Written to be read top to bottom.

---

## How to run (clean checkout, nothing but Python 3.9+)

There is nothing to install. I kept the whole thing on the standard library on
purpose — a KYC utility that dies at `pip install` on the reviewer's laptop is a
bad look, and it forced me to actually understand the algorithms instead of
importing them.

```bash
python3 --version                          # any 3.9+
python3 -m unittest discover -s tests -v   # 51 tests, expect OK   (make test)
python3 run.py                             # full comparison + diagnosis  (make report)
```

`run.py` prints everything below and writes `out/predictions.csv` (per-pair
score **and** decision for all six algorithms — this is how you verify any single
call) and `out/metrics.csv`. Flags: `--beta 2.0` (flip to recall-first),
`--daily-volume 250000` (reprojects the manual-review load), `--data`, `--outdir`.

The dataset is a hand-labelled file, `data/name_pairs.csv`. "Generating" it *is*
the labelling — that's the human-judgement part the exercise says matters most —
so it's version-controlled, not synthesised. `make validate` checks it's
well-formed.

---

## The dataset is where I spent most of my time

147 pairs, 92 match / 55 non-match, every row tagged with the phenomenon it tests
plus a one-line rationale so you can audit my labels. The brief says the dataset
is what they care about most, so I treated the other stuff as supporting it.

I deliberately went past the AI-obvious cases (typos, initials, Mohammed/Muhammad)
and seeded the pairs that come from actually having dealt with Indian documents:

- **Married-name change** (`married_name_change`) — maiden surname on an old
  Aadhaar vs husband's surname on a new PAN. `Priya Nair` ↔ `Priya Menon`. Same
  woman, **zero surname overlap**. This is the real KYC problem and most datasets
  skip it. Crucially I also added the decoy: `Priya Nair` vs `Priya Iyer`, two
  *different* women, same surface shape. The two categories are string-identical.
- **South-Indian initials chaos** (`initials_chaos`) — `Kishore Kumar S.` vs
  `S. Kishore Kumar` vs `Kishore Kumar Subramaniam`, where the `S.` is a father's
  name that floats to a different position (or expands) across documents.
- **Single-name convention** (`single_name_convention`) — someone whose legal
  name is just `Suresh`, matched against `Suresh Kumar` where a data-entry clerk
  added `Kumar`.
- **Muslim relational tokens** (`relational_token`) — `bin` / `binte` present in
  one document and dropped in the other (`Mohammed Bin Abdullah` ↔
  `Mohammed Abdullah`), plus the decoy where the father differs.
- **Government transliteration divergence** — the same office spelling the same
  Tamil/Malayalam name two ways: `Krishnan`/`Krishnaa`, `Subramaniam`/`Subramanian`,
  `Venkatesh`/`Venkatesan`.

~40% of the pairs are hard negatives (deceptively-close different people). Easy
negatives prove nothing; the whole signal is whether an algorithm can reject a
one-vowel-off sibling while still accepting a real transliteration variant.

---

## The algorithms (six, three families)

`exact`, `levenshtein`, `jaro_winkler` (character-level) · `token`
(order-independent, initial-aware) · `phonetic` (Soundex per token) · `hybrid`
(token structure + phonetic bridge + a join/split bridge). All primitives are in
`namematch/algorithms.py`, written from scratch.

The token/phonetic/hybrid family scores order-independently as the **harmonic
mean** of two directional coverages — that single choice is what makes a *missing
middle name* score ~0.8 (accept) while a *bare surname vs. full name* scores ~0.67
(reject). A `min` or `max` gets one of those wrong.

---

## Why F0.5, not accuracy

Primary metric is **F0.5** (precision weighted 2×), reported next to precision,
recall, F1, accuracy and the raw confusion matrix.

The two errors are not equal in KYC:

- **False positive** = two *different* people accepted as the same. If a "match"
  auto-approves, nobody rechecks it — the mismatch is now inside the system.
  Security failure, expensive, hard to unwind.
- **False negative** = a genuine same-person pair rejected → routed to manual
  review, where a human recovers it. Costs money and friction, but self-corrects.

Asymmetric cost → asymmetric metric. I did **not** headline accuracy: the set is
imbalanced and adversarial, so accuracy just rewards learning the base rate. The
confusion matrix is in the output so you can apply your own cost weighting; F0.5
is my summary of it. If this were a *retrieval* step ("surface candidate
duplicates for a human to merge") I'd run `--beta 2.0` and the recommendation
flips to recall-first — the code supports it.

---

## Results (from `python3 run.py`)

| matcher | thr | TP | FP | FN | TN | precision | recall | **F0.5** |
|---|---|---|---|---|---|---|---|---|
| **hybrid** | 0.80 | 80 | 6 | 12 | 49 | 0.930 | 0.870 | **0.917** |
| token | 0.75 | 51 | 0 | 41 | 55 | **1.000** | 0.554 | 0.861 |
| phonetic | 0.80 | 57 | 6 | 35 | 49 | 0.905 | 0.620 | 0.828 |
| jaro_winkler | 0.90 | 41 | 25 | 51 | 30 | 0.621 | 0.446 | 0.576 |
| levenshtein | 0.85 | 25 | 10 | 67 | 45 | 0.714 | 0.272 | 0.539 |
| exact | 1.00 | 5 | 0 | 87 | 55 | 1.000 | 0.054 | 0.223 |

Character-level scoring is *unsafe* here: Jaro-Winkler makes **25 false
positives** because its prefix bonus rewards shared name stems. `token` never
makes a false positive but misses everything phonetic. `hybrid` wins.

---

## The diagnosis (this is the part I'd want a reviewer to read)

Aggregate F-scores hide the mechanism. The per-category × per-algorithm accuracy
table (section 3 of the report output) is the actual finding — it says *which*
approach solves *which* problem, and where the ceiling is:

```
category                           n  exact    lev     jw  token   phon hybrid
initials_expansion                10   0.00   0.00   0.00   1.00   0.00   1.00
order_swap                         8   0.00   0.00   0.00   1.00   1.00   1.00
transliteration                   21   0.00   0.62   0.86   0.00   0.95   1.00
hard_negative_one_char            14   1.00   0.57   0.29   1.00   0.93   0.93
hard_negative_phonetic_collision   5   1.00   0.80   0.00   1.00   0.20   0.20
single_name_convention             4   0.25   0.25   1.00   0.25   0.25   0.25
married_name_change                6   0.00   0.00   0.00   0.00   0.00   0.00
```

Read across the rows:

- **Transliteration** is solved by phonetics (`token` 0.00 → `phonetic` 0.95 →
  `hybrid` 1.00). **Initials** are the mirror image (`phonetic` 0.00, `token`/
  `hybrid` 1.00). This is *why* the hybrid exists — neither family alone is enough.
- **The one-char look-alikes** are where character-level dies: `jw` gets 0.29,
  i.e. it accepts different siblings as the same person. `token`/`hybrid` get ~0.93.
- **`married_name_change` is 0.00 for every single algorithm**, and it's not a
  bug — it's the ceiling. A married-name change and two-different-women have the
  identical string shape (same given, different surname). Every matcher gives
  both the *same* answer (there's a unit test asserting exactly this). No string
  method can separate them; it needs an external signal.

---

## Turning it into a product decision, not a classifier

A single threshold throws away the score. Since `token` has perfect precision, I
band it instead (numbers from the report; retune the edges with the flags):

- **auto-approve** if `token` matches OR `hybrid ≥ 0.90` → **58.5%** of volume,
  with **6 false approvals** (all the surname-collision cases — see below).
- **auto-reject** if `hybrid ≤ 0.50` → **36.7%**, with **8 missed matches** (the
  married-name changes land here — string-unsolvable, correctly the ones a human
  should see).
- **human review** for the middle → **4.8%**. At 100k verifications/day that's
  **~4,800 manual reviews/day**. Widen the approve band and that number drops but
  false approvals rise — that's the lever the ops/risk team actually owns, and
  the code exposes both edges so they can price it against fraud cost.

So the honest end-state isn't "ship hybrid." It's "ship hybrid, banded, and route
the two unsolvable classes — surname collisions and married-name changes — to a
step that has a second identity field."

---

## Recommendation (deterministic)

**Ship `hybrid`**, banded as above. On this data under the precision-weighted
metric it's the top matcher (F0.5 = 0.917). The report picks the winner
*programmatically* from the computed F0.5, so it moves with the data and with
`--beta`. It "depends" on exactly one thing: the cost ratio of a false positive to
a false negative. My default (FP ≫ FN → F0.5 → hybrid) is right for
identity-approval; flip β for a recall-first retrieval use.

---

## The edge case I'm proudest of

`Rajesh Kumar` vs `Ramesh Kumar` (row `n001`, non-match). One character apart.

| matcher | score | decision |
|---|---|---|
| levenshtein | 0.917 | **match ✗** |
| jaro_winkler | 0.956 | **match ✗** |
| token / phonetic / hybrid | 0.500 | non-match ✓ |

The obvious first-reach algorithms are *confidently wrong*, and Jaro-Winkler is
worse than plain Levenshtein because its prefix bonus rewards the shared `Ra…`.
In KYC that confidence means auto-approving two different people. The token
matchers reject it because `Rajesh` and `Ramesh` are distinct tokens with
distinct Soundex codes (`R220` vs `R520`). There's a whole family of these
(`Anil`/`Sunil`, `Karan`/`Kiran`), so it's systematic, not luck.

---

## Where my best algorithm still breaks (with the rows)

- **6 false positives — identical given + one-vowel-off surname**: `Simran Kaur`/
  `Simran Kar`, `Deepak Roy`/`Deepak Rai`, `Anjali Sen`/`Anjali Sain`, `Aishwarya
  Rai`/`Roy`, `Sania Mirza`/`Sana Mirza`, `Karan Johar`/`Kiran Johar`. `Kaur` and
  `Kar` share a Soundex code exactly like a real transliteration does — I can't
  tighten the string metric without breaking `Mohammed`/`Muhammad`. `token` avoids
  these, which is why it's the auto-approve gate.
- **Married-name changes** (§ diagnosis): unsolvable by construction.
- **Single-name convention** (`Suresh` vs `Suresh Kumar`): my subset guard that
  correctly rejects `Kumar` vs `Suresh Kumar` *also* rejects this real match.
  Telling "lone given + added surname" from "lone surname vs full name" needs
  name-part role tagging, which strings don't carry.
- **`Sri Devi`/`Sridevi`** (`Sri` stripped as an honorific but here it's the
  name) and **`Vishwanathan`/`Bishwanathan`** (word-initial Bengali V↔B, which
  Soundex splits on the first letter).

---

## Decision log — what I chose under time pressure

- **No external libraries** (`rapidfuzz`, `jellyfish`). Slower to write, but it
  honoured the "bare runtime" constraint and made every primitive unit-testable.
- **Kept Soundex, eyes open.** It's English-phonetics-tuned and it *does* mangle
  some Indian names — it's exactly why `Vishwanathan`/`Bishwanathan` fails and why
  the surname collisions happen. I kept it because it's cheap and it clearly wins
  the transliteration row; a proper Indic phonetic scheme is the first thing I'd
  build next (below). I did not pretend it was the right long-term tool.
- **No fuzzy token matching inside the hybrid.** I tried allowing edit-distance-1
  token pairs and it immediately re-accepted `Rajesh`/`Ramesh`. Dropped it;
  transliteration goes through phonetics only. A precision-first cut.
- **Spent the time on the dataset, not a seventh algorithm.** The brief says the
  dataset is what matters, and the married-name/decoy pairs are what turn this
  from "here's a number" into "here's the ceiling and why."
- **No ML / no probability calibration.** 147 pairs would overfit; transparent
  rules are more honest at this size.

## If I had another day

1. **An Indic-aware phonetic scheme** (custom code or Double Metaphone with
   Indian rules) to fix the V↔B / Sh↔S first-letter failures without loosening
   precision.
2. **A small equivalence table** (`Md`/`Mohd`→`Mohammed`; `Sri` as name vs title)
   folded into tokenisation.
3. **A real train/validation split** so the "best achievable" column stops being
   optimistic and I only report held-out numbers.
4. **Calibrate the score to a probability** so the band edges come from an
   explicit FP:FN cost ratio instead of hand-picked cut-offs.
5. **A second labeller** on the genuinely ambiguous pairs to measure agreement —
   the married-name and surname-collision rows are judgement calls, not facts.
