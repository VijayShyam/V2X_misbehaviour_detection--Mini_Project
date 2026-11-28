# Receiver-Coordinate Trust and Error-Model Audit

Audit date: 2026-11-28.

## Observed data facts

The raw VeReMi NextGen `InTAS_highway_2` Validation archive contains both
`receiver.pos` and `receiver.pos_noise` in every one of its 17,977 receiver-log
observations across 152 receivers. The coordinates are Cartesian UTM meters,
and the normalized loader now preserves the two horizontal receiver-noise
components as `receiver_pos_noise_x` and `receiver_pos_noise_y`.

For the benign Validation scenario, the magnitude of the provided receiver
position-noise vector is:

| Statistic | Magnitude (m) |
|---|---:|
| Minimum | 0.535 |
| Median | 4.144 |
| 95th percentile | 5.714 |
| Maximum | 7.288 |
| Mean | 3.811 |

The same noise summary is present in the constant-position-offset Validation
archive because the receiver observations are unchanged by that attack. The
receiver-noise components are comparatively stable within a receiver: the
median per-receiver standard deviation is approximately 0.085 m for x and
0.081 m for y, while the maximum is approximately 0.197 m and 0.204 m.

## Trust conclusion

The dataset provides a usable *simulator error field*, but not a trustworthy
real-world receiver-coordinate error model. In particular, the repository does
not establish:

- whether `receiver.pos` is an independently measured position or simulator
  ground truth plus the supplied noise;
- the distribution family, temporal correlation, or calibration procedure for
  `receiver.pos_noise`;
- whether receiver coordinates are independent across receivers; or
- whether the same error behavior applies outside this simulator scenario.

Therefore the supplied noise may be used to build a sensitivity analysis and a
simulation-aware detector, but it must not be described as externally validated
position uncertainty. A multi-receiver detector should report performance under
explicit uncertainty assumptions and include a no-noise/oracle sensitivity
comparison.

## Implication for the next detector

Receiver coordinates are suitable for a Validation-only prototype using an
uncertainty margin derived from `receiver.pos_noise`. The margin must be frozen
before Test evaluation. The detector should also retain an explicit
`coordinate_uncertainty_assumption` in its configuration so that results are not
mistaken for validation of real-world GPS accuracy.
