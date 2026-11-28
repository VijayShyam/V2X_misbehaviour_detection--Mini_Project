# Final Experiment Report: VeReMi NextGen Contextual Trajectory Validation

## 1. Implemented Functionality
- **Dataset Ingestion (`v2x/dataset_loader.py`)**: Streams VeReMi NextGen `.zip` archives (`InTAS_highway_2` benign + 5 attack scenarios), preserves `source_file`, `archive_member`, `record_index`, `receiver_id`, `sender_id`, `pseudonym`, `scenario`, and `split`, validates against official `(sender_id, messageID)` ground-truth files, and strips all ground-truth/attacker fields from detector inputs.
- **Preprocessing (`v2x/preprocess.py`)**: Normalizes nanosecond timestamps to seconds, computes pairwise trajectory features (`delta_t_s`, `displacement_m`, `derived_speed_mps`, `speed_error_mps`, `derived_acceleration_mps2`, `acceleration_error_mps2`, `heading_error_deg` using compass CW North=+y convention, `message_delay_s`), handles `dt <= 0`, large gaps (`> 5.0 s`), and identity/pseudonym boundaries.
- **Detectors (`v2x/detectors.py`, `v2x/contextual_detector.py`, `v2x/semantic_gateway.py`)**: Stateless baseline plausibility (`A`), deterministic contextual trajectory validation (`B`), and combined Baseline + Semantic Security Gateway (`C`) returning `ACCEPT`, `FLAG`, `REJECT`, or `INSUFFICIENT_CONTEXT`.
- **Threshold Selection**: Frozen from official `Validation` split (`veremi_contextual_v2`, method `validation_grid_search_fpr_le_0.015`): `max_implied_speed=60.0 m/s`, `max_speed_error=1.2 m/s`, `max_acceleration_error=1.0 m/s^2`, `max_heading_error=35.0 deg`.

## 2. Measured Results (Official Test Split)

### 2.1 Overall Comparison (Receiver-Log Observations, N=265554)
| Configuration | TP | FP | TN | FN | Precision | Recall | F1 | FPR | Legit Accept | Baseline Missed | Additional Detections |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A. Baseline only | 568 | 0 | 227900 | 37086 | 1.0000 | 0.0151 | 0.0297 | 0.0000 | 1.0000 | 37086 | 0 |
| B. Contextual only | 27316 | 1224 | 226676 | 10338 | 0.9571 | 0.7254 | 0.8253 | 0.0054 | 0.9946 | 37086 | 26771 |
| C. Baseline + Gateway | 27339 | 1224 | 226676 | 10315 | 0.9571 | 0.7261 | 0.8257 | 0.0054 | 0.9946 | 37086 | 26771 |

### 2.2 Deduplicated Transmitted-Message Comparison (Unique `(scenario, sender_id, message_id)`, N=113352)
| Configuration | TP | FP | TN | FN | Precision | Recall | F1 | FPR | Additional Detections |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A. Baseline only | 186 | 0 | 97008 | 16158 | 1.0000 | 0.0114 | 0.0225 | 0.0000 | 0 |
| C. Baseline + Gateway | 12370 | 613 | 96395 | 3974 | 0.9528 | 0.7569 | 0.8436 | 0.0063 | 12184 |

### 2.3 Per-Attack Results (Test Split, Receiver Observations)
| Scenario | N | Malicious | Baseline Recall (A) | Combined Recall (C) | Combined Precision | Combined F1 | Combined FPR | Additional Detections |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| InTAS_highway_2 | 44259 | 0 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0051 | 0 |
| InTAS_highway_2_constantSpeedOffset | 44259 | 8900 | 0.0631 | 0.9136 | 0.9796 | 0.9455 | 0.0048 | 7569 |
| InTAS_highway_2_constantPositionOffset | 44259 | 8710 | 0.0000 | 0.0573 | 0.7338 | 0.1063 | 0.0051 | 499 |
| InTAS_highway_2_feignedBraking | 44259 | 3496 | 0.0017 | 0.9196 | 0.9228 | 0.9212 | 0.0066 | 3209 |
| InTAS_highway_2_randomPositionOffset | 44259 | 8280 | 0.0000 | 0.9359 | 0.9769 | 0.9560 | 0.0051 | 7749 |
| InTAS_highway_2_reversedHeading | 44259 | 8268 | 0.0000 | 0.9367 | 0.9751 | 0.9555 | 0.0055 | 7745 |

### 2.4 Computational Performance (Full Test Split, N=265554)
- Total pipeline time (preprocess + detect + evaluate): `39.609 s`
- Throughput: `6704.4 msg/s`
- Peak traced memory: `796.93 MB`
- Combined detector latency: mean `0.00476 ms`, p95 `0.00508 ms`, p99 `0.00975 ms`

## 3. Interpretation & Central Conclusion
On the official VeReMi NextGen `InTAS_highway_2` Test split (265554 receiver observations; 37654 malicious, 227900 benign):
- **Baseline (A)** detected `568` malicious messages (recall `0.0151`), missing `37086` messages whose reported fields remained within stateless physical bounds.
- **Combined Baseline + Semantic Security Gateway (C)** detected `26771` additional malicious messages missed by the baseline (total TP=`27339`, recall=`0.7261`, F1=`0.8257`), with a false-positive rate of `0.0054` (`1224` / `227900`) and mean per-message latency of `0.00476 ms`.
- **Attack-specific finding**: Contextual trajectory validation is highly effective on `constantSpeedOffset`, `feignedBraking`, `randomPositionOffset`, and `reversedHeading`. Pairwise kinematics do not observe a constant spatial translation because it cancels in `pos[t] - pos[t-1]`; the small residual `constantPositionOffset` detection comes from the independently available communication-range check, not from trajectory differences.

## 4. Limitations & Future Work
- Evaluated on the `InTAS_highway_2` subset (5 attack types; 0 pseudonym changes observed within splits).
- Single-sender pairwise kinematic checks cannot detect constant spatial offsets (`constantPositionOffset`). The current receiver-distance check detects only a small residual; stronger detection requires validated multi-receiver cross-validation or map/RSU geometry.
- Simulated authentication in the synthetic prototype is not cryptographic verification.
