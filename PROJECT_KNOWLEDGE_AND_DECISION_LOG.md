# Project Knowledge and Decision Log

## Scope

This project is a software research prototype for Vehicle-to-Everything (V2X)
communication security. It evaluates whether contextual and temporal consistency
checks add detection capability beyond a stateless plausibility baseline. It is
not a production V2X stack, cryptographic authentication system, vehicle-control
system, or claim of universal attack detection.

## Current research question

> Does contextual and semantic validation improve detection of selected
> malicious or misleading V2X messages that pass the baseline validation checks
> implemented in the prototype?

## Architecture (verified from the current repository)

`data/raw` → dataset loader and ground-truth isolation → preprocessing and
trajectory features → baseline plausibility (A) → contextual detector / Semantic
Security Gateway (B/C) → post-hoc ground-truth evaluation → CSV metrics, plots,
failure analysis, and reports.

Ground-truth labels and attacker fields are excluded from detector inputs and
attached only after a decision is made. The gateway can return `ACCEPT`, `FLAG`,
`REJECT`, or `INSUFFICIENT_CONTEXT`.

## Dataset and evaluation

- Dataset: VeReMi NextGen, `InTAS_highway_2` subset.
- Splits: official Train, Validation, and Test.
- Test unit: 265,554 receiver-log observations; a separate analysis contains
  113,352 deduplicated transmissions.
- Test composition: 227,900 benign and 37,654 malicious observations across five
  attack scenarios.
- Attack scenarios: constant position offset, constant speed offset, feigned
  braking, random position offset, and reversed heading.
- A byte-identical duplicate feigned-braking archive is excluded from counting.

## Authoritative results decision

The authoritative frozen-Test sources are:

- `results/metrics/overall_comparison.csv`
- `results/metrics/deduplicated_comparison.csv`
- `results/per_attack/per_attack_baseline.csv`
- `results/per_attack/per_attack_combined.csv`
- `results/confusion_matrices/test_confusion_matrices.csv`

The checked-in reconciliation states that a full rerun reproduced stored counts
and metrics. Latency values are benchmark measurements and may vary between
runs. The current combined receiver-observation result is recall `0.7261`, F1
`0.8257`, and FPR `0.0054`; the older `0.7038` / `0.8115` pair is stale for the
current checked-in dataset and configuration.

## Decisions and unresolved conflicts

1. Use the frozen Test CSVs as the numerical source for future tables and slides.
2. Report both receiver-log and deduplicated-transmission analyses when the
   evaluation unit matters.
3. Describe `auth_ok` in the synthetic prototype as simulated authentication;
   do not claim cryptographic verification.
4. Do not claim LLM implementation; none is present in the inspected code.
5. Preserve the constant-position-offset weakness as a primary limitation.
6. The frozen threshold file records `FPR <= 0.015`, while other project text
   records `FPR <= 0.02`. The repository does not contain the historical grid
   search artifact, so the exact selection procedure remains unverified.
7. The current PPT contains an earlier 13-message synthetic result. It is useful
   for prototype behavior but is not the final VeReMi experiment result.
8. Overleaf/report-source integration is pending the user-provided source.

## Evidence labels

- **VERIFIED**: supported by current source, checked-in documentation, or stored
  structured output.
- **IMPLEMENTED**: present in current source code.
- **MEASURED**: produced by the recorded experiment or test run.
- **PROPOSED**: not implemented or measured.
- **UNVERIFIED**: evidence is insufficient.

## Required follow-up

- Obtain the original threshold-selection artifact and resolve the 0.015 versus
  0.02 documentation conflict.
- Obtain the Overleaf source and integrate the Results and Discussion section.
- Confirm guide approval and final bibliography before submission.
- If desired, perform a separately documented multi-receiver or map-based
  constant-offset experiment using Validation-selected thresholds.
