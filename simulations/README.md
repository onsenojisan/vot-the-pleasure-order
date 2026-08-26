# Amendment 2 simulation tools

Status: **method development only; no Amendment 2 verdict authorized**

This directory contains five different layers. They must not be treated as one
completed fitting engine:

1. registry, access and data-preflight validators;
2. the two-sided calibration-result summarizer;
3. a scalar synthetic VOT + R0–R6/S0 reference harness;
4. a scalar latent-state/VFE/EFE **P0 candidate engine**, stopped after failed
   C1 recovery;
5. exact target-specific latent-state VFE/EFE and locked-validation code —
   **not yet implemented**.

## Reference harness

`amendment2_reference_harness.py` now supplies the first executable comparison
loop. It:

- generates every registered VOT, R1, R2, S0 and R3–R6 scenario;
- keeps observed agent action `a_t` separate from external forcing `u_t`;
- applies one chronological 60/20/20 split within every person/arm;
- fits R0 baseline variants, R1–R6/S0 and the selected shared-fold VOT under
  the same ridge and policy-grid budget;
- reports held-out observation, action and joint log scores;
- reports fold-family separation independently from the D5 VOT-versus-best-
  rival absorption disposition;
- emits the CSV contract consumed by `calibrate_amendment2.py`;
- writes a full per-model audit when `--audit-output` is supplied.

Run a bounded smoke test:

```powershell
python simulations/amendment2_reference_harness.py `
  simulations/amendment2_scenarios.v0.json `
  --scenario r1_smooth_moderate_noise `
  --scenario vot_shared_fold_strong `
  --cases-cap 4 `
  --observations-cap 50 `
  --replicates 3 `
  --replicate-start 101 `
  --output reference_results.csv `
  --audit-output reference_audit.json
```

Summarize the provisional result contract:

```powershell
python simulations/calibrate_amendment2.py reference_results.csv `
  --output reference_summary.json
```

Do not use `--require-pass` to imply a ratified result. The current registry,
margin and acceptance targets are not locked.

## Scientific boundary

The reference harness is intentionally insufficient for P0. It uses:

- a scalar observed-state identity approximation rather than latent-state VFE;
- a one-step risk-only policy approximation rather than the full ambiguity,
  habit and multi-step EFE contract;
- the selected [shared-fold VOT development estimator](../VOT_SHARED_FOLD_ESTIMATOR_SPEC.md)
  with observed `y` substituted for latent-state inference;
- a ridge partial-pooling approximation for hierarchical R6 rather than a
  fitted hierarchical Bayesian model;
- a provisional zero score margin unless another calibration-only value is
  supplied explicitly.

Every CSV row therefore carries:

```text
harness_status=METHOD_DEVELOPMENT_ONLY
verdict_authorized=False
```

The next implementation step is to replace the reference approximations with
the exact frozen observation/state-inference and multi-step EFE models, then
calibrate the structure and D5 absorption rules before any independent locked
validation registry is opened.

The first all-scenario engineering baseline is recorded in
[`AMENDMENT2_REFERENCE_BENCHMARK_2026-08-26.md`](../AMENDMENT2_REFERENCE_BENCHMARK_2026-08-26.md).
At 20 development replicates per scenario, the reference harness recovered the
strong shared fold but failed every weak-fold scenario and frequently confused
S0 switching with a fold. Those are regression targets, not an Amendment 2
result.

## P0 latent-state candidate

`amendment2_p0_harness.py` implements the choices frozen in the
[`P0 Implementation Contract`](../AMENDMENT2_P0_IMPLEMENTATION_CONTRACT.md):

- scalar Gaussian latent-state inference by an extended-Kalman assumed-density
  filter;
- a Gaussian innovation/VFE approximation with separate process and
  observation noise;
- risk-plus-ambiguity EFE, empirical habit priors and horizons 1/3 for R3–R6;
- the one-step nuisance policy retained for VOT and non-active baselines;
- fitted Gaussian empirical-Bayes partial pooling for R4 and R6;
- the same chronological partitions and result-contract boundary as the
  reference harness.

Run a compact all-family smoke test:

```powershell
python simulations/amendment2_p0_harness.py `
  simulations/amendment2_scenarios.v0.json `
  --cases-cap 4 `
  --observations-cap 50 `
  --replicates 1 `
  --output p0_smoke.csv `
  --audit-output p0_smoke.audit.json
```

Every output remains `P0_CANDIDATE_NOT_CALIBRATED` and
`verdict_authorized=False`. The engine is a deterministic Gaussian development
implementation, not an exact-posterior claim, an operative 2B or a locked
validation instrument.

Version `0.1.1-p0-latent` restores the R6 mean-geometry constraints used by the
reference rule and passes 53 software tests. Its fresh-seed compact run still
failed S0 specificity, weak-fold sensitivity, strong-fold stability and D5
separation. It is therefore stopped at failed C1 before quantitative C2. See
the [P0 Candidate Diagnostic](../AMENDMENT2_P0_CANDIDATE_DIAGNOSTIC_2026-08-26.md).

## Tests

```powershell
python -m unittest discover -s simulations -p 'test_*.py'
```
