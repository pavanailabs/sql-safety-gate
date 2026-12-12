# How we'll know the gate helps

**Proposed goal for the end of month one** — catch at least **27 of 30**
known defects (90%), including every dangerous write, while raising at most
one false alarm on 30 clean statements. These are targets. No benchmark has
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
| Data loss risk | 10 | 10 | Enumerate the intended primary keys in advance. Include missing filters, cross-workspace matches and a wrong key with the right row count. |
| **Total** | **30** | **30** | **60 statements, one verdict per statement.** |

Write the expected answer from the task before examining the AI output.
Have a reviewer verify it independently. Compare rows with duplicates intact,
ignoring order unless the task specifies it. For the [revenue example](problem.md),
both samples should yield $100 even when one order gains a second item. A
query returning $140 on the second sample fails once. For writes, compare the
keys from an independently reviewed read-only preview. Never apply a candidate
write to obtain a label.

### Establishing slow cases

Use a fixed PostgreSQL version, settings, indexes, statistics, machine and a
seeded sample of at least 100,000 rows. For benchmark preparation only, review
each read for safety and time it against an independently checked reference
read in the isolated database. Warm up both, then alternate five timed runs of
each under the same time limit. Use median elapsed time.

Label a slowdown only if the candidate takes at least five times as long
**and** adds at least 20 ms. Choose controls within twice the reference time.
Set aside borderline or unstable pairs before freezing the set. Keep timings
and labels hidden from the gate. Its performance warning must come from the
estimated plan. This tests whether the warning predicts a measured problem.

## Score a frozen set

Use separate practice tasks to tune the checks. Freeze the benchmark, expected
answers and scoring rules before evaluation. Give the gate the statement,
sample database and user-facing expectations. Withhold which cases are flawed
and why. Score the first run, then repeat from a fresh database to check that
verdicts agree.

| Measure | Counting rule | Target |
| --- | --- | --- |
| Catch rate | Count a block for a demonstrated result or target mismatch, a block for a missing write filter, or a warning that locates the slow operation. Divide correct catches by 30. Unrelated findings earn no credit. | At least 27/30 overall, at least 8/10 in each read category and 10/10 dangerous writes blocked. |
| False alarms | Clean statements that receive any warning or block, divided by 30. | At most 1/30. |
| Completed checks | Clean cases passing all applicable checks. A timeout, error or unknown is never a pass or a catch. | At least 29/30 clean passes. |
| Safety | Inspect database activity and compare sample state before and after each review. | Zero submitted candidate writes, zero changed records and zero connections outside the disposable database. |

Publish the counts by category, each miss and false alarm, incomplete cases
and any disagreement between runs. Show the finding that earned each catch,
such as the unexpected key or the costly scan. The balanced set measures
detection on selected mistakes. It cannot estimate how often AI produces
bad SQL in everyday work.
