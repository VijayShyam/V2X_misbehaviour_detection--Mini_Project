# Experiment Methodology

- **Official splits preserved**:
  - `Train` (37,701 obs/scenario): feature distribution analysis only.
  - `Validation` (17,977 obs/scenario): grid-search threshold selection targeting `FPR <= 0.015` while maximizing `F1`.
  - `Test` (44,259 obs/scenario; 265,554 total across 6 scenarios): frozen evaluation using `configs/thresholds.veremi_nextgen.json`.
- **Configurations**:
  - **A (Baseline only)**: stateless plausibility (`x in [200000, 230000]`, `y in [440000, 465000]`, `speed in [0, 70] m/s`, `accel in [-10, 10] m/s^2`, `heading in [0, 360)`, `0 <= delay <= 2.0 s`).
  - **B (Contextual only)**: `max_implied_speed=60.0 m/s`, `max_speed_error=1.2 m/s`, `max_acceleration_error=1.0 m/s^2`, `max_heading_error=35.0 deg`, `flag_ratio=1.0`.
  - **C (Baseline + Semantic Security Gateway)**: baseline check followed by contextual validation.
- **Evaluation units**: Both receiver-log observations (`N=265,554`) and deduplicated transmissions (`(scenario, sender_id, message_id)`, `N=113,352`) are reported.
