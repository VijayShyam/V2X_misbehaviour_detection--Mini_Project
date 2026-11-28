# Limitations

1. **Constant spatial offset (`constantPositionOffset`)**: Pairwise single-sender trajectory differences `pos[t] - pos[t-1]` cancel out a constant offset. The current receiver-distance check provides only a small residual (`5.73%` recall; `499 / 8,710`), so reliable detection requires multi-observer triangulation, RSU/map matching, or validated cross-vehicle plausibility.
2. **Subset scope**: Evaluated on `InTAS_highway_2` (5 attack types; 0 pseudonym changes observed within splits). Urban scenarios and frequent pseudonym rotation are not tested here.
3. **Cold-start / insufficient context**: `16,712` Test observations (`6.29%`) lack prior trajectory history (first message or `dt > 5.0 s`) and receive `INSUFFICIENT_CONTEXT`.
4. **No cryptographic authentication or LLM**: Simulated `auth_ok` in `v2x/scenarios.py` is a synthetic fixture, not cryptographic PKI verification. No LLM is used.
5. **Synthetic vs. real tests**: `tests/test_project.py` tests the synthetic prototype; `results/` reports real VeReMi NextGen measurements.
