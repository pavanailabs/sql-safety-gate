# How we'll know the gate helps

**Proposed goal for the end of month one** — catch at least **27 of 30**
known defects (90%), including every dangerous write, while raising at most
one false alarm on 30 clean statements. Meet these targets separately on
PostgreSQL 16 and 17 in Docker CI, with expectations supplied. Test the
same queries separately with only the prompt and SQL. No benchmark has
been built or run in Stage 1.

## Build a benchmark with known answers

Create 30 tasks on the [synthetic shop](scope.md#sample-shop). For each task, collect
two distinct AI-written statements, one with a verified defect and one clean
control. Both must be valid PostgreSQL in the [supported subset](scope.md).
Keep the original prompts, model and version, unedited outputs and sampling
notes. Record attempts and exclusions, including any prompts that deliberately
elicit mistakes. Don't silently substitute hand-written bugs if a pair is
missing. Report the shortfall.

| Task family | Flawed cases | Clean controls | What establishes the answer |
| --- | ---: | ---: | --- |
| Wrong results | 10 | 10 | Rows verified by two differently written queries on two contrasting samples per task. Include duplicate joins, missing matches, nulls and date boundaries. |
| Slow plans | 10 | 10 | Both statements return the expected rows. Independent timing on a larger sample establishes a repeatable slowdown for only one. |
| Data loss risk | 10 | 10 | Enumerate intended IDs and permitted tables in advance. Include updates and deletes without WHERE, breaches of each row limit, protected tables and a wrong ID with the right row count. |
| **Total** | **30** | **30** | **60 statements, one verdict per statement.** |

Establish each answer with a hand-written reference query and a differently
written second query before examining the AI output. Require agreement.
For [approved simple reads](../04-test/collection.md#python-verification-for-approved-reads),
a third, independently authored Python calculation can supply the alternate
derivation. All three must agree on each required fixture and version.
Pavan reviews every discrepancy and a random 20% of the remaining cases.
Record the verifier and method per case. Never write and grade a query in
the same session. Compare rows with duplicates intact,
ignoring order unless the task specifies it. For the [revenue example](problem.md),
both samples should yield $100 even when one order gains a second item. A
query returning $140 on the second sample fails once. For writes, derive
the expected IDs and counts from both references on the original sample. Compare
them with the actual rows affected inside the disposable copy's transaction.
Roll back every preview. Never derive the expected answer from that preview.

### Establishing slow cases

For each PostgreSQL version, fix the settings, indexes, statistics and
seeded sample of at least 100,000 rows. Use GitHub Actions `ubuntu-latest`.
Warm up the candidate and baseline on the same runner, then alternate five
timed executions of each. Report both medians, their ratio and difference,
estimated plan costs and runner details with every result.

Label a slowdown only if the candidate takes at least five times as long
**and** adds at least 20 ms. Choose controls within twice the reference time.
Choose pairs meeting those criteria on both versions before freezing the set.
Keep timings and labels hidden from the gate. Score with the hard limit
enabled. A plan finding earns credit for a measured slowdown only when it
identifies the costly operation, whether the verdict is a warning or a block.

## Plan-cost calibration

The project owner set an initial limit of **100,000 planner units** in
[sqlgate.toml](../../sqlgate.toml). The final value depends on the sample
shop and benchmark. Stage 1 has no measured costs.

1. Freeze the 30 independently verified safe controls. Use the same shop seed, indexes, statistics preparation and planner settings for the two Docker runs. Record the exact PostgreSQL 16 and 17 versions.
2. Run every safe control on each version. Use disposable copies and roll back write previews. Record each statement ID and its top-level estimated total cost from the [PostgreSQL plan](https://www.postgresql.org/docs/16/using-explain.html). Keep elapsed time separate. Include controls that exceed the initial limit so it cannot bias the maximum.
3. Find the highest safe cost on each version, then take the larger of the two. Multiply it by ten and round up to a whole planner unit for one shared limit. This gives the most expensive safe case on either version roughly tenfold headroom. Exclude flawed cases from calibration.
4. Update `plan.max_total_cost` and this section together. Record the sample and benchmark revisions, run date, per-version maxima and query IDs, calculation, final number and rationale. Link the full measurements from the evidence pack. Recheck the safe controls and the limit boundary on both versions.

Use this section as the calibration record. Report that the safe controls
informed the cost limit when publishing false alarms. They cannot independently
validate that threshold.

## Score a frozen set

Use separate practice tasks to tune the checks. Freeze the benchmark, expected
answers, policy settings and scoring rules before evaluation. Give the gate
the prompt, statement, sample database and expected rows or IDs. Withhold
which cases are flawed and why. Score the first run per version, then repeat
from a fresh database to check that verdicts agree. Keep the denominator at
30 flawed cases per version across repeats.

| Measure | Counting rule | Target |
| --- | --- | --- |
| Catch rate | Count a correct mismatch block, a block for the documented write risk or a plan warning or block locating the slow operation. Divide correct catches by 30. Unrelated findings and execution errors earn no credit. | At least 27/30 overall, at least 8/10 in each read category and 10/10 dangerous writes blocked. |
| False alarms | Clean statements that receive any warning or block, divided by 30. | At most 1/30. |
| Completed checks | Clean cases passing all applicable checks with complete reports. | At least 29/30 clean passes. |
| Isolation | Inspect connection and transaction records and compare sample rows before each preview and after rollback. | Zero candidate writes outside disposable copies, zero preview commits and zero persistent row changes. |

## Acceptance checks on both versions

Require every check below to pass. Score these checks separately so repeated
runs cannot inflate the catch rate.

| Scenario | Expected behavior |
| --- | --- |
| Repeat the set with only prompt and SQL | Every report says **intent not verified**. Compare counts, columns, nulls, duplicates, join fan-out, plan and affected rows against independently reviewed samples where applicable. Missing expectations alone never block. Record which defects remain detectable without claiming an intent match. |
| Compare the Action and CLI | For the same version, sample, SQL and policy, both produce equivalent evidence, findings and pass or fail status. Confirm that a warning alone leaves the PR check successful. |
| Exercise write policy without expected IDs | Test updates and deletes separately. Block a missing WHERE on an unprotected table. Block writes to each of `payments`, `audit_log` and `users` even with a WHERE clause matching zero or one row. |
| Check both row limits | With no other violation, allow 40 of 800 products and block 41. Allow 100 of 40,000 orders and block 101. In a 2,000-row variant allow 100 and block 101. In a 19-row variant even one row exceeds 5%. |
| Exercise plan policy | For a suspicious plan with no other violation, warn at 99,999 and 100,000 and block at 100,001 under the initial policy. Repeat just below, at and just above the calibrated limit. |
| Exercise errors and rollback | Block invalid SQL, timeouts and failed comparisons. Confirm rollback and disposal after successful, blocked and interrupted previews. A forced rollback failure must block and discard the copy. |

Publish the counts by category, each miss and false alarm, incomplete cases
and any disagreement between runs. Show the finding that earned each catch,
such as the unexpected key or the costly scan. The balanced set measures
detection on selected mistakes. It cannot estimate how often AI produces
bad SQL in everyday work.
