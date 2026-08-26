# Amendment 2 Reference Harness — Engineering Benchmark (2026-08-26)

Status: **calibration-only engineering baseline; not P0, P1, P4 or locked validation**
Harness commit: `d3e0aca15e7741ef5ea28977eed09ba3e6281fe1`
Harness status in every row: `METHOD_DEVELOPMENT_ONLY`
Amendment 2 verdict authorized: **no**

## Purpose

This benchmark records the behavior of the scalar observed-state reference
harness before the latent-state/VFE/EFE P0 engine replaces its approximations.
It is a regression baseline and failure inventory, not a power estimate.

The run used every registered development scenario at its declared case and
observation counts, `20` replicates per scenario, the provisional zero margin,
and the existing un-locked scenario seeds:

```powershell
python simulations/amendment2_reference_harness.py `
  simulations/amendment2_scenarios.v0.json `
  --replicates 20 `
  --output simulations/reference_benchmark_r20.csv `
  --audit-output simulations/reference_benchmark_r20.audit.json
```

The result file was summarized with `calibrate_amendment2.py`, but the candidate
acceptance targets were not ratified or used to authorize a pass.

## Structure Dispositions

| Scenario | Truth | Correct | Opposite error | Tie / other | Median fold-minus-non-fold ELPD |
|---|---:|---:|---:|---:|---:|
| `r1_smooth_moderate_noise` | non-fold | 20/20 | 0/20 | 0/20 | -0.044822 |
| `r2_forced_jump_high_noise` | non-fold | 20/20 | 0/20 | 0/20 | -0.429537 |
| `s0_switching_no_bifurcation` | non-fold | 3/20 | **9/20 false-fold** | 8/20 | +0.007684 |
| `r3_independent_person_arm` | non-fold | 12/20 | 0/20 | 8/20 | -0.002367 |
| `r4_hierarchical_partial_pool` | non-fold | 13/20 | 0/20 | 7/20 | -0.004145 |
| `r5_shared_decline_recovery` | non-fold | 20/20 | 0/20 | 0/20 | -0.017995 |
| `vot_shared_fold_strong` | fold | 20/20 | 0/20 | 0/20 | +0.021008 |
| `vot_shared_fold_weak_narrow` | fold | **0/20** | 10/20 false-non-fold | 10/20 | -0.000508 |
| `r6_fold_strong` | fold | 16/20 | 4/20 false-non-fold | 0/20 | +0.014615 |
| `r6_fold_weak_narrow` | fold | **0/20** | 14/20 false-non-fold | 6/20 | -0.004409 |

## D5 Reference Dispositions

The strong heterogeneous R6 truth produced:

- `ABSORBED_BY_RIVAL`: 8/20;
- `VOT_PREFERRED_REFERENCE`: 7/20;
- `NO_VOT_STRUCTURE_PASS`: 5/20.

Its median VOT-minus-best-rival joint ELPD was `-0.048559`, but the unstable
three-way disposition shows that the reference approximation is not adequate
for a D5 conclusion. The weak R6 truth produced no structure pass at all.

## Engineering Verdict

The reference harness succeeds at the easy ends of the grid: smooth and jump
non-folds, shared linear recovery, and a strong globally shared VOT fold. It
fails at both load-bearing boundaries:

1. **specificity:** non-bifurcation state switching is frequently called a
   fold;
2. **sensitivity:** weak/narrow VOT and R6 folds are never recovered.

The result is therefore a useful **failed calibration baseline**. It cannot be
rescued by choosing a non-zero margin: a positive margin may reduce S0
false-folds, but would further reduce weak-fold sensitivity. The next engine
must improve model and state inference rather than tune a verdict threshold
against these results.

## Forward Rule

The files from this run remain development artifacts. They may be used to:

- regression-test the generators, splits and output contract;
- identify S0-versus-fold and weak-fold recovery as primary P0/P1 tests;
- compare the latent-state engine against a fixed observed-state baseline.

They may not be used to ratify a margin, populate Amendment 2B, open locked
validation, justify participant recruitment, or support/downgrade VOT.
