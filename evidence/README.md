# Codex Evidence Pack

**SQL Safety Gate** · [Run the CLI](../README.md#try-it) · [Watch the verdicts change](../docs/07-ship/demo.md) · [Review the results](05-review.md)

A plausible number and a successful update can both conceal a mistake.
This project gives a reviewer the rows, estimates and rollback evidence
needed to challenge a SQL change against a synthetic shop. Each stage
below links its decisions, tests and limitations.

| Stage | What to inspect | Selected work |
| --- | --- | --- |
| [01 Understand](01-understand.md) | The extra $40, cancellation across accounts and agreed success criteria | [Problem](../docs/01-understand/problem.md) · [PR #1](https://github.com/pavanailabs/sql-safety-gate/pull/1) |
| [02 Plan](02-plan.md) | Isolation, typed comparisons, architecture and test-first milestones | [Test plan](../docs/02-plan/test-plan.md) · [PR #16](https://github.com/pavanailabs/sql-safety-gate/pull/16) |
| [03 Build](03-build.md) | Seeded shop, parser, engine, plan findings and rollback worker | [Sandbox](../docs/03-build/sandbox.md) · [Write policy PR #28](https://github.com/pavanailabs/sql-safety-gate/pull/28) |
| [04 Test](04-test.md) | Human baselines, independent graders, approved Python checks, replacement history and two timing attempts | [Freeze](04-test.md#confirmed-benchmark-freeze) · [PR #44](https://github.com/pavanailabs/sql-safety-gate/pull/44) |
| [05 Review](05-review.md) | First scores, repeat stability, replays, misses and 120 verified rollbacks | [Scorecards](../benchmark/evaluation/scorecards.json) · [PR #46](https://github.com/pavanailabs/sql-safety-gate/pull/46) |
| [06 Document](06-document.md) | Reproducible calibration, shared limits and operating instructions | [Calibration](../docs/01-understand/success.md#plan-cost-calibration) · [PR #45](https://github.com/pavanailabs/sql-safety-gate/pull/45) |
| [07 Ship](07-ship.md) | Clean installation, local/hosted comparisons and publication status | [Demo](../docs/07-ship/demo.md) · [PR #47](https://github.com/pavanailabs/sql-safety-gate/pull/47) |
| [08 Automate](08-automate.md) | Base-only SQL review, version jobs and artifacts on success and failure | [Workflow](../.github/workflows/sql-review.yml) · [PR #25](https://github.com/pavanailabs/sql-safety-gate/pull/25) · [Live checks](07-ship.md#live-pull-request-review) |

The table follows lifecycle numbering. The PR check was needed during
the build and the policy had to be calibrated before scoring.
The [milestones](../docs/02-plan/milestones.md) record those dependencies.

## Human and Codex contributions

Pavan set the business rules, wrote the [primary baselines](../benchmark/baselines.sql),
approved calculation methods and reviewed disagreements, sampled cases
and replacements. Codex helped research, plan, implement tests and code,
operate Git and Docker, inspect Actions evidence and reproduce results.
Separate sessions generated candidates and independently checked answers.
The [review record](05-review.md#verification-and-sampling) explains the draw.

The stage records identify the model and effort available for each task.
Recorded `gpt-6.3-astra` sessions used high or extra-high reasoning for
design, isolation, implementation and verification. GPT-6 sessions also
supported the study, evaluation and release rehearsal. Exact builds or
effort settings were unavailable for some sessions. The records mark
those fields as unavailable.

## Results and limits

Both supported versions met the detection, per-family, clean-pass,
false-alarm and isolation targets with expectations. See
[the two missed plans](05-review.md#both-missed-plans), the [calibration disclosure](06-document.md)
and the [separate replay](05-review.md#fresh-stacks-and-replay).
The [shipping record](07-ship.md#publication-status) distinguishes
verified local execution from public submission readiness.
