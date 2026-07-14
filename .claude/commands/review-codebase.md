---
description: Run the agentic namematch review over the codebase (or a scope you name) using the four reviewer subagents, the shared rulebook, and the requirements acceptance criteria.
argument-hint: "[optional scope: a path, 'diff', a commit/PR, or blank for whole codebase]"
---

Run a full agentic review of this KYC name-matching codebase.

**Scope:** $ARGUMENTS
If empty, review the whole codebase. If it names a path, commit, or PR, restrict
the review to that change set. For working-tree scopes, never rely on plain
`git diff`, which omits staged and untracked work:
- `diff`: inspect `git status --short`, `git diff HEAD`, and every relevant
  untracked file.
- `staged`: inspect `git status --short` and `git diff --cached`.
- `unstaged`: inspect `git status --short`, `git diff`, and every relevant
  untracked file.

## Process

1. Load the rulebook `.claude/skills/codebase-review/SKILL.md` yourself first so
   you can consolidate against it. Determine the file set in scope.

2. Dispatch the four reviewer subagents **in parallel**, each over the scope
   above, each told to follow the rulebook's finding format:
   - `domain-safety-reviewer` — KYC precision / false-positive invariants
   - `standards-reviewer` — pylint >=9.0 gate, PEP 8, zero-dep guarantee, idioms
   - `tests-docs-reviewer` — Test Enforcement Map, test integrity, metric truth
   - `requirements-reviewer` — compliance with the brief
     (`.claude/docs/requirements.md`: R1-R5, C1-C5, N1-N4, S1-S3)
   Each starts cold by design; give each the exact scope and the paths that
   matter for its dimension. The gates (pylint score, Test Enforcement Map) and
   the requirements check run over the whole package/submission even when the
   scope is a diff — a change can break a gate or a deliverable elsewhere.

3. Consolidate their findings into one report:
   - De-duplicate overlaps (keep the highest severity).
   - Group Critical → Major → Minor → Nit, each finding in the rulebook format
     with `path:line`. Lead with the **pylint score** + gate status and the
     **requirements-compliance** summary (mandatory deliverables MET / not).
   - State each dimension that came back clean explicitly.
   - End with one overall **verdict**: `SHIP`, `FIX FIRST`, or `DISCUSS` (per the
     rulebook). `FIX FIRST` if any subagent returned a Critical or Major,
     including a pylint score < 9.0 or a missing mandated test family.

4. **Then apply the review → ask → fix workflow — do not fix anything yet:**
   - If the verdict is `SHIP` with no findings, stop and say so.
   - Otherwise, present the report and **ask the user which findings to fix**
     (offer: all Critical+Major, everything, a specific subset, or nothing).
     Wait for their answer — do not touch code before it.
   - On approval, fix **only** the chosen findings, honouring every invariant and
     the no-silencing lint rule (never disable a check to make a fix pass). Do
     not smuggle in unrelated changes.
   - After fixing, **re-verify**: run `make lint` and `make test` (and
     `make report` if a metric could have moved), and report the new pylint score
     and test result so the user sees the gate is green. Update any doc numbers
     the fix changed, per invariant 7.
   - For a `DISCUSS` item (a deliberate invariant trade-off), surface it for a
     human decision rather than resolving it yourself.
