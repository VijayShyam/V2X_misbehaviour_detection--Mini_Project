"""Tests that evaluation labels remain outside detector-facing records."""

import unittest

from v2x.dataset_loader import IngestionReport, iter_veremi_archive, parse_veremi_record


class GroundTruthIsolationTests(unittest.TestCase):
    def test_parser_returns_label_separately(self):
        raw = {
            "rcvTime": "2000000000",
            "sendTime": "1999999000",
            "sender_id": "veh_1",
            "sender_alias": "alias-1",
            "messageID": "7",
            "attacker": 1,
            "ground_truth": "malicious",
            "attack_type": "constantPositionOffset",
            "sender": {"pos": "216000,450000,0", "spd": "10", "acl": "0", "hed": "90"},
        }
        record, label = parse_veremi_record(
            raw,
            scenario="scenario",
            split="Test",
            receiver_id="veh_2",
            source_file="sample.zip",
            archive_member="veh_2.json",
            record_index=0,
            report=IngestionReport(),
        )

        self.assertEqual(label, "malicious")
        self.assertIsNotNone(record)
        self.assertNotIn("attacker", record)
        self.assertNotIn("ground_truth", record)
        self.assertNotIn("attack_type", record)

    def test_archive_sink_keeps_labels_out_of_records_if_dataset_exists(self):
        from pathlib import Path

        archive = Path("data/raw/InTAS_highway_2_constantSpeedOffset/Validation/InTAS_highway_2_constantSpeedOffset.zip")
        gt = Path("data/raw/InTAS_highway_2_Validation_groundTruth.json")
        if not archive.exists() or not gt.exists():
            self.skipTest("VeReMi NextGen archive not present")

        labels = {}
        records = iter_veremi_archive(
            archive,
            scenario="constantSpeedOffset",
            split="Validation",
            report=IngestionReport(),
            ground_truth_sink=labels,
        )
        first = next(records)
        self.assertNotIn("_eval_ground_truth", first)
        self.assertNotIn("attacker", first)
        key = (
            "Validation",
            first["scenario"],
            first["receiver_id"],
            first["sender_id"],
            first["message_id"],
            first["provenance"]["archive_member"],
            first["provenance"]["record_index"],
        )
        self.assertIn(key, labels)


if __name__ == "__main__":
    unittest.main()
