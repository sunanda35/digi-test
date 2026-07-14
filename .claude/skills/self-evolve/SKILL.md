---
name: self-evolve
description: The requirements-driven self-evolution loop for namematch — review everything, report, root-cause the issues, ask the user, fix properly, verify, log, and ask to repeat — until the codebase fully satisfies .claude/docs/requirements.md and the review rulebook. Use when the user wants the system to iteratively improve itself toward the brief.
user-invocable: false
---

# Self-evolution loop — namematch

An iterative improve-verify loop with a fixed fitness function and a human gate
at every decision. The system converges toward the brief; it never redefines the
brief to declare victory.

## The fitness function (what "done" means)

Convergence is reached when **all** of the following hold at once:

1. Every mandatory ID in `.claude/docs/requirements.md` (R1–R5, C1–C5, N1) is
   **MET** — as graded by the `requirements-reviewer`, with evidence.
2. The consolidated review verdict is **SHIP** (no Critical or Major findings in
   any dimension).
3. `make lint` ≥ 9.0 and `make test` fully green.
4. Every metric number quoted in the repo's docs matches live `make report`
   output.

`requirements.md` is the only fitness authority. An external criterion may be
corrected only when evidence from the original brief proves it was transcribed
incorrectly; it may never be weakened to fit the implementation. Project-owned
invariants may be changed through an explicit user-approved **Decision record**,
but such a record never changes MET / PARTIAL / MISSING grading for the brief.

## One generation

### 1. REVIEW
Run the full review exactly as `/review-codebase` does: dispatch
`domain-safety-reviewer`, `standards-reviewer`, `tests-docs-reviewer`, and
`requirements-reviewer` **in parallel** over the whole codebase, each against
the rulebook (`.claude/skills/codebase-review/SKILL.md`).

### 2. REPORT
Consolidate into one report: pylint score + gate status, the requirements
compliance table (ID → MET/PARTIAL/MISSING), findings Critical → Nit
(de-duplicated, highest severity kept), clean dimensions stated, one verdict.

### 3. ANALYZE (root cause, not symptoms)
For the findings, do genuine diagnosis before proposing anything:
- **Cluster** findings that share a mechanism (e.g. three stale doc numbers are
  one cause: a metric moved).
- For each cluster ask **"what single underlying cause explains all of these?"**
  — keep asking *why* until the answer is a design decision, a missing
  guard, or a wrong assumption, not a line of code.
- For each root cause, design the **minimal fix at the cause**, then run an
  **impact check**: could this fix break an invariant, weaken a safety test,
  shift a documented metric, or regress another requirement ID? Say so
  explicitly.
- If a finding's proper fix requires new coverage, plan the tests via
  `.claude/skills/test-generation/SKILL.md` as part of the same fix.

### 4. ASK (human gate — never skip)
Present the analysis: clusters, root causes, proposed fixes with impact notes,
and an effort/risk estimate per fix. Ask the user which to apply
(all / Critical+Major only / a named subset / none). **No code changes before
an explicit answer.**

### 5. FIX
Apply only the approved fixes, smallest change at the root cause:
- Honour every invariant and the no-silencing lint rule — never disable a
  check, delete a test, or loosen an assertion to make a fix pass.
- New behaviour gets a pinning test (test-generation skill) in the same change.
- If a metric or count moves, update the quoting docs in the same change.
- No unrelated changes smuggled in.

### 6. VERIFY
Run `make lint`, `make test`, and `make report`. Confirm each fixed finding is
actually gone (re-check the specific claim, don't assume). If verification
fails, fix forward within this generation or revert that change — never leave
the tree red between generations.

### 7. LOG
Append one entry to `.claude/docs/evolution-log.md` (create it on first use):
generation number, date, verdict before → after, findings fixed (with IDs),
findings deferred, pylint score, test count, and any Decision records added.
The log is the loop's memory — read it at the start of every generation.

### 8. ASK REPEAT (human gate)
Report the delta: what improved, what remains, whether the loop is converging.
Then ask the user: **run another generation, or stop?**
- If the fitness function is fully satisfied, say so and recommend stopping —
  declare convergence rather than inventing work.
- Never start the next generation without an explicit yes.

## Anti-degeneration rails

These outrank convergence. A loop that cheats its fitness function is worse
than no loop:

- **No metric gaming.** Silencing a lint rule, weakening/deleting a safety
  test, or softening a requirement to reach "green" is itself a Critical
  finding for the next generation.
- **Monotonicity check.** A generation must not end with more Critical findings
  than it started with. If it would, revert its changes and report why.
- **Stuck detection.** If the same root cause survives two consecutive
  generations' approved fixes, stop retrying: escalate it to the user as
  `DISCUSS` with the history of attempts — the loop's model of the problem is
  wrong, and a human needs to reframe it.
- **Scope discipline.** Only approved findings are fixed; anything else
  discovered mid-fix goes into the next generation's REVIEW, not this FIX.
- **Spec integrity.** External R/C/N/S criteria are immutable except for a
  correction proven against the original brief; project deviations remain
  findings. Internal invariant changes need explicit user approval and a dated,
  reasoned Decision record.
