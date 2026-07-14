---
name: test-generation
description: Generate senior-engineer-grade test cases for the namematch KYC system — every meaningful edge case, error boundary, contract, and adversarial negative — derived from .claude/docs/requirements.md and placed per the Test Enforcement Map. Use when adding test coverage, when a reviewer flags a coverage gap, or when new matcher behaviour needs pinning.
user-invocable: false
---

# Test generation — namematch

How to design tests for this codebase the way a senior engineer would: derive
them from the requirements, enumerate systematically, prioritize by KYC risk,
and never write a test that can't fail.

**Sources of truth:** `.claude/docs/requirements.md` (what the system must do)
and the Test Enforcement Map in `.claude/skills/codebase-review/SKILL.md`
(where each kind of test lives). Read both first.

## Philosophy

- **Tests exist to keep false positives impossible.** A false positive (two
  different people accepted as one) is a security failure. Coverage that guards
  acceptance paths outranks coverage of rejection paths.
- **One test, one phenomenon.** Behavioural, stdlib `unittest`, named for the
  phenomenon it locks (`test_bare_surname_rejected`, not `test_matcher_3`).
- **A test that cannot fail is not a test.** Before trusting a new test,
  confirm it exercises the behaviour: mentally (or actually) break the code the
  test guards and check the test would go red.
- **Never weaken existing safety tests** (look-alike trap, bare-surname guard,
  hard-negative rejection, FP-baseline cap). Deleting or loosening one to make a
  change pass is a Critical review finding, not a fix.

## The process

1. **Inventory** — list current test names (`grep -h "def test_" tests/*.py`)
   and map them against the dimension grid below. The gaps are your candidates.
2. **Enumerate** — for each public function / matcher in scope, walk the grid
   and write down concrete input pairs for every cell that applies.
3. **Prioritize by KYC risk** — first: anything that could *create a false
   positive* if it regressed (adversarial negatives, threshold boundaries,
   normalization that could merge distinct names). Second: contract violations
   (bounds, determinism). Third: error boundaries. Last: polish.
4. **Present the plan** — before writing, show the user the proposed tests as a
   table (name → phenomenon → target file → expected outcome) and ask which to
   write. Do not write tests before approval.
5. **Write** — in the file the Test Enforcement Map mandates, matching the
   existing style (class-per-behaviour-family, plain asserts with matcher-name
   messages where looped).
6. **Verify** — run `make test` (all green, count updated) and `make lint`
   (gate ≥ 9.0 still holds). If a doc quotes the test count, update it in the
   same change.

## The dimension grid

### Contracts (every matcher)
- Identity: `score(x, x) == 1.0` for valid input with semantic alphabetic name
  content; stripped, punctuation-only, and numeric-only inputs score `0.0`.
- Bounds: `0.0 <= score(a, b) <= 1.0` — including adversarial input.
- Symmetry: `score(a, b) == score(b, a)`.
- Determinism: same pair scored twice gives the identical result (invariant 5).
- Threshold boundary: a score exactly at `default_threshold` predicts `True`
  (the `>=` contract) — and one epsilon below predicts `False`.

### Degenerate inputs
- Empty string; whitespace-only; punctuation-only.
- Honorific-only names (normalize to zero tokens) — on both and on one side.
- Single character; bare initial vs. bare initial; single-token names.

### Normalization (transformations AND non-transformations)
- Casing, accents, apostrophes, hyphens/dots/slashes, multiple spaces.
- Relational tokens (`s/o`, `d/o`, `w/o`, `bin`, `binte`) removed; **`md` kept**
  (it means Mohammed, not a title).
- Names that merely *start like* honorifics (`Shriya`, `Kumaran`) stay intact —
  unlike the exact honorific tokens `Shri` and `Kumari` required by R2.e.
- Digits and mixed-script input: must not crash, must stay in bounds.

### Positive families (requirements R2.a–R2.e — each needs a safe-accept)
- Initials vs. expanded (R2.a); ordering swap (R2.b); transliteration variants
  (R2.c); missing/abbreviated middle names (R2.d); honorifics stripped (R2.e).

### Adversarial negatives (R2.f — each needs a safe-reject; highest priority)
- One-char-apart siblings (`Rajesh`/`Ramesh`) under token/phonetic/hybrid.
- The same siblings **with differing token counts** (`Ramesh Kumar` vs
  `Rajeshkumar`) — the concatenation-bridge path must not reopen the trap.
- Bare surname vs. full name; common surname + different given name.
- Married-name structure: same given + different surname must score the *same*
  whether it's truly one person or two (the honesty ceiling, invariant 4).

### Error boundaries (must raise, with useful messages)
- Dataset: missing file, missing columns, empty id, duplicate id, invalid
  label, empty file — each raises with `path:line` context; never silently
  skipped.
- Evaluation: mismatched prediction/label lengths raise; empty inputs and
  all-one-class labels produce defined values (0.0, not ZeroDivisionError).

### Algorithm primitives (from-scratch code needs reference anchoring)
- Known reference values (hand-computed Levenshtein/Jaro/Soundex examples).
- Identity, symmetry, empty-vs-empty, empty-vs-nonempty, fully disjoint strings.
- Soundex: known codes, unicode input, single letters.

## Placement (Test Enforcement Map)

| Phenomenon family | File |
|---|---|
| Algorithm primitives | `tests/test_algorithms.py` |
| Normalization transforms + non-transforms | `tests/test_normalize.py` |
| Matcher accepts/rejects/contracts/limitations | `tests/test_matchers.py` |
| Metric math, error boundaries, thresholds | `tests/test_evaluation.py` |
| Dataset composition, ratio, hard-negative gates | `tests/test_dataset.py` |
