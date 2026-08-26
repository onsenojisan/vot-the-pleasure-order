#!/usr/bin/env python3
"""Run the latent-state Amendment 2 P0 development harness.

The dependency-free reference harness remains the regression baseline.  This
engine adds scalar Gaussian latent-state inference, a Gaussian VFE proxy,
multi-step risk-plus-ambiguity EFE for R3-R6, and fitted Gaussian partial
pooling for R4/R6.  It is still calibration-only method development: no output
authorizes an Amendment 2 verdict or a target-specific 2B.
"""

from __future__ import annotations

import argparse
import csv
import itertools
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Sequence

try:
    from simulations.amendment2_reference_harness import (
        FOLD_IDS,
        MODEL_IDS,
        NON_FOLD_IDS,
        PRECISION_GRID,
        PREFERENCE_GRID,
        REQUIRED_RIVAL_IDS,
        RIDGE_GRID,
        Transition,
        _median,
        _ridge_fit,
        generate_scenario,
        split_transitions,
    )
    from simulations.validate_scenario_registry import load_registry, validate_registry
except ModuleNotFoundError:  # Direct ``python simulations/...py`` execution.
    from amendment2_reference_harness import (
        FOLD_IDS,
        MODEL_IDS,
        NON_FOLD_IDS,
        PRECISION_GRID,
        PREFERENCE_GRID,
        REQUIRED_RIVAL_IDS,
        RIDGE_GRID,
        Transition,
        _median,
        _ridge_fit,
        generate_scenario,
        split_transitions,
    )
    from validate_scenario_registry import load_registry, validate_registry


ENGINE_VERSION = "0.1.1-p0-latent"
ENGINE_STATUS = "P0_CANDIDATE_NOT_CALIBRATED"
MIN_VARIANCE = 1e-4
MAX_VARIANCE = 1e4
OBSERVATION_FRACTION_GRID = (0.25, 0.50, 0.75)
ACTIVE_INFERENCE_IDS = {"R3", "R4", "R5", "R6"}
HORIZON_GRID = (1, 3)
EM_STEPS = 3
HABIT_PSEUDOCOUNT = 1.0


@dataclass(frozen=True)
class LatentPair:
    row: Transition
    x: float
    x_next: float


@dataclass(frozen=True)
class P0Score:
    observation: float
    action: float
    joint: float
    occasions: int
    gaussian_vfe: float


@dataclass
class P0Model:
    model_id: str
    coefficients: dict[str, list[float]]
    process_sd: float
    observation_sd: float
    ridge: float
    threshold: float = 0.0
    preference: float = 0.0
    preference_sd: float = 1.0
    policy_precision: float = 1.0
    horizon: int = 1
    habit_positive: float = 0.5
    hierarchy_sd: list[float] | None = None
    parameter_count: int = 0
    identified: bool = True
    failure_reason: str = ""

    def group_key(self, row: Transition) -> str:
        if self.model_id in {"R3", "R4"}:
            return row.unit_key
        if self.model_id in {"R5", "R6"}:
            return row.case_key
        return "GLOBAL"

    def coefficients_for(self, row: Transition) -> list[float]:
        values = self.coefficients.get(self.group_key(row)) or self.coefficients.get("GLOBAL")
        if values is None:
            raise KeyError(f"{self.model_id} has no coefficients for {self.group_key(row)}")
        return values

    def transition_mean(self, row: Transition, x: float, action: int | None = None) -> float:
        selected = row.action if action is None else action
        features = _latent_features(self.model_id, row, x, selected, self.threshold)
        return _bounded(sum(value * coefficient for value, coefficient in zip(features, self.coefficients_for(row))))

    def transition_jacobian(self, row: Transition, x: float) -> float:
        coefficients = self.coefficients_for(row)
        if self.model_id == "R0_MEAN":
            return 0.0
        if self.model_id in {"R0_AR", "R0_GENERIC", "R1", "R2", "R3", "R4", "R5"}:
            return coefficients[1]
        if self.model_id == "S0":
            state = 1.0 if x > self.threshold else 0.0
            return coefficients[1] + state * coefficients[5]
        if self.model_id in FOLD_IDS:
            return coefficients[1] - 3.0 * coefficients[2] * x * x
        raise ValueError(f"unsupported model: {self.model_id}")


