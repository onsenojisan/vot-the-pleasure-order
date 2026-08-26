# Amendment 2 P0/P1 — Calibration And Stop-Rule Ledger

Status: **development rule; candidate thresholds remain unratified**
Date: 2026-08-26

## Purpose

This ledger prevents the P0 engine from becoming an open-ended rescue project.
It separates software completion, debugging calibration, full-size synthetic
recovery, margin selection and independent locked validation.

No stage in this file authorizes participant recruitment, controlled-data
access, target-specific 2B completion or an Amendment 2 verdict.

## Stages

| Stage | Data | Permitted use | Exit condition |
|---|---|---|---|
| C0 software | deterministic unit/smoke fixtures | code correctness only | every required model runs or fails explicitly; audit and boundary tests pass |
| C1 compact development | known, re-used open development seeds; capped cases/observations | find gross generator, inference and score defects | all families exercised; failures named, not tuned away by verdict wording |
| C2 full-size development | open calibration scenarios and seeds | revise inference/model implementation | stable two-sided recovery under the declared full-size registry |
| C3 rule calibration | a separate calibration seed registry | choose proper score, complexity treatment and meaningful tie/win margin | one frozen rule and sensitivity set selected |
| C4 locked validation | independently committed, previously unopened seeds | one permitted validation run | every ratified scenario-level target passes, or the version fails |

C4 is not open. The current scenario registry states
`registry_ready_for_locked_validation=false`.

## Current Failure Inventory

### Observed-state reference baseline

The 20-replicate engineering benchmark failed at:

- **S0 specificity:** 9/20 non-bifurcation switching replicates were called
  `FOLD`;
- **weak VOT sensitivity:** 0/20 weak/narrow VOT folds were recovered;
- **weak R6 sensitivity:** 0/20 weak/narrow R6 folds were recovered;
- **R6 D5 stability:** strong R6 truth split among rival absorption, VOT
  preference and no VOT structure pass.

The baseline therefore fails C2. A non-zero margin cannot fix both sensitivity
and specificity because the weak-fold and S0 score-gap distributions overlap.

### Latent-state P0 candidate

The first compact three-replicate all-family run produced:

- S0 switching: 3/3 `NO_FOLD`;
- strong shared VOT fold: 3/3 `FOLD`, but VOT was absorbed by R6 in 2/3;
- weak shared VOT fold: 0/3 `FOLD`;
- strong R6 fold: 1/3 `FOLD`;
- weak R6 fold: 0/3 `FOLD`;
- R1–R5 non-folds: no false-folds, with two ties across R4/R5.

The candidate therefore fixes the compact S0 error while failing fold
sensitivity and stable VOT-versus-R6 recovery. This is C1 information only. It
does not establish improvement until a revised version and full-size recovery
runs agree.

### Corrected latent-state P0 candidate (`0.1.1`)

Inspection found one rule inconsistency: P0's R6 admissibility check omitted
the reference rule's pooled mean-linear and mean-cubic sign constraints. The
corrective version restored those constraints without changing generators,
truth labels, scores, grids or the zero development margin, and passed all 53
software tests.

A fresh compact run on replicate indices 101–103 still produced one S0
false-fold, zero of three recoveries for each weak/narrow fold family, only two
of three strong VOT recoveries and one of three strong R6 recoveries. D5 also
remained unstable. The detailed result and the non-quantitative pre-fix
full-size warning run are recorded in the
[P0 Candidate Diagnostic](AMENDMENT2_P0_CANDIDATE_DIAGNOSTIC_2026-08-26.md).

The corrected candidate therefore fails C1 two-sided recovery and is stopped
before quantitative C2. C0 software completion does not clear P0.

## Required Two-Sided Recovery

Before C2 may be called complete, the same frozen decision rule must recover:

1. VOT strong and weak/narrow shared-fold truths as fold structure;
2. R6 strong and weak/narrow heterogeneous-fold truths as fold structure;
3. R1 smooth, R2 jump, S0 switching and R3–R5 active-inference truths as
   non-fold or a predeclared inconclusive outcome, never a favorable VOT pass;
4. VOT-versus-R6 identity: VOT truth must be distinguishable from the stronger
   hierarchical R6 truth often enough to make D5 adjudicable;
5. all required rival fits without privileged restarts or post-result grids.

The provisional `0.80` lower-95% power floor, `0.05` upper-95% opposite-error
ceiling and `0.01` worst-case MCSE ceiling remain candidate C3 targets. They
are not ratified by this ledger.

## Redesign Discipline

Every material change after viewing C1/C2 results must:

- increment the engine or scenario version;
- state which named failure it addresses;
- leave the failed result in the ledger;
- use a fresh calibration seed set for the next quantitative comparison;
- keep VOT, R0–R6 and S0 under the same information and budget contract;
- avoid changing the target truth label or disposition to turn a failure into a
  success.

Before C3 begins, the author must set an explicit maximum number of further
material redesign versions. Exceeding that maximum closes the current
distinctiveness route rather than opening another calibration set.

For the current development cycle, the single post-result corrective version
was `0.1.1`; that allowance is consumed. Any renewed redesign requires a new
prospective cap and a separately committed calibration-seed registry.

## Stop And Reclassification Rule

The empirical distinctiveness route stops for the current model family if any
of the following persists through the predeclared redesign allowance:

- weak/narrow folds cannot be recovered at a practically collectable design;
- S0 or another required non-fold family breaches the ratified false-fold
  ceiling;
- R6 ties or beats VOT under conditions where the design was supposed to
  identify the globally shared VOT restriction;
- required action, preference or hierarchy fields remain materially
  unidentified;
- the required observation count, forcing range or participant burden is not
  ethically or institutionally feasible.

Stopping this route does not erase the philosophy or the methodological safety
framework. It reclassifies VOT's empirical status as synthesis/redescription
rather than a distinct validated theory.

## Continuation Rule

Only a C4 pass permits the project to seek a concrete target for an operative
2B. Even then, S1 structure alone is insufficient: P3 external alignment and
D5 rival separation remain separate required evidence units under the
[Core Claim Test Contract](CORE_CLAIM_TEST_CONTRACT.md).
