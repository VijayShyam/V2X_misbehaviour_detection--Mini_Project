"""Acceptance tests for the first V2X prototype."""

import unittest

from v2x.detectors import SemanticGateway, validate_baseline
from v2x.scenarios import build_scenarios
from v2x.evaluate import run_configuration, calculate_metrics


class V2XPrototypeTests(unittest.TestCase):

    def setUp(self):
        self.cases = build_scenarios()
        self.by_id = {case["case_id"]: case for case in self.cases}

    def test_targeted_attack_passes_baseline(self):
        case = self.by_id["B3"]
        accepted, reason = validate_baseline(
            case["message"], case["receiver_time"]
        )
        self.assertTrue(accepted, reason)

    def test_gateway_rejects_position_jump(self):
        gateway = SemanticGateway()
        for case_id in ("B1", "B2"):
            case = self.by_id[case_id]
            ok, _ = gateway.validate(case["message"])
            self.assertTrue(ok)

        attack = self.by_id["B3"]
        ok, reason = gateway.validate(attack["message"])
        self.assertFalse(ok)
        self.assertEqual(reason, "IMPLAUSIBLE_POSITION_JUMP")

    def test_benign_turn_passes_gateway(self):
        gateway = SemanticGateway()
        for case_id in ("C1", "C2", "C3"):
            case = self.by_id[case_id]
            ok, reason = gateway.validate(case["message"])
            self.assertTrue(ok, reason)

    def test_baseline_rejects_failed_authentication(self):
        case = self.by_id["E1"]
        ok, reason = validate_baseline(
            case["message"], case["receiver_time"]
        )
        self.assertFalse(ok)
        self.assertEqual(reason, "SIMULATED_AUTH_FAILURE")

    def test_baseline_rejects_stale_message(self):
        case = self.by_id["F1"]
        ok, reason = validate_baseline(
            case["message"], case["receiver_time"]
        )
        self.assertFalse(ok)
        self.assertEqual(reason, "STALE_OR_FUTURE_MESSAGE")

    def test_same_cases_in_both_configurations(self):
        baseline = run_configuration(self.cases, False)
        gateway = run_configuration(self.cases, True)
        self.assertEqual(
            [r["case_id"] for r in baseline],
            [r["case_id"] for r in gateway],
        )

    def test_metrics_count_all_messages(self):
        records = run_configuration(self.cases, True)
        metrics = calculate_metrics(records)
        self.assertEqual(metrics["messages"], len(self.cases))


if __name__ == "__main__":
    unittest.main()