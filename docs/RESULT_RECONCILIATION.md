# Result Reconciliation

Audit date: 2026-11-28.

## Authoritative source

The authoritative result source is the output of `v2x.run_experiment` using the frozen configuration in `configs/thresholds.veremi_nextgen.json`. The generated files are:

- `results/metrics/overall_comparison.csv`
- `results/metrics/deduplicated_comparison.csv`
- `results/per_attack/per_attack_baseline.csv`
- `results/per_attack/per_attack_combined.csv`
- `results/confusion_matrices/test_confusion_matrices.csv`

A full rerun in a temporary output directory reproduced the stored counts and metrics. Latency fields are benchmark measurements and naturally vary between runs.

## Receiver-log test results (N=265,554)

| Configuration | TP | FP | TN | FN | Precision | Recall | F1 | FPR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A baseline | 568 | 0 | 227,900 | 37,086 | 1.0000 | 0.0151 | 0.0297 | 0.0000 |
| B contextual | 27,316 | 1,224 | 226,676 | 10,338 | 0.9571 | 0.7254 | 0.8253 | 0.0054 |
| C combined | 27,339 | 1,224 | 226,676 | 10,315 | 0.9571 | 0.7261 | 0.8257 | 0.0054 |

These values reconcile the previously reported alternatives: `0.7261` recall and `0.8257` F1 are the current CSV-derived combined values. The older `0.7038` / `0.8115` pair is stale for the current checked-in dataset/configuration.

## Validation and configuration discrepancy

The threshold JSON records `selection_method = validation_grid_search_fpr_le_0.015`, while the methodology text says the target was `FPR <= 0.02`. This is a documentation inconsistency, not a test-set metric discrepancy. The exact selection rule used for the frozen configuration must be confirmed from the historical threshold-selection run before claiming a 0.02 target.

## Metric checks

The stored confusion matrices satisfy the stated formulas. For combined receiver observations:

- Precision = `27,339 / (27,339 + 1,224) = 0.9571`.
- Recall = `27,339 / (27,339 + 10,315) = 0.7261`.
- F1 = `0.8257`.
- FPR = `1,224 / (1,224 + 226,676) = 0.0054`.

Zero denominators are represented as `0.0` by `evaluate_predictions()`.

## Required follow-up

Generate all future narrative tables from the CSVs or directly from the structured run output. Do not manually copy headline values between README, paper, and reports.
