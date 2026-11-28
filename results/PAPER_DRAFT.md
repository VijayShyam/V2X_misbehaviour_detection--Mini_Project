# Evaluating Contextual Trajectory Consistency Validation for V2X Misbehavior Detection on VeReMi NextGen

## Abstract
Stateless plausibility checks on Vehicle-to-Everything (V2X) Cooperative Awareness Messages (CAMs) fail to detect semantically inconsistent attacks whose reported values remain within nominal physical bounds. We evaluate a deterministic contextual trajectory consistency layer (Semantic Security Gateway) paired with a stateless baseline on the VeReMi NextGen `InTAS_highway_2` benchmark (265554 test receiver observations across benign traffic and five attack types). Using thresholds frozen on the official Validation split, the combined detector increases overall attack recall from 0.0151 (Baseline) to 0.7261 (Combined, F1=0.8257) while maintaining a false-positive rate of 0.0054 and throughput of 6704.4 msg/s. Attack-wise analysis reveals strong detection on `constantSpeedOffset`, `feignedBraking`, `randomPositionOffset`, and `reversedHeading`, alongside a fundamental observability limit for `constantPositionOffset`.

## 1. Methodology
- **Data & Splits**: Official `Train` (threshold-free feature analysis), `Validation` (grid-search threshold selection targeting FPR <= 1.5%), and `Test` (frozen evaluation) splits of VeReMi NextGen `InTAS_highway_2`.
- **Ground-Truth Isolation**: All label and `attacker` fields are stripped prior to detector execution and attached only during post-hoc evaluation via `(sender_id, messageID)`.
- **Features**: Pairwise chronological trajectory kinematics (`derived_speed_mps`, `speed_error_mps`, `acceleration_error_mps2`, `heading_error_deg`) with explicit `INSUFFICIENT_CONTEXT` handling for first messages or large time gaps (`> 5.0 s`).

## 2. Results
See [FINAL_EXPERIMENT_REPORT.md](./FINAL_EXPERIMENT_REPORT.md) and `results/metrics/` for full tables, confusion matrices, and SVG figures.

## 3. Limitations & Future Work
- Constant spatial offsets cancel in single-sender differential kinematics; multi-observer triangulation or road-geometry constraints are needed for `constantPositionOffset`.
- Evaluation covers the `highway_2` subset; urban and multi-pseudonym-change scenarios remain for future benchmarking.