def _bounded(value: float, lower: float = -6.0, upper: float = 6.0) -> float:
    return min(upper, max(lower, value))


def _variance(value: float) -> float:
    return min(MAX_VARIANCE, max(MIN_VARIANCE, value))


def _log_normal(value: float, mean: float, variance: float) -> float:
    bounded = _variance(variance)
    return -0.5 * (math.log(2.0 * math.pi * bounded) + (value - mean) ** 2 / bounded)


def _logsumexp(values: Sequence[float]) -> float:
    maximum = max(values)
    if not math.isfinite(maximum):
        return maximum
    return maximum + math.log(sum(math.exp(value - maximum) for value in values))


def _latent_features(model_id: str, row: Transition, x: float, action: int, threshold: float) -> list[float]:
    if model_id == "R0_MEAN":
        return [1.0]
    if model_id == "R0_AR":
        return [1.0, x]
    if model_id in {"R0_GENERIC", "R3", "R4", "R5"}:
        return [1.0, x, float(action), row.forcing]
    if model_id == "R1":
        return [
            1.0,
            x,
            float(action),
            row.forcing,
            row.time_fraction,
            1.0 if row.arm == "recovery" else 0.0,
        ]
    if model_id == "R2":
        post_jump = 1.0 if row.time_fraction >= 0.5 else 0.0
        arm_sign = 1.0 if row.arm == "recovery" else -1.0
        return [
            1.0,
            x,
            float(action),
            row.forcing,
            row.time_fraction,
            1.0 if row.arm == "recovery" else 0.0,
            post_jump,
            post_jump * arm_sign,
        ]
    if model_id == "S0":
        state = 1.0 if x > threshold else 0.0
        return [
            1.0,
            x,
            float(action),
            row.forcing,
            state,
            state * x,
            state * float(action),
            state * row.forcing,
        ]
    if model_id in FOLD_IDS:
        return [1.0, x, -(x**3), float(action), row.forcing]
    raise ValueError(f"unsupported model: {model_id}")


def _group_rows(rows: Iterable[Transition]) -> dict[str, list[Transition]]:
    grouped: dict[str, list[Transition]] = {}
    for row in rows:
        grouped.setdefault(row.unit_key, []).append(row)
    return {key: sorted(values, key=lambda item: item.t) for key, values in grouped.items()}


def _future_row(rows: Sequence[Transition], index: int, offset: int) -> Transition:
    candidate_index = min(len(rows) - 1, index + offset)
    candidate = rows[candidate_index]
    current = rows[index]
    if candidate.unit_key != current.unit_key or candidate.t != current.t + offset:
        return current
    return candidate


def _predict(model: P0Model, row: Transition, mean: float, variance: float, action: int) -> tuple[float, float]:
    predicted_mean = model.transition_mean(row, mean, action)
    jacobian = model.transition_jacobian(row, mean)
    predicted_variance = _variance(jacobian * jacobian * variance + model.process_sd**2)
    return predicted_mean, predicted_variance


def _update(predicted_mean: float, predicted_variance: float, observation: float, observation_sd: float) -> tuple[float, float, float]:
    innovation_variance = _variance(predicted_variance + observation_sd**2)
    gain = predicted_variance / innovation_variance
    updated_mean = _bounded(predicted_mean + gain * (observation - predicted_mean))
    updated_variance = _variance((1.0 - gain) * predicted_variance)
    return updated_mean, updated_variance, innovation_variance


def _habit_probability(rows: Sequence[Transition]) -> float:
    positive = sum(row.action == 1 for row in rows)
    return (positive + HABIT_PSEUDOCOUNT) / (len(rows) + 2.0 * HABIT_PSEUDOCOUNT)


def _normal_kl(mean: float, variance: float, target_mean: float, target_variance: float) -> float:
    left = _variance(variance)
    right = _variance(target_variance)
    return 0.5 * ((left + (mean - target_mean) ** 2) / right - 1.0 + math.log(right / left))


