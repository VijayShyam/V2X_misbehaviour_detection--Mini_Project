# Reproducibility

1. Place the official VeReMi NextGen `InTAS_highway_2` files under `data/raw/` (do not modify raw files).
2. Verify dataset structure and hashes against [dataset_manifest.json](./dataset_manifest.json):
   ```sh
   PYTHONPATH=. python -m v2x.inspect_dataset data/raw
   ```
3. Run all unit and integration tests:
   ```sh
   PYTHONPATH=. python tests/test_project.py
   PYTHONPATH=. python tests/test_dataset_pipeline.py
   PYTHONPATH=. python -m unittest discover -s tests -q
   ```
4. Run the full frozen-threshold experiment (writes `data/processed/` and `results/`):
   ```sh
   PYTHONPATH=. python -m v2x.run_experiment --root data/raw --thresholds configs/thresholds.veremi_nextgen.json
   ```
