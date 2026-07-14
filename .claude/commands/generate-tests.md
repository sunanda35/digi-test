---
description: Generate senior-engineer-grade test cases for namematch — edge cases, error boundaries, contracts, adversarial negatives — per the test-generation skill and the requirements.
argument-hint: "[optional scope: a module, a matcher, a phenomenon family, or blank for a full-coverage pass]"
---

Generate test cases for this codebase by following
`.claude/skills/test-generation/SKILL.md` exactly (load it first).

**Scope:** $ARGUMENTS
If empty, run a full-coverage pass: inventory existing tests against the
skill's dimension grid and target every gap. If a scope is named, enumerate the
grid for that scope only.

Follow the skill's process strictly — in particular:
1. Inventory current tests, map against the dimension grid, find gaps.
2. Enumerate concrete cases, prioritized by KYC risk (false-positive-creating
   regressions first).
3. **Present the plan as a table and ask which tests to write. Do not write any
   test before approval.**
4. Write approved tests in the files the Test Enforcement Map mandates,
   matching existing style.
5. Verify with `make test` and `make lint`; update any doc that quotes the test
   count in the same change.
