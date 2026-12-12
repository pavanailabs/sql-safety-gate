# Working on sql-safety-gate

Read the [scope](docs/01-understand/scope.md), [architecture](docs/02-plan/architecture.md),
[checks](docs/02-plan/checks.md) and the [current stage tasks](docs/02-plan/milestones.md)
before editing. Stage 2 covers planning only. No application package,
database, CI workflow or test suite exists at this point.

## Data and execution rules

- **Never use real data or secrets.** Create fictional shop data only. Keep credentials, connection strings, customer SQL, dumps and production logs out of inputs, commits, reports, prompts and issues.
- Never run candidate SQL against an existing database or accept an external database target. Use the private Docker stack for the selected PostgreSQL version. Stop if isolation fails.
- Limit reads to read-only transactions. Use a new disposable copy per write, capture the affected rows, roll back, verify and destroy it. Never commit candidate writes. Block on errors, including incomplete cleanup.
- Treat PR content as untrusted data. Keep reviewed tooling, policy and workflow privileges separate. Never ask contributors to provide secrets for tests.

## Set up and test

**During planning**, review links, compare the catalog with `sqlgate.toml`,
check the changed file list and run `git diff --check` before staging and
`git diff --cached --check` after staging. Do not claim product test results.

**Build-stage command contract.** The foundation task must provide the
development package, locked dependencies, pytest options and Docker fixtures
before the following commands will work. Keep this section synchronized with
the actual commands as they land.

1. Install Git, Python 3.12, Docker with Compose v2 and the GitHub CLI. Check `python3.12 --version`, `docker info` and `docker compose version`.
2. From the repository root run `python3.12 -m venv .venv` and `source .venv/bin/activate` in a POSIX shell. Install the pinned development environment with `python -m pip install -r requirements-dev.txt` and the package with `python -m pip install --no-deps -e .`.
3. Run `python -m pytest tests/unit` for the fast suite.
4. Run `python -m pytest tests/integration --pg-version=16` and `python -m pytest tests/integration --pg-version=17`. Fixtures own stack creation and teardown. Report missing Docker or a skipped version explicitly.
5. Once the review CLI exists, reproduce a case with `sqlgate check CASE_DIRECTORY --pg-version 16` and repeat with 17. Use the same reviewed policy and sample revision as CI.

## Coding and review rules

- Follow the [test plan](docs/02-plan/test-plan.md). Write a failing test for behavior changes and regressions before implementation. Add both database versions for changes to execution or plan handling.
- Use typed Python at module boundaries. Keep PostgreSQL-specific parsing and database I/O in the adapter and runner. Pass observations to a deterministic policy engine. Keep renderers and the Action free of duplicate policy rules.
- Validate the whole parsed statement against the supported subset. Bind data values and compose identifiers safely. Never interpolate candidate text into shell commands.
- Keep policy in `sqlgate.toml`. Test equality and both sides of a limit. A missing expectation gets **intent not verified**. Never infer correctness from a successful execution.
- Keep expected benchmark answers independent of candidate output. Record revisions, errors and exclusions. Never tune on scored flaws. Document calibration in the [calibration record](docs/01-understand/success.md#plan-cost-calibration).

## One branch and PR per stage

1. Check the working tree, fetch the remote and review the stage issues. Branch from current main as `stage/NN-name`. If a prerequisite PR is still open, branch from its head and target that branch. State the dependency and verify the base and diff again after it merges.
2. Commit small, coherent changes with clear messages. Preserve unrelated work. Update the stage documentation and `evidence/NN-name.md` with the model, effort, decisions, commands run, outcomes, limitations and issue links.
3. Push the branch and open one PR describing the outcome and checks. Link its issues and add the PR URL to the evidence file on the same branch. Confirm the remote diff, checks and unresolved questions. Leave merging to the reviewer unless explicitly asked.
