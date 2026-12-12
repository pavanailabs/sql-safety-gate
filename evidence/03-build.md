# Stage 3 — Build

## [#2 · Python package and test commands](https://github.com/pavanailabs/sql-safety-gate/issues/2)

12 December 2026 · [PR #18](https://github.com/pavanailabs/sql-safety-gate/pull/18)
from `stage/03-build/2-python-foundation` into `main` at `6e397fd`.

I used Codex with `gpt-6.3-astra` and `xhigh` reasoning effort, confirmed
in the session metadata. The extra reasoning helped separate the Docker
prerequisites from the later sandbox work and check that a missing service
or unfinished CLI could never produce a passing review. I used the GitHub
connector to compare the Build issues with the [milestones](../docs/02-plan/milestones.md)
and the terminal to run pytest, inspect image digests and repeat the
installation from a clean local clone.

### From failing tests to working commands

1. [Tests first](https://github.com/pavanailabs/sql-safety-gate/commit/fe83e9611cc5ee0260e49509ef36c09daafdc511).
   With only pytest installed, all 14 unit cases failed. There was no
   `sqlgate` executable. Both integration commands rejected `--pg-version`
   and running without it exposed the missing fixture.
2. [Package and CLI](https://github.com/pavanailabs/sql-safety-gate/commit/f318c1038dbb3bdad0af0e97cdfa3b54760d7bb9).
   Pinned the Python 3.12 build backend, Psycopg binary driver, pglast,
   pytest and transitive dependencies. Generated [the lock file](../requirements-dev.txt)
   with uv. Six [CLI tests](../tests/unit/test_cli.py) cover installed help,
   both supported versions, missing and invalid versions and a rejected host option.
3. [Integration targets](https://github.com/pavanailabs/sql-safety-gate/commit/88a148010ca29a7527e6ec0df42bdc0a4a66861e).
   Eight [command tests](../tests/unit/test_integration_command.py) cover
   collection, version selection and explicit failures for missing Docker,
   an unavailable daemon, missing Compose and a failed container. A
   [Docker test](../tests/integration/test_postgres.py) compares the selected
   major with the actual binary in each [digest-pinned image](../tests/integration/conftest.py).

### Verification at `88a1480`

Repeated the [setup commands](../AGENTS.md#set-up-and-test) in a clean clone
on macOS arm64 with Python 3.12.14, Docker 29.8.1 and Compose v5.5.1.
The two local integration runs were independent.

| Check | Result |
| --- | --- |
| New venv, `python -m pip install -r requirements-dev.txt`, `python -m pip install --no-deps -e .`, `python -m pip check` | Installed with no broken requirements. Imported pglast 7.25 and Psycopg 3.3.10 with its binary implementation. |
| `sqlgate check --help` | Displayed the case directory and both target versions. A review request exits 2 before reading SQL. |
| `python -m pytest tests/unit` with only the virtual environment on `PATH` | 14 passed without Docker. |
| `python -m pytest tests/integration --pg-version=16` | 1 passed, PostgreSQL 16.16. |
| `python -m pytest tests/integration --pg-version=17` | 1 passed, PostgreSQL 17.12. |

The Docker probes ran only `postgres --version` with networking disabled
and automatic removal. A container count by image digest returned zero
for both versions after the probes. No shop records, SQL or credentials
were needed.

### Plan and limits

Pavan requested a separate branch and PR for each Build issue. This PR
proposes that Stage 3 exception to the original per-stage workflow.
The development commands match the plan. The probes establish tool
availability only. The [Week 1](../docs/02-plan/milestones.md) exit
criterion still needs the synthetic shop, isolated stacks, copies and
benchmark references. No database execution, CI or rollback result is claimed.
