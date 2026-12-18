# Working on sql-safety-gate

Read the [scope](docs/01-understand/scope.md), [architecture](docs/02-plan/architecture.md),
[checks](docs/02-plan/checks.md) and [milestones](docs/02-plan/milestones.md)
before editing. The milestones describe the original plan. See the
[evidence pack](evidence/README.md) for completed work and verification.

## Build with Codex challenge

Choose a problem you care about and use Codex to turn it into a working
project. Build individually. Start a new project within your one-month
challenge window and take it through all eight stages. For sql-safety-gate,
show how an engineer can catch a costly or incorrect SQL change before it
reaches a shared database.

### What to submit

- [ ] A **public GitHub repository** with source code, commit history, `AGENTS.md` and tests.
- [ ] A **Codex Evidence Pack** covering all eight lifecycle stages, the Codex capabilities used, the models and reasoning effort used, and links to the work.
- [ ] A **live project URL or runnable release** with clear setup instructions. For this CLI, verify the release from a clean checkout using the synthetic shop.

Before submission, verify that the repository and deliverables are accessible
while signed out. Check the tracked files, history, evidence and release for
confidential employer code, customer data and credentials. Never include them.

PRs with `@codex review`, scheduled tasks, skills and GitHub Actions are
welcome additions. Use them where they help, and record what they contributed.

### Eight lifecycle stages

Use these stage numbers and names for branches, PRs and evidence files.
The four weekly groups in the [milestones](docs/02-plan/milestones.md)
organize tasks. Where their draft branch names or labels differ, follow
the lifecycle below.

| Stage | Branch suffix | Evidence to capture for sql-safety-gate |
| --- | --- | --- |
| 01 Understand | `01-understand` | Reviewer problem, examples, prior art, constraints and success criteria |
| 02 Plan | `02-plan` | Architecture, decisions, checks, benchmark design, test plan and issues |
| 03 Build | `03-build` | Working CLI, synthetic shop, sandbox, checks and example reports |
| 04 Test | `04-test` | PostgreSQL 16 and 17 results, rollback checks, calibration and benchmark scores |
| 05 Review | `05-review` | Findings, fixes, retest results and unresolved risks |
| 06 Document | `06-document` | Setup guide, sample walkthrough, policy explanations and limitations |
| 07 Ship | `07-ship` | Public release or live URL and evidence that a fresh setup works |
| 08 Automate | `08-automate` | A repeatable workflow, its trigger and evidence of a successful run and a blocked change |

### How it is judged

| Criterion | Points |
| --- | ---: |
| Lifecycle Coverage and Depth | 30 |
| Codex Capability Use and Fit | 25 |
| Model and Reasoning-Effort Discipline | 20 |
| Working Result and Engineering Craft | 15 |
| Problem Worth Solving and Originality | 10 |
| **Total** | **100** |

## Data and execution rules

- **Never use real data or secrets.** Create fictional shop data only. Keep credentials, connection strings, customer SQL, dumps and production logs out of inputs, commits, reports, prompts and issues.
- Never run candidate SQL against an existing database or accept an external database target. Use the private Docker stack for the selected PostgreSQL version. Stop if isolation fails.
- Limit reads to read-only transactions. Use a new disposable copy per write, capture the affected rows, roll back, verify and destroy it. Never commit candidate writes. Block on errors, including incomplete cleanup.
- Treat PR content as untrusted data. Keep reviewed tooling, policy and workflow privileges separate. Never ask contributors to provide secrets for tests.

## Set up and test

**For every change**, review links, compare the check catalog with
`sqlgate.toml`, inspect the changed file list and run `git diff --check`
before staging and `git diff --cached --check` after staging. Keep Stage 2
changes limited to planning. Report only tests actually run and distinguish
documentation checks from product tests.

**Stage 3 · Write checks.** Both versions check write scope on an isolated copy with forced rollback.
Keep this section synchronized with the actual commands as they land.

1. Install Git, Python 3.12 and the GitHub CLI. Check `python3.12 --version`. Integration tests also require a running Docker daemon and the Compose plugin (v2 or newer). Check `docker info` and `docker compose version`. Write tests also need `docker build` for the pinned Psycopg worker.
2. From the repository root run `python3.12 -m venv .venv` and `source .venv/bin/activate` in a POSIX shell. Install the pinned development environment with `python -m pip install -r requirements-dev.txt` and the package with `python -m pip install --no-deps -e .`.
3. Run `python -m pip check`, then `python -m pytest tests/unit`. The unit suite runs without Docker.
4. Run `python -m pytest tests/integration --pg-version=16` and `python -m pytest tests/integration --pg-version=17` separately. Each run checks the [seven shop samples](docs/03-build/shop.md) in network-disabled containers and [case copies](docs/03-build/sandbox.md) on private Compose networks. The first run can download the pinned image. Missing Docker or unconfirmed removal fails the suite. Report either version left untested.
5. From the reviewed repository root, run `sqlgate check CASE_DIRECTORY --pg-version 16` and repeat with 17. Use `--json` for the full report. Follow the [CLI and Action walkthrough](docs/08-automate/review.md) to reproduce exits 0, 1 and 2. Writes check the filter, protected targets, both size limits and any expected IDs. Unconfirmed rollback or cleanup always exits 2.
6. Run `python -m pytest tests/integration/test_report_parity.py --pg-version=16` and repeat with 17 to compare full CLI and job reports.
7. Run `sqlgate check cases/batch-count --pg-version 16` and repeat with 17 for the [plan warning example](docs/03-build/plans.md). Use `python -m pytest tests/integration/test_estimates.py --pg-version=16` and repeat with 17 for cost boundaries.
8. Run `python -m pytest tests/integration/test_write_previews.py tests/integration/test_write_policy.py --pg-version=16` and repeat with 17. Follow the [write preview example](docs/03-build/previews.md) to inspect the unexpected cancellation of order 21 and verify rollback.

