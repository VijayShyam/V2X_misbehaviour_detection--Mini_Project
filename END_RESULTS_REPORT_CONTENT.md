# Results and Discussion Content (Pending Overleaf Integration)

## Experimental environment

The evaluation uses VeReMi NextGen `InTAS_highway_2` with official Train,
Validation, and Test splits. Thresholds are frozen in
`configs/thresholds.veremi_nextgen.json` before Test evaluation. The Test split
contains 265,554 receiver-log observations: 227,900 benign and 37,654 malicious,
covering constant-position offset, constant-speed offset, feigned braking,
random-position offset, and reversed-heading scenarios. A separate
deduplicated-transmission analysis contains 113,352 unique transmissions.

The detector configurations are A, stateless baseline; B, contextual-only; and
C, baseline followed by contextual validation. Ground-truth labels are attached
after detector decisions. Therefore, the metrics evaluate detector behavior
without passing attack labels into the detector.

## Overall performance

| Configuration | TP | FP | TN | FN | Precision | Recall | F1 | FPR | Legitimate acceptance |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline | 568 | 0 | 227,900 | 37,086 | 1.0000 | 0.0151 | 0.0297 | 0.0000 | 1.0000 |
| Contextual-only | 27,316 | 1,224 | 226,676 | 10,338 | 0.9571 | 0.7254 | 0.8253 | 0.0054 | 0.9946 |
| Combined gateway | 27,339 | 1,224 | 226,676 | 10,315 | 0.9571 | 0.7261 | 0.8257 | 0.0054 | 0.9946 |

**Figure 1.** Overall precision, recall, and F1 comparison, generated from
`results/metrics/overall_comparison.csv` by `v2x/run_experiment.py` and stored
as `results/plots/precision_recall_f1.svg`.

The baseline is conservative: it produces no false positives but misses 37,086
malicious observations. Contextual checks detect 26,771 of those baseline misses
in the combined configuration. The combined gateway therefore improves recall
substantially over the baseline, but its incremental effect over contextual-only
is small: 23 additional true positives and F1 improvement of 0.0004.

## Confusion-matrix analysis

The baseline confusion matrix is TP=568, FP=0, TN=227,900, FN=37,086. The
combined matrix is TP=27,339, FP=1,224, TN=226,676, FN=10,315. The combined
matrix totals 265,554 observations and yields precision 0.9571, recall 0.7261,
F1 0.8257, and FPR 0.0054.

**Figure 2.** Confusion matrices for baseline, contextual-only, and combined
configurations. Source: `results/confusion_matrices/test_confusion_matrices.csv`.

The principal trade-off is visible in the increase from zero false positives to
1,224 false positives, in exchange for a much larger reduction in false
negatives.

## Attack-specific evaluation

| Attack | Malicious observations | Baseline recall | Combined recall | Combined F1 |
|---|---:|---:|---:|---:|
| Constant speed offset | 8,900 | 0.0631 | 0.9136 | 0.9455 |
| Constant position offset | 8,710 | 0.0000 | 0.0573 | 0.1063 |
| Feigned braking | 3,496 | 0.0017 | 0.9196 | 0.9212 |
| Random position offset | 8,280 | 0.0000 | 0.9359 | 0.9560 |
| Reversed heading | 8,268 | 0.0000 | 0.9367 | 0.9555 |

**Figure 3.** Baseline-versus-combined attack recall from
`results/per_attack/per_attack_baseline.csv` and
`results/per_attack/per_attack_combined.csv`.

Contextual validation is strong for four tested attacks because their changes
produce detectable kinematic inconsistency. Constant-position offset remains
largely undetected: a constant translation cancels in successive position
differences. The residual 499 detections are associated with communication-range
plausibility and should not be interpreted as a complete solution.

## Computational performance

For the full Test split, the recorded pipeline time is 39.609 seconds,
throughput is 6,704.4 messages/s, and peak traced memory is 796.93 MB. The
combined detector records mean, p95, and p99 per-message latency of 0.00476 ms,
0.00508 ms, and 0.00975 ms respectively.

**Figure 4.** Throughput and latency scaling from
`results/performance/scaling_benchmark.csv`.

These values are measurements of the recorded execution environment and should
not be presented as hardware-independent deployment guarantees. Hardware details
must be added after confirmation of the benchmark machine.

## Discussion and limitations

The results support the narrower claim that contextual consistency checks add
measurable detection capability for selected attacks in this VeReMi NextGen
scenario. They do not support claims of complete V2X security, cryptographic
authenticity, accident prevention, real-vehicle validation, or generalization to
untested scenarios. The exact historical threshold-grid procedure remains
unverified because its candidate grid and selection artifact are absent. The
current experiment also reports 16,712 Test observations without usable prior
context; these are treated as insufficient context rather than malicious
detections.

The most important future experiment is a Validation-tuned independent spatial
consistency method, such as multi-receiver agreement or map-constrained position
checking, followed by a frozen Test comparison. This is proposed future work,
not an implemented result.
