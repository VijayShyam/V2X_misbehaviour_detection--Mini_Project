# Multi-Receiver Constant-Position-Offset Detector

## Implementation

`v2x.multi_receiver_detector` groups observations by
`(scenario, sender_id, message_id)`. It computes the claimed sender-to-receiver
distance for every receiver and marks the transmission suspicious when:

- at least two receiver observations are available;
- at least one observation exceeds the 330 m communication range after the
  receiver's Euclidean `receiver.pos_noise` margin; and
- at least 25% of the group's valid receiver observations violate that bound.

The decision is shared by all observations of a transmission. The detector API
accepts no labels or attacker fields.

## Validation selection

The configuration was selected on the official Validation receiver-log split,
using only candidates with the documented `FPR <= 0.015` constraint. The
uncertainty multiplier was constrained to `1.0`; candidates that ignored the
provided receiver noise were not eligible. The selected configuration is frozen
in `configs/multi_receiver.veremi_nextgen.json`.

## Measured result

| Split | TP | FP | Recall | F1 | Constant-position-offset recall |
|---|---:|---:|---:|---:|---:|
| Validation | 548 | 0 | 0.0363 | 0.0700 | 384 / 3,247 = 0.1183 |
| Test | 963 | 0 | 0.0256 | 0.0499 | 676 / 8,710 = 0.0776 |

The existing single-observation communication-range check detects 499 / 8,710
constant-position-offset Test observations (5.73%). The grouped detector
increases this to 676 / 8,710 (7.76%), but it does not solve the attack. Its
overall recall and F1 are low because constant offsets remain only weakly
observable from the available receiver geometry.

## Interpretation

This is a real cross-receiver aggregation detector, not a claim of triangulated
ground truth. The error field is simulator-provided and has not been externally
calibrated. Results should therefore be reported as simulation-specific and
paired with sensitivity analyses for alternative uncertainty assumptions.