def _policy_log_probability(
    model: P0Model,
    unit_rows: Sequence[Transition],
    index: int,
    mean: float,
    variance: float,
) -> float:
    row = unit_rows[index]
    active = model.model_id in ACTIVE_INFERENCE_IDS
    horizon = model.horizon if active else 1
    policies = itertools.product((-1, 1), repeat=horizon)
    logits_by_first: dict[int, list[float]] = {-1: [], 1: []}
    habit_positive = min(1.0 - 1e-9, max(1e-9, model.habit_positive))

    for policy in policies:
        policy_mean = mean
        policy_variance = variance
        efe = 0.0
        habit_log_prior = 0.0
        for offset, action in enumerate(policy):
            policy_row = _future_row(unit_rows, index, offset)
            policy_mean, policy_variance = _predict(
                model,
                policy_row,
                policy_mean,
                policy_variance,
                action,
            )
            outcome_variance = _variance(policy_variance + model.observation_sd**2)
            efe += _normal_kl(
                policy_mean,
                outcome_variance,
                model.preference,
                model.preference_sd**2,
            )
            if active:
                efe += 0.5 * math.log(2.0 * math.pi * math.e * _variance(model.observation_sd**2))
                habit_log_prior += math.log(habit_positive if action == 1 else 1.0 - habit_positive)
        logits_by_first[policy[0]].append(-model.policy_precision * efe + habit_log_prior)

    positive = _logsumexp(logits_by_first[1])
    negative = _logsumexp(logits_by_first[-1])
    denominator = _logsumexp([positive, negative])
    selected = positive if row.action == 1 else negative
    return selected - denominator


def infer_latent_pairs(model: P0Model, rows: Sequence[Transition]) -> tuple[list[LatentPair], float]:
    pairs: list[LatentPair] = []
    observation_log_score = 0.0
    for unit_rows in _group_rows(rows).values():
        mean = unit_rows[0].y
        variance = _variance(model.observation_sd**2)
        previous_t: int | None = None
        for row in unit_rows:
            if previous_t is None or row.t != previous_t + 1:
                mean = row.y
                variance = _variance(model.observation_sd**2)
            current_mean = mean
            predicted_mean, predicted_variance = _predict(model, row, current_mean, variance, row.action)
            updated_mean, updated_variance, innovation_variance = _update(
                predicted_mean,
                predicted_variance,
                row.y_next,
                model.observation_sd,
            )
            observation_log_score += _log_normal(row.y_next, predicted_mean, innovation_variance)
            pairs.append(LatentPair(row=row, x=current_mean, x_next=updated_mean))
            mean = updated_mean
            variance = updated_variance
            previous_t = row.t
    return pairs, observation_log_score


def _fit_group_coefficients(
    model_id: str,
    pairs: Sequence[LatentPair],
    ridge: float,
    threshold: float,
) -> tuple[dict[str, list[float]], list[float] | None]:
    def key(pair: LatentPair) -> str:
        if model_id in {"R3", "R4"}:
            return pair.row.unit_key
        if model_id in {"R5", "R6"}:
            return pair.row.case_key
        return "GLOBAL"

    grouped: dict[str, list[LatentPair]] = {}
    for pair in pairs:
        grouped.setdefault(key(pair), []).append(pair)

    pooled_mean: list[float] | None = None
    hierarchy_sd: list[float] | None = None
    if model_id in {"R4", "R6"}:
        pooled_design = [
            _latent_features(model_id, pair.row, pair.x, pair.row.action, threshold)
            for pair in pairs
        ]
        pooled_mean = _ridge_fit(pooled_design, [pair.x_next for pair in pairs], ridge)
        preliminary: list[list[float]] = []
        for group_pairs in grouped.values():
            design = [
                _latent_features(model_id, pair.row, pair.x, pair.row.action, threshold)
                for pair in group_pairs
            ]
            if len(group_pairs) < len(design[0]) + 2:
                raise ValueError("insufficient transitions for hierarchical unit")
            preliminary.append(_ridge_fit(design, [pair.x_next for pair in group_pairs], ridge, prior=pooled_mean))
        hierarchy_sd = []
        for coefficient_index in range(len(pooled_mean)):
            variance = sum(
                (values[coefficient_index] - pooled_mean[coefficient_index]) ** 2
                for values in preliminary
            ) / max(1, len(preliminary))
            hierarchy_sd.append(math.sqrt(max(1e-3, variance)))

    coefficients: dict[str, list[float]] = {}
    for group_key, group_pairs in grouped.items():
        design = [
            _latent_features(model_id, pair.row, pair.x, pair.row.action, threshold)
            for pair in group_pairs
        ]
        if len(group_pairs) < len(design[0]) + 2:
            raise ValueError(f"group {group_key} has insufficient transitions")
        group_ridge = ridge
        if hierarchy_sd is not None:
            mean_variance = sum(value * value for value in hierarchy_sd) / len(hierarchy_sd)
            group_ridge = min(100.0, max(ridge, 1.0 / max(1e-3, mean_variance)))
        coefficients[group_key] = _ridge_fit(
            design,
            [pair.x_next for pair in group_pairs],
            group_ridge,
            prior=pooled_mean,
        )
    return coefficients, hierarchy_sd


