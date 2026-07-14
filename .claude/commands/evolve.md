---
description: Run the requirements-driven self-evolution loop — review, root-cause, ask, fix, verify, log, repeat — until the codebase satisfies .claude/docs/requirements.md.
argument-hint: "[optional: a focus area for this generation, or blank for the full loop]"
---

Run one generation of the self-evolution loop by following
`.claude/skills/self-evolve/SKILL.md` exactly (load it first).

**Focus:** $ARGUMENTS
If empty, the generation covers the whole codebase against the full fitness
function. If a focus is named, weight the ANALYZE/FIX phases toward it — but the
REVIEW phase always runs complete, and the fitness function never narrows.

Non-negotiables from the skill:
- The fitness function is `.claude/docs/requirements.md` + the rulebook verdict.
  Never soften it to converge; spec changes only via approved Decision records.
- Two human gates per generation: **ask before fixing** (step 4) and **ask
  before repeating** (step 8). Never proceed through either without an explicit
  answer.
- Read and append `.claude/docs/evolution-log.md` every generation.
- Anti-degeneration rails apply: no metric gaming, monotonicity, stuck
  detection, scope discipline.
