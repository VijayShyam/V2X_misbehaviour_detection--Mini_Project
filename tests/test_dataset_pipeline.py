import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from v2x.inspect_dataset import inspect
from v2x.contextual_detector import ContextualConfig, validate_context
from v2x.dataset_loader import (
    IngestionReport,
    iter_dataset,
    iter_veremi_archive,
    load_ground_truth_keys,
    parse_veremi_record,
    strip_ground_truth,
)
from v2x.detectors import BaselineConfig, validate_baseline_record
from v2x.evaluate import evaluate_predictions
from v2x.preprocess import PreprocessingReport, _distance, enrich_trajectory, iter_sorted_for_trajectory, sort_for_trajectory
from v2x.semantic_gateway import SemanticSecurityGateway
from v2x.multi_receiver_detector import MultiReceiverConfig, evaluate_group, evaluate_records


class DatasetPipelineTests(unittest.TestCase):
    def test_multi_receiver_detector_aggregates_one_transmission(self):
        records = [
            {"scenario": "s", "sender_id": "sender", "message_id": "1", "x": 0.0, "y": 0.0, "receiver_x": 100.0, "receiver_y": 0.0, "receiver_pos_noise_x": 0.0, "receiver_pos_noise_y": 0.0},
            {"scenario": "s", "sender_id": "sender", "message_id": "1", "x": 0.0, "y": 0.0, "receiver_x": 340.0, "receiver_y": 0.0, "receiver_pos_noise_x": 0.0, "receiver_pos_noise_y": 0.0},
        ]
        decision = evaluate_group(records, MultiReceiverConfig())
        self.assertTrue(decision.detected)
        self.assertEqual(decision.receiver_count, 2)
        self.assertEqual(decision.violation_count, 1)
        self.assertEqual(evaluate_records(records)[0], decision)
        self.assertEqual(evaluate_records(records)[1], decision)

    def test_disk_backed_ordering_matches_trajectory_order(self):
        records = [
            {"split": "Test", "scenario": "s", "receiver_id": "r", "sender_id": "b", "pseudonym": "p", "timestamp": 2.0},
            {"split": "Test", "scenario": "s", "receiver_id": "r", "sender_id": "a", "pseudonym": "p", "timestamp": 3.0},
            {"split": "Test", "scenario": "s", "receiver_id": "r", "sender_id": "b", "pseudonym": "p", "timestamp": 1.0},
        ]
        fields = ("split", "scenario", "receiver_id", "sender_id", "pseudonym")
        self.assertEqual(list(iter_sorted_for_trajectory(records, identity_fields=fields)), sort_for_trajectory(records))

    def test_inspection_reports_schema_and_manifest_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "raw"
            archive_dir = root / "scenario" / "Test"
            archive_dir.mkdir(parents=True)
            archive = archive_dir / "records.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("receiver.json", json.dumps([{"sender_id": "s", "sender": {"spd": 1.0}}]))
            import hashlib
            manifest = Path(directory) / "manifest.json"
            with archive.open("rb") as stream:
                checksum = hashlib.file_digest(stream, "sha256").hexdigest()
            manifest.write_text(json.dumps({"entries": [{
                "path": "scenario/Test/records.zip",
                "sha256": checksum,
                "duplicate_of": None,
            }]}), encoding="utf-8")
            report = inspect(root, limit=1, manifest_path=manifest, verify_checksums=True)
            self.assertEqual(report["summary"]["archives"], 1)
            self.assertEqual(report["summary"]["errors"], 0)
            self.assertIn("sender.spd", report["schema"])
            self.assertTrue(report["manifest_validation"]["checks"][0]["sha256_matches"])

    def test_loader_preserves_provenance_and_reports_missing_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "records.json"
            path.write_text(json.dumps([{"id": "a", "t": 1}, {"id": "b"}]), encoding="utf-8")
            report = IngestionReport()
            records = list(iter_dataset(directory, field_map={"message_id": "id", "timestamp": "t"}, report=report))
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["provenance"]["record_index"], 0)
            self.assertEqual(report.missing_field_records, 1)

    def test_loader_nested_json_multiple_files_and_malformed(self):
        with tempfile.TemporaryDirectory() as directory:
            sub = Path(directory) / "nested"
            sub.mkdir()
            (sub / "a.json").write_text(json.dumps({"records": [{"id": "1", "t": 10}]}), encoding="utf-8")
            (sub / "b.jsonl").write_text('{"id": "2", "t": 20}\n{bad json\n', encoding="utf-8")
            report = IngestionReport()
            records = list(iter_dataset(directory, field_map={"message_id": "id", "timestamp": "t"}, record_key="records", report=report))
            self.assertEqual(len(records), 2)
            self.assertGreaterEqual(report.malformed_records, 1)

    def test_veremi_parser_timestamp_conversion_and_gt_isolation(self):
        raw = {
            "rcvTime": "12600442361408",
            "sendTime": "12600440832645",
            "sender_id": "veh_3923",
            "sender_alias": "4302773759",
            "messageID": "28130",
            "attacker": 1,
            "sender": {"pos": "216422.0,452642.0,0.0", "spd": "11.6", "acl": "-0.1", "hed": "155.5"},
        }
        report = IngestionReport()
        rec, gt = parse_veremi_record(
            raw, scenario="test", split="Validation", receiver_id="veh_4079",
            source_file="test.zip", archive_member="veh_4079.json", record_index=0, report=report,
        )
        self.assertIsNotNone(rec)
        self.assertEqual(gt, "malicious")
        self.assertNotIn("attacker", rec)
        self.assertNotIn("ground_truth", rec)
        self.assertAlmostEqual(rec["timestamp"], 12600.440832645, places=6)
        self.assertIsNone(rec["receiver_pos_noise_x"])
        self.assertIsNone(rec["receiver_pos_noise_y"])
        stripped = strip_ground_truth({"x": 1, "attacker": 1, "ground_truth": "malicious"})
        self.assertEqual(stripped, {"x": 1})

    def test_veremi_parser_reports_unparseable_timestamp(self):
        raw = {
            "rcvTime": "not_a_number",
            "sendTime": "1000",
            "sender_id": "veh_1",
            "sender_alias": "111",
            "messageID": "1",
            "sender": {"pos": "0,0,0", "spd": "1", "acl": "0", "hed": "0"},
        }
        report = IngestionReport()
        rec, gt = parse_veremi_record(
            raw, scenario="test", split="Train", receiver_id="veh_2",
            source_file="test.zip", archive_member="veh_2.json", record_index=0, report=report,
        )
        self.assertIsNone(rec)
        self.assertIsNone(gt)
        self.assertEqual(report.unparseable_timestamp_records, 1)

    def test_geographic_and_cartesian_distance(self):
        self.assertAlmostEqual(_distance((0.0, 0.0), (3.0, 4.0), "cartesian"), 5.0)
        geo_d = _distance((48.76, 11.42), (48.77, 11.42), "geographic")
        self.assertGreater(geo_d, 1000.0)
        self.assertLess(geo_d, 1200.0)

    def test_trajectory_features_speed_accel_heading_and_edge_cases(self):
        records = [
            {"split": "Train", "scenario": "s", "receiver_id": "r1", "sender_id": "s1", "pseudonym": "p1", "timestamp": 1.0, "receiver_time": 1.01, "x": 0.0, "y": 0.0, "speed": 10.0, "acceleration": 0.0, "heading": 0.0},
            {"split": "Train", "scenario": "s", "receiver_id": "r1", "sender_id": "s1", "pseudonym": "p1", "timestamp": 2.0, "receiver_time": 2.01, "x": 0.0, "y": 10.0, "speed": 12.0, "acceleration": 2.0, "heading": 0.0},
            {"split": "Train", "scenario": "s", "receiver_id": "r1", "sender_id": "s1", "pseudonym": "p1", "timestamp": 2.0, "receiver_time": 2.01, "x": 0.0, "y": 10.0, "speed": 12.0, "acceleration": 2.0, "heading": 0.0},
            {"split": "Train", "scenario": "s", "receiver_id": "r1", "sender_id": "s1", "pseudonym": "p1", "timestamp": 1.5, "receiver_time": 1.51, "x": 0.0, "y": 5.0, "speed": 12.0, "acceleration": 2.0, "heading": 0.0},
        ]
        rep = PreprocessingReport()
        out = list(enrich_trajectory(records, identity_fields=("split", "scenario", "receiver_id", "sender_id", "pseudonym"), report=rep))
        self.assertTrue(out[0]["features"]["insufficient_context"])
        self.assertAlmostEqual(out[1]["features"]["derived_speed_mps"], 10.0)
        self.assertAlmostEqual(out[1]["features"]["speed_error_mps"], 2.0)
        self.assertAlmostEqual(out[1]["features"]["derived_acceleration_mps2"], 2.0)
        self.assertAlmostEqual(out[1]["features"]["acceleration_error_mps2"], 0.0)
        self.assertAlmostEqual(out[1]["features"]["heading_error_deg"], 0.0)
        self.assertEqual(out[2]["features"]["record_status"], "suspicious_zero_dt")
        self.assertEqual(out[3]["features"]["record_status"], "suspicious_negative_dt")
        self.assertEqual(rep.suspicious_zero_dt, 1)
        self.assertEqual(rep.suspicious_negative_dt, 1)

    def test_identity_boundary_and_receiver_separation(self):
        records = [
            {"receiver_id": "r1", "sender_id": "s", "pseudonym": "p1", "timestamp": 1.0, "x": 0.0, "y": 0.0},
            {"receiver_id": "r1", "sender_id": "s", "pseudonym": "p2", "timestamp": 2.0, "x": 100.0, "y": 0.0},
            {"receiver_id": "r2", "sender_id": "s", "pseudonym": "p2", "timestamp": 3.0, "x": 200.0, "y": 0.0},
        ]
        output = list(enrich_trajectory(records, identity_fields=("receiver_id", "sender_id", "pseudonym")))
        self.assertTrue(output[1]["features"]["insufficient_context"])
        self.assertTrue(output[2]["features"]["insufficient_context"])

    def test_gateway_decisions_and_threshold_config(self):
        cfg = ContextualConfig(max_implied_speed=50.0, max_speed_error=2.0, flag_ratio=0.8)
        gw = SemanticSecurityGateway(cfg)
        self.assertEqual(gw.evaluate({"insufficient_context": True}).decision, "INSUFFICIENT_CONTEXT")
        self.assertEqual(gw.evaluate({"insufficient_context": False, "implied_speed_mps": 10.0, "speed_error_mps": 0.5}).decision, "ACCEPT")
        self.assertEqual(gw.evaluate({"insufficient_context": False, "implied_speed_mps": 10.0, "speed_error_mps": 1.7}).decision, "FLAG")
        self.assertEqual(gw.evaluate({"insufficient_context": False, "implied_speed_mps": 60.0, "speed_error_mps": 0.5}).decision, "REJECT")

    def test_metrics_empty_and_class_imbalance_and_per_attack(self):
        empty = evaluate_predictions([])
        self.assertEqual(empty["messages"], 0)
        self.assertEqual(empty["precision"], 0.0)
        preds = [
            {"ground_truth": "benign", "detected": False, "baseline_detected": False, "reason": "CONTEXT_ACCEPT"},
            {"ground_truth": "benign", "detected": False, "baseline_detected": False, "reason": "CONTEXT_ACCEPT"},
            {"ground_truth": "malicious", "detected": True, "baseline_detected": False, "reason": "REPORTED_SPEED_INCONSISTENT"},
        ]
        m = evaluate_predictions(preds)
        self.assertEqual(m["TP"], 1)
        self.assertEqual(m["TN"], 2)
        self.assertEqual(m["additional_contextual_detections"], 1)

    def test_actual_veremi_sample_if_present(self):
        zp = Path("data/raw/InTAS_highway_2_constantSpeedOffset/Validation/InTAS_highway_2_constantSpeedOffset.zip")
        gt_path = Path("data/raw/InTAS_highway_2_Validation_groundTruth.json")
        if not zp.exists() or not gt_path.exists():
            self.skipTest("VeReMi NextGen archive not present")
        gt_keys = load_ground_truth_keys(gt_path)
        rep = IngestionReport()
        recs = []
        for r in iter_veremi_archive(zp, scenario="constantSpeedOffset", split="Validation", report=rep, gt_keys=gt_keys, include_ground_truth=False):
            self.assertNotIn("attacker", r)
            self.assertNotIn("_eval_ground_truth", r)
            recs.append(r)
            if len(recs) >= 200:
                break
        self.assertEqual(len(recs), 200)
        self.assertEqual(rep.unmatched_records, 0)
        self.assertIsNotNone(recs[0]["receiver_pos_noise_x"])
        self.assertIsNotNone(recs[0]["receiver_pos_noise_y"])
        ok, _ = validate_baseline_record(recs[0], BaselineConfig())
        self.assertTrue(ok)


if __name__ == "__main__":
    unittest.main()