def _initial_model(model_id: str, rows: Sequence[Transition], ridge: float, observation_fraction: float) -> P0Model:
    observed_pairs = [LatentPair(row=row, x=row.y, x_next=row.y_next) for row in rows]
    threshold = _median([row.y for row in rows]) if model_id == "S0" else 0.0
    coefficients, hierarchy_sd = _fit_group_coefficients(model_id, observed_pairs, ridge, threshold)
    provisional = P0Model(
        model_id=model_id,
        coefficients=coefficients,
        process_sd=1.0,
        observation_sd=1.0,
        ridge=ridge,
        threshold=threshold,
        hierarchy_sd=hierarchy_sd,
    )
    residuals = [row.y_next - provisional.transition_mean(row, row.y) for row in rows]
    total_sd = math.sqrt(max(MIN_VARIANCE, sum(value * value for value in residuals) / len(residuals)))
    provisional.observation_sd = max(0.01, total_sd * observation_fraction)
    provisional.process_sd = max(
        0.01,
        math.sqrt(max(MIN_VARIANCE, total_sd**2 - provisional.observation_sd**2)),
    )
    provisional.habit_positive = _habit_probability(rows)
    return provisional


def fit_latent_dynamics(
    model_id: str,
    rows: Sequence[Transition],
    ridge: float,
    observation_fraction: float,
) -> P0Model:
    try:
        model = _initial_model(model_id, rows, ridge, observation_fraction)
        for _ in range(EM_STEPS):
            pairs, _ = infer_latent_pairs(model, rows)
            if not pairs:
                raise ValueError("latent filter produced no transitions")
            if model_id == "S0":
                model.threshold = _median([pair.x for pair in pairs])
            model.coefficients, model.hierarchy_sd = _fit_group_coefficients(
                model_id,
                pairs,
                ridge,
                model.threshold,
            )
            residuals = [
                pair.x_next - model.transition_mean(pair.row, pair.x)
                for pair in pairs
            ]
            learned_process = math.sqrt(
                max(MIN_VARIANCE, sum(value * value for value in residuals) / len(residuals))
            )
            model.process_sd = max(0.01, 0.5 * model.process_sd + 0.5 * learned_process)
        model.parameter_count = sum(len(values) for values in model.coefficients.values())
        if model.hierarchy_sd is not None:
            model.parameter_count += 2 * len(model.hierarchy_sd)
        return model
    except (KeyError, OverflowError, ValueError, ZeroDivisionError) as exc:
        return P0Model(
            model_id=model_id,
            coefficients={},
            process_sd=1.0,
            observation_sd=1.0,
            ridge=ridge,
            identified=False,
            failure_reason=str(exc),
        )


