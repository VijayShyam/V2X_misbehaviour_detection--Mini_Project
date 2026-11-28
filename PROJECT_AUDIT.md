# Project Audit

Updated 2026-11-25 after full VeReMi NextGen (`InTAS_highway_2`) integration.

- **Synthetic prototype preserved**: `v2x/scenarios.py`, `v2x/detectors.py` (`validate_baseline`, `SemanticGateway`), and `tests/test_project.py` remain intact and pass (7/7 tests).
- **Verified dataset integration**: `data/raw/` contains `InTAS_highway_2` benign and 5 attack scenarios (`constantPositionOffset`, `constantSpeedOffset`, `feignedBraking`, `randomPositionOffset`, `reversedHeading`) across official `Train`, `Validation`, and `Test` splits, plus official ground-truth JSONs. (`InTAS_highway_2_feignedBraking (1)` is a byte-identical duplicate and excluded.)
- **Ground-truth isolation**: `v2x/dataset_loader.py` strips all `attacker` and label fields from detector inputs; ground truth is attached post-hoc by `v2x/run_experiment.py` / `v2x/evaluate.py` using `(sender_id, messageID)`.
- **No fabricated claims**: All metrics, confusion matrices, scaling benchmarks, and SVG plots under `results/` are generated directly from actual runs.
