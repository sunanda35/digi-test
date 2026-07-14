---
name: codebase-review
description: The namematch review rulebook — the project's custom rules, severity scale, and finding format for reviewing the name-matching KYC codebase. Load this before reviewing any change or the whole codebase, and whenever running /review-codebase, /evolve, or a reviewer subagent.
user-invocable: false
---

# namematch codebase review rulebook

The single source of truth for how this project is reviewed. Every reviewer
(human or agent) grades against these rules and reports in this format. If a
rule and the code disagree, that is a finding — do not "fix" the rule silently.

## Context you must hold

This is a **KYC name-matching** library: given two clean name *strings*, decide
if they refer to the same person, tuned for Indian identity-document noise.
- **A false positive (two different people accepted as one) is a security
  failure.** A false negative (same person sent to human review) is recoverable
  friction. The whole design is precision-weighted (**F0.5**, precision ×2).
- **Zero runtime dependencies, by design.** Python ≥ 3.9 standard library only.
- Read `.claude/docs/requirements.md` — the brief transcribed as stable IDs
  (R1–R5, C1–C5, N1–N4, S1–S3) — before judging a design choice "wrong": most
  surprising choices trace to a requirement, and approved deviations are listed
  in its **Decision records** section. That file is the only spec authority.

## Requirements compliance (source of truth: `.claude/docs/requirements.md`)

Two questions are reviewed and kept separate: **"is the code good?"** (the
invariants + standards below) and **"does the submission satisfy the brief?"**
The brief lives in `.claude/docs/requirements.md`; the `requirements-reviewer`
grades every ID as MET / PARTIAL / MISSING with evidence.

- A **missing mandatory deliverable** (any R/C item, or N1 run-instructions) is
  **Critical** — the submission does not meet the brief.
- A **partial or weakly-evidenced** deliverable, or a missing N2–N4, is **Major**.
- **S3** is where the two questions meet: the brief assumes a **runtime-only
  reviewer**, which is the *origin* of invariant 1 (zero runtime dependency).
  A new runtime dependency breaks both the invariant and the brief.

## The invariants (breaking one = Critical unless an internal invariant change is
explicitly approved and recorded in requirements.md)

Decision records can clarify or change project-owned invariants. They cannot
waive, weaken, or redefine the external R/C/N/S acceptance criteria; an unmet
brief criterion remains a requirements finding regardless of any decision note.

1. **No runtime dependency.** Nothing added to `pyproject.toml` `dependencies`;
   no third-party import in `namematch/`. Stdlib only. (Origin: the brief
   assumes a runtime-only reviewer — requirements.md **S3**.)
2. **The look-alike trap stays shut.** Sibling names one char apart
   (`Rajesh Kumar` / `Ramesh Kumar`) must NOT match under token, phonetic, or
   hybrid matchers. Character-level matchers are *documented* to fail this — that
   is expected, not a bug.
3. **Bare surname never matches a full name** (`Kumar` vs `Suresh Kumar`).
4. **Married-name ceiling is honest.** String-only matchers cannot separate a
   maiden/married-surname change from two different people with the same given
   name. Don't add a "fix" that pretends to; that reintroduces false positives.
5. **Determinism & purity.** Matchers/normalise/algorithms are pure functions of
   their inputs: no I/O, no clocks, no randomness, no global mutable state.
6. **Scores bounded [0.0, 1.0]; identical valid normalized input scores 1.0.**
   Inputs without semantic alphabetic name content are invalid and score 0.0,
   even when both sides collapse to the same empty token sequence.
7. **Documented numbers stay true.** If code changes shift a metric quoted in
   the repo's docs — `README.md` and the C5 notes deliverable (e.g. hybrid
   F0.5 = 0.909, production band = zero false approvals, Jaro-Winkler makes
   26 FPs) — the
   quoting docs are updated in the same change.

## Convention rules (deviation = Major or Minor)

- `from __future__ import annotations` at the top of every module.
- Public surface declared in `__all__`; helpers are `_underscore`-prefixed.
- Data holders are `@dataclass(frozen=True)`; interfaces are `Protocol`.
- Comments explain **why** (the domain reason), not what — match the existing
  density. A non-obvious threshold or branch without a rationale comment is a
  finding.
- Dataset loading stays **strictly validated** with `path:line` error messages;
  never silently skip a bad row.
