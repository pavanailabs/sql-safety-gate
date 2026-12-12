import subprocess

import pytest


# Multi-platform image indexes. Only invoke the binary's version command.
IMAGES = {
    "16": "postgres:16@sha256:ce81150802644ddfac1db4da9e63be6f2a3818aa6ee98a7a28838aeea65dc37a",
    "17": "postgres:17@sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9",
}


def docker(*args: str, failure: str, timeout: int = 15) -> str:
    try:
        result = subprocess.run(
            ["docker", *args], capture_output=True, text=True, timeout=timeout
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
