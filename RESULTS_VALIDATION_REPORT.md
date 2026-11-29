# Results Validation Report

## Authority

The frozen Test outputs under `results/metrics/`, `results/per_attack/`, and
`results/confusion_matrices/` are treated as authoritative because the repository
reconciliation records a full rerun reproducing their counts and metrics.

## Overall receiver-log results

| Configuration | TP | FP | TN | FN | Precision | Recall | F1 | FPR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A Baseline | 568 | 0 | 227,900 | 37,086 | 1.0000 | 0.0151 | 0.0297 | 0.0000 |
| B Contextual | 27,316 | 1,224 | 226,676 | 10,338 | 0.9571 | 0.7254 | 0.8253 | 0.0054 |
| C Combined | 27,339 | 1,224 | 226,676 | 10,315 | 0.9571 | 0.7261 | 0.8257 | 0.0054 |

The combined configuration detects 26,771 malicious observations missed by the
baseline. Its improvement over contextual-only is small: 23 additional true
positives, recall +0.0006, and F1 +0.0004.

## Attack-specific validation

Combined recall is 0.9136 for constant-speed offset, 0.9196 for feigned braking,
0.9359 for random-position offset, 0.9367 for reversed heading, and 0.0573 for
constant-position offset. The last result is a failure/observability finding,
not evidence of successful general detection.

## Confusion-matrix validation

For the combined configuration, `TP + FP + TN + FN = 27,339 + 1,224 + 226,676 +
10,315 = 265,554`. The stored formulas produce precision 0.9571, recall 0.7261,
F1 0.8257, and FPR 0.0054.

## Performance validation

The scaling benchmark records 39.609 s total pipeline time, 6,704.4 messages/s,
and 796.93 MB peak traced memory for the full Test split. Combined per-message
latency is recorded as mean 0.00476 ms, p95 0.00508 ms, and p99 0.00975 ms in
the overall CSV. These are environment-specific measurements, not deployment
guarantees.

## Caveats

- The exact historical threshold grid, candidate values, tie-breaking rule, and
  selection unit are not recoverable from the current repository.
- `INSUFFICIENT_CONTEXT` observations are not malicious detections.
- The results cover one scenario subset and five attack types.
- The results do not establish cryptographic authenticity, safety, or universal
  V2X attack detection.
