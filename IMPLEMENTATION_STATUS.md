# Implementation Status

## Verified implemented

| Area | Status | Evidence |
|---|---|---|
| VeReMi NextGen ZIP ingestion | IMPLEMENTED | `v2x/dataset_loader.py`, dataset audit |
| Ground-truth isolation | IMPLEMENTED | loader/evaluator audit and passing tests |
| Timestamp normalization and kinematic features | IMPLEMENTED | `v2x/preprocess.py` |
| Stateless baseline plausibility | IMPLEMENTED | `v2x/detectors.py` |
| Contextual trajectory validation | IMPLEMENTED | `v2x/contextual_detector.py` |
| Semantic Security Gateway decisions | IMPLEMENTED | `v2x/semantic_gateway.py` |
| Receiver-log and deduplicated evaluation | IMPLEMENTED | `v2x/run_experiment.py` |
| Per-attack metrics and confusion matrices | IMPLEMENTED | `results/per_attack/`, `results/confusion_matrices/` |
| Scaling benchmark | IMPLEMENTED/MEASURED | `results/performance/scaling_benchmark.csv` |
| SVG graph generation | IMPLEMENTED/MEASURED | `v2x/reporting.py`, `results/plots/` |

## Verified absent or out of scope

- Cryptographic signature or PKI verification: **NOT IMPLEMENTED**.
- LLM-based analysis: **NOT IMPLEMENTED**.
- Production vehicle, OBU, RSU, or safety-control integration: **NOT IMPLEMENTED**.
- A validated multi-receiver consensus detector for the final reported result:
  **NOT ESTABLISHED**.
- Cross-scenario generalization study: **NOT MEASURED** in the supplied results.
- Threshold-sensitivity curves: **NOT AVAILABLE** as a reproducible artifact.
- Adversarial-evasion experiment: **NOT AVAILABLE** as a reproducible artifact.

## Test evidence

The repository test command `/usr/bin/python -m unittest discover -s tests -q`
completed successfully: **22 tests passed**. The VS Code test controller did not
discover these unittest files, so the terminal unittest result is the applicable
execution evidence.

## Important implementation boundary

The synthetic prototype in `tests/test_project.py` and the VeReMi pipeline are
related but distinct evaluation layers. Synthetic tests validate targeted
behavior such as the B3 position jump. The final quantitative claims come from
the VeReMi Test CSVs, not from the 13-message synthetic fixture.
