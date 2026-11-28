# Project Audit

Audit date: 2026-11-28. The local project was inspected before changes. No Git metadata is present, so the original tree was backed up at `/home/vijayshyam/v2x-mini-backup-20261128` before edits.

## Inventory and implementation status

| Area | Evidence | Status |
|---|---|---|
| Synthetic baseline and gateway | `v2x/detectors.py`, `v2x/scenarios.py`, `tests/test_project.py` | Implemented and passing (7 tests) |
| VeReMi ingestion | `v2x/dataset_loader.py` | Implemented; streams ZIP members and records provenance |
| Ground-truth join | `load_ground_truth_keys()` and the evaluator side map | Implemented; labels are not detector fields after this audit change |
| Chronological preprocessing | `v2x/preprocess.py`, `v2x/streaming.py` | Implemented; identity-aware state reset and explicit gap handling |
| Baseline detector | `validate_baseline_record()` | Implemented and stateless |
| Contextual detector | `v2x/contextual_detector.py`, `v2x/semantic_gateway.py` | Implemented with configurable checks and explicit decisions |
| Test evaluation | `v2x/evaluate.py`, `v2x/run_experiment.py` | Implemented for receiver observations and deduplicated transmissions |
| Report generation | `v2x/reporting.py`, `v2x/run_experiment.py` | Implemented; metrics and reports are generated from one run |
| Constant-position-offset mitigation | No detector beyond single-sender differential checks | Not implemented; documented as an observability limitation |
| Cryptographic authentication | Synthetic `auth_ok` only in the fixture | Not implemented |

## Verified facts

- Direct unit/integration entry points pass: 7 synthetic tests and 12 dataset-pipeline tests.
- `pytest` is not installed in the selected system Python 3.14.9 environment, so the documented pytest command is currently unavailable.
- A full run in a temporary output directory processed 599,622 records with zero malformed, missing-field, timestamp, or unmatched-ground-truth records.
- The same run reproduced the stored confusion matrices and headline metrics; latency values varied as expected.
- The official local data contains receiver coordinates, so communication-distance checks are observable. It does not by itself provide an independent receiver consensus or map-matched road geometry implementation.

## Issues found and disposition

1. Evaluation labels were previously carried through intermediate records under `_eval_*`, even though they were stripped immediately before detector calls. The pipeline now keeps labels in an evaluator-owned side map and passes only label-free records through ingestion, preprocessing, and detector execution.
2. The root `README.md` and `RESULTS_SUMMARY.md` contained stale headline values relative to `results/metrics/overall_comparison.csv`. The reconciliation record in `docs/RESULT_RECONCILIATION.md` identifies the authoritative values and the documentation update.
3. `InTAS_highway_2_constantPositionOffset` remains poorly observable to pairwise single-sender kinematics because a constant translation cancels in successive differences. No threshold was lowered to manufacture detection.
4. The full experiment materializes split lists and performs repeated evaluation passes. This is acceptable for the current 599,622-record benchmark but is a measurable scaling/memory limitation for larger datasets.

## Unresolved questions

- Whether future experiments should treat receiver-log observations or unique transmissions as the primary statistical unit. Both are retained, but they answer different questions.
- Whether the receiver position fields are independently trustworthy enough for a multi-receiver spatial-consistency detector. Their presence is verified; their sensor-error model is not.
- Whether a future map/RSU source is available and licensed for the selected scenario.
