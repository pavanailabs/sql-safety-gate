# Independent reference regrade for issue #5

Use a new chat without the authoring history. Give the grader the following
instructions, the frozen checkout and the private worksheet path. Keep the
earlier judgments out of the first assessment.

## Instructions for the grader

Read AGENTS.md, the [verification protocol](../02-plan/benchmark.md#verify-expected-answers)
and the [collection procedure](collection.md#for-an-independent-grader).
Use the selected revision of the synthetic shop. Do not edit any query,
task, fixture or policy. Do not generate candidates, draw a sample or freeze
the benchmark.

1. Verify the checkout revision and record SHA-256 digests of the actual
   worksheet, task file, secondary queries, fixture and policy. Keep earlier
   attempts, preflights, author assessments and proposed answers closed
   until step 4. Record your own fresh grading session ID, actual verifier,
   model and reasoning effort. Decline grading if you authored any input.
2. Independently assess the scope and derivation of all 30 pairs. Check
   [task contracts](../../benchmark/tasks.json) and the shop schema.
   Identify shared reasoning, assumptions about generated values, nulls,
   absent matches and cases the samples cannot distinguish. A different
   parsed tree alone cannot establish independence. Apply the
   [independence criteria](../02-plan/benchmark.md#decide-whether-the-references-are-independent)
   and record a [coverage witness](../02-plan/benchmark.md#check-fixture-assumptions-and-coverage)
   for each intended defect. Keep prior review lists closed during this step.
   Save and hash the blind assessment before reading the Python functions,
   authoring notes, registration source or task decisions.
3. For [registered reads](collection.md#python-verification-for-approved-reads),
   inspect the [functions](../../src/sqlgate/benchmark/python_calculations.py)
   after sealing the assessment. Verify the source, tests, task file and
   dependency digests against the [handoff](../../benchmark/python-authoring-01.json).
   Check the author session, function names and decision links using
   metadata only. Keep the rationales and prior grades closed. Run the
   collector using the completed worksheet, the actual revision
   author label and a new output path. Use both required Docker majors and
   every required sample. Capture both outputs, exact types, duplicates,
   ordering when requested, write targets, assignments, intended IDs,
   rollback and cleanup. Check the task independently of both queries.
   Save the blind assessment and raw collector output separately. Record
   their digests before reading any prior decisions. The current registry
   covers five result tasks on two samples and five plan tasks on
   one sample per major. Expect 30 Python answers alongside the 80 SQL
   comparisons across both majors. Check each registered pair's
   `python_check.runs` for every required key and compare all three answers.
   Do not count a third answer as another benchmark case.
4. Now inspect the [supplemental checks](../../benchmark/reference-checks.json).
   They are separate from the collector. For each applicable version and
   sample use a private `sandbox(major, sample=sample)` context. Pass
   each individual SQL string to `stack.read` on a fresh copy. Compare
   with your saved assessment and retain any counterexample or unverified
   assumption. Never use a supplemental check to waive either SQL reference.
5. Match each registration to its pinned decision and rationale.
   Reconcile with all earlier attempts. Carry forward the union of all
   original disputed case IDs, even when a correction succeeds. Add both
   reserved IDs for each newly disputed task. Preserve author labels per
   revision, changed inputs, conflicts, rerun evidence and outstanding
   decisions. Only Pavan can record his personal review. Use a new,
   non-overwriting report path for the combined record. Check the union
   against the [retained review group](../../evidence/04-test.md#attempt-03-review-group)
   only after saving the blind record. Record any new disputes separately.

Report measured agreement by family and version, independent derivation
concerns, unsupported generalizations, rollback and cleanup evidence,
and readiness for candidate collection. Stop for Pavan's review. Leave
both issues open and the working files local.
