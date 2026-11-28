# Architecture

```
data/raw/*.zip (read-only)
  -> v2x/dataset_loader.py (streaming ZIP/JSON/JSONL ingestion, provenance, GT isolation)
  -> v2x/preprocess.py (chronological sorting, ns->s normalization, pairwise kinematics -> data/processed/*.jsonl)
  -> v2x/detectors.py (A: stateless BaselineConfig / validate_baseline_record)
  -> v2x/contextual_detector.py + v2x/semantic_gateway.py (B/C: ACCEPT, FLAG, REJECT, INSUFFICIENT_CONTEXT)
  -> v2x/evaluate.py + v2x/run_experiment.py (post-hoc GT attachment, receiver-log & deduplicated metrics)
  -> v2x/reporting.py -> results/{metrics,confusion_matrices,per_attack,failure_analysis,performance,plots,FINAL_EXPERIMENT_REPORT.md,PAPER_DRAFT.md}
```

- Ground truth is never passed to `validate_baseline_record`, `validate_context`, or `SemanticSecurityGateway`.
- Trajectory state is keyed by `(split, scenario, receiver_id, sender_id, pseudonym)` and resets on any boundary change.
- Missing history yields `INSUFFICIENT_CONTEXT` (not classified as malicious).
