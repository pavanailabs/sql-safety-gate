# 002 · Clone the synthetic shop inside a private Docker stack

## Options

- Recreate a server and load all shop records for every statement. Isolation is simple, but every benchmark pass repeats the load.
- Share one mutable database across cases. A failed cleanup could contaminate later measurements.
- Seed once per version and job, then copy the sealed database for each case.

## Choice and rationale

Choose the third option. Run the review worker and one PostgreSQL server on
a job-specific [internal Compose network](https://docs.docker.com/compose/how-tos/networking/).
Publish no database port. Give neither service a Docker socket, host data
directory or external network. The host CLI manages the stack and passes
case data to the worker. Ignore ambient database settings and reject external
connection inputs. Use disposable storage and explicit CPU, memory and time
bounds. Load no company data, credentials or secrets.

Build the [six shop tables](../../01-understand/scope.md#sample-shop) from a
fixed seed, refresh planner statistics and disconnect every seed session.
PostgreSQL requires the source to be idle when
[copying a database](https://www.postgresql.org/docs/17/sql-createdatabase.html).
A setup session outside the candidate transaction creates a uniquely named
copy from the template. Only that copy is available to the restricted
candidate role. The setup session never runs candidate SQL.

## Consequences

Serialize cloning within a job. Close candidate connections before dropping
the copy. Tie resource names to the job and remove only its own resources
on exit or cancellation. If isolation, cloning, verification or removal fails,
stop the job, report an error and discard the stack. Never fall back to an
existing database. Parallel jobs use different stacks.
