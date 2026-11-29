# V2X Semantic Security Gateway

Deterministic baseline plausibility validation paired with contextual and
temporal consistency checks for selected V2X misbehavior scenarios.

This is an academic research prototype evaluated on the VeReMi NextGen
`InTAS_highway_2` benchmark. It is not a production V2X infrastructure, a
cryptographic authentication system, a vehicle-control system, or a safety
certification.

## Research question

Does contextual and semantic validation improve detection of selected malicious
or misleading V2X messages that pass the baseline validation checks implemented
in the prototype?

## Main measured result

Official frozen Test split: **265,554 receiver observations** consisting of
227,900 benign and 37,654 malicious observations.

| Configuration | Precision | Recall | F1 | FPR | Legitimate acceptance |
|---|---:|---:|---:|---:|---:|
| A. Baseline only | 1.0000 | 0.0151 | 0.0297 | 0.0000 | 1.0000 |
| B. Contextual only | 0.9571 | 0.7254 | 0.8253 | 0.0054 | 0.9946 |
| C. Baseline + Gateway | 0.9571 | 0.7261 | 0.8257 | 0.0054 | 0.9946 |

The combined detector performs strongly on four tested attack categories but
remains weak on constant-position offset (`0.0573` recall). This limitation is
reported as an observability finding, not hidden behind the aggregate score.

## Synthetic prototype versus benchmark evaluation

The repository contains two related evaluation layers:

- **Synthetic prototype:** small targeted scenarios used by the unit tests to
  verify baseline behavior, gateway rejection, reason codes, and evaluator
  accounting.
- **VeReMi benchmark:** the source of the reported Test metrics, attack-wise
  results, confusion matrices, and performance measurements.

The synthetic fixture uses a simulated `auth_ok` field. The project does not
implement cryptographic signatures, PKI verification, or an LLM.

## Repository structure

```text
v2x/       Dataset ingestion, preprocessing, detectors, evaluation, reporting
tests/     Synthetic, dataset-pipeline, and ground-truth-isolation tests
configs/   Baseline/contextual thresholds and field mappings
results/   Metrics, reports, confusion matrices, failure analysis, and plots
docs/      Audits, methodology, decision history, and limitations
PPT/       Presentation template and current project presentation
```

## Installation

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
```

The current package uses the Python standard library at runtime. The supported
Python floor declared in `pyproject.toml` is Python 3.11.

## Dataset and reproducibility

Raw VeReMi NextGen archives are intentionally not committed. Obtain the
official `InTAS_highway_2` files separately and place them under `data/raw/`.
The repository includes the manifest, field mappings, schema audit, and frozen
threshold configuration needed to reproduce the evaluation.

```sh
# Inspect the dataset and verify the tracked manifest
PYTHONPATH=. python -m v2x.inspect_dataset data/raw \
  --manifest dataset_manifest.json --verify-checksums

# Run all repository tests
PYTHONPATH=. python -m unittest discover -s tests -q

# Run the complete VeReMi experiment
PYTHONPATH=. python -m v2x.run_experiment \
  --root data/raw \
  --thresholds configs/thresholds.veremi_nextgen.json

# Run the small synthetic demonstration
PYTHONPATH=. python -m v2x.evaluate
```

The authoritative result sources are:

- [Overall metrics](./results/metrics/overall_comparison.csv)
- [Deduplicated metrics](./results/metrics/deduplicated_comparison.csv)
- [Baseline per-attack metrics](./results/per_attack/per_attack_baseline.csv)
- [Combined per-attack metrics](./results/per_attack/per_attack_combined.csv)
- [Confusion matrices](./results/confusion_matrices/test_confusion_matrices.csv)
- [Experiment metadata](./results/experiment_metadata.json)

## Results and project documentation

- [Results summary](./RESULTS_SUMMARY.md)
- [Results validation report](./RESULTS_VALIDATION_REPORT.md)
- [Final experiment report](./results/FINAL_EXPERIMENT_REPORT.md)
- [Experiment methodology](./EXPERIMENT_METHODOLOGY.md)
- [Dataset audit](./DATASET_AUDIT.md)
- [Implementation status](./IMPLEMENTATION_STATUS.md)
- [Limitations](./LIMITATIONS.md)
- [End Results PPT content](./END_RESULTS_PPT_CONTENT.md)
- [Viva questions](./END_RESULTS_VIVA_QUESTIONS.md)

## Evidence boundaries

- VeReMi NextGen is benchmark/simulation data, not field measurement data.
- Results cover one scenario subset and five attack types.
- Constant-position offset remains difficult for pairwise single-sender
  trajectory checks because a constant translation cancels in differences.
- The exact historical threshold-grid selection artifact is not included, so
  the selection provenance is documented as unresolved.
- The measurements do not establish universal V2X attack detection, accident
  prevention, cryptographic authenticity, or deployment readiness.
