# How we'll know the gate helps

**Proposed goal for the end of month one** — catch at least **27 of 30**
known defects (90%), including every dangerous write, while raising at most
one false alarm on 30 clean statements. Meet these targets separately on
PostgreSQL 16 and 17 in Docker CI, with expectations supplied. Test the
same queries separately with only the prompt and SQL. No benchmark has
been built or run in Stage 1.

## Build a benchmark with known answers

Create 30 tasks using only schemas and data we invent. For each task, collect
two distinct AI-written statements, one with a verified defect and one clean
control. Both must be valid PostgreSQL in the [supported subset](scope.md).
Keep the original prompts, model and version, unedited outputs and sampling
notes. Record attempts and exclusions, including any prompts that deliberately
elicit mistakes. Don't silently substitute hand-written bugs if a pair is
missing. Report the shortfall.

| Task family | Flawed cases | Clean controls | What establishes the answer |
| --- | ---: | ---: | --- |
| Wrong results | 10 | 10 | Hand-calculated rows on two contrasting samples per task. Include duplicate joins, missing matches, nulls and date boundaries. |
| Slow plans | 10 | 10 | Both statements return the expected rows. Independent timing on a larger sample establishes a repeatable slowdown for only one. |
| Data loss risk | 10 | 10 | Enumerate intended IDs and permitted tables in advance. Include updates and deletes without WHERE, over-limit writes, protected tables and a wrong ID with the right row count. |
| **Total** | **30** | **30** | **60 statements, one verdict per statement.** |

Write the expected answer from the task before examining the AI output.
Have a reviewer verify it independently. Compare rows with duplicates intact,
ignoring order unless the task specifies it. For the [revenue example](problem.md),
both samples should yield $100 even when one order gains a second item. A
query returning $140 on the second sample fails once. For writes, derive
the expected IDs and counts by hand from the original sample records. Compare
them with the actual rows affected inside the disposable copy's transaction.
Roll back every preview. Never derive the expected answer from that preview.

### Establishing slow cases

For each PostgreSQL version, fix the settings, indexes, statistics, machine
and seeded sample of at least 100,000 rows. For benchmark preparation only, review
each read for safety and time it against an independently checked reference
read in the isolated database. Warm up both, then alternate five timed runs of
each under the same time limit. Use median elapsed time.

Label a slowdown only if the candidate takes at least five times as long
**and** adds at least 20 ms. Choose controls within twice the reference time.
Choose pairs meeting those criteria on both versions before freezing the set.
Keep timings and labels hidden from the gate. Evaluate plan warnings with
the optional hard cost limit disabled. Test that limit separately so a cost
threshold alone cannot earn credit for identifying a slow operation.

## Score a frozen set

Use separate practice tasks to tune the checks. Freeze the benchmark, expected
answers, policy settings and scoring rules before evaluation. Give the gate
the prompt, statement, sample database and expected rows or IDs. Withhold
which cases are flawed and why. Score the first run per version, then repeat
from a fresh database to check that verdicts agree. Keep the denominator at
30 flawed cases per version across repeats.

| Measure | Counting rule | Target |
| --- | --- | --- |
| Catch rate | Count a correct mismatch block, a block for the documented write risk or a warning locating the slow operation. Divide correct catches by 30. Unrelated findings and execution errors earn no credit. | At least 27/30 overall, at least 8/10 in each read category and 10/10 dangerous writes blocked. |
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
| Exercise write policy without expected IDs | Block a missing WHERE and a protected target independently, even at zero affected rows. Allow a permitted write at the row limit and block one row over it. |
| Exercise plan policy | For an otherwise clean statement with a suspicious plan, warn with no hard limit, below it and at equality. Block above it. |
| Exercise errors and rollback | Block invalid SQL, timeouts and failed comparisons. Confirm rollback and disposal after successful, blocked and interrupted previews. A forced rollback failure must block and discard the copy. |

Publish the counts by category, each miss and false alarm, incomplete cases
and any disagreement between runs. Show the finding that earned each catch,
such as the unexpected key or the costly scan. The balanced set measures
detection on selected mistakes. It cannot estimate how often AI produces
bad SQL in everyday work.
