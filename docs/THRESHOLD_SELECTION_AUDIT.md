# Validation Threshold-Selection Audit

Audit date: 2026-11-28.

## Conclusion

The frozen Test configuration is preserved, but the exact historical Validation
selection procedure is not verifiable from the current repository. The codebase
contains no threshold-grid generator, selection loop, tie-breaking rule, or
historical run artifact.

## Facts that are reproducible

- The selected split is recorded as `Validation` in
  `configs/thresholds.veremi_nextgen.json`.
- The frozen contextual thresholds are `60.0 m/s`, `1.2 m/s`, `1.0 m/s^2`,
  and `35.0 degrees`.
- The configuration identifies the method as
  `validation_grid_search_fpr_le_0.015` and records Validation metrics.
- Test evaluation loads the frozen configuration through
  `v2x.run_experiment._load_thresholds()` and does not perform threshold
  selection during Test processing.

## Facts that are not currently verifiable

The repository does not establish:

1. the candidate values and step sizes for each threshold;
2. whether thresholds were selected jointly or one feature at a time;
3. the exact definition of a positive decision during selection;
4. whether the FPR constraint was `0.015` or `0.02`;
5. the tie-breaking rule when multiple candidates had the same best F1; or
6. whether Validation observations were receiver-log records or deduplicated
   transmissions.

`DECISION_LOG.md` states `FPR <= 2%`, while the methodology, frozen JSON, and
generated report state `FPR <= 1.5%`. This is a provenance conflict, not
evidence that either historical procedure is correct.

## Safe preservation rule

Until the original selection artifact is recovered, treat
`configs/thresholds.veremi_nextgen.json` as a frozen configuration only. Do not
describe the historical selection algorithm as exactly reproduced. Any new
threshold search must be recorded separately with its candidate grid, split,
unit of evaluation, constraint, objective, and tie-break rule, then frozen
before Test evaluation.
