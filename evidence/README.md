# Codex Evidence Pack

**SQL Safety Gate** · [Download v0.1.0.dev0](https://github.com/pavanailabs/sql-safety-gate/releases/tag/v0.1.0.dev0) · [Run the CLI](../README.md#try-it) · [Watch the verdicts change](../docs/07-ship/demo.md) · [Review the results](05-review.md)

## If you only have 10 minutes

1. [See how $100 becomes $140 and why order 21 would be cancelled](../docs/07-ship/demo.md#run-the-demonstration). Compare the same SQL before and after adding expectations.
2. [Read the first scored results](05-review.md#first-scored-run). Each version blocked 20 defects and warned on eight with expectations. Without expectations it blocked nine and warned on eight. Warnings allow the change.
3. [Read the Codex P1 review on PR #44](https://github.com/pavanailabs/sql-safety-gate/pull/44#discussion_r4962091353). Local checks exposed seven unstable labels. The hosted review showed that the scorer could still accept them. We replaced the pairs and [confirmed the reference run separately](04-test.md#confirmed-benchmark-freeze).
4. [Check the model and reasoning effort by stage](#codex-use-by-stage), including where settings were unavailable.
5. [Inspect the blocked change in Stage 08](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50132271877). Both jobs failed as intended when expectations exposed the extra $40 and order 21.
6. [Read the first health audit](08-automate.md#first-health-audit). See which failures needed a fix, which block was expected and how the published archive matched its tag.

## The eight stages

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
| [08 Automate](08-automate.md) | PR checks, [workflow trust limits](../docs/08-automate/review.md#pull-request-workflow) and artifacts on success and failure | [Workflow](../.github/workflows/sql-review.yml) · [PR #25](https://github.com/pavanailabs/sql-safety-gate/pull/25) · [Live checks](07-ship.md#live-pull-request-review) |

## Timeline and dependencies

The [four weekly milestones](../docs/02-plan/milestones.md) grouped planned work. The first commit through the demo merge spanned **12–18 December 2026 (IST)**.

- **08 during 03.** [#25](https://github.com/pavanailabs/sql-safety-gate/pull/25) delivered the shared CLI and PR reports. The [plan checks](https://github.com/pavanailabs/sql-safety-gate/pull/26), [write previews](https://github.com/pavanailabs/sql-safety-gate/pull/27) and [write rules](https://github.com/pavanailabs/sql-safety-gate/pull/28) needed those reports to show findings and rollback evidence.
- **16 PRs for 04.** I reused `stage/04-test` from [#29](https://github.com/pavanailabs/sql-safety-gate/pull/29) through [#44](https://github.com/pavanailabs/sql-safety-gate/pull/44), departing from the one-PR plan. Separate merges gave independent authors and graders fixed inputs and let Pavan approve verification methods, replacements and the freeze at each handoff.
- **06 before 05.** [#45](https://github.com/pavanailabs/sql-safety-gate/pull/45) set the cost limit from clean controls before [#46](https://github.com/pavanailabs/sql-safety-gate/pull/46) scored the defects. This kept the scored failures out of threshold selection.

## Human and Codex contributions

Pavan set the business rules, wrote the [primary baselines](../benchmark/baselines.sql),
approved calculation methods and reviewed disagreements, sampled cases
and replacements. Codex helped research, plan, implement tests and code,
operate Git and Docker, inspect Actions evidence and reproduce results.
Separate sessions generated candidates and independently checked answers.
The [review record](05-review.md#verification-and-sampling) explains the draw.

## Codex use by stage

| Stage | Codex surface | Model | Reasoning effort | Why it fit | Evidence |
| --- | --- | --- | --- | --- | --- |
| 01 Understand | Local Codex, web research | `gpt-6.3-astra` | xhigh for discovery, high for follow-up | Check prior art against two concrete SQL mistakes | [Discovery](01-understand.md) |
| 02 Plan | Local Codex, GitHub | `gpt-6.3-astra` | high | Trace isolation and policy decisions into testable requirements | [Decisions](02-plan.md) |
| 03 Build | Local Codex, terminal and GitHub | `gpt-6.3-astra` | xhigh for packaging, CI and shop setup, high for subsequent checks | Check setup failures, then test parser boundaries and rollback | [Build log](03-build.md) |
| 04 Test | Local Codex, terminal and GitHub | `gpt-6.3-astra` | medium, high and xhigh across 91 turns | Separate grading from measurement and reject unstable labels | [Protocol](04-test.md) |
| 04 Independent checks | Separate local Codex threads | `gpt-6.3-astra` | medium, high, xhigh | Keep authors, Python verifiers and blind graders independent | [Reference checks](04-test.md#attempt-05-reference-verification) · [Batch 01](04-test.md#authorship-and-independent-grading) |
| 05 Review | Local Codex, terminal and GitHub | `gpt-6.3-astra` | high | Audit misses, repeatability and cleanup against frozen evidence | [Evaluation](05-review.md) |
| 06 Document | Local Codex, terminal and GitHub | `gpt-6.3-astra` | high | Reproduce the cost calculation and explain the limit | [Guides and calibration](06-document.md) |
| 07 Ship | Local Codex, terminal and GitHub | `gpt-6.3-astra` | high | Compare local and hosted reports from the same revisions | [Demo](07-ship.md) |
| 08 Automate | Local Codex, terminal and GitHub | `gpt-6.3-astra` | high | Separate proposed inputs from policy and retain failed reports | [Action](08-automate.md) |
| 08 Maintenance | Codex desktop, GitHub and offline checks | `gpt-6.3-astra` | ultra for the on-demand audit, high configured for weekly checks | Reconcile run history, policy, published files and frozen evidence | [Health audit](08-automate.md#first-health-audit) |
| All stages | Codex on GitHub, `@codex review` | Unavailable | Unavailable | Challenge changes before merge, including the provisional freeze | [Review contributions](05-review.md#codex-review-contributions) |
| 05 Submission review | Codex desktop, terminal and GitHub CLI | `gpt-6.3-astra` | high | Trace review outcomes and test two incomplete-check paths | [Local verification](05-review.md#local-submission-review) |

“Local Codex” identifies a local project thread. The table uses the
turn records in the PDF export, which identified `gpt-6.3-astra` for
all 2,498 local calls through PR #50 and recorded effort per turn.
For example, turn 02.003 records xhigh for shop setup. Earlier stage notes
retain what was known at the time. A thread's
current setting alone cannot establish its past settings.

At submission review, Codex app metadata for 22 separate Stage 4 threads
showed 4 medium, 15 high and 3 xhigh settings. For example, the
[Batch 01 grader](04-test.md#authorship-and-independent-grading) thread showed
xhigh. These are thread settings. The original handoffs retain their
unavailable fields where per-generation settings were missing.

The original development record through PR #50 used GitHub Actions for
automation. A later [weekly Codex audit](../docs/08-automate/health-audit.md)
checks the public project every Monday. The first audit ran on demand.
The [Stage 08 log](08-automate.md#first-health-audit) records the schedule
and the limits of that evidence. The PDF skill helped package the evidence.

## Results and limits

The gate runs only on the fictional shop. See [why the SQL subset is narrow
and what could come next](../README.md#why-so-narrow-and-whats-next).

Both supported versions met the detection, per-family, clean-pass,
false-alarm and isolation targets with expectations. See
[the two missed plans](05-review.md#both-missed-plans), the [calibration disclosure](06-document.md)
and the [separate replay](05-review.md#fresh-stacks-and-replay).
The [shipping record](07-ship.md#publication-status) covers signed-out
access and verification of the published archive. The
[branch protection record](08-automate.md#required-checks-on-main) lists
the five checks required on `main`.
