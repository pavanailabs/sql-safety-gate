# 001 · Use Python for the CLI and engine

**Decision for the build.** Use Python 3.12, its standard argument parser and
[TOML reader](https://docs.python.org/3.12/library/tomllib.html), Psycopg 3,
pglast and pytest. Pin compatible dependencies in the first build PR.

## Options

- Python keeps the runner, policy checks and offline benchmark in one language.
- Go would simplify distribution as a binary but requires a separate choice of PostgreSQL parser bindings and test tooling.
- TypeScript fits a JavaScript Action but would still need a local runtime and PostgreSQL parser.

## Why and consequences

The demonstration already needs Docker. Shipping one binary is less valuable
than sharing result comparisons, SQL parsing and test data between the CLI
and benchmark. Keep the engine independent of Psycopg and pglast so a later
database adapter can return the same observations. Lock and test the parser
with both server versions. A parsed statement still needs server validation.
