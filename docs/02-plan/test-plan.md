# How to test the gate

Start with a failing test for the decision under review. Use invented data
only. The [check catalog](checks.md) is the list of behaviors to cover.
No product tests exist in Stage 2. The [contributor guide](../../AGENTS.md)
defines the planned commands.

## Write these tests first

| Before implementing | Unit test to make fail first | PostgreSQL or workflow proof |
| --- | --- | --- |
| Input and policy loading | Reject missing files, invalid types, unknown settings and external targets. Distinguish absent expectations from an empty set. | A proposed policy change cannot silently loosen the PR check. |
| Parser and scope | Test quoted names, aliases, a WHERE in a comment, multiple statements, unsupported syntax, transaction control and modifying CTEs. | Both servers accept supported cases. Rejected inputs never reach candidate execution. |
| Sandbox lifecycle | Simulate an unavailable stack, wrong target, occupied template, stale copy and cleanup failure. | A second case sees a fresh baseline. Neither setup privileges nor a real connection can reach candidate SQL. |
| Result comparator | Preserve types, nulls and duplicate counts. Exercise unordered rows, explicitly ordered rows, empty output and changed columns. | One item per order gives 100. An extra item exposes 140 against expected 100 with fan-out from two to three rows. |
| Plan analysis | Supply small plan fixtures for each warning and a neighbor below each threshold. Check root cost without adding child costs. | Capture actual JSON plans on 16 and 17. Assert relevant operations and evidence, avoiding exact snapshots of variable optimizer estimates. |
| Write checks | Test absence of WHERE, protected identities, exact percentage arithmetic, count limits and equal counts with different IDs. | Exercise both updates and deletes, including the cancellation of orders 11 and 21 when only 11 was intended. |
| Rollback protocol | Inject errors before execution, after row capture and during rollback. Assert no commit path and failure on uncertain cleanup. | Verify target digest and count after rollback from a new connection. Drop each clone and verify teardown. |
| Report and Action | Test verdict priority, exit codes 0/1/2, escaped output, missing measurements, intent label and display limits. | Compare normalized JSON from CLI and Action on the same inputs. Only timing and ephemeral identifiers may vary. |
| Benchmark scorer | Use invented judgments for duplicates, wrong reasons, missing cases, errors and reruns. Check 27/30 and 1/30 numerically. | Replay a practice set on both versions and keep denominators separate. |

Write the Docker lifecycle and rollback integration tests **before** the
runner paths they protect. Once the fixture exists, capture plans and add
cross-version regressions. Add a failing regression before each bug fix.
Keep test examples separate from the frozen benchmark.

## Docker matrix

Run independent jobs for PostgreSQL 16 and 17 without canceling the sibling
on failure. Pin images, use the same seed, clock, indexes and statistics
procedure and record exact versions. Confirm all [six table counts](../01-understand/scope.md#sample-shop)
before testing. Use small variants to exercise sizes absent from the main shop.

| Boundary on an otherwise permitted case | Expected result on both versions |
| --- | --- |
| 0 rows in target | A filtered write matching zero passes the size rules. Missing WHERE still blocks. |
| 19, 20 and 21 rows | One affected row blocks at 19 and passes at 20 and 21. Two block at 21. |
| 800 products | Allow 40, block 41. For deletes the denominator is 800 before the write. |
| 2,000-row variant and 40,000 orders | Allow 100, block 101 in each. Verify which limits fired. |
| Each protected table | Block filtered updates and deletes affecting zero or one row, regardless of expected IDs. |
| Suspicious plan and root cost | Use controlled policy settings just above, equal to and below an observed cost. Warn at or below the cost limit and block above it. Repeat after calibration. |

Test normal writes, policy failures, database errors, timeouts, lost sessions
and cancellation. Verify rollback where possible. If a session disappears
or teardown fails, require a failed check and quarantine the stack for
destruction. Verify no candidate write outside its own clone, no committed
preview and no persistent sample changes. Inspect resource cleanup after
the job, including after interruption.

## Benchmark integrity tests

Write these tests before implementing verification, sampling and reporting.

- Reject a missing reference, a disagreement on just one fixture or version, a missing verifier or method, or any query graded by its authoring session. A correction requires another independent comparison.
- Check that every disputed case reaches Pavan. With 60 agreements, select 12 distinct cases. With three disagreements, select those three plus 12 of the remaining 57. Replay the same seed and verify identical selections. With zero agreements there is no random sample. Require Pavan's recorded review for every mandatory and sampled case.
- Use five unsorted durations with one large outlier to verify the median. For example, 12, 11, 200, 10 and 13 ms give 12 ms. Against a 3 ms baseline median the ratio is 4 and the difference is 9 ms. Keep estimated cost separate.
- Reject incomplete timing sets, unmatched jobs or versions, missing runner details, absent plan costs and zero baseline medians. Verify that five measurements still produce only one scored case.
- In both `ubuntu-latest` jobs, compare the recorded runner image, CPU, memory, architecture and run identifiers with the actual job. Confirm that each candidate and baseline share the same runner and that the report includes both plan costs and relative timings.

## Acceptance before the demo

Run a clean read, a mismatch, a warning and a blocked write through the
local CLI and a PR check with the same reviewed revision. Repeat without
expectations. Confirm that summaries and artifacts are readable and a
failure on either version prevents a successful review. Record the two
job links, commands, versions and failing cases. Then apply the
[benchmark scoring rules](benchmark.md#score-the-first-run) independently.
Do not claim readiness from a skipped version or missing evidence.
