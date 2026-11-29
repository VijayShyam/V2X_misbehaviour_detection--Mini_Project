<<<<<<< HEAD
# V2X Semantic Security Gateway (VeReMi NextGen Integration)

Deterministic baseline plausibility validation paired with contextual trajectory consistency validation (Semantic Security Gateway) evaluated on the **VeReMi NextGen** (`InTAS_highway_2`) benchmark.

## Dataset Placement & Extraction

- Place the official VeReMi NextGen `InTAS_highway_2` archives and ground-truth JSONs under `data/raw/`.
- The loader (`v2x/dataset_loader.py`) streams `.zip` archives directly without modifying `data/raw/`.
- Verified schema and checksums are recorded in [DATASET_SCHEMA.md](./DATASET_SCHEMA.md), [DATASET_AUDIT.md](./DATASET_AUDIT.md), and [dataset_manifest.json](./dataset_manifest.json).

## Installation

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
```

## Exact Commands

```sh
# 1. Inspect dataset
PYTHONPATH=. python -m v2x.inspect_dataset data/raw

# 1a. Validate the archive inventory and checksums
PYTHONPATH=. python -m v2x.inspect_dataset data/raw --manifest dataset_manifest.json --verify-checksums

# 2. Run all tests (synthetic + VeReMi pipeline)
PYTHONPATH=. python tests/test_project.py
PYTHONPATH=. python tests/test_dataset_pipeline.py
PYTHONPATH=. python -m unittest discover -s tests -q

# 3. Run complete reproducible VeReMi NextGen experiment (preprocessing, frozen Test eval, scaling, plots, reports)
PYTHONPATH=. python -m v2x.run_experiment --root data/raw --thresholds configs/thresholds.veremi_nextgen.json

# 4. Run synthetic prototype evaluation
PYTHONPATH=. python -m v2x.evaluate
```

## Key Results (Official Test Split, N=265,554 receiver observations)

| Configuration | Precision | Recall | F1 | FPR | Legitimate Acceptance |
|---|---:|---:|---:|---:|---:|
| A. Baseline only | 1.0000 | 0.0151 | 0.0297 | 0.0000 | 1.0000 |
| B. Contextual only | 0.9571 | 0.7254 | 0.8253 | 0.0054 | 0.9946 |
| C. Baseline + Gateway | 0.9571 | 0.7261 | 0.8257 | 0.0054 | 0.9946 |

See [RESULTS_SUMMARY.md](./RESULTS_SUMMARY.md), [results/FINAL_EXPERIMENT_REPORT.md](./results/FINAL_EXPERIMENT_REPORT.md), and [LIMITATIONS.md](./LIMITATIONS.md).
=======
# V2X_misbehaviour_detection--Mini_Project
>>>>>>> 0444a07e2136e8c9a3950801724ea714e07743ab
