# Prepare the synthetic shop references

[Issue #5](https://github.com/pavanailabs/sql-safety-gate/issues/5)
starts with 30 tasks. There are no verified pairs yet. Keep the
[benchmark protocol](../02-plan/benchmark.md) in force throughout.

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

## After reference agreement

Only then collect two distinct unedited AI statements per task. Record
the precise prompts, variants, model and settings, raw outputs, attempts,
exclusions, deliberate error prompting, session IDs and revisions. A
separate grading session verifies actual outputs without access to the
author's predictions. Never use the gate's verdict to choose a pair.

Combine all original disputes before the random draw. Use the preselected
seed `20261215` and the [review procedure](benchmark.md#prepare-the-independent-record).
Pavan reviews every dispute and a random 20% of the initially agreeing
case IDs rounded up. Preserve the original draw, reviewer, method, date,
decision and correction history. Do not credit personal review before
it happens. Only independently verified records belong in the manifest.
Leave slow labels and the freeze pending under
[#12](https://github.com/pavanailabs/sql-safety-gate/issues/12).

## Test the handoff without grading benchmark queries

```sh
python -m pytest tests/unit/test_collection.py
python -m pytest tests/integration/test_reference_transport.py --pg-version=16
python -m pytest tests/integration/test_reference_transport.py --pg-version=17
```

The unit tests inspect the packet statically and use invented observations
for comparisons. The database test uses existing Stage 3 practice SQL only.
