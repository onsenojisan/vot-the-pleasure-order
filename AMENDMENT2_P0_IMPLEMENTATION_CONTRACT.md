# Amendment 2 P0 — Latent-State/VFE/EFE Development Contract

Status: **development freeze for P0 engineering; not an operative Amendment 2B**
Date: 2026-08-26
Governed by: [Amendment 2A](AMENDMENT_2A_GOVERNANCE_RULES.md)

## Purpose

This contract fixes the next implementation increment before its synthetic
results are used. It replaces the scalar observed-state approximations in the
reference harness with a latent-state comparison loop while keeping every
output at `METHOD_DEVELOPMENT_ONLY` / `verdict_authorized=False`.

It does not freeze target-specific variables, priors, dimensions, margins,
seeds or acceptance targets. Those remain Amendment 2B fields.

## Common Scalar State Contract

The P0 development engine uses one scalar latent state for every candidate:

```text
y_t | x_t ~ Normal(x_t, sigma_y^2)
x_t+1 | x_t, a_t, u_t ~ Normal(f_model(x_t,a_t,u_t), sigma_x^2)
```

`H=1` and `d=0` are fixed in this development version to anchor the scalar
state scale and prevent an avoidable `H`/state-scale non-identifiability. A
future target may use a different frozen mapping only through its 2B annex.

State inference uses a scalar Gaussian assumed-density / extended-Kalman
filter. Its innovation evidence is the engine's explicit Gaussian variational
free-energy approximation. Process and observation noise stay separate and
are selected using training/validation data only.

## Learning And Sharing

- VOT uses one global cubic transition across every person and arm.
- R3 fits each person/arm separately.
- R4 uses Gaussian partial pooling across person/arm coefficients.
- R5 shares each person's linear transition across decline/recovery arms.
- R6 uses Gaussian partial pooling across person-level cubic transitions and
  shares each person's transition across arms.
- R0–R2 and S0 retain the baseline/non-fold roles recorded in the scenario
  registry.

The R4/R6 implementation is a deterministic mean-field empirical-Bayes
Gaussian approximation: group means and between-unit variances are learned
from the training partition, then unit coefficients are MAP-updated toward the
learned group distribution. It is a fitted hierarchy, but it is not an MCMC or
exact-posterior claim.

## Policy And Expected Free Energy

The observed action set remains `{-1,+1}`.

For R3–R6, the development engine enumerates finite policies and scores the
registered risk-plus-ambiguity EFE:

```text
G(pi) = sum_tau KL[Q(y_tau|pi) || P_C(y_tau)]
        + E_Q H[p(y_tau|x_tau)]
```

The policy prior is a smoothed empirical habit learned from training actions.
Candidate horizons are `1` and `3`; future external forcing is treated as a
known schedule when present and otherwise held at the last declared value.

VOT and the descriptive/non-active-inference baselines retain the frozen
one-step risk nuisance policy. They do not acquire a multi-step EFE mechanism
to rescue their joint score.

Preference location and policy precision use the same bounded grids already
exercised by the reference harness. No candidate receives target outcomes,
extra restarts or an expanded post-result grid.

## Held-Out Score And Failure Boundary

The primary development score remains:

```text
elpd_joint = mean_test[log p(y_t+1|history_t) + log p(a_t|history_t)]
```

Observation and action components are reported separately. Missing required
rivals, non-finite filtering, insufficient per-unit transitions, or materially
unidentified hierarchy fields yield `UNIDENTIFIED` or `INCONCLUSIVE`, never a
VOT win.

## What This Increment Can And Cannot Clear

Passing software and synthetic recovery checks can clear the code-presence
part of P0 and permit calibration-only work. It cannot by itself clear P1,
ratify a margin, open locked validation, approve a target, authorize data
access or produce an Amendment 2 verdict.

Before any P0-clearance statement, the implementation must demonstrate:

1. deterministic generation, split and fitting under fixed seeds;
2. separate latent, observation and action-score audit fields;
3. multi-step EFE behavior that differs from the one-step nuisance policy;
4. R6 absorption of a heterogeneous cubic truth under at least one registered
   stress case;
5. two-sided recovery diagnostics across every registered generator;
6. explicit failure rather than a favorable score when a required model is
   unidentified.

## Implementation Outcome

Version `0.1.1-p0-latent` implemented this development contract and passed the
C0 software suite, but failed fresh-seed C1 two-sided recovery. It is stopped
before quantitative C2 under the
[P0 Candidate Diagnostic](AMENDMENT2_P0_CANDIDATE_DIAGNOSTIC_2026-08-26.md).
The contract remains a record of the attempted increment, not a clearance.
