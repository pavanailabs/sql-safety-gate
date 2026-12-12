# 004 · Keep one reviewed TOML policy

## Options and choice

Hard-coded constants require a release to tune a threshold. CLI flags or
environment variables can drift between local and CI runs. JSON and YAML
could represent the same values. Keep the existing [sqlgate.toml](../../../sqlgate.toml)
because it supports comments, is easy to review and already records the
[owner's decisions](../../01-understand/problem.md#decisions-for-the-first-demo).

## Rules and consequences

The four fields in the [catalog](../checks.md) are required. Reject duplicate,
missing or unknown keys, non-integer or negative row limits, a percentage
outside 0 through 100, a non-positive or non-finite cost and unknown or
duplicate protected table names. A percentage of 5 means five percent.
Resolve table identities against the sample schema. No connection settings,
credentials or per-query bypasses belong here.

Use the reviewed policy from the PR base. Record its digest in every report.
A proposed policy change gets a separate validation and diff in review.
It cannot loosen the policy governing its own check. Local reproduction
uses that same policy revision. Change the initial cost only through the
[documented calibration](../benchmark.md#calibrate-before-scoring).
