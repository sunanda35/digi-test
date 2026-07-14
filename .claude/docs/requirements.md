# Requirements — Name Matching Across Identity Documents

Authoritative acceptance criteria for this codebase, transcribed from the
**Pre-Interview Coding Exercise** brief (Digio). This file is the single source
of truth for *what the system must satisfy*: the review system grades against
these IDs, and the self-evolution loop uses them as its fitness function.
Requirement IDs are stable — cite them in findings, fixes, and decisions.

## Context

Digio verifies identity by matching information extracted from Proof-of-Identity
/ Proof-of-Address documents (PAN, Aadhaar, Passport, Voter ID, Driving License,
utility bills, bank statements). Core sub-problem: **the same person's name often
appears differently across two documents**, and the system must decide whether
two name *strings* refer to the same person. This exercise builds and evaluates
that decision logic.

- **In scope:** the string-to-string same-person decision and its evaluation.
- **Out of scope (S-OOS):** OCR, image processing, text extraction. Names are
  assumed already extracted cleanly as strings — start from text, not the image.

## Mandatory deliverables (the Task)

**R1 — At least three different name-matching approaches.** Libraries or
from-scratch is the author's choice, **but the choice must be justified** in the
submission notes.

**R2 — An own-generated dataset of 100+ labelled name pairs**, each labelled
`match` or `non_match`. This is the most-weighted part of the exercise. It must
reflect "noisy but same person" in Indian KYC documents and must include
**deceptively-close genuine non-matches** (negative data), not just easy cases.
Seed categories the dataset must cover (non-exhaustive; the author should add
more):
- **R2.a** Initials vs. expanded names (`S. Kumar` vs `Suresh Kumar`).
- **R2.b** Surname-first vs. given-name-first ordering (common in some state ID
  formats).
- **R2.c** Transliteration variants with multiple valid spellings
  (`Mohammed` / `Mohammad` / `Muhammad`).
- **R2.d** Missing, abbreviated, or reordered middle names / father's-name /
  husband's-name conventions.
- **R2.e** Honorifics and suffixes (`Smt.`, `Shri`, `Kumari`, `Jr.`).
- **R2.f** Genuine non-matches that are deceptively close — siblings, common
  surnames, near-duplicate names (the negative test data).

**R3 — Run all implemented algorithms against the full dataset and report results
so someone else can verify the conclusion** — not just a single final number.

**R4 — Define own evaluation metric(s) and justify why it is right for this use
case.** Specifically reason about what a **false positive vs. a false negative**
means in identity verification, and whether they should be weighted equally.

**R5 — A clear, deterministic recommendation:** given the data and metric, which
algorithm (or combination) to ship, and why. "It depends" is acceptable *only*
if it specifies on what it depends and how the decision would be made in
production.

## Submission checklist

- **C1** — Source code for **at least three** matching implementations. *(=R1)*
- **C2** — The generated dataset (100+ labelled pairs) as a file, with a brief
  note on **how/why** it was constructed. *(=R2)*
- **C3** — A **runnable test suite** that executes all algorithms against the full
  dataset and outputs a comparison. *(=R3)*
- **C4** — A **results table** (algorithm vs. chosen metric(s)) and the final
  recommendation. *(=R3, R5)*
- **C5** — A short notes file (bullets fine) containing N1–N4 below.

## Notes-file required content

- **N1 — Run instructions:** clear, specific, exact commands, in order, from a
  **clean checkout** — environment setup / dependency install, how to
  (re)generate the dataset, how to run the test suite, where to find the output.
  Assume the reviewer has **only the language runtime installed and nothing
  else**; a missing or ambiguous step will not be guessed.
- **N2 — Why the chosen metric(s)?**
- **N3 — The one edge case in the dataset the author is proudest of catching, and
  which algorithm(s) failed it.**
- **N4 — If given another day, what to build or fix next.**

## Scope constraints

- **S1 — No UI required.** A CLI script or test-runner output is sufficient.
- **S2 — Not production-grade in two hours.** The bar is clear thinking, clean
  code, and an honest, well-reasoned conclusion. If time runs out, a smaller but
  complete and well-tested implementation beats a larger untested one — and the
  notes should state what was **deliberately cut**.
- **S3 — Runtime-only reviewer.** The reviewer has *only the language runtime*
  installed. This is the origin of the codebase's zero-runtime-dependency
  invariant: from a clean checkout with just Python, everything in C1–C4 must run
  with no install step. *(Dev-only lint tooling is the sole documented exception
  and is never required to run the deliverables.)*

## Decision records

Approved changes to project-owned invariants and other internal design decisions
are recorded here — never applied silently. External R/C/N/S acceptance criteria
remain immutable: a project decision can explain a deviation but cannot waive it
or change its MET / PARTIAL / MISSING grade. Each entry records the date, affected
ID or invariant, change, reason, and approver. The self-evolution loop appends
only after explicit user approval.

- **2026-07-14 — invariant 6 clarification (approved by the user):** the
  identical-input score contract applies only when normalization leaves semantic
  alphabetic name content. Honorific-only, punctuation-only, and numeric-only
  inputs are invalid and must score 0.0 rather than matching each other. This
  closes a false-positive path without changing R1–R5 or C1–C5.
