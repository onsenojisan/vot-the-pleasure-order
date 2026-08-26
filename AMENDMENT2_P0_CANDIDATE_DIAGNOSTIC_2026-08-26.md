# Amendment 2 P0 Candidate Diagnostic

Status: **failed C1 recovery candidate; not C2 evidence**

Date: 2026-08-26

Engine: `0.1.1-p0-latent`

Verdict boundary: `P0_CANDIDATE_NOT_CALIBRATED`; `verdict_authorized=False`

## Decision

The first latent-state/VFE/EFE candidate is software-complete at C0 but does
not survive compact two-sided recovery at C1. It is therefore stopped before a
quantitative C2 run. P0 and P1 remain uncleared; C3 rule calibration, C4 locked
validation, participant-data work and a target-specific Amendment 2B remain
closed.

This is an engineering result about the candidate method. It is not evidence
for or against the substantive collapse-gate claim.

## Corrective Version

After the initial C1 results, inspection found that the P0 R6 fold-admissibility
rule omitted the pooled mean-linear and mean-cubic sign checks used by the
reference harness. Version `0.1.1-p0-latent` restores those checks and adds a
regression test. No generator, truth label, score, margin or parameter grid was
changed. The final suite then passed 53 tests.

The command-line runner also gained `--replicate-start`, so post-correction
diagnostics can use new seeds without editing the registry. Replicate `r` uses
the already declared deterministic seed transformation
`registered_seed + r * 1,000,003`.

## Fresh C1 Diagnostic

The corrected engine was run at four cases, 50 observations per arm, zero
margin and fresh replicate indices 101–103. These are deliberately small C1
debugging runs, not power estimates or acceptance-rate estimates.

| Scenario | Truth | FOLD | NO_FOLD | TIE | Median gap |
|---|---:|---:|---:|---:|---:|
| R1 smooth | non-fold | 0 | 3 | 0 | -0.016406 |
| R2 forced jump | non-fold | 0 | 3 | 0 | -2.074919 |
| S0 switching | non-fold | **1** | 2 | 0 | -0.032335 |
| R3 person/arm | non-fold | 0 | 3 | 0 | -0.220866 |
| R4 hierarchical | non-fold | 0 | 2 | 1 | -0.004133 |
| R5 arm-shared | non-fold | 0 | 3 | 0 | -0.003316 |
| VOT strong | fold | 2 | **1** | 0 | +0.011201 |
| VOT weak/narrow | fold | **0** | 3 | 0 | -0.033108 |
| R6 strong | fold | **1** | 2 | 0 | -0.021103 |
| R6 weak/narrow | fold | **0** | 3 | 0 | -0.018542 |

Among favorable `FOLD` dispositions, D5 was also unstable: the two recovered
strong VOT replicates split between `VOT_PREFERRED_P0` and
`ABSORBED_BY_RIVAL`; the one recovered strong R6 replicate was
`ABSORBED_BY_RIVAL`. The S0 false-fold was incorrectly
`VOT_PREFERRED_P0`.

Reproduction command:

```powershell
python simulations/amendment2_p0_harness.py `
  simulations/amendment2_scenarios.v0.json `
  --cases-cap 4 `
  --observations-cap 50 `
  --replicates 3 `
  --replicate-start 101 `
  --margin 0 `
  --output p0_compact_v011_r101.csv `
  --audit-output p0_compact_v011_r101.audit.json
```

## Full-Size Warning Signal

Before the admissibility repair, version `0.1-p0-latent` completed one
registered-size replicate per scenario. It produced a false S0 fold; ties for
both weak/narrow fold scenarios; a tie for R5; and favorable folds for strong
VOT and strong R6. Because this was one replicate and predates the corrective
version, it is neither a C2 result nor a quantitative comparison. It is retained
only as a warning that the compact failures do not obviously disappear with
the registered case and observation counts.

## Stop Boundary

The one post-result corrective version allowed in this development cycle has
been used. No further coefficient, grid, margin or truth-label adjustment is
authorized here. Reopening implementation work requires a new prospective
decision that:

1. names a structural defect rather than a desired result;
2. fixes a maximum number of material redesign versions;
3. commits a separate calibration-seed registry before results are inspected;
4. preserves the common information/budget contract for VOT and every rival;
5. accepts synthesis/redescription as the terminal classification if the cap
   is exhausted.

Until that decision is made, the empirical distinctiveness route is paused at
failed C1 recovery. The current public classification remains synthesis /
redescription with one untested collapse-gate wager.
