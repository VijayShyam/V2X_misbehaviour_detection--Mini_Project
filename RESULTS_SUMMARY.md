# Results Summary

All values below are measured on the official `Test` split (`configs/thresholds.veremi_nextgen.json`).

## Overall Comparison (Receiver-Log Observations, N=265,554)
- **A (Baseline only)**: TP=568, FP=0, TN=227,900, FN=37,086 | Precision=1.0000, Recall=0.0151, F1=0.0297, FPR=0.0000
- **B (Contextual only)**: TP=27,316, FP=1,224, TN=226,676, FN=10,338 | Precision=0.9571, Recall=0.7254, F1=0.8253, FPR=0.0054
- **C (Baseline + Gateway)**: TP=27,339, FP=1,224, TN=226,676, FN=10,315 | Precision=0.9571, Recall=0.7261, F1=0.8257, FPR=0.0054, Additional Detections=26,771

## Deduplicated Transmissions (N=113,352)
- **A (Baseline only)**: TP=186, FP=0, TN=97,008, FN=16,158 | Recall=0.0114, F1=0.0225
- **C (Baseline + Gateway)**: TP=12,370, FP=613, TN=96,395, FN=3,974 | Precision=0.9528, Recall=0.7569, F1=0.8436, FPR=0.0063, Additional Detections=12,184

## Per-Attack Recall (Baseline A -> Combined C)
- `constantSpeedOffset`: 0.0631 -> 0.9136 (F1=0.9455, +7,569 detections)
- `feignedBraking`: 0.0017 -> 0.9196 (F1=0.9231, +3,209 detections)
- `randomPositionOffset`: 0.0000 -> 0.9359 (F1=0.9560, +7,749 detections)
- `reversedHeading`: 0.0000 -> 0.9367 (F1=0.9555, +7,745 detections)
- `constantPositionOffset`: 0.0000 -> 0.0573 (F1=0.1063, +499 detections — most of the constant offset remains unobservable to pairwise differences)

Full tables, plots, and reports are in `results/`.
