import json
import signal
import subprocess
import sys

import pytest


@pytest.fixture(autouse=True)
def require_image(pg_version, postgres_version):
    assert postgres_version.startswith(f"postgres (PostgreSQL) {pg_version}.")


def inspect_project(project: str, resource: str) -> list[str]:
    return subprocess.check_output(
        ["docker", resource, "ls", "-q", *(["-a"] if resource == "container" else []),
         "--filter", f"label=com.docker.compose.project={project}"],
        text=True, timeout=15,
    ).split()


def assert_removed(project: str) -> None:
    for kind in ("container", "network", "volume"):
        assert not inspect_project(project, kind)


def test_private_stack_and_two_fresh_cases(pg_version, monkeypatch):
    from sqlgate.sandbox import SandboxError, sandbox

    monkeypatch.setenv("PGHOST", "example.invalid")
    monkeypatch.setenv("PGDATABASE", "unrelated")
    with sandbox(pg_version) as stack:
        project = stack.project
        network, = inspect_project(project, "network")
        details = json.loads(subprocess.check_output(
            ["docker", "network", "inspect", network], timeout=15,
        ))[0]
        assert details["Internal"]
        containers = inspect_project(project, "container")
        assert len(containers) == 2
        for info in json.loads(subprocess.check_output(
            ["docker", "inspect", *containers], timeout=15,
        )):
            assert not info["HostConfig"]["PortBindings"]
            assert list(info["NetworkSettings"]["Networks"]) == [details["Name"]]
            assert all(mount["Type"] == "tmpfs" for mount in info["Mounts"])
            assert info["HostConfig"]["ReadonlyRootfs"]
            assert info["HostConfig"]["Memory"] > 0
            assert info["HostConfig"]["NanoCpus"] > 0

        with stack.case() as first:
            assert first.role == "sqlgate"
            assert first.counts == (5000, 800, 40000, 100000, 32000, 50000)
            assert first.databases == [first.database]
            assert first.read_only and not first.elevated
            assert stack._admin("SELECT datallowconn FROM pg_database WHERE datname='shop';") == "f"
            for database, role in [
                ("shop", "sqlgate"),
                ("postgres", "sqlgate"),
                ("template1", "sqlgate"),
                (first.database, "postgres"),
            ]:
                # Use a table-independent probe. Missing shop tables in a
                # maintenance database must not count as a refused login.
                probe = subprocess.run(
                    ["docker", "exec", stack._worker_id, "psql", "-Xw", "-h", stack._ip,
                     "-U", role, "-d", database, "-c", "BEGIN READ ONLY; SELECT 1; ROLLBACK;"],
                    capture_output=True, timeout=15,
                )
                assert probe.returncode == 2
                assert b"FATAL" in probe.stderr
            with pytest.raises(SandboxError):
                with stack.case():
                    pytest.fail("concurrent clone")
        assert first.database not in stack._admin("SELECT datname FROM pg_database;").splitlines()
        with stack.case() as second:
            assert first.database != second.database
            assert second.counts == first.counts
            assert len(first.digests) == 6
            assert first.digests == second.digests
    assert_removed(project)


@pytest.mark.parametrize("failure", [RuntimeError, KeyboardInterrupt])
def test_discard_on_failure_or_interrupt(pg_version, failure):
    from sqlgate.sandbox import sandbox

    with pytest.raises(failure):
        with sandbox(pg_version, sample="orders-19") as stack:
            project = stack.project
            with stack.case() as case:
                assert case.counts == (1, 0, 19, 0, 0, 0)
                if failure is KeyboardInterrupt:
                    signal.raise_signal(signal.SIGINT)
                raise RuntimeError("simulated case failure")
    assert_removed(project)


def test_stale_copy_aborts_stack(pg_version):
    from sqlgate.sandbox import SandboxError, sandbox

    with pytest.raises(SandboxError, match="stale"):
        with sandbox(pg_version, sample="orders-0") as stack:
            project = stack.project
            stack._admin("CREATE DATABASE case_stale;")
            with stack.case():
                pytest.fail("stale copy accepted")
    assert_removed(project)


def test_unsealed_template_aborts_stack(pg_version):
    from sqlgate.sandbox import SandboxError, sandbox

    with pytest.raises(SandboxError, match="template"):
        with sandbox(pg_version, sample="orders-0") as stack:
            project = stack.project
            stack._admin("ALTER DATABASE shop ALLOW_CONNECTIONS true;")
            with stack.case():
                pytest.fail("unsealed template accepted")
    assert_removed(project)


def test_termination_drops_live_stack(pg_version):
    # Signal a child so a missing handler cannot terminate pytest itself.
    result = subprocess.run(
        [sys.executable, "-c", """
import signal
import sys
from sqlgate.sandbox import sandbox
try:
    with sandbox(sys.argv[1], sample="orders-0") as stack:
        with stack.case():
            print(stack.project, flush=True)
            signal.raise_signal(signal.SIGTERM)
except KeyboardInterrupt:
    sys.exit(42)
""", pg_version],
        capture_output=True, text=True, timeout=180,
    )
    assert result.returncode == 42, result.stderr
    assert result.stdout.strip()
    assert_removed(result.stdout.strip())
