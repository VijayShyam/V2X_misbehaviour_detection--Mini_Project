# Comparison With Papers in the Project Folder

## Scope correction

The folder contains six PDF files, but not six distinct research papers:

- [Physics Joins AI: A Real-Time Hybrid Misbehavior Detection Framework for Vehicular Networks](../1-s2.0-S014036642600109X-main.pdf) — one research paper.
- [LA-DETECTS: Local and Adaptive Data-Centric Misbehavior Detection Framework for Vehicular Technology Security](../LA-DETECTS_Local_and_Adaptive_Data-Centric_Misbehavior_Detection_Framework_for_Vehicular_Technology_Security.pdf) — one research paper.
- [VehiGAN: Generative Adversarial Networks for Adversarially Robust V2X Misbehavior Detection Systems, pages 1–10](../VehiGAN_%20Generative%20Adversarial%20Networks%20for%20Adversarially%20Robust%20V2X%20Misbehavior%20Detection%20Systems(1-10).pdf), [pages 11–20](../VehiGAN_%20Generative%20Adversarial%20Networks%20for%20Adversarially%20Robust%20V2X%20Misbehavior%20Detection%20Systems(11-20).pdf), and [pages 21–26](../VehiGAN_%20Generative%20Adversarial%20Networks%20for%20Adversarially%20Robust%20V2X%20Misbehavior%20Detection%20Systems(21-26).pdf) — three fragments of one research paper.
- [IEEE-conference_template.pdf](../IEEE-conference_template.pdf) — a manuscript template, not a research paper.

Therefore, this is a comparison with the three distinct research papers available in the folder, plus the current project.

## Technical comparison

| Work | Main approach | Data/evaluation | Constant-position-offset capability | Main strength | Main limitation relative to this project |
|---|---|---|---|---|---|
| Current project | Stateless plausibility baseline plus contextual trajectory validation and a grouped multi-receiver range detector | VeReMi NextGen, InTAS_highway_2, official Validation/Test split; 265,554 Test receiver observations | The hardest case. Combined detector: 499/8,710 = 5.73%; multi-receiver detector: 676/8,710 = 7.76%; 0 observed multi-receiver false positives on Test | Reproducible split-aware evaluation, attack-wise results, explicit threshold audit, receiver-coordinate audit, and memory measurements | Receiver coordinates are simulator-provided; the error model is not externally calibrated, so the multi-receiver result is simulation-specific |
| Ghiro et al., *Physics Joins AI* | AI detector combined with deterministic physical/kinematic rules and confidence fusion | VeReMi plus real-time Plexe platooning simulation | The paper explicitly reports that pure kinematic checks are weak for constant-position behavior; an inter-vehicle-distance/EMC check is needed | Hybrid AI + physics and runtime platooning reaction-time evaluation; the neural model is reduced to about 39k parameters | Uses different data, labels, scenarios, and decision protocol; its headline metrics cannot be numerically compared to this project without a common benchmark |
| Sultana et al., *LA-DETECTS* | Adaptive data-centric checks using Kalman/Hampel consistency, plausibility/range checks, confidence intervals, and weighted fusion | VeReMi extension dataset | The paper states that constant position offset is difficult because the forged position can remain plausible; only a range check may expose it | Broad local checks and adaptive thresholds for several attack families | Primarily single-receiver/local detection; its reported results use a different VeReMi extension and attack setup, so direct metric comparison is not valid |
| Shahriar et al., *VehiGAN* | Physics-guided features, WGAN anomaly detectors, ensemble selection, and adversarial-robustness evaluation | VASP/MisbehaviorX: 1,018,098 benign BSMs, 2,641,309 malicious BSMs, 35 evaluated misbehaviors | Not a multi-receiver geometric detector; it targets learned anomaly patterns and adversarial perturbations | Strong breadth of attacks and explicit adaptive-adversary analysis; the paper reports the ensemble is best on 20/35 evaluated misbehaviors | Different dataset, unsupervised training objective, thresholding, and threat model; it does not establish a trustworthy receiver-coordinate error model |

## Results from this project

On the official Test split, the combined baseline plus contextual gateway produced:

- Precision: **0.9571**
- Recall: **0.7261**
- F1: **0.8257**
- FPR: **0.0054**
- TP/FP/TN/FN: **27,339 / 1,224 / 226,676 / 10,315**

The important attack-specific result is that contextual trajectory checks detect speed, braking, random-position, and reversed-heading attacks well, but a constant spatial translation cancels in consecutive position differences. The new multi-receiver detector is a genuine cross-receiver aggregation, but it only improves constant-position-offset recall from **5.73% to 7.76%**. It should therefore be presented as a validated partial improvement, not as a solved detector.

## What can and cannot be claimed

The project’s defensible contribution is not “the best detector against all papers.” The defensible claim is:

> This work provides a reproducible VeReMi NextGen evaluation pipeline that combines contextual trajectory validation with a cross-receiver detector for constant-position-offset attacks. It substantially improves overall detection while maintaining a low observed false-positive rate, and it quantifies the remaining limitation: constant offsets are only weakly observable from the available simulated receiver geometry.

The comparison is directional rather than a leaderboard because the papers use different datasets, attack taxonomies, split procedures, thresholds, and observation units. A fair numerical comparison would require re-running all methods on the same VeReMi NextGen split with the same message-level and receiver-level definitions.

## Priority for a stronger paper comparison

1. Obtain the missing distinct papers if a six-paper literature table is required.
2. Reproduce at least one baseline from each paper on the current official Test split.
3. Report both receiver-observation and deduplicated-transmission metrics.
4. Add sensitivity analysis for receiver-coordinate noise and communication range.
5. Keep the historical Validation threshold procedure separate from newly selected detector parameters until its original artifact is recovered.

