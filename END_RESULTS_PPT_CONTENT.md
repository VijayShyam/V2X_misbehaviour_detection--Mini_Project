# End Results PPT Content

Use the existing BMSCE deck style and replace the current synthetic-only Results
slide with the following measured-results section. All figures should cite the
source CSV in the speaker notes.

## Slide 1 — Experimental setup

- VeReMi NextGen, `InTAS_highway_2`.
- Official Train/Validation/Test split; frozen Test evaluation.
- Test: 265,554 receiver observations; 227,900 benign and 37,654 malicious.
- Five attack types: constant position, constant speed, feigned braking, random
  position, reversed heading.
- Configurations: baseline, contextual-only, baseline + gateway.
- Metrics: TP/FP/TN/FN, precision, recall, F1, FPR, legitimate acceptance.

## Slide 2 — Overall detection performance

Place `results/plots/precision_recall_f1.svg` and
`results/plots/false_positive_rate.svg` as separate visuals.

| Configuration | Precision | Recall | F1 | FPR |
|---|---:|---:|---:|---:|
| Baseline | 1.0000 | 0.0151 | 0.0297 | 0.0000 |
| Contextual | 0.9571 | 0.7254 | 0.8253 | 0.0054 |
| Combined | 0.9571 | 0.7261 | 0.8257 | 0.0054 |

Speaker note: contextual validation provides the large improvement; the baseline
adds only 23 true positives beyond contextual-only on this Test split.

## Slide 3 — Confusion matrices

Use three labelled matrices from `results/confusion_matrices/test_confusion_matrices.csv`:

- Baseline: TP 568, FP 0, TN 227,900, FN 37,086.
- Contextual: TP 27,316, FP 1,224, TN 226,676, FN 10,338.
- Combined: TP 27,339, FP 1,224, TN 226,676, FN 10,315.

Explain that malicious is the positive class and that counts are receiver-log
observations, not unique transmissions.

## Slide 4 — Attack-wise detection

Use `results/plots/baseline_vs_combined_detection.svg`.

Combined recall: constant speed 91.36%, feigned braking 91.96%, random position
93.59%, reversed heading 93.67%, constant position 5.73%. Emphasize that the
constant-position result is the dominant failure case.

## Slide 5 — Gateway contribution

Show a compact contribution table:

- Baseline missed malicious: 37,086.
- Additional contextual detections in combined result: 26,771.
- Contextual-only → combined: TP 27,316 → 27,339; recall 72.54% → 72.61%;
  F1 0.8253 → 0.8257.

Conclusion: the gateway is measurably valuable relative to the stateless
baseline, while the baseline adds only a small incremental benefit beyond the
contextual detector in this experiment.

## Slide 6 — Computational performance

Use `results/plots/throughput_vs_dataset_size.svg` and
`results/plots/latency_distribution.svg`.

- Full Test pipeline: 39.609 s.
- Throughput: 6,704.4 messages/s.
- Peak traced memory: 796.93 MB.
- Combined mean/p95/p99 latency: 0.00476/0.00508/0.00975 ms.

State the hardware and exact runtime environment in the final deck only after
the team confirms the benchmark machine details.

## Slide 7 — Limitations and failure analysis

- Constant-position offset recall: 5.73% (499/8,710).
- Pairwise position differences cancel a constant translation.
- Residual detections are attributable to communication-range checking, not a
  solved trajectory-detection problem.
- 16,712 Test observations lack usable prior context.
- One scenario subset; no universal attack or deployment claim.
- No cryptographic authentication or LLM implementation.

## Slide 8 — Final findings

The contextual gateway raised attack recall from 1.51% baseline-only to 72.61%
combined, with F1 0.8257 and FPR 0.54%. It worked strongly for four attack
categories but remained weak for constant spatial translation. The evidence
supports incremental contextual detection for the tested scenario and threat
models, not complete V2X security or production readiness.