def score_p0_model(model: P0Model, rows: Sequence[Transition]) -> P0Score:
    if not model.identified or not rows:
        return P0Score(float("-inf"), float("-inf"), float("-inf"), len(rows), float("inf"))
    observation = 0.0
    action = 0.0
    occasions = 0
    try:
        for unit_rows in _group_rows(rows).values():
            mean = unit_rows[0].y
            variance = _variance(model.observation_sd**2)
            previous_t: int | None = None
            for index, row in enumerate(unit_rows):
                if previous_t is None or row.t != previous_t + 1:
                    mean = row.y
                    variance = _variance(model.observation_sd**2)
                action += _policy_log_probability(model, unit_rows, index, mean, variance)
                predicted_mean, predicted_variance = _predict(model, row, mean, variance, row.action)
                updated_mean, updated_variance, innovation_variance = _update(
                    predicted_mean,
                    predicted_variance,
                    row.y_next,
                    model.observation_sd,
                )
                observation += _log_normal(row.y_next, predicted_mean, innovation_variance)
                mean = updated_mean
                variance = updated_variance
                previous_t = row.t
                occasions += 1
    except (KeyError, OverflowError, ValueError, ZeroDivisionError):
        return P0Score(float("-inf"), float("-inf"), float("-inf"), len(rows), float("inf"))
    return P0Score(
        observation=observation / occasions,
        action=action / occasions,
        joint=(observation + action) / occasions,
        occasions=occasions,
        gaussian_vfe=-observation,
    )


def _select_policy(model: P0Model, validation: Sequence[Transition]) -> None:
    horizons = HORIZON_GRID if model.model_id in ACTIVE_INFERENCE_IDS else (1,)
    best = (float("-inf"), 0.0, 1.0, 1)
    for preference in PREFERENCE_GRID:
        for precision in PRECISION_GRID:
            for horizon in horizons:
                model.preference = preference
                model.policy_precision = precision
                model.horizon = horizon
                score = score_p0_model(model, validation).joint
                if score > best[0]:
                    best = (score, preference, precision, horizon)
    model.preference = best[1]
    model.policy_precision = best[2]
    model.horizon = best[3]


def fit_p0_with_common_budget(
    model_id: str,
    train: Sequence[Transition],
    validation: Sequence[Transition],
) -> P0Model:
    best_model: P0Model | None = None
    best_score = float("-inf")
    failures: list[str] = []
    for ridge in RIDGE_GRID:
        for observation_fraction in OBSERVATION_FRACTION_GRID:
            model = fit_latent_dynamics(model_id, train, ridge, observation_fraction)
            if not model.identified:
                failures.append(model.failure_reason)
                continue
            _select_policy(model, validation)
            score = score_p0_model(model, validation).joint
            if score > best_score:
                best_score = score
                best_model = model
    if best_model is not None:
        return best_model
    return P0Model(
        model_id=model_id,
        coefficients={},
        process_sd=1.0,
        observation_sd=1.0,
        ridge=RIDGE_GRID[0],
        identified=False,
        failure_reason="; ".join(sorted(set(failures))) or "no finite validation score",
    )


def _fold_admissible(model: P0Model) -> bool:
    if model.model_id not in FOLD_IDS or not model.coefficients:
        return False
    groups = list(model.coefficients.values())
    admissible = sum(values[1] > 1.0 and values[2] > 0.0 for values in groups)
    if model.model_id == "VOT":
        return len(groups) == 1 and admissible == 1
    mean_linear = sum(values[1] for values in groups) / len(groups)
    mean_cubic = sum(values[2] for values in groups) / len(groups)
    return admissible / len(groups) >= 0.75 and mean_linear > 1.0 and mean_cubic > 0.0


def _finite(value: float) -> float | None:
    return value if math.isfinite(value) else None


