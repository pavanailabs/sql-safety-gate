# From a SQL change to a review decision

An engineer should be able to reproduce the pull request check before pushing.
Both entry points run the same CLI with the same policy and shop revision.
This is the design for the build stage. See the [Stage 1 scope](../01-understand/scope.md)
for the agreed limits and sample data.

```mermaid
flowchart TD
    Author[Local author] --> CLI[CLI]
    PR[Pull request] --> Action[GitHub Action]
    Action -->|PostgreSQL 16 and 17 jobs| CLI
    Case[Prompt, SQL and optional expectations] --> CLI
    Policy[Trusted sqlgate.toml] --> CLI
    CLI -->|Validated request| Engine[Check engine]
    Engine -->|One supported statement| Runner[Sandbox runner]
    Runner -->|Clone the seeded shop| Copy[(Disposable PostgreSQL)]
    Copy -->|Plan, rows and affected IDs| Runner
    Runner -->|Observations and cleanup status| Engine
    Engine -->|Findings and verdict| Report[Report output]
    Report --> Local[Terminal and JSON]
    Report --> Check[Job summary and check status]
```

## One review

1. **Collect inputs.** One case directory contains a prompt, one SQL file and optional expected rows or write IDs. The CLI selects 16 or 17 and loads the [shared policy](../../sqlgate.toml). There is no database URL input. The prompt is context for the reviewer. No model call is required.
2. **Check the request.** The engine validates the case and policy, then asks the PostgreSQL adapter to parse the whole statement. Resolve aliases and targets in the known shop schema. Record missing filters and protected writes. Stop before execution on unsupported syntax, invalid inputs or failed isolation. A policy violation on an otherwise supported statement still gets a disposable preview.
3. **Observe.** The runner starts or reuses a private Docker stack for this job. A separate setup connection clones the sealed shop for this case. A restricted session obtains the original estimated plan, then executes a read in a read-only transaction or a write in a forced-rollback transaction. The engine never gets a connection.
4. **Finish cleanup.** Capture complete observations before rollback. Verify the original rows, drop the clone and pass cleanup status back with observations. The job owner removes the stack even on cancellation. A missing cleanup acknowledgement fails the check. Never retry a failed write on another target.
5. **Decide once.** The engine applies the [check catalog](checks.md). A block outranks a warning, which outranks a pass. Missing expectations add **intent not verified** independently of the verdict. A failure retains earlier findings and marks missing measurements unavailable.
6. **Publish.** Render the same report as terminal text, JSON and escaped Markdown. Exit 0 for pass or warn, 1 for a policy block and 2 for an incomplete check or internal error. Both nonzero exits fail the PR. Preserve failures when publishing summaries. Either version failing fails the review.

## Contracts between parts

| Boundary | What crosses it | What stays private |
| --- | --- | --- |
| CLI to engine | Case ID, prompt, SQL, optional typed expectations, policy, engine version and shop revision | Paths, arguments and CI event details |
| Engine to runner | Validated statement, resolved tables, required measurements and case ID | Expected answers and benchmark labels |
| Runner to engine | Estimated plan, result columns and typed rows, join counts, affected rows, pre-write table size, errors and rollback/cleanup status | Database handles, setup privileges and Docker lifecycle |
| Engine to renderers | Versioned report with case ID, policy and fixture revisions, PostgreSQL version, ordered findings, evidence, limits, verdict and intent status | Driver objects and raw exception traces |

Renderers do no policy evaluation. Show counts and a bounded sample in the
summary, linking to the full synthetic JSON report for long lists. A display
limit must never change comparisons. The benchmark reads JSON after the run
and keeps its answer key separate.

## What the reviewer would see

For the [cancellation example](../01-understand/problem.md), the preview
reports orders 11 and 21, two of 40,000 rows (0.005%), an allowance of 100
and a confirmed rollback. With only the prompt and SQL, the count check
passes and intent remains unverified. With expected ID 11, the same evidence
blocks the change and identifies order 21. This is an example, not a run.

## Design decisions

- [Language and dependencies](decisions/001-language.md)
- [Sandbox lifecycle](decisions/002-sandbox.md)
- [Write previews](decisions/003-write-previews.md)
- [Policy file](decisions/004-configuration.md)
- [Supported SQL and measurements](decisions/005-sql-analysis.md)
- [CLI and GitHub integration](decisions/006-review-interface.md)
