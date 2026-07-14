# Evolution log

## Generation 1 — 2026-07-14

- **Verdict:** `FIX FIRST` → `SHIP`
- **Requirements:** all R1–R5, C1–C5, and N1 mandatory deliverables remain MET
- **Pylint:** 9.99/10 → 9.99/10
- **Tests:** 61 → 90, all passing
- **Dataset:** 147 → 148 pairs; added `n056` to expose ambiguous initial
  expansion rather than hiding it outside the evaluation data
- **Production band:** 6 false approvals → 0 on the labelled dataset; ambiguous
  initials, hybrid phonetic collisions, and married-name shapes now go to review
- **Headline metric:** hybrid F0.5 0.917 → 0.909 after adding the harder negative;
  the recommendation remains hybrid with a separate precision-first band

### Findings fixed

- **G1-A — Unsafe production approval:** removed hybrid similarity as automatic
  approval evidence, required token score 1.0, made the reject edge strict, and
  pinned zero labelled false approvals plus married-name review routing.
- **G1-B — Invalid semantic inputs and identity contract:** honorific-only,
  punctuation-only, and numeric-only names now score 0.0 and fail dataset
  validation; identical valid names containing non-phonetic tokens score 1.0.
- **G1-C — False metric/documentation claims:** made F-beta weighting labels
  beta-aware; corrected dataset, matcher, failure-family, married-name, banding,
  and recommendation claims across README, NOTES, CLAUDE, and reviewer guidance.
- **G1-D — Test Enforcement Map gaps:** added independent metric tests, complete
  matcher contracts, degenerate/adversarial inputs, algorithm anchors, genuine
  ExactMatcher rejection, strict dataset error paths, production-band safety,
  and an unambiguous honorific-look-alike test. Corrected the test-generation
  skill's invariant reference and contradictory `Kumari` example.

### Deferred findings

The user approved Critical and Major findings only. These pre-existing Minor
standards findings remain for a later generation:

- `namematch/evaluation.py:43` — pylint R0902, eight `Metrics` attributes.
- `run.py:1` — missing the house `from __future__ import annotations` header.
- `tests/test_*.py:1` — test modules omit the same house header.
- `namematch/matchers.py:46` — default-threshold selection rationale is not
  adjacent to the constants.

### Decision records

- Added the approved invariant 6 clarification: the identical-input score
  contract applies only to inputs containing semantic alphabetic name content.

## Generation 2 — 2026-07-14

- **Verdict:** `FIX FIRST` → `SHIP`
- **Requirements:** all R1–R5, C1–C5, N1–N4, and S1–S3 are MET
- **Pylint:** 9.99/10 → 10.00/10
- **Tests:** 90 → 101, all passing
- **Dataset:** 148 → 150 pairs; added two labelled honorific-collision negatives
  covering singleton, multi-token, and order-swapped `Sri` ambiguity
- **Production band:** remains at 0 false approvals; 26 auto-approve, 110 human
  review, and 14 auto-reject decisions over the 150 labelled pairs
- **Headline metric:** hybrid remains the deterministic winner at F0.5 0.909
  (precision 0.920, recall 0.870, 7 FP, 12 FN)

### Findings fixed

- **G2-A — Asymmetric token assignment:** replaced greedy first-token matching
  with exact maximum-weight one-to-one assignment and pinned equal scores and
  predictions in both input directions.
- **G2-B — Unsafe honorific collapse:** ambiguous `Sri`-as-name removal now
  produces review evidence across token counts and token orders, while identical
  valid names and unambiguous `Smt` removal retain their prior behavior.
- **G2-C — Test Enforcement Map gaps:** added relational-token coverage,
  single-token and bare-initial identities, one-sided invalid dataset rows,
  every production-band branch, dataset band reachability, and beta-1 report
  regression coverage.
- **G2-D — Reporting and Python standards:** removed duplicate F1 columns for
  beta 1, derived `Metrics.accuracy`, added house future imports, documented
  threshold rationale, and replaced narrating docstrings.
- **G2-E — Workflow governance:** made the external acceptance criteria
  explicitly non-waivable, defined complete diff/staged/unstaged review scopes,
  hid reference skills from the slash menu, aligned invariant wording, and
  narrowed local command permissions.

### Deferred findings

None.

### Decision records

None added.