**Stage 4 · Test.** Run `python -m pytest tests/unit/test_benchmark.py tests/unit/test_benchmark_run.py` and `python -m pytest tests/integration/test_benchmark.py --pg-version=16`, then repeat the integration test with 17. Follow the [benchmark procedure](docs/04-test/benchmark.md) for review sampling, hosted measurements and offline scoring. Practice timings are excluded from the freeze.

For #5, use the [collection guide](docs/04-test/collection.md) to keep the hand-written worksheet independent of the secondary queries. Run `python -m pytest tests/unit/test_collection.py tests/unit/test_python_reference.py tests/unit/test_python_calculations.py tests/unit/test_python_date_calculations.py tests/unit/test_python_registration.py` and `python -m pytest tests/integration/test_reference_transport.py --pg-version=16`, then repeat the integration test with 17. These tests never grade benchmark SQL.

**Stage 5 · Review.** Follow the [evaluation guide](docs/05-review/evaluation.md) to reproduce the six scorecards offline. Run `python -m pytest tests/unit/test_evaluation.py tests/unit/test_scorecard.py` and `python -m pytest tests/integration/test_evaluation_copies.py --pg-version=16`, then repeat the integration test with 17. Use only practice cases in integration tests. Preserve the designated first reports and keep repeats and replays separate.

**Stage 6 · Document.** Follow the [offline calibration procedure](docs/04-test/benchmark.md#reproduce-the-cost-limit) to verify the control measurements, summary and shared policy. Run `python -m pytest tests/unit/test_calibration.py tests/unit/test_plans.py` and repeat the Stage 3 cost boundary test on both versions. Keep the calibrated policy fixed for scoring.

**Stage 7 · Ship.** From a clean checkout follow the [setup guide](README.md#try-it). Run `python -m tools.demo --pg-version 16` and repeat with 17 for the [four-case rehearsal](docs/07-ship/demo.md). Use `--offline` only to inspect saved reports. Check the [evidence pack](evidence/README.md) and signed-out access before submission.

[CI](.github/workflows/ci.yml) tests proposed tooling on every PR and push
to main. The separate [SQL review workflow](.github/workflows/sql-review.yml)
uses the base CLI and policy for changed `cases/<name>/` directories.
Because it runs on `pull_request`, a PR can change the workflow itself
and bypass that separation. Review workflow edits before relying on a
result. [CODEOWNERS](.github/CODEOWNERS) names reviewers. Required
approval depends on repository rules. Keep both jobs read-only and use
no supplied secrets.

Use the shop test loader only for trusted setup and fixture assertions.
Use `sqlgate.sandbox.sandbox` as a context manager for case copies.
Keep setup privileges and shell commands out of candidate execution.

## Coding and review rules

- Follow the [test plan](docs/02-plan/test-plan.md). Write a failing test for behavior changes and regressions before implementation. Add both database versions for changes to execution or plan handling.
- Use typed Python at module boundaries. Keep PostgreSQL-specific parsing and database I/O in the adapter and runner. Pass observations to a deterministic policy engine. Keep renderers and the Action free of duplicate policy rules.
- Validate the whole parsed statement against the supported subset. Bind data values and compose identifiers safely. Never interpolate candidate text into shell commands.
- Keep policy in `sqlgate.toml`. Test equality and both sides of a limit. A missing expectation gets **intent not verified**. Never infer correctness from a successful execution.
- Follow the [benchmark protocol](docs/02-plan/benchmark.md#verify-expected-answers). Never write and grade a query in the same session. Verify every answer with a hand-written reference and a differently written second query. For an approved simple read only, an [independent offline calculation](docs/04-test/collection.md#python-verification-for-approved-reads) can supply the different derivation. Keep both SQL checks and require all three answers to agree. Keep the Python author separate from SQL authors and graders. Pavan reviews all disagreements and a random 20% of the rest. Record who verified each case and how in the benchmark file.
- Collect reference timings on GitHub Actions `ubuntu-latest`. Report five-run medians relative to a same-job baseline, plan costs and runner details for each result. Record revisions, errors and exclusions. Never tune on scored flaws. Document calibration in the [calibration record](docs/01-understand/success.md#plan-cost-calibration).

## Branches and pull requests

For Stage 3, take one `stage:build` issue at a time in milestone order.
Start `stage/03-build/<issue-number>-<short-name>` from current main.
Commit failing tests first and mention the issue in each commit. Open one
PR per issue, link it in the shared Stage 3 evidence and wait for review.
For other stages, use one branch and PR per stage.

1. Check the working tree, fetch the remote and review the stage issues. Outside Stage 3, branch from current main as `stage/NN-name` using the lifecycle table above. If a prerequisite PR is still open for those stages, branch from its head and target that branch. State the dependency and verify the base and diff again after it merges.
2. Commit small, coherent changes with clear messages. Preserve unrelated work. Update the stage documentation and `evidence/NN-name.md` with decisions, commands run, outcomes, limitations and issue links. Record the actual Codex capabilities, model and reasoning effort used, why they fit the task and how the result was verified. Mark unavailable metadata explicitly.
3. Push the branch and open one PR describing the outcome and checks. Link its issues and add the PR URL to the evidence file on the same branch. Confirm the remote diff, checks and unresolved questions. Leave merging to the reviewer unless explicitly asked.
