# Stage 1 — Understand

**Build with Codex challenge · sql-safety-gate · 12 December 2026**

I used **OpenAI Codex (GPT-6)** to research existing approaches, draft the
problem and evaluation criteria, and review the documents together. The
repository was empty, so I created an empty base commit on `main` and put all
Stage 1 work on `stage/01-understand`. The exact model build and
reasoning effort for this discovery work are unavailable. The thread
also covers planning, so its latest settings cannot establish the
settings used for discovery.

## Files created

| File | Work completed |
| --- | --- |
| [problem.md](../docs/01-understand/problem.md) | Identified the PR reviewer as the first user. Illustrated double-counted revenue and a cancellation affecting the wrong customer. Recorded the owner's decisions. |
| [prior-art.md](../docs/01-understand/prior-art.md) | Compared six tools or database features using their documentation. Reviewed research on testing query results across multiple datasets. Linked the sources beside each comparison. |
| [success.md](../docs/01-understand/success.md) | Proposed a benchmark of 30 flawed AI-written statements and 30 clean controls. Defined how to establish expected answers, measure detection and count false alarms. |
| [scope.md](../docs/01-understand/scope.md) | Documented the six-table shop, proposed row counts, GitHub Action and local CLI, PostgreSQL 16 and 17 in Docker CI, report, blocking rules and four weekly milestones. |
| [sqlgate.toml](../sqlgate.toml) | Saved the shared write limits, protected tables and initial hard plan-cost limit as configuration. |
| [evidence/01-understand.md](01-understand.md) | Recorded the session, model, files and review checks. |

## What changed after review

The project owner answered the five initial questions in this session.
I updated [PR #1](https://github.com/pavanailabs/sql-safety-gate/pull/1) to distinguish a
verified mismatch from observations labeled **intent not verified**. I
replaced the proposed read-only write simulation with transactional previews
on disposable synthetic copies. I added acceptance checks for rollback, policy
boundaries and agreement between local and PR checks on both database versions.

The owner then chose a small online shop and confirmed the policy values.
The smaller of 100 rows and 5% of the target table governs updates and
deletes. All writes to `payments`, `audit_log` and `users` block. The initial
plan-cost limit is 100,000. The [calibration record](../docs/01-understand/success.md#plan-cost-calibration)
describes how to use the most expensive safe benchmark plan across both
versions to set and justify the final value during the build.

## Review and limits

I parsed the TOML, checked the order examples and reviewed the limit
arithmetic. The proposed 800 products allow 40 affected rows, while 40,000
orders allow 100. Both caps coincide at 2,000 rows. I also checked the
proposed 90% target against the 30 flawed cases, reviewed Markdown links and
checked the diff for whitespace errors and unrelated files.

All example data was invented for this session. No company records or secrets
were used as inputs. Stage 1 produced documentation and configuration only.
The owner deferred database creation and calibration to the build stage.
No implementation, SQL execution or benchmarking took place.
