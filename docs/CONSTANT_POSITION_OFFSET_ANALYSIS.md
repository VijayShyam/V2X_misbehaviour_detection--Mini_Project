# Constant-Position-Offset Analysis

Audit date: 2026-11-28.

## Mathematical limitation

For a reported position `p(t) = p_true(t) + b`, where `b` is a constant spatial offset, the pairwise displacement used by the current preprocessor is:

`p(t) - p(t-1) = [p_true(t) + b] - [p_true(t-1) + b] = p_true(t) - p_true(t-1)`.

Therefore `derived_speed_mps`, displacement, derived heading, and the pairwise kinematic errors are unchanged by the constant offset. Lowering a kinematic threshold would increase false positives without making this attack observable.

## Fields actually available

The local VeReMi records contain `receiver.pos` as well as `sender.pos`. The loader parses these into `receiver_x` and `receiver_y`, and preprocessing derives `comm_distance_m`. This supports a sender-to-receiver range plausibility check. The current configuration uses `max_comm_range_m=330.0` m.

The dataset does not currently provide an implemented independent receiver-consensus model, RSU map geometry, or a calibrated sensor-error model for deciding whether receiver coordinates are trustworthy enough for triangulation.

## Measured result

On the frozen Test split, `constantPositionOffset` combined recall is `0.0573` (`499 / 8,710`), with `181` benign false positives in that scenario. This is not evidence that pairwise trajectory validation solves the attack: the residual detections are attributable to the communication-range feature. The dominant failure mode remains the unobservable constant translation.

## Candidate improvements

1. Multi-receiver agreement: compare the claimed sender position against independently received observations and aggregate only when receiver identities and timestamps support a valid comparison.
2. Range consistency: compare reported sender-to-receiver distance with expected communication geometry and an empirically validated error bound; this requires threshold selection on Validation, not Test.
3. Road/map constraints: test whether a claimed position lies on a permitted road corridor, with a documented map version and coordinate transform.
4. Cross-vehicle agreement: compare relative motion or shared-neighbor geometry while accounting for synchronized timestamps, duplicate receptions, and sensor noise.

These are proposed experiments, not implemented or measured improvements. The next safe step is to design one feature using the available receiver coordinates, tune it on Validation, and compare it against the frozen baseline on Test without changing the threat model.
