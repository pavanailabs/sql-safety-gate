import csv
import io
import json
import subprocess
from collections.abc import Callable
from importlib.resources import files
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from psycopg import sql

from sqlgate.shop import build_shop

# Multi-platform image indexes shared by the probe and fixture loader.
IMAGES = {
    "16": "postgres:16@sha256:ce81150802644ddfac1db4da9e63be6f2a3818aa6ee98a7a28838aeea65dc37a",
    "17": "postgres:17@sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9",
}


def docker(
    *args: str, failure: str, timeout: int = 15, stdin: str | None = None
) -> str:
    try:
        result = subprocess.run(
            ["docker", *args],
            input=stdin,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except OSError:
        pytest.fail("Docker CLI unavailable. Check the installation and PATH.", pytrace=False)
    except subprocess.TimeoutExpired:
        pytest.fail(f"{failure} (timed out after {timeout}s)", pytrace=False)
    if result.returncode:
        # Docker diagnostics can contain local paths and connection details.
        pytest.fail(f"{failure} (exit {result.returncode})", pytrace=False)
    return result.stdout.strip()


@pytest.fixture(scope="session")
def pg_version(pytestconfig: pytest.Config) -> str:
    major = pytestconfig.getoption("--pg-version")
    if major is None:
        pytest.fail("Integration testing requires --pg-version=16 or 17", pytrace=False)
    return major


@pytest.fixture(scope="session")
def postgres_version(pg_version: str) -> str:
    docker("info", "--format", "{{.ServerVersion}}", failure="Docker daemon unavailable")
    docker("compose", "version", failure="Docker Compose unavailable")
    return docker(
        "run",
        "--rm",
        "--network=none",
        "--read-only",
        "--memory=128m",
        "--cpus=1",
        "--user=postgres",
        "--entrypoint=postgres",
        IMAGES[pg_version],
        "--version",
        failure=f"PostgreSQL {pg_version} probe failed",
        timeout=180,
    )


def _fixture_script(sample: str, checks: str) -> str:
    """Send only generated rows and trusted test assertions to psql."""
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
    script.write("BEGIN READ ONLY;\n")
    script.write(checks)
    script.write("\nROLLBACK;\n")
    return script.getvalue()


@pytest.fixture(scope="session")
def load_shop(
    pg_version: str, postgres_version: str
) -> Callable[[str, str], dict[str, Any]]:
    if not postgres_version.startswith(f"postgres (PostgreSQL) {pg_version}."):
        pytest.fail("Wrong PostgreSQL binary for shop setup", pytrace=False)
    startup = Path(__file__).with_name("load_shop.sh").read_text(encoding="utf-8")

    def load(sample: str, checks: str) -> dict[str, Any]:
        script = _fixture_script(sample, checks)
        name = f"sqlgate-shop-{uuid4().hex}"
        try:
            output = docker(
                "run",
                "--rm",
                "--interactive",
                "--name",
                name,
                "--network=none",
                "--read-only",
                "--user=postgres",
                "--tmpfs=/var/lib/postgresql/data:rw,noexec,nosuid,size=384m,mode=1777",
                "--memory=768m",
                "--cpus=2",
                "--pids-limit=80",
                "--entrypoint=sh",
                IMAGES[pg_version],
                "-eu",
                "-c",
                startup,
                stdin=script,
                timeout=120,
                failure=f"Shop setup or checks failed for {sample}",
            )
        finally:
            failure = "Shop container removal unconfirmed"
            if docker("ps", "-aq", "--filter", f"name=^/{name}$", failure=failure):
                docker("rm", "--force", "--volumes", name, failure=failure)
                pytest.fail(failure, pytrace=False)

        result = {}
        for line in output.splitlines():
            result.update(json.loads(line))
        return result

    return load
