"""Pinned PostgreSQL fixtures shared by the stack and the data tests."""

import csv
import io
from importlib.resources import files

from psycopg import sql

from sqlgate.shop import build_shop

# Multi-platform image indexes shared by the probe and fixture loader.
IMAGES = {
    "16": "postgres:16@sha256:ce81150802644ddfac1db4da9e63be6f2a3818aa6ee98a7a28838aeea65dc37a",
    "17": "postgres:17@sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9",
}


def seed_script(sample: str) -> str:
    """Trusted psql input for an empty synthetic shop."""
    script = io.StringIO()
    script.write("BEGIN;\n")
    script.write(files("sqlgate.shop").joinpath("schema.sql").read_text(encoding="utf-8"))
    writer = csv.writer(script, lineterminator="\n")
    for table, rows in build_shop(sample)._asdict().items():
        name = sql.Identifier(table).as_string()
        script.write(f"\nCOPY {name} FROM STDIN WITH (FORMAT csv);\n")
        writer.writerows(rows)
        script.write("\\.\n")
    script.write("SET LOCAL default_statistics_target = 500;\nANALYZE;\nCOMMIT;\n")
    return script.getvalue()
