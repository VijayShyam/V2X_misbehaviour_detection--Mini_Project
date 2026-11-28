# Full-Pipeline Memory Optimization

## Changes

The experiment runner now:

- streams each split into disk-backed chronological ordering instead of
  materializing all Train, Validation, and Test records together;
- retains enriched records only for Test, which is the only split evaluated by
  the detector;
- retains evaluator-side labels only for Test;
- stores compact prediction records containing only fields required by metrics,
  deduplication, reporting, and failure analysis; and
- accepts `--work-dir` so SQLite sort databases can be placed on a filesystem
  with sufficient capacity instead of a small `/tmp` mount.

## Full-run validation

The full local dataset was rerun into a temporary output directory with the
multi-receiver detector enabled.

| Measurement | Before | After |
|---|---:|---:|
| Peak traced memory | 796.93 MB | 743.85 MB |
| Test C combined TP | 27,339 | 27,339 |
| Test C combined FPR | 0.0054 | 0.0054 |
| Test D multi-receiver TP | not present | 963 |

The resulting peak is approximately 6.7% lower than the prior checked-in
benchmark while preserving the historical A/B/C metrics. Disk-backed sorting
increases elapsed time and requires adequate space in the configured
`--work-dir`.