def run_p0_replicate(scenario: dict[str, Any], replicate: int, margin: float = 0.0) -> dict[str, Any]:
    seed = int(scenario["seed"]) + replicate * 1_000_003
    train, validation, test = split_transitions(generate_scenario(scenario, seed))
    if not train or not validation or not test:
        return _underpowered_result(scenario, replicate, len(train), len(validation), len(test))

    fitted = {model_id: fit_p0_with_common_budget(model_id, train, validation) for model_id in MODEL_IDS}
    scores = {model_id: score_p0_model(model, test) for model_id, model in fitted.items()}
    unidentified = sorted(model_id for model_id in REQUIRED_RIVAL_IDS if not fitted[model_id].identified)
    model_audit = []
    for model_id in MODEL_IDS:
        model = fitted[model_id]
        score = scores[model_id]
        model_audit.append(
            {
                "model_id": model_id,
                "identified": model.identified,
                "failure_reason": model.failure_reason,
                "ridge": model.ridge,
                "parameter_count": model.parameter_count,
                "process_sd": model.process_sd,
                "observation_sd": model.observation_sd,
                "horizon": model.horizon,
                "preference": model.preference,
                "policy_precision": model.policy_precision,
                "habit_positive": model.habit_positive,
                "hierarchy_sd": model.hierarchy_sd,
                "observation_elpd": _finite(score.observation),
                "action_elpd": _finite(score.action),
                "joint_elpd": _finite(score.joint),
                "gaussian_vfe": _finite(score.gaussian_vfe),
                "test_occasions": score.occasions,
                "fold_admissible": _fold_admissible(model),
            }
        )

    if unidentified:
        disposition = "UNIDENTIFIED"
        score_gap: float | str = ""
        winning_model = best_fold = best_non_fold = best_rival = ""
        vot_gap: float | str = ""
        d5_disposition = "UNIDENTIFIED"
        failure_reason = f"required rivals unidentified: {', '.join(unidentified)}"
    else:
        best_non_fold = max(NON_FOLD_IDS, key=lambda model_id: scores[model_id].joint)
        admissible_folds = [model_id for model_id in FOLD_IDS if _fold_admissible(fitted[model_id])]
        fold_pool = admissible_folds or list(FOLD_IDS)
        best_fold = max(fold_pool, key=lambda model_id: scores[model_id].joint)
        score_gap = scores[best_fold].joint - scores[best_non_fold].joint
        winning_model = max(MODEL_IDS, key=lambda model_id: scores[model_id].joint)
        if score_gap > margin and best_fold in admissible_folds:
            disposition = "FOLD"
        elif score_gap < -margin:
            disposition = "NO_FOLD"
        else:
            disposition = "TIE"

        best_rival = max(
            (model_id for model_id in MODEL_IDS if model_id != "VOT"),
            key=lambda model_id: scores[model_id].joint,
        )
        vot_gap = scores["VOT"].joint - scores[best_rival].joint
        if disposition != "FOLD" or not _fold_admissible(fitted["VOT"]):
            d5_disposition = "NO_VOT_STRUCTURE_PASS"
        elif vot_gap > margin:
            d5_disposition = "VOT_PREFERRED_P0"
        elif vot_gap < -margin:
            d5_disposition = "ABSORBED_BY_RIVAL"
        else:
            d5_disposition = "ABSORBED_TIE"
        failure_reason = ""

    return {
        "scenario_id": scenario["id"],
        "truth": scenario["truth"],
        "generator": scenario["generator"],
        "replicate": replicate,
        "disposition": disposition,
        "score_gap": score_gap,
        "winning_model": winning_model,
        "best_fold_model": best_fold,
        "best_non_fold_model": best_non_fold,
        "best_rival_model": best_rival,
        "vot_vs_best_rival_gap": vot_gap,
        "d5_reference_disposition": d5_disposition,
        "harness_status": ENGINE_STATUS,
        "verdict_authorized": False,
        "failure_reason": failure_reason,
        "train_rows": len(train),
        "validation_rows": len(validation),
        "test_rows": len(test),
        "models": model_audit,
    }


def _underpowered_result(
    scenario: dict[str, Any],
    replicate: int,
    train_rows: int,
    validation_rows: int,
    test_rows: int,
) -> dict[str, Any]:
    return {
        "scenario_id": scenario["id"],
        "truth": scenario["truth"],
        "generator": scenario["generator"],
        "replicate": replicate,
        "disposition": "UNDERPOWERED",
        "score_gap": "",
        "winning_model": "",
        "best_fold_model": "",
        "best_non_fold_model": "",
        "best_rival_model": "",
        "vot_vs_best_rival_gap": "",
        "d5_reference_disposition": "UNDERPOWERED",
        "harness_status": ENGINE_STATUS,
        "verdict_authorized": False,
        "failure_reason": "chronological split produced an empty partition",
        "train_rows": train_rows,
        "validation_rows": validation_rows,
        "test_rows": test_rows,
        "models": [],
    }


