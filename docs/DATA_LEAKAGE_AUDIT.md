# Data Leakage Audit

Audit date: 2026-11-28.

## Data-flow boundary

The detector-facing record contains message identity, timing, position, sender kinematics, receiver position, provenance, and derived features. It does not contain `attacker`, `ground_truth`, `attack_type`, or `_eval_*` fields.

The evaluator owns a separate label map keyed by complete observation provenance: `(split, scenario, receiver_id, sender_id, message_id, archive_member, record_index)`. The official `(sender_id, messageID)` key is still used to verify ground-truth coverage and to aggregate unique transmissions, but it is not sufficient to preserve observation-level labels. `iter_veremi_archive()` populates the side map while yielding detector-safe records.

## Findings

Before this audit, labels were attached to temporary records as `_eval_ground_truth` and `_eval_attack_type`, then filtered immediately before detector calls. No detector branch read them, but the intermediate structure was unnecessarily exposed to preprocessing. This was corrected by removing that intermediate transport from the experiment pipeline.

The official ground-truth join key is still checked against every parsed transmission. The full local run reported 599,622 valid records and zero unmatched keys.

## Tests

`tests/test_ground_truth_isolation.py` verifies both:

1. Parser output returns the label separately and excludes injected label fields from the detector record.
2. Archive loading can populate an evaluator-owned side map while yielded records remain free of evaluation metadata.

The detector APIs themselves accept only message records or derived feature dictionaries; no ground-truth parameter is present.

## Remaining limitation

The raw attack scenario name is used by the evaluator for per-attack reporting and is not a detector feature. Future detector APIs should continue to enforce this separation structurally, ideally with separate detector-record and evaluation-record types.
