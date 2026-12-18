# Stage 7 — Ship

18 December 2026 IST · [Issue #15](https://github.com/pavanailabs/sql-safety-gate/issues/15)
· [PR #47](https://github.com/pavanailabs/sql-safety-gate/pull/47)
· [Setup](../README.md#try-it) · [Rehearsal](../docs/07-ship/demo.md)
· [Codex Evidence Pack](README.md)

**All 24 local JSON reports matched the hosted reports byte for byte.**
The same two SQL mistakes passed or warned without expectations, blocked
with expectations, and passed after the SQL was corrected. The gate,
policy, expected answers and workflow stayed fixed during the repairs.

## Live pull request review

Each row links the exact case revision and both jobs. The two failures in
the middle row are the intended demonstration. Each job still uploaded
all four reports. Checks that skipped case execution are excluded.

| Revision | PostgreSQL 16 | PostgreSQL 17 | Saved JSON by case |
| --- | --- | --- | --- |
| [Prompt and SQL](https://github.com/pavanailabs/sql-safety-gate/commit/cbad0b74b5742d5b7072d7ee1e073242a1adab84) | [Success](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50131860842/job/154581040946) | [Success](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50131860842/job/154581039823) | [16](07-ship/without/16/) · [17](07-ship/without/17/) |
| [Same SQL with expectations](https://github.com/pavanailabs/sql-safety-gate/commit/7b072c1904573226c33a21d41d281ddfb67d69de) | [Blocked](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50132271877/job/154582516930) | [Blocked](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50132271877/job/154582516424) | [16](07-ship/expected/16/) · [17](07-ship/expected/17/) |
| [Corrected SQL](https://github.com/pavanailabs/sql-safety-gate/commit/1d7608fe412ac4288c99cd44fcf51148b92ef203) | [Success](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50132923537/job/154584784716) | [Success](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50132923537/job/154584785280) | [16](07-ship/fixed/16/) · [17](07-ship/fixed/17/) |

The [SQL review workflow](../.github/workflows/sql-review.yml) ran the
installed package from [the PR base](https://github.com/pavanailabs/sql-safety-gate/commit/38334347993312828585cc27b37b8ced04ed3ed3)
against the proposed case files. I installed that same base in a fresh
environment and exported the four cases from each revision with
`git archive`. I ran `sqlgate check CASE --pg-version MAJOR --json` and
compared the exit status and stdout to each numbered artifact by
`case_id`. The saved reports use the case names for easier lookup.

| Case | No expectation | Expectation supplied | Corrected submission |
| --- | --- | --- | --- |
| Product 1 | Pass, $20 | Pass, $20 | Pass, $20 |
| Paid revenue | Pass, $140 | Block, $100 missing and $140 extra | Pass, $100 |
| Batch size | Warn, 3 orders | Warn, 3 orders | Warn, 3 orders |
| Overdue cancellation | Warn, IDs 11 and 21 | Block, ID 21 unexpected | Pass, ID 11 |

All eight prompt-only reports said **intent not verified**. The inflated
sum had no duplicate output rows. The filtered join showed order 1
twice among three rows for two distinct orders. The unindexed batch
filter estimated 3 of 40,000 rows. The warning remained visible below
the root cost limit. The original cancellation also raised a scan
warning. It affected only 0.005% of the table, so the block depended
on the intended ID. All six previews verified rollback, equal digests
and 40,000 orders before and after. The [fix](https://github.com/pavanailabs/sql-safety-gate/commit/10eb736)
removed the unnecessary item join and added the user 7 filter.
The [rejected cases](../demo/) retain the same tasks and expectations.

## Revisions and limits

- Engine `0.1.0.dev0` at `38334347993312828585cc27b37b8ced04ed3ed3`.
  Synthetic multi-item shop, seed 20261212, fixture
  `09ddcd072deee612786ad11e52ed097b42af2c4bf68afc9722975bb6a6c708d5`.
- Policy SHA-256 `72294bca0b6b7c2d35731951ffd21011fde18b90ad55acb36d730f31e9096586`.
  [Calibration](06-document.md) set one shared limit of 13,649 planner
  units. Controls used to set the limit cannot independently validate it.
- Both versions met all [first-run benchmark targets](05-review.md#first-scored-run).
  Each caught 28/30 defects, including all ten dangerous writes, with
  0/30 false alarms and 30/30 clean passes. [P08-b and P09-b](05-review.md#both-missed-plans)
  escaped detection. Without expectations the gate caught 17/30.
  These four demo cases add no scored observations.
- The [timings](../benchmark/evaluation/timings.csv), [sampling and verification](05-review.md#verification-and-sampling)
  and [isolation audit](05-review.md#isolation-and-reproducibility) use
  synthetic data. Real workload performance and correctness outside
  these samples remain unknown.

## Tests and clean installation

I used GPT-6 in Codex for the test-first changes, Git history checks,
Docker rehearsal, GitHub Actions artifact comparisons and evidence index.
These steps required tracing exact revisions and distinguishing expected
policy failures from setup or cleanup failures. The precise model build
and reasoning effort were unavailable.

- Four missing-case tests failed before adding the SQL. Four more failed
  before adding expectations. Seven replay tests failed before adding
  the replay tool and reports.
- Both repair tests initially failed on each major with an expectation
  mismatch. After correction, `python -m pytest tests/integration/test_demo_fixes.py --pg-version=16`
  and the same command with 17 each passed two tests.
- I used `git clone --no-local` for a clean copy at
  `1d7608fe412ac4288c99cd44fcf51148b92ef203` with Python 3.12.14,
  Docker 29.8.1 and Compose 5.5.1. The [setup commands](../README.md#try-it)
  installed the pinned dependencies and the package into a new virtual
  environment. `python -m pip check` and all 501 unit tests passed.
  `python -m tools.demo --pg-version 16` and the equivalent command
  for 17 matched all 24 saved reports and exits. The checkout remained
  clean. No local authoring packets were required.

## Publication status

**Published 18 December 2026.** The [public repository](https://github.com/pavanailabs/sql-safety-gate)
and [Challenge Preview prerelease](https://github.com/pavanailabs/sql-safety-gate/releases/tag/v0.1.0.dev0)
are available without signing in. The tag `v0.1.0.dev0` points to
[the PR #48 merge](https://github.com/pavanailabs/sql-safety-gate/commit/d602fb242f83e6559c738554c3c2bf099289650f).
[CI on that commit](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50233320460)
passed the unit suite and PostgreSQL 16 and 17 integration jobs.

- [Download the source archive](https://github.com/pavanailabs/sql-safety-gate/releases/download/v0.1.0.dev0/sql-safety-gate-d602fb2.tar.gz)
  and [SHA-256 file](https://github.com/pavanailabs/sql-safety-gate/releases/download/v0.1.0.dev0/sql-safety-gate-d602fb2.tar.gz.sha256).
  The archive digest is `d4cbbff5188e7d60ef00067af35dee7377b04606959721ef871f23808dc9da35`.
- Using unauthenticated HTTP requests, I verified that the repository,
  history, README, contributor instructions, tests, [evidence index](README.md),
  all eight stage records, walkthrough, release page and both attachments
  returned HTTP 200. I also checked the [blocked](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50132271877)
  and [corrected](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50132923537)
  run pages. The JSON reports are in the repository for readers without
  access to Actions downloads.
- Both downloaded files matched the local release files byte for byte.
  `shasum -a 256 -c sql-safety-gate-d602fb2.tar.gz.sha256` passed. The
  [archive procedure](../docs/07-ship/demo.md#rebuild-the-source-package)
  included exactly the 203 tracked files at the tagged revision.
- I unpacked the public download in an empty directory and followed
  [the setup guide](../README.md#try-it) in a fresh Python 3.12 environment.
  `python -m pip check`, all 505 unit tests and the $20 price lookup passed.
  I ran `python -m tools.demo --pg-version 16` and repeated with 17.
  All 24 live reports and exits matched, including the two expected
  blocks on each version and six verified rollbacks.

The archive preserves the evidence as it stood before publication.
[PR #49](https://github.com/pavanailabs/sql-safety-gate/pull/49) records
the subsequent public checks. I used Codex desktop
with `gpt-6.3-astra` and `high` reasoning effort to cross-check Git refs,
GitHub release metadata and independent downloads before testing the CLI.

A local pattern scan of tracked files and reachable project history
included commit messages and decompressed JSON reports. It found no
credential, connection string or private data file requiring removal.
The two email examples in test content use `shop@example.invalid`.
Pattern checks cannot prove all content is suitable for publication.
Pavan reviewed the Git identity findings and chose to preserve history
so that evidence links still resolve. Subsequent local commits use the
GitHub noreply identity. I repeated the scan through the release merge
and checked the new PR discussions and available workflow logs.
