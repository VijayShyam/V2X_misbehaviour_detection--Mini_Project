# Decision Log

- 2026-11-25: Preserved the original synthetic detector (`v2x/detectors.py`) and tests (`tests/test_project.py`).
- 2026-11-25: Verified VeReMi NextGen `InTAS_highway_2` schema from `data/raw/` `.zip` archives and official ground-truth JSONs; join key is `(sender_id, messageID)` with 100% overlap across Train/Validation/Test.
- 2026-11-25: Excluded `InTAS_highway_2_feignedBraking (1)` after SHA-256 verification showed it is a byte-identical duplicate of `InTAS_highway_2_feignedBraking`.
- 2026-11-25: Verified SUMO compass heading convention (`0° = North/+y, 90° = East/+x`, `atan2(dx, dy) % 360`) against benign trajectory pairs.
- 2026-11-25: Selected contextual thresholds on the official `Validation` split (`FPR <= 2%` grid search) and froze them in `configs/thresholds.veremi_nextgen.json` prior to `Test` evaluation.
- 2026-11-25: Included `split` and `scenario` in `identity_fields` during trajectory enrichment so state resets cleanly between scenarios.
- 2026-11-25: Reported `constantPositionOffset` negative/near-zero detection result honestly as a structural limitation of single-sender differential kinematics.
