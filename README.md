# SQL Safety Gate

[Download v0.1.0.dev0 (tar.gz)](https://github.com/pavanailabs/sql-safety-gate/releases/download/v0.1.0.dev0/sql-safety-gate-d602fb2.tar.gz) · [Release notes and checksum](https://github.com/pavanailabs/sql-safety-gate/releases/tag/v0.1.0.dev0) · [Setup](#try-it)

Review a proposed PostgreSQL query before it reaches a shared database.
The CLI and GitHub Action run one statement at a time, [only on the
fictional shop](#why-so-narrow-and-whats-next). They show the result,
estimated plan, join fan-out or affected rows and
a **pass**, **warn**, **block** or **incomplete** verdict.

A revenue query returns **$140** for two paid orders worth **$100**.
The join counts one order twice. A cancellation intended for order 11
also selects order 21. The [four-case demo](docs/07-ship/demo.md) shows
both mistakes, what happens without expectations and how to fix the SQL.

[Codex Evidence Pack](evidence/README.md) · [Benchmark results](evidence/05-review.md) · [Policy](sqlgate.toml) · [PR workflow](docs/08-automate/review.md)

## Try it

Use Python 3.12, Git, Docker with a running daemon, Docker Compose v2 or
newer and Docker image builds. Run these commands in a POSIX shell
from a reviewed source checkout or unpacked source archive. The first
installation and image builds need network access. Supply only synthetic
inputs. There is no external database argument or credential setup.

```sh
python3.12 --version
docker info --format '{{.ServerVersion}}'
docker compose version
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pip install --no-deps .
python -m pip check
sqlgate check cases/product-price --pg-version 16
```

Expect a pass for the $20 product. Keep the repository root as the
working directory so the CLI can load `sqlgate.toml`. To run the full
demonstration on the two supported majors, use

```sh
python -m tools.demo --pg-version 16
python -m tools.demo --pg-version 17
```

For a quick look without Docker, Python 3.12 can display the saved
reports directly from the source tree.

```sh
python3.12 -m tools.demo --pg-version 16 --offline
```

## Understand the verdict

| Exit | Meaning | Next check |
| ---: | --- | --- |
| 0 | Pass or warning | Look at any scan or join warnings and whether intent was verified. |
| 1 | Block | Inspect all findings and fix the SQL or clarify the expected answer. |
| 2 | Incomplete | Investigate the input, execution or cleanup error before proceeding. |

**Who writes `expected.json`?** Before looking at the AI’s SQL, the person
requesting the query should record a known answer for a read or the intended
IDs for a write. For example, [`{"ids":[11]}`](cases/cancel-overdue/expected.json)
makes order 21 an unexpected cancellation. If you only have `prompt.txt`
and `query.sql`, the report says **intent not verified** even on a pass.
See the [case format](docs/03-build/validation.md#case-files) and
[check catalog](docs/02-plan/checks.md). Add `--json` for the complete report.

- Reads use read-only transactions. Each update or delete gets a new
  disposable database copy. The gate captures affected rows, forces
  rollback, checks original data and removes the copy.
- A missing write filter, a protected target or exceeding either 100
  rows or 5% of the table blocks the change. The shared plan cost
  limit is [13,649 planner units](docs/01-understand/success.md#plan-cost-calibration).
- Changes under `cases/<name>/` trigger SQL review on PRs. The
  [workflow](.github/workflows/sql-review.yml) uses the base revision's CLI
  and policy. A PR can also change the `pull_request` workflow itself and
  bypass those checks. Review workflow changes before trusting the result.
  The intentionally incorrect examples under [demo/](demo/) remain available
  for practice.

## What the trial found

On PostgreSQL 16 and 17 the gate caught **28/30** selected defects per
version with expectations and **17/30** without them. All ten dangerous
writes blocked with expectations. Two slow plans escaped detection.
The 30 clean controls raised no alarms and helped set the cost limit.

We built the synthetic shop and tasks and prompted Codex to introduce
specific flaws, so these scores cannot predict AI error rates or production
performance. We separated authoring from blind grading, used
[independent Python checks for approved reads](evidence/04-test.md#attempt-05-reference-verification)
and had Pavan [review disagreements and a random sample of agreements](evidence/05-review.md#verification-and-sampling).

## Why so narrow and what’s next?

You can’t connect your own database. We deliberately limited the schema
and SQL so we could validate the whole statement and verify that each
write preview restores the original data.

The [SQL subset](docs/03-build/validation.md#policy-and-sql) excludes
CTEs, window functions, `UNION` and `LIMIT`. It allows only simple `count`,
`sum`, `avg`, `min` and `max` aggregates. Joins must be explicit inner or
left joins with one equality between a declared foreign key and its referenced ID.

The method can carry over to other schemas. Run the SQL on an isolated
copy, compare the result with an independent expectation and inspect the
plan. For writes, force a rollback and verify the original data.

**Possible next steps** (none implemented in this release)

- Let reviewers supply a schema and generate synthetic data for it.
- Extend validation and result checks to CTEs and window functions.
- Test duplicate handling for `UNION` and require deterministic ordering for `LIMIT`.

See the [supported scope](docs/01-understand/scope.md), [sandbox limits](docs/03-build/sandbox.md#limits),
[offline evaluation](docs/05-review/evaluation.md) and
[development and testing commands](AGENTS.md#set-up-and-test).
