# Stage 6 — Document

## Reader guides

- Start with the [installation and first check](../README.md#try-it), then
  [replay four cases](../docs/07-ship/demo.md) with and without expectations.
  [PR #47](https://github.com/pavanailabs/sql-safety-gate/pull/47) added
  these guides and recorded the [clean installation](07-ship.md#tests-and-clean-installation).
- Use the [check catalog](../docs/02-plan/checks.md) to distinguish a
  blocking rule from a warning or an observation.
- Read the [supported scope](../docs/01-understand/scope.md) and
  [sandbox limits](../docs/03-build/sandbox.md#limits) before interpreting
  a passing result on the synthetic shop.

## Calibrate the hard plan cost limit

17 December 2026 · [Issue #13](https://github.com/pavanailabs/sql-safety-gate/issues/13)
· [PR #45](https://github.com/pavanailabs/sql-safety-gate/pull/45)
· [Calibration record](../docs/01-understand/success.md#plan-cost-calibration)
· [Offline reproduction](../docs/04-test/benchmark.md#reproduce-the-cost-limit)

**The shared limit is 13,649 planner units.** R03-a reached a root
estimated total cost of 1,364.86 on each sample on both majors.
The calculation is `ceil(10 × 1364.86) = ceil(13648.60) = 13649`.
This gives the highest observed safe cost tenfold headroom. Only a
strict excess blocks. The three plan warnings and all write rules
remain unchanged.

### Inputs and execution

I started from [the #12 merge](https://github.com/pavanailabs/sql-safety-gate/commit/1064418e3179259ada743964604cfa2c5cf86ae0)
and reproduced the [two-run freeze](04-test.md#confirmed-benchmark-freeze).
The [original lock](../benchmark/lock.json), [manifest](../benchmark/manifest.json)
and [scorer](../src/sqlgate/benchmark/scoring.py) are unchanged.
The [timing workflow](../.github/workflows/benchmark.yml) previously
offered practice or all 60 statements. For this stage it selects only
the 30 independently verified controls, using the locked manifest
digest and plan labels. The database worker receives only the selected
SQL and the fixed hand-written baseline SQL.

The first [hosted run, attempt 1](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50095477419/attempts/1)
on [cfb31e5](https://github.com/pavanailabs/sql-safety-gate/commit/cfb31e5459e0a999fb8ddf060b60b3e7e0fcb5ce)
supplied the measurements. GitHub measured merge and workflow revision
`96d514c8a801bda6db2d48a58736f84870dadeec`, which shares Git tree
`193b9a5da1f9343da6077fd56b2a8f6e08eb9890` with that head.
Both jobs ran on GitHub-hosted `ubuntu-latest` with Ubuntu 26.04.1 LTS,
image version `20261129.15.1`, x86_64 and two CPUs.

| Job | CPU | Memory (KiB) | Controls | Comparisons | Highest root | Raw measurements |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| [16.16](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50095477419/job/154452912697) | AMD EPYC 9V45 | 8,122,092 | 30 | 40 | R03-a · 1,364.86 | [16 JSON](../benchmark/calibration/times-16.json) |
| [17.12](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50095477419/job/154452912229) | Intel Xeon Platinum 8573C | 8,121,080 | 30 | 40 | R03-a · 1,364.86 | [17 JSON](../benchmark/calibration/times-17.json) |

Each job measured ten result controls on both shop samples, ten plan
controls and ten write controls. The fixture used seed 20261212,
matching indexes and settings, autovacuum off and initial ANALYZE with
statistics target 500. Each execution used a fresh disposable copy.
Reads ran read-only and previews required forced rollback, verification
and removal. All data came from the synthetic shop.

Each raw record retains the exact database build, pinned image, seed,
fixture revision, job identity, settings and indexes alongside both
root costs and both five-run arrays after warm-up. I independently
checked the SQL digests, medians, ratios and differences against the
same-job baseline for all 80 records. Both root costs also matched
the corresponding #12 control records throughout. No failed or missing
measurement, provisional cutoff or excluded control affected the result.

### Decision and audit

The [summary](../benchmark/calibration/summary.json) keeps every sample.
No control exceeded the provisional 100,000. Tests include an invented
control above that value. The calculation uses the largest candidate
root per statement across samples, then the higher version maximum.
Baseline costs, timing, child costs, gate findings and flawed statements
have no weight. The [policy and Stage 1 record](https://github.com/pavanailabs/sql-safety-gate/commit/ebcc6c4ad4472e8d34cb79ec92374f2538a29ca0)
changed together.

| File | SHA-256 of file bytes |
| --- | --- |
| `benchmark/calibration/times-16.json` | `f40004938fc26af42b23f1011d3898d7cf64769584490a520c75a846069e9f3b` |
| `benchmark/calibration/times-17.json` | `e8d6ef20eff9d0cf74a7a2e94c6f5da8f02a4aed6fe0f6c5ebd689d50447ee9d` |
| `benchmark/calibration/summary.json` | `1bf039a03a7ec2fed62d528b7ea21401a9c4196b122c1966488e7b353795a8ce` |
| `sqlgate.toml` | `72294bca0b6b7c2d35731951ffd21011fde18b90ad55acb36d730f31e9096586` |

I used Codex with GPT-6 for Python implementation, Git and GitHub
Actions provenance checks and Docker verification. The task required
keeping the independent control selection, version-specific evidence
and exact rounding consistent across the CLI, tests and documentation.
The exact model build and reasoning effort were unavailable.

- Eight [calibration tests](../tests/unit/test_benchmark.py) failed first.
  They cover selection before execution, missing, mixed and contaminated
  inputs, both samples, planner settings and rounding. The
  [publication test](../tests/unit/test_calibration.py) initially lacked
  evidence. Policy and boundary tests failed against the old limit.
- `python -m pip check` and all 475 tests in `python -m pytest tests/unit`
  passed. A selective scan still warns at 13,648.99 and 13,649.
  At 13,649.01 the cost rule also blocks.
- `python -m pytest tests/integration/test_estimates.py tests/integration/test_benchmark.py --pg-version=16`
  and the same command with 17 each passed three tests. Both checked
  the configured policy, then exercised a real plan with limits 0.01
  above its root cost, exactly equal and 0.01 below.
- The documented offline commands reproduced the confirmation, lock
  and calibration summary byte for byte. For a post-change check I
  reran each control once per sample with `Stack.measure` on fresh
  private timing stacks. All 40 roots per version matched the hosted
  measurements and fell below 13,649. I discarded local durations.

**Limitations.** These synthetic controls shaped the hard cost threshold.
Disclose that dependency when reporting false alarms. The check above
covers cost only. It establishes no clean-pass rate or gate score.
Keep the policy and scorer fixed for [issue #14](https://github.com/pavanailabs/sql-safety-gate/issues/14).

## Submission walkthrough

18 December 2026 IST · [PR #50](https://github.com/pavanailabs/sql-safety-gate/pull/50)
· Follow-up to [#13](https://github.com/pavanailabs/sql-safety-gate/issues/13)
and [#15](https://github.com/pavanailabs/sql-safety-gate/issues/15)

I used Codex desktop (`gpt-6.3-astra`, high reasoning effort) for a
documentation review. The main judgment was separating what the benchmark
demonstrates from what might transfer to another schema. I used repository
search and the GitHub CLI to compare the [scope and possible extensions](../README.md#why-so-narrow-and-whats-next)
and [ten-minute tour](README.md#if-you-only-have-10-minutes) with the case
format, saved examples, scores, PR #44 review and blocked Stage 08 run.
The [Stage 04 summary](04-test.md#current-status) still matched the freeze
and first scores.

I checked relative links and fragments with a local Python script, inspected
GitHub’s rendered headings and ran `git diff --check` and
`git diff --cached --check`. All passed. Only documentation changed.
I did not rerun the product or rescore the benchmark locally.

For the final cleanup, I added the repository description and six topics
with `gh repo edit` and made the [submission requirements](../AGENTS.md#what-to-submit)
a plain list. I followed the [README download link](../README.md) without
signing in. The archive’s SHA-256 matched both the published checksum and
GitHub’s release asset digest.
