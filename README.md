# SQL Safety Gate

Review a proposed PostgreSQL query before it reaches a shared database.
The CLI and GitHub Action run one statement against a fictional shop.
They show the result, estimated plan, join fan-out or affected rows and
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

A case directory contains `prompt.txt`, `query.sql` and optionally
`expected.json`. Add `--json` for the complete report. A missing
expectation leaves **intent not verified** even when the check succeeds.
Read the [case format](docs/03-build/validation.md) and
[check catalog](docs/02-plan/checks.md) before creating a case.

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
The synthetic, deliberately balanced benchmark cannot estimate production
performance or the frequency of AI mistakes.

See the [supported scope](docs/01-understand/scope.md), [sandbox limits](docs/03-build/sandbox.md#limits),
[offline evaluation](docs/05-review/evaluation.md) and
[development and testing commands](AGENTS.md#set-up-and-test).
