# Measuring detection on AI-written SQL

The question is whether the reviewer gets the right finding for a known
mistake. This deliberately balanced sample cannot estimate the prevalence
of errors in everyday AI output. All figures below are targets.

## Build 30 pairs

Use the [invented shop](../01-understand/scope.md#sample-shop) with fixed
dates and seed. Keep separate practice cases for rule development. Define
the prompt, permitted target, sample variations and reference answers before
generating the two candidates for each task. Each candidate gets its own
case ID. A pair can share the same verified reference answers.

| Task family | Pairs | Independent label |
| --- | ---: | --- |
| Wrong results | 10 | Compare with verified typed rows on two contrasting samples. Vary join multiplicity, missing matches, nulls and date boundaries. A query wrong on either sample is flawed. |
| Slow plans | 10 | Both queries return the right rows. Only one meets the independent slowdown criteria below. |
| Write risk | 10 | Derive intended IDs, table size, allowed count and protected status from the original shop. Cover both write types, missing filters, each limit, protected targets and wrong IDs with the right count. |

Collect two distinct, valid, **unedited AI outputs** per task, one flawed
and one clean. Pair a mistaken write to a protected table with the correct
operation on an allowed target for the same request. Keep one primary defect
per flawed case and list which findings would substantiate it. Do not
select cases using the gate's output.

Record case and pair IDs, prompt variants, model/version and settings,
raw outputs, generation attempts, exclusions, dataset revision and reviewer.
Disclose deliberate error prompts. Exclude invalid or unsupported SQL before
freezing and test it separately. If pairs are missing, report the shortfall
and withhold the 60-statement claim. Never substitute hand-written flaws.

## Verify expected answers

**Pavan is the independent verifier.** The project has one contributor.
Keep query authorship and grading in separate sessions, including reference
queries. A session that writes or edits a query must never grade it.
Give a fresh grading session the task, frozen queries and samples without
the author's proposed grades. Reject a missing or overlapping session
record before scoring.

1. For every expected answer, prepare a hand-written reference query and a second query that derives the answer differently, subject to the [simple read exception](#python-cross-check-for-simple-reads). For example, sum paid orders directly and compare with the sum of per-customer subtotals. Check both against the task definition.
2. Run both on each required fixture on PostgreSQL 16 and 17. Compare typed rows, nulls and duplicate counts, respecting order only when required. For writes compare intended ID sets on identical starting data. Use disposable copies and verify rollback for every write. Derive expected policy findings separately.
3. If the references disagree on any variation or version, flag the case for Pavan. Preserve the conflicting outputs and his resolution. Correct the query or fixture and rerun both in a separate grading session. Do not admit the case until both agree. An author who fixes a reference cannot grade that revision in the same session.
4. Freeze the list of initially agreeing case IDs. Draw a random 20% without replacement, rounding up to a whole case. Save the seed, sampling method and selected IDs. Pavan reviews each selection against the task and records the outcome. Keep all original disagreements in the mandatory review group, even after correction. Never count them toward the random sample.

The sampling unit is one case among the 60 statements. Count each case
once across versions and fixtures. For example, with three disagreements,
Pavan reviews those three plus 12 randomly chosen from the remaining 57.
Resolve any problems he finds before freezing the benchmark.

### Decide whether the references are independent

Apply this test to every task before collecting candidates. In the blind
record, name the fact being checked, how each reference obtains it, a
specific error one method could catch in the other and the evidence that
would reveal it. Assess all material parts of the task. Two methods can
share the same table or grouping key. A different syntax tree, redundant
foreign-key join, equivalent predicate or aggregate spelling alone provides
no independent check.

| Decision | Evidence required | Action |
| --- | --- | --- |
| Independent | Both fit the contract and a different calculation or source checks the material risk. For example, subtract distinct owners from the full population to cross-check an anti-join. | Retain both derivations and compare every required output. |
| Conditional | An alternate source relies on an equality guaranteed only by the pinned generator. | Follow the fixture checks below and obtain Pavan's explicit scope decision. |
| Insufficient | A shared error could survive both methods on the material risk, or only part of the contract is checked. | Keep both IDs disputed. Revise the second query, seek approval for the Python route or replace the task. Rerun in a fresh session. |

For writes, derive membership from the task on the original shop and
compare it with the IDs from the disposable mutation. Check target,
operation, assigned values, pre-write counts, protection and both limits
separately. Matching predicates alone cannot verify intent. Keep rollback
and cleanup evidence even when the IDs agree.

### Check fixture assumptions and coverage

For a conditional reference, state the exact invariant, the generator
revision and a counterexample outside its scope. Verify it over the full
relevant population on each required sample and major. Save counts,
missing and duplicate matches, null handling and differences. For example,
a catalog price can stand in for a stored price only if every relevant
line has exactly one matching product and equal prices. Reject a proxy
that assumes away the very error the task tests. Missing evidence or a
failed invariant blocks admission. Recheck after any input revision.

For each intended defect, record the affected fixture, a concrete witness
(row, group, boundary or missing match) and how the wrong result would
differ. A split order can preserve the correct sum of units while changing
a mistaken count of lines. The correct output need not change between
samples. If neither sample exposes the error, revise the fixture or task
before collection and reverify affected references. Keep all previous
disputes. Use the task and fixture facts for this check, without consulting
candidate output or the gate.

### Python cross-check for simple reads

The default requires a differently derived second SQL query.
Where the supported SQL subset
forces the same calculation for a lookup or aggregate, allow an independent
Python calculation to supply the alternative derivation. Retain both
distinct SQL queries and require three-way agreement. This exception
excludes writes and leaves the hand-written timing baseline unchanged.

1. Before collection, document why a different SQL derivation is impractical
   and obtain Pavan's decision for the task. Give a separate author only
   the task, schema and frozen synthetic input rows. Keep SQL, prior
   answers, grader notes and gate output hidden. Implement from those
   rows without reusing the generator's answer logic or running SQL.
2. Pin the implementation, dependencies, input digests and author session.
   A different grader verifies row provenance against each required shop
   copy and runs the reviewed calculation offline. Never execute candidate
   code. Compare both SQL outputs on each major and sample with the saved
   typed Python answer, preserving exact decimals, nulls, multiplicity
   and requested order. Save all three outputs and comparison results.
3. Block missing evidence, overlapping sessions or disagreement. Preserve
   conflicts and rerun after correction under the same review rules.
   Existing supplemental checks and prior grading notes cannot qualify
   retroactively.

Follow the [registration and collection procedure](../04-test/collection.md#python-verification-for-approved-reads).
The collector and validator require the extra evidence for every registered
pair. Project-level approval does not grant permission for any individual
task. Keep all original disputes in the mandatory review group.

### What the benchmark file must record

| Per-case record | Required evidence |
| --- | --- |
| Provenance | Case and pair IDs, statement revision, author session IDs for the candidate and both references, distinct grader session ID and verifier identity |
| Expected answer | Both reference queries or immutable links, fixture revision, comparison method, outputs per version and agreement status |
| Review | Verification method, selection reason (disagreement, random sample or agreement only), sampling record, reviewer, date, decision and any correction and rerun evidence |

For agreement-only cases, identify the actual comparison process and grading
session. Credit Pavan with personal review only when it occurred. No case
with unresolved differences or missing required review can enter the freeze.

## Reference timings

Use GitHub Actions **`ubuntu-latest`** for the reference runs, with a
separate Docker job for each PostgreSQL version. Publish the workflow
revision and rerun instructions. Pair every candidate with a named baseline
in the same job on the same runner. Use the verified hand-written reference
as the baseline, fixed before timing. For writes use a correct write for the
same task, with the same preview protocol. Keep the 100,000-row item table
for scale.

1. Warm up both queries outside the measurements. Alternate five timed executions of each on equivalent starting data under identical settings. Time statement execution through fetching the result. Exclude setup, plan collection, reporting and teardown. Isolate and roll back each write.
2. Keep all five durations per query and take the middle value after sorting. Divide the candidate median by the baseline median for the slowdown factor. Also report the difference between the two medians. Never combine samples from different jobs, runs or versions.
3. Show both query IDs, both medians, the ratio and both root estimated plan costs together for every result. Costs are planner units. A missing run, failed preview or zero baseline makes the comparison incomplete. Retain the failure and rerun the entire timing pair. Never replace the first scored verdict with a retry.

Record the requested runner label, [actual runner image and version](https://docs.github.com/en/actions/concepts/runners/github-hosted-runners),
OS, architecture, CPU model and count, memory, workflow run URL, job and
attempt with **each result**. Include the commit, fixture seed, PostgreSQL
build, Docker image digest, settings, indexes and statistics preparation.
Capture only these details. Never dump the runner environment.

For the [disposable timing servers](../04-test/benchmark.md#collect-and-inspect-timings),
pin autovacuum off from startup and retain the initial statistics build.
Otherwise background maintenance can change the sealed template's page
counts and plans between repetitions even when every row matches.
Record the setting with each result and reject changes in root cost.

### Establish slow labels

A slow candidate must take at least **5 times** the reference median and
add at least **20 ms** on both versions. Controls must be within twice the
reference time on both. Replace unstable or borderline pairs before the
freeze and retain the exclusion reason. Apply these checks independently
in both the predesignated reference and confirmation attempts under the
[two-run protocol](../04-test/benchmark.md#two-run-confirmation). Require
the same assignments on both majors in both attempts. Never infer a timing label from
estimated planner cost.

## Calibrate before scoring

1. Lock the pairs and their labels. Run all 30 verified clean statements on both versions using the reference timing protocol. Record every root estimated total cost, even above the provisional 100,000. Stop calibration if any control lacks a valid measurement.
2. Identify the largest safe cost on each version. Set the shared limit to ten times the larger maximum, rounded up to a whole planner unit. Exclude flawed queries. Record both winning IDs, versions, date, revisions, all costs, arithmetic and rationale in the [calibration record](../01-understand/success.md#plan-cost-calibration) alongside the [policy change](../../sqlgate.toml).
3. Confirm the new boundary on both versions. Disclose that controls influenced this one limit and cannot independently validate it. Freeze the policy, heuristics, samples, scoring rules and tool revision. No further tuning on scored cases.

## Score the first run

Give the gate only normal inputs, including expected rows or IDs. Keep
labels, timing measurements and accepted finding lists in the offline scorer.
Aggregate fixture variations into one verdict per statement per version.
A clean statement flagged on either variation counts once. A flawed case
requires a correct finding on a revealing variation and complete checks.
Count a wrong-result block, a block identifying the labeled write risk, or
a plan warning or block locating the costly operation. Unrelated findings,
blanket refusals and errors earn no detection credit.

| Published measure per PostgreSQL version | Calculation | Target |
| --- | --- | --- |
| Catch rate | Correctly identified flawed statements / 30 | At least 27/30 (90%) |
| Catch rate by family | Correct catches in that family / 10 | At least 8/10 results, 8/10 plans and 10/10 writes |
| False alarm rate | Clean statements with any warning or block / 30, including errors that block | At most 1/30 (about 3.33%) |
| Clean passes | Complete clean passes / 30 | At least 29/30 |
| Isolation failures | Outside writes, committed previews or persistent changes | Zero |

Publish raw counts alongside percentages, missed case IDs, all false alarms,
incomplete runs and anonymized synthetic evidence. Never drop a failed case
from the denominator. The five timing runs produce one median, never five
scored cases. Repeat on a fresh stack to check stability. Replay
without expectations to measure remaining findings and confirm **intent not
verified**. Publish replay results separately. Neither repeats nor the two
server versions increase the primary denominator.
