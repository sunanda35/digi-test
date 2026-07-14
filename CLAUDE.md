# CLAUDE.md — namematch

Guidance for Claude Code working in this repo. Keep this file lean; the
acceptance criteria live in `.claude/docs/requirements.md` and the review rules
in `.claude/skills/codebase-review/SKILL.md` — those two files are the only
sources of authority.

## What this is

A **KYC name-matching** library: decide whether two clean name *strings* refer
to the same person, tuned for the noise in Indian identity documents (PAN,
Aadhaar, Passport, Voter ID). OCR/extraction is out of scope — input is already
clean strings. The brief this implements is transcribed as stable acceptance
criteria in `.claude/docs/requirements.md` (R1–R5 / C1–C5 / N1–N4 / S1–S3) —
cite those IDs in findings and fixes.

## Non-negotiable invariants

These define the project. Breaking one is a Critical issue, not a refactor —
only do it deliberately, with user approval, recorded as a **Decision record**
in `.claude/docs/requirements.md`.

1. **Zero runtime dependencies.** Python ≥ 3.9 **standard library only**.
   `pyproject.toml` `dependencies` stays `[]`; nothing under `namematch/`
   imports a third-party package. There is nothing to `pip install`. (Origin:
   the brief assumes a runtime-only reviewer — requirements.md **S3**.)
2. **Precision over recall — always.** A false positive (two different people
   accepted as one) is a *security failure*; a false negative (same person sent
   to human review) is recoverable friction. The metric is **F0.5**.
3. **The look-alike trap stays shut.** One-char-apart siblings
   (`Rajesh Kumar` / `Ramesh Kumar`) must NOT match under the token, phonetic,
   or hybrid matchers. Character-level matchers *are documented to fail this* —
   expected, not a bug.
4. **Bare surname never matches a full name** (`Kumar` vs `Suresh Kumar`).
5. **The married-name ceiling is honest.** String-only matching cannot separate
   a maiden/married surname change from two different people with the same given
   name. Don't add a "fix" that pretends it can — that reintroduces false
   positives. This case is routed to human review by design.
6. **Pure & deterministic.** Matchers, normalisation, and algorithms are pure
   functions: no I/O, clocks, randomness, or global mutable state.
7. **Score contracts reject invalid semantic inputs.** Scores stay in [0, 1],
   and identical valid normalized names score 1.0. Inputs without semantic
   alphabetic name content score 0.0 even if both sides collapse identically.
8. **Docs stay true.** If a change moves a number quoted in the repo's docs —
   `README.md` and the C5 notes deliverable (hybrid F0.5 = 0.909, production
   band = zero false approvals, Jaro-Winkler = 26 FPs, 150 pairs, 101 tests) — update the
   quoting doc in the same change.

## Layout

```
namematch/
  algorithms.py   Levenshtein, Jaro, Jaro-Winkler, Soundex — from scratch
  normalize.py    casing / accents / punctuation / honorifics / relational tokens
  matchers.py     6 matchers, one Protocol interface (exact → hybrid)
  dataset.py      load + strictly validate the labelled pairs
  evaluation.py   confusion matrix, precision/recall/F1/F0.5, threshold search
  report.py       score everything, diagnose, band, recommend, write artefacts
data/name_pairs.csv   150 hand-labelled pairs, tagged by the phenomenon they test
tests/                101 stdlib-unittest behavioural tests
```

## House style

- PEP 8 (naming, spacing, import order, shallow nesting). Small functions, one
  job each; typed where useful; **comments only for non-obvious decisions or
  product-risk trade-offs** — never narration of what the code plainly does.
- `from __future__ import annotations` at the top of every module.
- Public surface in `__all__`; helpers are `_`-prefixed.
- Data holders are `@dataclass(frozen=True)`; interfaces are `Protocol`.
- Dataset loading is **strictly validated** with `path:line` errors; never
  silently skip a bad row.
- Tests are stdlib `unittest`, behavioural, named for the *phenomenon* they lock.
  New matcher behaviour needs a test pinning its distinguishing outcome.

## Lint gate

- `make lint` runs `pylint namematch tests run.py`; the review gate requires
  **score ≥ 9.0** (`fail-under = 9.0` in `pyproject.toml`).
- pylint is **dev-only tooling**, never a runtime dependency (`pip install
  pylint` to run it). Config + documented disables live in
  `pyproject.toml [tool.pylint]`.
- **Never silence a rule to make a warning disappear.** Any disabled rule must be
  documented with *why it is unsuitable here* (only the per-def docstring rules
  are disabled today; module docstrings stay required).

## Commands

```bash
make test      # full unit + integration suite (python3 -m unittest discover -s tests)
make lint      # pylint review gate (score must be >= 9.0; needs `pip install pylint`)
make report    # run all matchers over the dataset, print + write out/
make validate  # load and validate the dataset only
make clean     # remove generated artefacts
```

Runtime is stdlib-only (no install/venv). `make lint` is the one exception — it
needs the dev-only `pylint`.

## The agentic review & evolution system

Three workflows, all graded against the same two authorities — the
**requirements** (`.claude/docs/requirements.md`: is the brief met?) and the
**rulebook** (`.claude/skills/codebase-review/SKILL.md`: is the code good?).
Update criteria/rules there, never in scattered places.

- **`/review-codebase [scope]`** — one-shot review. Dispatches four reviewer
  subagents in parallel, consolidates one report (led by the pylint score and
  the requirements-compliance table), then **asks which findings to fix before
  changing any code**; after approval it fixes and re-runs `make lint` +
  `make test`. Verdicts: `SHIP` / `FIX FIRST` / `DISCUSS`.
  - `domain-safety-reviewer` — KYC precision / false-positive invariants
  - `standards-reviewer` — pylint ≥ 9.0 gate, PEP 8, zero-dep guarantee, idioms
  - `tests-docs-reviewer` — Test Enforcement Map, test integrity, metric truth
  - `requirements-reviewer` — brief compliance (R1–R5 / C1–C5 / N1–N4 / S1–S3)
- **`/evolve [focus]`** — the self-evolution loop
  (`.claude/skills/self-evolve/SKILL.md`): review → report → root-cause →
  **ask** → fix → verify → log (`.claude/docs/evolution-log.md`) → **ask to
  repeat**, converging on the requirements as its fitness function. Human gates
  before fixing and before repeating; anti-degeneration rails (no metric gaming,
  monotonicity, stuck detection) outrank convergence.
- **`/generate-tests [scope]`** — senior-engineer test design
  (`.claude/skills/test-generation/SKILL.md`): dimension grid (contracts,
  degenerates, normalization, R2 families, adversarial negatives, error
  boundaries), prioritized by false-positive risk, placed per the Test
  Enforcement Map, plan approved by the user before any test is written.

When making changes yourself, self-check against the invariants above before
declaring done; run `make lint` and `make test` (and `make report` if numbers
may have moved).
