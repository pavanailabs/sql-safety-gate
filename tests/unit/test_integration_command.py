import os
import subprocess
import sys
from pathlib import Path

import pytest


def run_integration(bin_dir: Path, *args: str) -> subprocess.CompletedProcess[str]:
    # Only test doubles are on PATH. Even a broken fixture cannot use host Docker.
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "tests/integration", *args],
        cwd=Path(__file__).resolve().parents[2],
        env={**os.environ, "PATH": str(bin_dir), "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"},
        capture_output=True,
        text=True,
        timeout=15,
    )


@pytest.mark.parametrize("major", ["16", "17"])
def test_can_collect_each_target_without_docker(tmp_path: Path, major: str) -> None:
    result = run_integration(tmp_path, "--collect-only", f"--pg-version={major}")
    assert result.returncode == 0, result.stderr


def test_unsupported_target_is_a_usage_error(tmp_path: Path) -> None:
    result = run_integration(tmp_path, "--pg-version=18")
    assert result.returncode == pytest.ExitCode.USAGE_ERROR
    assert "invalid choice" in result.stderr


def test_integration_requires_an_explicit_target(tmp_path: Path) -> None:
    result = run_integration(tmp_path)
    assert result.returncode == pytest.ExitCode.TESTS_FAILED
    assert "requires --pg-version" in result.stdout


def test_no_docker_executable_fails_explicitly(tmp_path: Path) -> None:
    result = run_integration(tmp_path, "--pg-version=16")
    assert result.returncode == pytest.ExitCode.TESTS_FAILED
    assert "Docker CLI unavailable" in result.stdout


@pytest.mark.parametrize(
    ("command", "message"),
    [
        ("info", "Docker daemon unavailable"),
        ("compose", "Docker Compose unavailable"),
        ("run", "PostgreSQL 17 probe failed"),
    ],
)
def test_docker_errors_fail_instead_of_skipping(
    tmp_path: Path, command: str, message: str
) -> None:
    docker = tmp_path / "docker"
    docker.write_text(
        f'#!/bin/sh\n[ "$1" = {command} ] || exit 0\necho private-detail >&2\nexit 1\n'
    )
    docker.chmod(0o700)
    result = run_integration(tmp_path, "--pg-version=17")
    assert result.returncode == pytest.ExitCode.TESTS_FAILED
    assert message in result.stdout
    assert "private-detail" not in result.stdout + result.stderr


def test_shop_rejects_unconfirmed_container_removal(tmp_path: Path) -> None:
    docker = tmp_path / "docker"
    docker.write_text(
        """#!/bin/sh
case "$1 $*" in
  run*--version*) echo 'postgres (PostgreSQL) 16.16' ;;
  run*) echo '{"orders":0,"items":0,"payments":0}' ;;
  ps*) echo 'still-present' ;;
esac
"""
    )
    docker.chmod(0o700)
    result = run_integration(tmp_path, "--pg-version=16", "-k", "test_boundary_orders[0]")
    assert result.returncode == pytest.ExitCode.TESTS_FAILED
    assert "Shop container removal unconfirmed" in result.stdout
