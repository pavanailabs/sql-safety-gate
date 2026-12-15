# Stage 4 — Test

15 December 2026 · [Issue #12](https://github.com/pavanailabs/sql-safety-gate/issues/12)
· [Draft PR #29](https://github.com/pavanailabs/sql-safety-gate/pull/29)
from `stage/04-test` into `main` at `995cb32`.

## Status and dependency

**0 of 30 verified pairs.** [#5](https://github.com/pavanailabs/sql-safety-gate/issues/5)
is open. The [Week 1 verification criterion](../docs/02-plan/milestones.md)
remains unmet. This draft keeps #12 open. No candidate collection,
independent grades, personal review by Pavan, slow labels, freeze,
calibration or benchmark scores are claimed.

The [handoff procedure](../docs/04-test/benchmark.md) describes how to
resume on this same Stage 4 branch. Obtain the two independent references
and the unedited outputs with authorship records. Use separate grading
sessions. Preserve disagreements and the sampling record. Pavan reviews
all disputes and the seeded selection before admission. Replace unstable
pairs with independently verified pairs and retain the exclusions. The
[protocol](../docs/02-plan/benchmark.md) and `sqlgate.toml` are unchanged.

## Development and testing

I used Codex with `gpt-6.3-astra` and `high` reasoning effort to trace
the separation of grading and execution, review the measurement boundaries
and test that missing evidence cannot inflate detection. I used the GitHub
connector to check prerequisites and inspect the PR and jobs, the terminal
for pytest and Docker, and GitHub CLI to read the practice artifacts.

- [Tests first](https://github.com/pavanailabs/sql-safety-gate/commit/55bbbe60a6c26f8ecda9d4c26f9ef7b27f652424)
  failed in 34 unit cases and one integration case per major. The new
  [unit suite](../tests/unit/test_benchmark.py) uses invented judgments
  to exercise a 27/30 catch count and one false alarm, duplicate and missing
  reports, wrong findings and operation paths, errors, replays, reference
  agreement, session separation, review sampling and timing boundaries.
- [Runner tests](../tests/unit/test_benchmark_run.py) exposed two missing
  CLI and failure-handling behaviors before implementation. Three more
  regressions caught formatting-only reference differences, unrecognized
  runs and unevaluated primary intent. A final failing workflow test
  showed that requiring a manifest on main would force an early merge.
  The Stage 4 PR now supports verified inputs before merge.
- [The database test](../tests/integration/test_benchmark.py) checks
  separate clone removal for a read, update and delete, original counts,
  an invalid batch and a failing update. The full suites also exercise
  forced rollback and teardown errors.

| Local command | Result |
| --- | --- |
| `python -m pip check` | Passed |
| `python -m pytest tests/unit` | 350 passed |
| `python -m pytest tests/integration --pg-version=16` | 45 passed |
| `python -m pytest tests/integration --pg-version=17` | 45 passed |

Local documentation links and `git diff --check` passed. After both
suites the local Docker inventory showed no remaining `sqlgate_`
containers, networks or volumes.

[Initial CI at d1e7302](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49591400392)
passed 349 unit tests and 45 integration tests per major with Python
3.12.16. The additional local unit test covers the pre-merge workflow
condition added after that run.

## Hosted practice only

[Workflow run 49591400202](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49591400202)
used merge revision `9f16c7c2eaf12e71a54f2b237ce89c79711f82ac`
for PR head `d1e7302`. Both jobs ran the existing [batch count](../cases/batch-count/query.sql)
as `practice-batch` and `practice-self` on separate clones. Each job
warmed up both, then alternated five times. Timing covers execution through
fetch. This self-comparison checks collection only. Both artifacts were
rejected by the official timing validator as practice.

| Job | Candidate / baseline medians (ms) | Ratio | Difference (ms) | Root costs (planner units) |
| --- | --- | --- | --- | --- |
| [PostgreSQL 16.16](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49591400202/job/152709496191) | 2.363072 / 2.397977 | 0.98544× | −0.034905 | 820.02 / 820.02 |
| [PostgreSQL 17.12](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49591400202/job/152709495657) | 2.649568 / 2.656758 | 0.99729× | −0.007190 | 820.02 / 820.02 |

Both ran on `ubuntu-latest`, image `ubuntu26` version `20261129.15.1`,
Ubuntu 26.04.1 LTS, x86_64, two CPUs, attempt 1. Job `measure-16`
used Intel Xeon Platinum 8573C with 8,121,080 KiB. Job `measure-17`
used AMD EPYC 7763 with 8,122,092 KiB. Both recorded the pinned image,
database build, fixture revision, seed 20261212, settings, indexes and
ANALYZE with statistics target 500. I recalculated the table from the
two artifacts. These are the original nanoseconds in execution order.

| Job | Candidate | Baseline |
| --- | --- | --- |
| 16 | 3759277, 2407734, 2363072, 2341196, 2332439 | 2415864, 2449098, 2329586, 2397977, 2292128 |
| 17 | 2702772, 2725800, 2617799, 2649568, 2606373 | 2663799, 2641894, 2655751, 2773797, 2656758 |

Both [SQL review artifacts](https://github.com/pavanailabs/sql-safety-gate/actions/runs/49591400365)
said **no SQL was reviewed**. This tooling PR changed no case files.
