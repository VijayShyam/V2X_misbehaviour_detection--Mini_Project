# Preprocessing

Implemented in `v2x/preprocess.py` and executed by `v2x/run_experiment.py`, writing processed JSONL files and `data/processed/preprocessing_report.json`.

- **Timestamp normalization**: `sendTime` and `rcvTime` (nanoseconds) converted to seconds (`timestamp`, `receiver_time`); `message_delay_s = receiver_time - timestamp`.
- **Coordinates & Heading**: `sender.pos` (`"x,y,z"`) parsed as UTM Cartesian meters (`z=0.0`). Heading consistency uses SUMO compass convention (`0° = North (+y), 90° = East (+x)`, `atan2(dx, dy) % 360`) when `displacement_m >= 0.5 m`.
- **Edge-case handling**:
  - `dt == 0`: marked `suspicious_zero_dt`, `insufficient_context=True`
  - `dt < 0`: marked `suspicious_negative_dt`, `insufficient_context=True`
  - `dt > 5.0 s`: marked `ordinary_large_gap`, `insufficient_context=True`
  - Missing coordinates/speed: flagged in `missing_values`, never silently dropped
  - Identity/pseudonym/receiver/scenario changes: trajectory state resets cleanly
- **Observed counts across all splits (599,622 total records)**: `ordinary_records=597,894`, `invalid_records=0`, `suspicious_zero_dt=0`, `suspicious_negative_dt=0`, `large_time_gaps=1,728`, `insufficient_context=35,706`, `pseudonym_changes=0`, `receiver_changes=6,657`, `duplicate_transmissions=554,521`.
