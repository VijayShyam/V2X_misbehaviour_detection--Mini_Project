# Dataset Audit

Audited 2026-11-25 against the local `data/raw/` archives without modifying any raw files.

## Source & Version
- Dataset: **VeReMi NextGen** (`InTAS_highway_2` highway scenario subset)
- Official sources: Zenodo `19665762`, `https://veremi-dataset.github.io/veremi-nextgen/`, `https://github.com/VeReMi-dataset/VeReMi-NextGen`
- Environment: Ingolstadt Traffic Scenario (`InTAS`), `highway_2` (UTM Cartesian coordinates, `x` in `[216148.97, 216797.94]` m, `y` in `[449728.32, 454215.27]` m, `z=0.0`).

## Split & Record Counts (Per Scenario)
| Split | Receiver Files | Receiver Observations | Unique Transmissions `(sender_id, messageID)` | GT Match |
|---|---:|---:|---:|---:|
| Train | 482 | 37,701 | 19,186 | 19,186 / 19,186 (100%) |
| Validation | 152 | 17,977 | 7,023 | 7,023 / 7,023 (100%) |
| Test | 476 | 44,259 | 18,892 | 18,892 / 18,892 (100%) |

## Attacker Counts (`attacker == 1` vs `attacker == 0` in Receiver Observations)
| Scenario | Train (`0` / `1`) | Validation (`0` / `1`) | Test (`0` / `1`) |
|---|---:|---:|---:|
| `InTAS_highway_2` (benign) | 37,701 / 0 | 17,977 / 0 | 44,259 / 0 |
| `InTAS_highway_2_constantPositionOffset` | 29,870 / 7,831 | 14,730 / 3,247 | 35,549 / 8,710 |
| `InTAS_highway_2_constantSpeedOffset` | 30,171 / 7,530 | 13,979 / 3,998 | 35,359 / 8,900 |
| `InTAS_highway_2_feignedBraking` | 35,001 / 2,700 | 16,218 / 1,759 | 40,763 / 3,496 |
| `InTAS_highway_2_randomPositionOffset` | 29,867 / 7,834 | 14,813 / 3,164 | 35,979 / 8,280 |
| `InTAS_highway_2_reversedHeading` | 31,041 / 6,660 | 15,046 / 2,931 | 35,991 / 8,268 |

Note: `InTAS_highway_2_feignedBraking (1)` is a byte-for-byte duplicate of `InTAS_highway_2_feignedBraking` (identical SHA-256 across Train/Validation/Test zips) and is excluded from double-counting.

## Data Quality Findings
- Missing / `NaN` / `z != 0` values in `InTAS_highway_2` (benign): `0` across all 99,937 records.
- Pseudonym changes (`sender_alias` per `sender_id`) within a split: `0` (1-to-1 in `highway_2`).
- Message delay (`rcvTime - sendTime`): `0.944 ms` to `2.922 ms` (`0.000944 s` to `0.002922 s`).
- Speed range in benign data: `0.00` to `55.57 m/s`; Acceleration: `-9.00` to `+3.10 m/s^2`; Heading: `0.00` to `360.00 deg` (compass CW from North/+y).