def run_registry(
    registry: dict[str, Any],
    replicates: int,
    margin: float = 0.0,
    scenario_ids: set[str] | None = None,
    cases_cap: int | None = None,
    observations_cap: int | None = None,
    replicate_start: int = 1,
) -> list[dict[str, Any]]:
    validate_registry(registry)
    selected = []
    for registered in registry["calibration_scenarios"]:
        if scenario_ids and registered["id"] not in scenario_ids:
            continue
        scenario = dict(registered)
        if cases_cap is not None:
            scenario["cases"] = min(int(scenario["cases"]), cases_cap)
        if observations_cap is not None:
            scenario["observations_per_arm"] = min(
                int(scenario["observations_per_arm"]), observations_cap
            )
        selected.append(scenario)
    if scenario_ids and scenario_ids != {item["id"] for item in selected}:
        missing = sorted(scenario_ids - {item["id"] for item in selected})
        raise ValueError(f"unknown scenario ids: {', '.join(missing)}")
    return [
        run_p0_replicate(scenario, replicate, margin)
        for scenario in selected
        for replicate in range(replicate_start, replicate_start + replicates)
    ]


CSV_FIELDS = (
    "scenario_id",
    "truth",
    "replicate",
    "disposition",
    "score_gap",
    "winning_model",
    "best_fold_model",
    "best_non_fold_model",
    "best_rival_model",
    "vot_vs_best_rival_gap",
    "d5_reference_disposition",
    "generator",
    "harness_status",
    "verdict_authorized",
    "failure_reason",
    "train_rows",
    "validation_rows",
    "test_rows",
)


def write_results(path: Path, results: Sequence[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for result in results:
            writer.writerow({field: result.get(field, "") for field in CSV_FIELDS})


def build_audit(results: Sequence[dict[str, Any]], margin: float) -> dict[str, Any]:
    return {
        "engine_version": ENGINE_VERSION,
        "status": ENGINE_STATUS,
        "amendment2_verdict_authorized": False,
        "margin": margin,
        "contract": "AMENDMENT2_P0_IMPLEMENTATION_CONTRACT.md",
        "state_inference": "scalar Gaussian assumed-density extended-Kalman filter",
        "learning_objective": "Gaussian innovation VFE proxy plus held-out joint score",
        "active_inference_policy": {
            "models": sorted(ACTIVE_INFERENCE_IDS),
            "horizon_grid": list(HORIZON_GRID),
            "risk": "Gaussian KL to preferred-outcome distribution",
            "ambiguity": "Gaussian observation entropy",
            "habit": "Beta-smoothed empirical training action prior",
        },
        "hierarchy": "deterministic mean-field empirical-Bayes Gaussian MAP for R4/R6",
        "limitations": [
            "development scalar state with H=1 and d=0",
            "not calibrated and not locked validation",
            "target-specific priors, variables, margins and seeds remain unset",
            "Gaussian assumed-density and empirical-Bayes approximations are not exact posterior inference",
            "no human-data, ethics, access or 2B authorization",
        ],
        "results": list(results),
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registry", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--audit-output", type=Path)
    parser.add_argument("--replicates", type=int, default=1)
    parser.add_argument("--replicate-start", type=int, default=1)
    parser.add_argument("--margin", type=float, default=0.0)
    parser.add_argument("--scenario", action="append", dest="scenarios")
    parser.add_argument("--cases-cap", type=int)
    parser.add_argument("--observations-cap", type=int)
    return parser


def main() -> int:
    args = _parser().parse_args()
    if args.replicates < 1:
        raise SystemExit("--replicates must be positive")
    if args.replicate_start < 1:
        raise SystemExit("--replicate-start must be positive")
    registry = load_registry(args.registry)
    results = run_registry(
        registry,
        replicates=args.replicates,
        margin=args.margin,
        scenario_ids=set(args.scenarios) if args.scenarios else None,
        cases_cap=args.cases_cap,
        observations_cap=args.observations_cap,
        replicate_start=args.replicate_start,
    )
    write_results(args.output, results)
    if args.audit_output:
        args.audit_output.parent.mkdir(parents=True, exist_ok=True)
        args.audit_output.write_text(
            json.dumps(build_audit(results, args.margin), indent=2, ensure_ascii=False, allow_nan=False) + "\n",
            encoding="utf-8",
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
