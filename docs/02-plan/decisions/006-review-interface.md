# 006 · Run one CLI and publish a GitHub check

## Options

- Separate local and hosted engines invite differences in decisions.
- A hosted service could centralize execution but adds infrastructure and credentials.
- A thin GitHub Action can run the same CLI and render its report.

## Choice and rationale

Choose the thin Action. Review a case directory containing `prompt.txt`,
`query.sql` and optionally `expected.json` with typed rows or target IDs.
Only a declared ordering requirement makes row order significant.
Compare the changed cases against the base revision. Each changed case
gets its own review. A missing required file in a selected case is an error.
A PR without cases reports that no SQL was reviewed.

Use a read-only pull request job with no supplied secrets. Run trusted
tooling and policy from the base revision and treat proposed case files as
data. Do not run PR scripts in the review job. Keep tests of new tooling in
a separate unprivileged CI job. Pin third-party actions to reviewed revisions
and follow [GitHub's secure use guidance](https://docs.github.com/en/actions/reference/security/secure-use).

## Consequences

Run the 16 and 17 jobs independently so one failure cannot hide the other.
Publish an escaped [job summary](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-commands)
and synthetic JSON evidence, with no PR-comment permission. Report the
case, version, policy digest and status even on failure. The reviewer opens
the check for details. Reproduce a result locally with the same case,
version, shop seed, tool and policy revision. The first end-to-end PR demo
requires a base revision that already contains the reviewed Action.
