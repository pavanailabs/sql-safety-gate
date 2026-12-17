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

On 17 December 2026, [issue #13](https://github.com/pavanailabs/sql-safety-gate/issues/13)
replaced the provisional 100,000 planner units with **13,649** in
[sqlgate.toml](../../sqlgate.toml). Both versions use this limit. Only
a root estimated total cost strictly above it triggers a cost block.

| PostgreSQL | Control with the highest root cost | Samples | Maximum | Full measurements |
| --- | --- | --- | ---: | --- |
| 16.16 | R03-a | one-item and multi-item | 1,364.86 | [40 comparisons](../../benchmark/calibration/times-16.json) |
| 17.12 | R03-a | one-item and multi-item | 1,364.86 | [40 comparisons](../../benchmark/calibration/times-17.json) |

**Calculation** — `ceil(10 × max(1364.86, 1364.86)) = ceil(13648.60) = 13649`.
Tenfold headroom above the most expensive verified control on either
version gives the shop one shared threshold. Planner units estimate work.
Elapsed times and baseline costs provide context only.

1. Use the [30 locked controls](../../benchmark/lock.json) from
   [the #12 merge](https://github.com/pavanailabs/sql-safety-gate/commit/1064418e3179259ada743964604cfa2c5cf86ae0).
   The canonical [manifest](../../benchmark/manifest.json) digest is
   `c60a2d8feb353cb76c749e2257c053f4288e553ede5d3527924737b41a6e3faf`.
   The shop uses seed 20261212 and fixture revision
   `09ddcd072deee612786ad11e52ed097b42af2c4bf68afc9722975bb6a6c708d5`.
2. [Run both versions](https://github.com/pavanailabs/sql-safety-gate/actions/runs/50095477419/attempts/1)
   with the same indexes, statistics preparation and planner settings.
   Use fresh disposable copies and roll back every preview. Keep every
   control's root estimated total cost, including costs above the provisional
   limit. None exceeded it. Exclude all flawed statements.
3. Retain both samples for each result task and take the larger root cost.
   Find the maximum across all 30 controls on each version. Multiply the
   larger maximum by ten and round up once. Stop on missing evidence.
4. [Reproduce the calculation](../04-test/benchmark.md#reproduce-the-cost-limit),
   update the policy and this record together, then recheck all controls
   and the boundary on both versions. See the [evidence](../../evidence/06-document.md)
   and [all root costs](../../benchmark/calibration/summary.json).

**False-alarm disclosure.** The controls informed this limit. Their
false-alarm rate cannot independently validate the threshold. Keep the
policy fixed when scoring the benchmark.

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
