import copy
import csv
import json
import tempfile
import unittest
from pathlib import Path

from simulations.amendment2_p0_harness import (
    ENGINE_STATUS,
    P0Model,
    _fold_admissible,
    _group_rows,
    _policy_log_probability,
    build_audit,
    fit_latent_dynamics,
    run_registry,
    run_p0_replicate,
    split_transitions,
    generate_scenario,
    write_results,
)
from simulations.validate_scenario_registry import load_registry


REGISTRY = Path(__file__).with_name("amendment2_scenarios.v0.json")


def compact_scenario(scenario_id, cases=4, observations=50):
    registry = load_registry(REGISTRY)
    scenario = copy.deepcopy(
        next(item for item in registry["calibration_scenarios"] if item["id"] == scenario_id)
    )
    scenario["cases"] = cases
    scenario["observations_per_arm"] = observations
    return scenario


class P0HarnessTests(unittest.TestCase):
    def test_latent_engine_separates_strong_fold_and_smooth_nonfold(self):
        smooth = run_p0_replicate(compact_scenario("r1_smooth_moderate_noise"), replicate=1)
        fold = run_p0_replicate(compact_scenario("vot_shared_fold_strong"), replicate=1)
        self.assertEqual(smooth["disposition"], "NO_FOLD")
        self.assertEqual(fold["disposition"], "FOLD")
        self.assertEqual(smooth["harness_status"], ENGINE_STATUS)
        self.assertFalse(smooth["verdict_authorized"])
        self.assertFalse(fold["verdict_authorized"])
        self.assertTrue(all(item["gaussian_vfe"] is not None for item in fold["models"]))
        self.assertTrue(all(item["observation_sd"] > 0 for item in fold["models"]))
        self.assertTrue(all(item["process_sd"] > 0 for item in fold["models"]))

    def test_r6_fits_a_gaussian_hierarchy_shared_across_arms(self):
        scenario = compact_scenario("r6_fold_strong")
        train, _, _ = split_transitions(generate_scenario(scenario, 2026))
        model = fit_latent_dynamics("R6", train, ridge=0.01, observation_fraction=0.5)
        self.assertTrue(model.identified, model.failure_reason)
        self.assertIsNotNone(model.hierarchy_sd)
        self.assertEqual(set(model.coefficients), {str(case_id) for case_id in range(4)})
        self.assertTrue(all(value > 0 for value in model.hierarchy_sd))

    def test_multistep_efe_changes_action_probability(self):
        scenario = compact_scenario("r3_independent_person_arm")
        train, _, _ = split_transitions(generate_scenario(scenario, 3030))
        model = fit_latent_dynamics("R3", train, ridge=0.01, observation_fraction=0.5)
        self.assertTrue(model.identified, model.failure_reason)
        unit_rows = next(iter(_group_rows(train).values()))
        mean = unit_rows[0].y
        variance = model.observation_sd**2
        model.preference = 1.0
        model.policy_precision = 2.0
        model.horizon = 1
        one_step = _policy_log_probability(model, unit_rows, 0, mean, variance)
        model.horizon = 3
        three_step = _policy_log_probability(model, unit_rows, 0, mean, variance)
        self.assertNotAlmostEqual(one_step, three_step, places=8)

    def test_nonactive_vot_policy_stays_one_step(self):
        row = next(iter(_group_rows(generate_scenario(compact_scenario("vot_shared_fold_strong"), 4040)).values()))[0]
        model = P0Model(
            model_id="VOT",
            coefficients={"GLOBAL": [0.0, 1.05, 0.05, 0.02, 0.05]},
            process_sd=0.2,
            observation_sd=0.2,
            ridge=0.01,
            horizon=3,
        )
        unit_rows = [row]
        forced_three = _policy_log_probability(model, unit_rows, 0, row.y, model.observation_sd**2)
        model.horizon = 1
        one = _policy_log_probability(model, unit_rows, 0, row.y, model.observation_sd**2)
        self.assertAlmostEqual(forced_three, one)

    def test_r6_fold_admissibility_requires_group_and_mean_geometry(self):
        model = P0Model(
            model_id="R6",
            coefficients={
                "0": [0.0, 1.1, 0.1, 0.0, 0.0],
                "1": [0.0, 1.1, 0.1, 0.0, 0.0],
                "2": [0.0, 1.1, 0.1, 0.0, 0.0],
                "3": [0.0, -2.0, -2.0, 0.0, 0.0],
            },
            process_sd=0.2,
            observation_sd=0.2,
            ridge=0.01,
        )
        self.assertFalse(_fold_admissible(model))
        model.coefficients["3"] = [0.0, 0.9, -0.01, 0.0, 0.0]
        self.assertTrue(_fold_admissible(model))

    def test_outputs_preserve_nonverdict_boundary(self):
        result = run_p0_replicate(compact_scenario("r1_smooth_moderate_noise"), replicate=1)
        audit = build_audit([result], margin=0.0)
        self.assertEqual(audit["status"], ENGINE_STATUS)
        self.assertFalse(audit["amendment2_verdict_authorized"])
        self.assertIn("not calibrated", " ".join(audit["limitations"]))
        json.dumps(audit, allow_nan=False)
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "p0.csv"
            write_results(output, [result])
            with output.open("r", encoding="utf-8", newline="") as handle:
                row = next(csv.DictReader(handle))
            self.assertEqual(row["harness_status"], ENGINE_STATUS)
            self.assertEqual(row["verdict_authorized"], "False")

    def test_registry_can_start_from_fresh_replicate_index(self):
        results = run_registry(
            load_registry(REGISTRY),
            replicates=1,
            scenario_ids={"r1_smooth_moderate_noise"},
            cases_cap=4,
            observations_cap=50,
            replicate_start=101,
        )
        self.assertEqual([result["replicate"] for result in results], [101])

    def test_too_short_scenario_is_underpowered(self):
        scenario = compact_scenario("r6_fold_strong", observations=6)
        result = run_p0_replicate(scenario, replicate=1)
        self.assertEqual(result["disposition"], "UNDERPOWERED")
        self.assertEqual(result["models"], [])


if __name__ == "__main__":
    unittest.main()
