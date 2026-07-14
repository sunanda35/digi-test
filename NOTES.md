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
python3 -m unittest discover -s tests -v   # 101 tests, expect OK  (make test)
python3 run.py                             # full comparison + diagnosis  (make report)
```

`run.py` prints everything below and writes `out/predictions.csv` (per-pair
score **and** decision for all six algorithms — this is how you verify any single
call) and `out/metrics.csv`. Flags: `--beta 2.0` (use a recall-weighted metric;
the current winner remains hybrid),
`--daily-volume 250000` (reprojects the manual-review load), `--data`, `--outdir`.

The dataset is a hand-labelled file, `data/name_pairs.csv`. "Generating" it *is*
the labelling — that's the human-judgement part the exercise says matters most —
so it's version-controlled, not synthesised. `make validate` checks it's
well-formed.

Any `data/synthetic_name_pairs_*.csv` files you may see locally are out-of-scope
scratch data for ad-hoc scale probing only — not the labelled dataset, not wired
into any code, test, or `make` target, and git-ignored so they are never
committed. The one and only dataset the brief refers to is `data/name_pairs.csv`.

---

## The dataset is where I spent most of my time

150 pairs, 92 match / 58 non-match, every row tagged with the phenomenon it tests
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

~31% of the pairs are hard negatives (deceptively-close different people). Easy
negatives prove nothing; the whole signal is whether an algorithm can reject a
one-vowel-off sibling while still accepting a real transliteration variant.

---

## The algorithms (six matchers, three families plus a hybrid)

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
duplicates for a human to merge") I'd run `--beta 2.0`; the metric becomes
recall-weighted, although hybrid remains the current winner.

---

## Results (from `python3 run.py`)

| matcher | thr | TP | FP | FN | TN | precision | recall | **F0.5** |
|---|---|---|---|---|---|---|---|---|
| **hybrid** | 0.80 | 80 | 7 | 12 | 51 | 0.920 | 0.870 | **0.909** |
| token | 0.75 | 51 | 1 | 41 | 57 | 0.981 | 0.554 | 0.850 |
| phonetic | 0.80 | 57 | 6 | 35 | 52 | 0.905 | 0.620 | 0.828 |
| jaro_winkler | 0.90 | 41 | 26 | 51 | 32 | 0.612 | 0.446 | 0.569 |
| levenshtein | 0.85 | 25 | 10 | 67 | 48 | 0.714 | 0.272 | 0.539 |
| exact | 1.00 | 5 | 0 | 87 | 58 | 1.000 | 0.054 | 0.223 |

Character-level scoring is *unsafe* here: Jaro-Winkler makes **26 false
positives** because its prefix bonus rewards shared name stems. `token` makes one
false positive on the deliberately ambiguous `A. Kumar`/`Anil Kumar` case;
the production policy routes it to review. `hybrid` still wins the comparison.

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
- **`married_name_change` has 0.00 accuracy for every single algorithm** at its
  default threshold, and it's not a bug — it's the ceiling. Token, phonetic, and
  hybrid each score these pairs 0.50. A married-name change and
  two-different-women have the identical string shape (same given, different
  surname), so every matcher gives both the *same* answer. No string method can
  separate them; the production policy routes this score to review.

---

## Turning it into a product decision, not a classifier

A single threshold throws away the score. The band therefore separates a
matcher's recommendation from evidence strong enough for automatic KYC approval:

- **auto-approve** only if `token = 1.00` → **17.3%** of volume, with **zero
  false approvals** on this adversarial dataset.
- **auto-reject** if `hybrid < 0.50` → **9.3%**, with **2 missed matches**
  (`Sri Devi`/`Sridevi` and the `Md.`→`Mohammed` + joined-`Shahrukh` combo).
- **human review** for the middle → **73.3%**. At 100k verifications/day that's
  **~73,333 manual reviews/day**. The load is intentionally high: initial
  expansion, phonetic similarity, surname collisions, and married-name shapes
  are not strong enough for unattended approval using name strings alone.

So the honest end-state isn't "ship hybrid and trust every positive." It's
"rank with hybrid, auto-approve only exact structural token evidence, and route
ambiguous shapes to a step that has a second identity field."

---

## Recommendation (deterministic)

**Ship `hybrid`**, banded as above. On this data under the precision-weighted
metric it's the top matcher (F0.5 = 0.909). The report picks the winner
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

- **7 hybrid false positives at its classifier threshold**: four are surname
  phonetic collisions (`Simran Kaur`/`Simran Kar`, `Deepak Roy`/`Deepak Rai`,
  `Anjali Sen`/`Anjali Sain`, `Aishwarya Rai`/`Aishwarya Roy`); two are given-name
  look-alikes (`Sania Mirza`/`Sana Mirza`, `Karan Johar`/`Kiran Johar`), and one
  is ambiguous initial expansion (`A. Kumar`/`Anil Kumar`). These remain visible
  in the comparison, but none crosses the stricter production auto-approve gate.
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
- **The join/split bridge only fires on an exact in-order decomposition.** It
  bridges `Ram Kumar`/`Ramkumar` by checking the split tokens appear verbatim
  (in order) inside the joined form — extra boundary vowels are fine, a
  substituted character is not. An earlier version scored a raw character ratio
  on the concatenation, which re-opened the look-alike trap across differing
  token counts (`Rajesh Kumar`/`Rameshkumar` scored 0.91); the exact-substring
  guard closes it. Locked by `test_joined_bridge_rejects_lookalike_across_token_counts`.
- **Spent the time on the dataset, not a seventh algorithm.** The brief says the
  dataset is what matters, and the married-name/decoy pairs are what turn this
  from "here's a number" into "here's the ceiling and why."
- **No ML / no probability calibration.** 150 pairs would overfit; transparent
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
