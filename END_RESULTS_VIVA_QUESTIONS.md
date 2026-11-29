# End Results Viva Questions and Defensible Answers

## Why use VeReMi NextGen?

It provides structured V2X observations, official splits, attack scenarios, and
ground truth suitable for a controlled software experiment. The tested records
are simulation-generated benchmark data, not claimed field measurements.

## What does the baseline detect?

It checks stateless field presence, numeric ranges, position bounds, speed,
acceleration, heading, and message delay. On the frozen Test split it achieved
precision 1.0000 but recall only 0.0151.

## What does the gateway add?

It evaluates contextual and temporal consistency, including derived kinematic
errors and communication range. Combined recall was 0.7261 versus 0.0151 for the
baseline, at FPR 0.0054.

## Is the combined configuration substantially better than contextual-only?

Not by much in this run. It adds 23 true positives: recall rises from 0.7254 to
0.7261 and F1 from 0.8253 to 0.8257.

## Why is constant-position detection poor?

A fixed spatial offset cancels in successive-position differences. The measured
5.73% residual is mainly associated with communication-range plausibility; it is
not proof that pairwise trajectory checks solve the attack.

## Are messages cryptographically authenticated?

No. The synthetic fixture has an `auth_ok` field, but the project does not
implement cryptographic signature or PKI verification.

## Does the project use an LLM?

No. The gateway is deterministic and rule/configuration based.

## Are the results real-world vehicle measurements?

No. They are measured executions on the VeReMi NextGen benchmark. They should not
be presented as field validation.

## What are the main limitations?

One scenario subset, five attack types, missing-history observations, weak
constant-offset observability, unresolved threshold-selection provenance, and no
deployment or safety validation.

## What future work is justified?

Validation-selected multi-receiver agreement, map/road constraints, calibrated
range checks, additional scenarios, and a reproducible threshold-sensitivity
study. These are proposed improvements, not current results.
