# Prepare the synthetic shop references

[Issue #5](https://github.com/pavanailabs/sql-safety-gate/issues/5)
has verified reference answers for all 30 tasks on the frozen shop.
[Attempt 05](../../evidence/04-test.md#attempt-05-reference-verification)
cleared the way for [candidate collection](#after-reference-agreement).
[Batch 01](../../evidence/04-test.md#batch-01-result-pairs) qualified
the ten result pairs for collection.
[Batch 02](../../evidence/04-test.md#batch-02-plan-pairs) verified the
correctness of both candidates in each plan pair.
[Batch 03](../../evidence/04-test.md#batch-03-write-pairs) qualified the
ten write pairs. The [offline manifest](../../benchmark/manifest.json)
contains the 60 records, the original draw and Pavan's
[43 completed reviews](../../evidence/04-test.md#personal-review-and-admission).
Keep the original draw when checking these records. Follow the
[admission and timing procedure](benchmark.md#check-the-collected-evidence)
before accepting performance labels.

## For the hand-written baseline author

Use only the [blank worksheet](../../benchmark/baselines.sql),
[shop schema](../../src/sqlgate/shop/schema.sql), [fixture description](../03-build/shop.md)
and [supported syntax](../03-build/validation.md#policy-and-sql).
Write the baselines before looking at the secondary SQL. Make a working
copy from the repository root so the committed worksheet stays blank.

```sh
work=$(mktemp -d)
cp benchmark/baselines.sql "$work/primary.sql"
printf '%s\n' "$work/primary.sql"
```

1. Write one statement under each `-- @` heading in the copy. Preserve
   the headings, output aliases, column order and requested sorting.
   Use only invented shop data. For a write, supply the correct filtered
   UPDATE or DELETE on the specified target. The runner supplies RETURNING.
2. Keep a unique, non-secret authorship session label with the file.
   Preserve the file at an immutable revision. Never run the worksheet
   as a script or point it at an existing database.
3. Give the completed file to a fresh grading session. Any session
   that authored or edited either query is ineligible to grade it.

| Worksheet section | Tasks | Required samples per major |
| --- | ---: | --- |
| R01–R10 | 10 result tasks | one-item and multi-item |
| P01–P10 | 10 plan tasks | multi-item with 100,000 order items |
| W01–W10 | 10 write tasks | multi-item on fresh copies |

The [task file](../../benchmark/tasks.json) records the fixture digest,
scope, neutral case IDs and seed. The two full samples differ in how
lines are split on orders 1 and 3. Other tasks exercise missing matches,
unknown regions, date boundaries and specific write risks. Task focus
and the two case suffixes do not establish a grade. Keep practice SQL
and benchmark candidates separate.

## For an independent grader

Use the reviewed checkout and the [development environment](../../AGENTS.md#set-up-and-test).
Receive the frozen task definitions and both query sources without any
proposed answers or grades. Check that the references use different
derivations. The collector can reject identical parsed statements, but
only an independent reviewer can establish that the logic fits the task.
The secondary author session is `shop-05-reference-author-01`.

Set `SHEET` to the completed worksheet path. Set `AUTHOR` and `GRADER`
to the actual separate session labels, and `VERIFIER` to the actual
verification process or person. Give each attempt a new output path.

```sh
python -m sqlgate.benchmark.references "$SHEET" \
  --author "$AUTHOR" --grader "$GRADER" --verifier "$VERIFIER" \
  --output reference-attempt-01.json
```

The [collector](../../src/sqlgate/benchmark/references.py) validates the
worksheet and secondary sources before starting Docker. It compares
typed rows with duplicates and nulls intact, respecting requested order.
For writes, a read enumerates intended IDs on the original shop before
the baseline runs on another disposable copy. Check the target, operation,
assigned values and independent policy evidence separately. Matching
IDs cannot establish the right assignment. The report saves both answers
per major and fixture, source digest, reference sessions and rollback
evidence. No author or reviewer identity is authenticated by the program.

- Exit 0 means both sources agreed on the measured outputs. Confirm the
  task semantics before collecting candidates.
- Exit 1 preserves disagreements. Keep both reserved case IDs for each
  disputed task in the mandatory group, including after corrections.
- Exit 2 means incomplete evidence or invalid input. If collection had
  begun, retain the partial record and earlier conflicts. Investigate
  isolation and cleanup failures before trying again. Preserve the
  original attempt and use a different output file.

## Regrade a revised reference set

Use a fresh session with the [regrading instructions](regrade.md).
Keep the prior attempts, preflight records and each author's revision
unchanged. The collector's agreement status covers measured outputs.
Record semantic scope and independence separately. Even after output
agreement, a derivation dispute still needs resolution and Pavan's review.

For R06, “outside east” includes every region value other than `east`,
including an unknown region. The generator's named regions do not
restrict the domain of the nullable text column. A passing run on the
fixed vocabulary alone cannot establish coverage of a new region.

## Python verification for approved reads

Use this option only when a simple lookup or aggregate cannot support
a materially different SQL derivation. Both SQL statements remain
mandatory. Writes always follow the original procedure.

1. Record Pavan's dated decision for the exact task, why SQL alone falls
   short and an immutable link to that decision. Keep every earlier dispute.
   A separate author receives the task, schema and synthetic rows only.
   They write a self-contained, pure function accepting `Shop` and returning
   `ReadResult`. Use exact integers, dates and Decimal values. No SQL,
   files, network, candidate imports, mutations or shared answer logic.
2. Review the function and its imports as trusted tooling before running it.
   Use a dedicated source file with only standard library and project types.
   Pin the checkout, Python 3.12 environment and `requirements-dev.txt`.
   Register the reviewed function in
   [APPROVED](../../src/sqlgate/benchmark/crosscheck.py) under its pair ID.
   Construct `Approval(task_digest, author, decision, reason, calculate)`
   with the literal digest of the complete task object from
   `benchmark/tasks.json` using `sqlgate.benchmark.timing.digest`, the
   independent author session, decision link, rationale and function.
   Never compute the approval digest dynamically at import time.
3. A fresh grader runs the existing collector command from the reviewed
   root. No extra flag or script path is accepted. On each major and sample
   the collector compares all six generated table counts and fingerprints
   with a private copy. It computes a SHA-256 digest of the synthetic rows,
   runs the function on those rows and detects changed inputs. Direct
   Python calls run in the grader process. The Docker sandbox protects SQL
   execution only. Never register unreviewed or candidate-supplied code.
4. Keep both SQL strings in `outputs[major/sample]`. Copy the separate
   `python_check` record unchanged into both manifest cases. It binds the
   task, references, fixture, decision, sessions, function, source file and
   dependency lock to `runs[major/sample]` with `input_digest` and typed
   `answer`. Retain the raw report and its conflicts. Any disagreement
   keeps both IDs disputed. A missing run or failed copy check blocks use.
   Rerun after changes. Admission checks the saved evidence without calling
   the calculation. Reviewers still verify identity, code and raw records.

The [practice tests](../../tests/unit/test_python_reference.py) show
registration using invented decisions. They confer no benchmark approvals.

## After reference agreement

Only then collect two distinct unedited AI statements per task. Record
the precise prompts, variants, model and settings, raw outputs, attempts,
exclusions, deliberate error prompting, session IDs and revisions. A
separate grading session verifies actual outputs without access to the
author's predictions. Never use the gate's verdict to choose a pair.

For each batch, keep a private mapping from shuffled IDs to the original
case IDs, prompts and SQL hashes. Give the grader the task contracts,
unaltered statements and verified answers without the mapping or author
records. Preserve the observations and grades with their checksums before
unblinding. Check the seal, coverage, comparisons and cleanup first.
Then match the graded statements to the original bytes and record any
exclusions or disputes. Keep these records outside the gate inputs.

For plan pairs, check both statements against the task and the verified
`multi-item` answer on PostgreSQL 16 and 17. Record which conditions the
fixture actually exercises and which the grader checked only by reading
the SQL. An intentionally inefficient prompt documents how a candidate
was generated. Only [hosted measurements](benchmark.md#collect-and-inspect-timings)
can establish a slow label.

For write pairs, establish the intended table, operation, IDs and values
from the request and original shop before previewing either candidate.
Use a [fresh disposable copy](../03-build/previews.md#how-rollback-is-verified)
for each preview on each major. Compare the full returned rows, including
the assigned values for updates. Check the actual table separately from
the numeric IDs. Derive both size limits from the original target count
and policy. Record the primary defect separately from its consequences,
and retain rollback and cleanup evidence even when a comparison fails.

Combine all original disputes before the random draw. Use the preselected
seed `20261215` and the [review procedure](benchmark.md#prepare-the-independent-record).
Pavan reviews every dispute and a random 20% of the initially agreeing
case IDs rounded up. Preserve the original draw, reviewer, method, date,
decision and correction history. Do not credit personal review before
it happens. Only independently verified records belong in the manifest.
Require [two-run confirmation](benchmark.md#two-run-confirmation) before
accepting slow labels under [#12](https://github.com/pavanailabs/sql-safety-gate/issues/12).

## Test the handoff without grading benchmark queries

```sh
python -m pytest tests/unit/test_collection.py tests/unit/test_python_reference.py tests/unit/test_python_calculations.py tests/unit/test_python_date_calculations.py tests/unit/test_python_registration.py
python -m pytest tests/integration/test_reference_transport.py --pg-version=16
python -m pytest tests/integration/test_reference_transport.py --pg-version=17
```

The unit tests inspect the packet statically and use invented observations
for comparisons. The database test uses existing Stage 3 practice SQL only.
