# Stage 1 — Understand

**Build with Codex challenge · sql-safety-gate · 12 December 2026**

I used **OpenAI Codex (GPT-6)** to research existing approaches, draft the
problem and evaluation criteria, and review the documents together. The
repository was empty, so I created an empty base commit on `main` and put all
Stage 1 work on `stage/01-understand`.

## Files created

| File | Work completed |
| --- | --- |
| [problem.md](../docs/01-understand/problem.md) | Identified the PR reviewer as the first user. Invented two examples covering a double-counted order and a deletion spanning workspaces. Recorded five answers and left the demo settings open. |
| [prior-art.md](../docs/01-understand/prior-art.md) | Compared six tools or database features using their documentation. Reviewed research on testing query results across multiple datasets. Linked the sources beside each comparison. |
| [success.md](../docs/01-understand/success.md) | Proposed a benchmark of 30 flawed AI-written statements and 30 clean controls. Defined how to establish expected answers, measure detection and count false alarms. |
| [scope.md](../docs/01-understand/scope.md) | Documented the GitHub Action and local CLI, PostgreSQL 16 and 17 in Docker CI, the report, blocking rules and four weekly milestones. |
| [evidence/01-understand.md](01-understand.md) | Recorded the session, model, files and review checks. |

## What changed after review

The project owner answered the five initial questions in this session.
I updated [PR #1](https://github.com/pavanailabs/sql-safety-gate/pull/1) to distinguish a
verified mismatch from observations labeled **intent not verified**. I
replaced the proposed read-only write simulation with transactional previews
on disposable synthetic copies. I added acceptance checks for rollback, policy
boundaries and agreement between local and PR checks on both database versions.

## Review and limits

I checked the example arithmetic and invitation IDs, cross-checked the proposed
90% target against the 30 flawed cases, reviewed the Markdown links and checked
the branch diff for whitespace errors and unrelated files.

All example data was invented for this session. No company records or secrets
were used as inputs. Stage 1 produced documentation only. I wrote no code, ran
no SQL and collected no benchmark results. The project owner confirmed the
workflow, database versions and review rules. The benchmark targets remain
proposals.
