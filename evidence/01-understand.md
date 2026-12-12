# Stage 1 — Understand

**Build with Codex challenge · sql-safety-gate · 12 December 2026**

I used **OpenAI Codex (GPT-6)** to research existing approaches, draft the
problem and evaluation criteria, and review the documents together. The
repository was empty, so I created an empty base commit on `main` and put all
Stage 1 work on `stage/01-understand`.

## Files created

| File | Work completed |
| --- | --- |
| [problem.md](../docs/01-understand/problem.md) | Identified three reviewers and their decisions. Invented two examples covering a double-counted order and a deletion spanning workspaces. Left five questions for the project owner at the end. |
| [prior-art.md](../docs/01-understand/prior-art.md) | Compared six tools or database features using their documentation. Reviewed research on testing query results across multiple datasets. Linked the sources beside each comparison. |
| [success.md](../docs/01-understand/success.md) | Proposed a benchmark of 30 flawed AI-written statements and 30 clean controls. Defined how to establish expected answers, measure detection and count false alarms. |
| [scope.md](../docs/01-understand/scope.md) | Proposed four weekly milestones, starting with local PostgreSQL, and documented limits on execution, data use and what a pass can mean. |
| [evidence/01-understand.md](01-understand.md) | Recorded the session, model, files and review checks. |

## Review and limits

I checked the example arithmetic and invitation IDs, cross-checked the proposed
90% target against the 30 flawed cases, reviewed the Markdown links and checked
the branch diff for whitespace errors and unrelated files.

All example data was invented for this session. No company records or secrets
were used as inputs. Stage 1 produced documentation only. I wrote no code, ran
no SQL and collected no benchmark results. The database choice, review policy
and targets remain proposals for the project owner.
