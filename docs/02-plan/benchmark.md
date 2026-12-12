# Measuring detection on AI-written SQL

The question is whether the reviewer gets the right finding for a known
mistake. This deliberately balanced sample cannot estimate the prevalence
of errors in everyday AI output. All figures below are targets.

## Build 30 pairs

Use the [invented shop](../01-understand/scope.md#sample-shop) with fixed
dates and seed. Keep separate practice cases for rule development. For
each task, write the prompt, permitted target, expected answer and sample
variation before generating SQL. Have a second reviewer check the answer
against the invented records. Keep a record of disagreements and resolve
them before admitting a case.

| Task family | Pairs | Independent label |
| --- | ---: | --- |
| Wrong results | 10 | Compare with hand-calculated typed rows on two contrasting samples. Vary join multiplicity, missing matches, nulls and date boundaries. A query wrong on either sample is flawed. |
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

## Establish slow labels

On the same machine, record PostgreSQL builds, settings, indexes, statistics
preparation and image digests. Use the 100,000-row item table for scale.
Independently review the reads, warm up candidate and trusted reference, then
alternate five timed executions of each under the same limits. Compare
median elapsed time separately on 16 and 17.

A slow candidate must take at least **5 times** the reference median and
add at least **20 ms** on both versions. Controls must be within twice the
reference time on both. Replace unstable or borderline pairs before the
freeze and retain the exclusion reason. Never infer a timing label from
estimated planner cost.

## Calibrate before scoring

1. Lock the pairs and their labels. Run all 30 verified clean statements on both versions in disposable copies. Roll back writes. Record every root estimated total cost, even above the provisional 100,000. Stop calibration if any control lacks a valid measurement.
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
from the denominator. Repeat on a fresh stack to check stability. Replay
without expectations to measure remaining findings and confirm **intent not
verified**. Publish replay results separately. Neither repeats nor the two
server versions increase the primary denominator.