- Tests are stdlib `unittest`, behavioural, and named for the *phenomenon* they
  lock (order independence, initial expansion, translit blind spot, …). New
  matcher behaviour needs a test that pins its distinguishing outcome.

## Python standards (PEP 8 + house discipline)

Graded as Major/Minor unless they hide a correctness problem.

- **PEP 8**: naming (`snake_case` funcs/vars, `CapWords` classes, `UPPER` consts),
  spacing, import order/grouping (stdlib → local, no unused, no wildcard), and
  line-length / nesting discipline. Keep nesting shallow — deep indentation is a
  refactor smell.
- **Small functions.** One job each; if a function needs a paragraph to explain
  or trips pylint's `too-many-*` checks, that is a finding to raise (not silence).
- **Typed where useful.** Public signatures and data holders are annotated;
  don't over-annotate obvious locals.
- **Comment discipline.** Comments/docstrings only for **non-obvious decisions or
  product-risk trade-offs** — not narration of what the code plainly does. A
  comment restating the code is a finding; a silent non-obvious threshold is too.

## Lint gate (pylint)

A hard gate, not advisory. The review **fails** (verdict `FIX FIRST`) if it is not met.

- **Score ≥ 9.0**, run over all three targets in one invocation:
  `python3 -m pylint namematch tests run.py` (or `make lint`). The gate is also
  enforced mechanically by `fail-under = 9.0` in `pyproject.toml`.
- **Never silence a rule just to make a warning disappear.** Do not add inline
  `# pylint: disable=...`, rename to dodge a check, or add names to `good-names`
  purely to raise the score.
- **A disabled rule must be documented** where it is disabled (in
  `pyproject.toml [tool.pylint]`) with *why it is unsuitable for this codebase*.
  Only `missing-class-docstring` / `missing-function-docstring` are disabled
  today (see the pyproject comment: our standard is names + inline why-comments,
  not per-def docstrings). Module docstrings stay required.
- Live findings that don't fail the gate (e.g. `too-many-locals`,
  `disallowed-name`, `unnecessary-lambda-assignment`) are **still reported** as
  Minor/Nit for a human to judge — they are intentionally left un-disabled.

## Test Enforcement Map

Each suite has a mandated remit. A missing mandated family is **Major** (the
guarantee is unproven); a mandated safety family that is *removed or weakened* is
**Critical**. To *add* coverage, follow
`.claude/skills/test-generation/SKILL.md`. Verify each file still covers its
remit:

- **`tests/test_algorithms.py`** — the Levenshtein, Jaro/Jaro-Winkler, and
  Soundex primitives: identity, symmetry, empty input, known reference values,
  and disjoint inputs.
- **`tests/test_normalize.py`** — transformations *and* non-transformations:
  casing, accents, punctuation, relational tokens, preserved meaningful text,
  and names that must NOT be treated as honorifics.
- **`tests/test_matchers.py`** — every matcher has an explicit safe-accept and
  safe-reject example, score contracts are checked, and known limitations are
  locked (look-alike trap, bare-surname guard, married-name ceiling).
- **`tests/test_evaluation.py`** — confusion-matrix math, precision, recall,
  F-scores, empty inputs, invalid-length errors, and threshold selection, each
  tested independently.
- **`tests/test_dataset.py`** — enforces the positive ratio (0.35–0.75), requires
  every hard-negative family, prevents the production band from auto-approving
  any labelled negative, and pins the hybrid matcher's documented false-positive
  baseline.

## Severity scale

- **Critical** — breaks an invariant above; a false-positive risk, a new
  dependency, non-determinism, or a docs/metric claim now false.
- **Major** — a convention broken in a way that will mislead or rot (missing
  validation, untested new behaviour, silent metric drift not yet asserted).
- **Minor** — style/comment/naming drift with no correctness impact.
- **Nit** — optional polish.

## Finding format (every reviewer emits exactly this)

```
[SEVERITY] path:line — one-line problem
  Why it matters: <tie to an invariant/rule number or domain reason>
  Suggest: <concrete change, or "confirm intended + record a Decision record in
  requirements.md">
```

Order findings Critical → Nit. If a dimension is clean, say so explicitly
("Domain-safety: no findings"). Never invent findings to fill space; a green
review is a valid result. End with a one-line **verdict**: `SHIP` (no Critical/
Major), `FIX FIRST` (any Critical/Major, **including a pylint score < 9.0 or a
missing mandated test family**), or `DISCUSS` (a deliberate invariant trade-off
that needs a human call).
