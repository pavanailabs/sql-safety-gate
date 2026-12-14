import subprocess
from unittest.mock import Mock

import pytest


@pytest.mark.parametrize("options", [
    {"version": "18"},
    {"version": "16", "target": "example.invalid"},
    {"version": "17", "target": ""},
    {"version": "16", "sample": "unknown"},
])
def test_reject_invalid_inputs_before_docker(monkeypatch, options):
    from sqlgate.sandbox import sandbox

    run = Mock(side_effect=AssertionError("unexpected Docker invocation"))
    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(ValueError):
        with sandbox(**options):
            pytest.fail("invalid sandbox opened")
    run.assert_not_called()


def test_start_failure_still_removes_partial_stack(monkeypatch):
    from sqlgate.sandbox import SandboxError, Stack, sandbox

    close = Mock()
    monkeypatch.setattr(Stack, "close", close)
    monkeypatch.setattr(Stack, "start", Mock(side_effect=SandboxError("unavailable")))
    with pytest.raises(SandboxError, match="unavailable"):
        with sandbox("16"):
            pytest.fail("stack opened")
    close.assert_called_once()


@pytest.mark.parametrize("problem", ["occupied template", "stale copy", "wrong target"])
def test_clone_failure_disables_reuse(monkeypatch, problem):
    from sqlgate.sandbox import SandboxError, Stack, sandbox

    monkeypatch.setattr(Stack, "start", lambda self: None)
    close = Mock()
    monkeypatch.setattr(Stack, "close", close)
    clone = Mock(side_effect=SandboxError(problem))
    monkeypatch.setattr(Stack, "_clone", clone)
    with sandbox("17") as stack:
        with pytest.raises(SandboxError, match=problem):
            with stack.case():
                pytest.fail("bad copy released")
        with pytest.raises(SandboxError):
            with stack.case():
                pytest.fail("failed stack reused")
    clone.assert_called_once()
    close.assert_called()


def test_copy_removal_failure_blocks_and_discards_stack(monkeypatch):
    from sqlgate.sandbox import SandboxError, Stack, sandbox

    monkeypatch.setattr(Stack, "start", lambda self: None)
    monkeypatch.setattr(Stack, "_clone", Mock(return_value=object()))
    monkeypatch.setattr(Stack, "_drop", Mock(side_effect=SandboxError("drop failed")))
    close = Mock()
    monkeypatch.setattr(Stack, "close", close)
    with pytest.raises(SandboxError, match="drop failed"):
        with sandbox("16") as stack:
            with stack.case():
                pass
    close.assert_called()


@pytest.mark.parametrize("resource", ["container", "network", "volume"])
def test_unconfirmed_teardown_is_an_error(monkeypatch, resource):
    from sqlgate.sandbox import SandboxError, Stack, sandbox

    monkeypatch.setattr(Stack, "start", lambda self: None)
    monkeypatch.setattr(Stack, "_compose", Mock(return_value=""))

    def remaining(*args, **kwargs):
        return "leftover" if resource in args else ""

    monkeypatch.setattr("sqlgate.sandbox.docker", remaining)
    with pytest.raises(SandboxError, match="removal"):
        with sandbox("16"):
            pass


@pytest.mark.parametrize("database", ["shop", "postgres", "case_stale", "example.invalid"])
def test_worker_only_accepts_generated_copy_names(monkeypatch, database):
    from sqlgate.sandbox import SandboxError, Stack

    stack = Stack("16", "orders-0")
    stack._worker_id = "worker"
    stack._ip = "127.0.0.1"
    execute = Mock()
    monkeypatch.setattr("sqlgate.sandbox.docker", execute)
    with pytest.raises(SandboxError):
        stack._worker(database)
    execute.assert_not_called()


def test_worker_rejects_wrong_copy_even_when_contents_match(monkeypatch):
    import json

    from sqlgate.sandbox import SandboxError, Stack

    stack = Stack("16", "orders-0")
    stack._db, stack._worker_id, stack._ip = identity = ("db", "worker", "127.0.0.1")
    stack._baseline = [[0, "empty"]] * 6
    monkeypatch.setattr("sqlgate.sandbox.inspect_stack", Mock(return_value=identity))
    monkeypatch.setattr(stack, "_admin", Mock(side_effect=["t", "", ""]))
    name = "case_" + "a" * 32
    report = {
        "cluster": stack.project, "major": 16, "database": "case_" + "b" * 32,
        "role": "sqlgate", "databases": [name], "read_only": True,
        "elevated": False, "tables": stack._baseline,
    }
    monkeypatch.setattr(stack, "_worker", Mock(return_value=json.dumps(report)))
    with pytest.raises(SandboxError, match="identity"):
        stack._clone(name)
