"""Job-scoped private PostgreSQL stack. Restricted reads and rolled-back previews."""

import json
import re
import signal
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from importlib.resources import files
from types import FrameType
from uuid import uuid4

from psycopg import sql

from sqlgate import _reads, _writes
from sqlgate._compose import DATA, SandboxError, configuration, docker, inspect_stack, preview_image
from sqlgate._explain import decode_plan
from sqlgate._seed import IMAGES, seed_script
from sqlgate.plans import Plan
from sqlgate.postgres import parse_statement
from sqlgate.results import ReadResult
from sqlgate.shop import BOUNDARIES, Shop


@dataclass(frozen=True)
class Case:
    database: str
    role: str
    databases: list[str]
    read_only: bool
    elevated: bool
    counts: tuple[int, ...]
    digests: tuple[str, ...]


def _fingerprints() -> str:
    # Hash rows in stable primary-key order, including nulls and duplicates.
    return sql.SQL(", ").join(
        sql.SQL("""(SELECT json_build_array(count(*),
            md5(coalesce(string_agg(md5(row_to_json(t)::text), '' ORDER BY id), '')))
            FROM public.{} t)""").format(sql.Identifier(table))
        for table in Shop._fields
    ).as_string()


_OBSERVE = """
BEGIN READ ONLY;
SELECT json_build_object(
    'cluster', current_setting('cluster_name'),
    'major', current_setting('server_version_num')::int / 10000,
    'database', current_database(),
    'role', current_user,
    'databases', (SELECT json_agg(datname) FROM pg_database
        WHERE datallowconn AND has_database_privilege(datname, 'CONNECT')),
    'read_only', current_setting('transaction_read_only')::boolean,
    'elevated', rolsuper OR rolcreaterole OR rolcreatedb OR rolreplication OR rolbypassrls
        OR EXISTS (SELECT FROM pg_auth_members WHERE member = r.oid)
        OR has_database_privilege(current_database(), 'CREATE,TEMP')
        OR has_schema_privilege('public', 'CREATE')
        OR EXISTS (SELECT FROM pg_class WHERE relnamespace = 'public'::regnamespace
            AND relkind = 'r' AND has_table_privilege(
                oid, 'INSERT,UPDATE,DELETE,TRUNCATE,REFERENCES,TRIGGER')),
    'tables', json_build_array(""" + _fingerprints() + """)
) FROM pg_roles r WHERE rolname = current_user;
ROLLBACK;
"""


class Stack:
    """Owned by sandbox(). Use case() for a single isolated clone."""

    def __init__(self, version: str, sample: str, *, previews: bool = False, timing: bool = False):
        if version not in IMAGES or sample not in ("one-item", "multi-item", *BOUNDARIES):
            raise ValueError("Unsupported PostgreSQL version or shop sample")
        self._project = "sqlgate_" + uuid4().hex
        self.version = version
        self.sample = sample
        self._timing = timing
        self._config = configuration(self.project, version, timing=timing)
        self._previews = previews
        self._worker_image = None
        self._lock = threading.Lock()
        self._failed = False
        self._closed = False

    @property
    def project(self) -> str:
        return self._project

    def _compose(self, *args: str) -> str:
        return docker(
            "compose", "--env-file", "/dev/null", "-p", self.project, "-f", "-", *args,
            stdin=self._config, timeout=180,
        )

    def _admin(self, script: str, database: str = "postgres") -> str:
        if database not in ("postgres", "shop"):
            raise SandboxError("Invalid setup database")
        if script.lstrip().startswith("SELECT"):
            script = "BEGIN READ ONLY;\n" + script + "\nROLLBACK;"
        return docker(
            "exec", "-i", self._db, "psql", "-XwqAt", "-v", "ON_ERROR_STOP=1",
            "-h", DATA, "-U", "postgres", "-d", database, stdin=script, timeout=90,
        )

    def start(self) -> None:
        if self._previews:
            self._worker_image = preview_image(self.version)
            self._config = configuration(
                self.project, self.version, self._worker_image, timing=self._timing,
            )
        self._compose("up", "--wait", "--wait-timeout", "60")
        self._db, self._worker_id, self._ip = inspect_stack(self.project, self.version, self._worker_image)
        self._admin("""
            CREATE ROLE sqlgate LOGIN NOINHERIT;
            ALTER ROLE sqlgate SET default_transaction_read_only = on;
            REVOKE ALL ON DATABASE postgres, template1 FROM PUBLIC;
            CREATE DATABASE shop;
            REVOKE ALL ON DATABASE shop FROM PUBLIC;
        """)
        if self._previews:
            self._admin("""
                CREATE ROLE sqlgate_preview LOGIN NOINHERIT;
                ALTER ROLE sqlgate_preview SET default_transaction_read_only = on;
            """)
        self._admin(seed_script(self.sample) + """
            REVOKE CREATE ON SCHEMA public FROM PUBLIC;
            GRANT SELECT ON ALL TABLES IN SCHEMA public TO sqlgate;
        """, "shop")
        self._baseline = json.loads(self._admin(
            f"SELECT json_build_array({_fingerprints()});", "shop"
        ))
        self._admin("ALTER DATABASE shop ALLOW_CONNECTIONS false;")

    def _worker(self, database: str, script: str = _OBSERVE) -> str:
        if not re.fullmatch(r"case_[0-9a-f]{32}", database):
            raise SandboxError("Invalid worker database")
        return docker(
            "exec", "-i", self._worker_id, "psql", "-XwqAt", "-v", "ON_ERROR_STOP=1",
            "-h", self._ip, "-U", "sqlgate", "-d", database, stdin=script,
        )

    def read(
        self, query: str, *, on_plan: Callable[[Plan], None] | None = None
    ) -> ReadResult:
        """Validate a read before cloning. Return observations only after cleanup."""
        request = _reads.prepare(query)
        with self.case() as case:
            if on_plan is not None:
                try:
                    estimate = self._worker(case.database, request.explain)
                except SandboxError:
                    raise SandboxError("PostgreSQL planning failed") from None
                sizes = dict(zip(Shop._fields, case.counts, strict=True))
                on_plan(decode_plan(estimate, sizes))
            try:
                output = self._worker(case.database, request.script)
            except SandboxError:
                raise SandboxError("PostgreSQL read or diagnostic failed") from None
            return _reads.decode(output, request, case.counts)

    def _clone(self, name: str) -> Case:
        if inspect_stack(self.project, self.version, self._worker_image) != (self._db, self._worker_id, self._ip):
            raise SandboxError("Stack identity changed")
        if self._admin("""
            SELECT NOT datallowconn AND NOT EXISTS (
                SELECT FROM pg_stat_activity WHERE datname = 'shop'
            ) FROM pg_database WHERE datname = 'shop';
        """) != "t":
            raise SandboxError("Missing, unsealed or occupied template")
        if self._admin("SELECT datname FROM pg_database WHERE datname ~ '^case_';"):
            raise SandboxError("Found stale copy")
        self._admin(sql.SQL("""
            CREATE DATABASE {db} TEMPLATE shop ALLOW_CONNECTIONS false;
            REVOKE ALL ON DATABASE {db} FROM PUBLIC;
            GRANT CONNECT ON DATABASE {db} TO sqlgate;
            ALTER DATABASE {db} ALLOW_CONNECTIONS true;
        """).format(db=sql.Identifier(name)).as_string())
        case = self._observe(name)
        baseline = [[n, digest] for n, digest in zip(case.counts, case.digests, strict=True)]
        if baseline != self._baseline:
            raise SandboxError("Copy baseline mismatch")
        return case

    def _observe(self, name: str) -> Case:
        report = json.loads(self._worker(name))
        if (
            report["cluster"] != self.project or report["major"] != int(self.version)
            or report["database"] != name or report["role"] != "sqlgate"
            or report["databases"] != [name] or not report["read_only"]
            or report["elevated"]
        ):
            raise SandboxError("Copy identity, privileges or baseline mismatch")
        counts, digests = zip(*report["tables"], strict=True)
        return Case(name, report["role"], report["databases"], report["read_only"],
                    report["elevated"], counts, digests)

    def _grant_preview(self, database: str, request: _writes.WriteQuery) -> None:
        if (not self._previews or not re.fullmatch(r"case_[0-9a-f]{32}", database)
                or request.target not in Shop._fields):
            raise SandboxError("Invalid preview grant")
        privilege = {"update": sql.SQL("UPDATE"), "delete": sql.SQL("DELETE")}[request.operation]
        # Local setup receives identifiers from the catalog and the generated
        # clone name only. No statement, predicate or assignment reaches it.
        grant = sql.SQL("""
            GRANT SELECT, {} ON public.{} TO sqlgate_preview;
            GRANT CONNECT ON DATABASE {} TO sqlgate_preview;
        """).format(privilege, sql.Identifier(request.target), sql.Identifier(database))
        docker("exec", "-i", self._db, "psql", "-XwqAt", "-v", "ON_ERROR_STOP=1",
               "-h", DATA, "-U", "postgres", "-d", database, stdin=grant.as_string())

    def _run_preview(self, database: str, request: _writes.WriteQuery) -> dict:
        return self._run_worker(database, asdict(request))

    def _run_worker(self, database: str, statement: dict) -> dict:
        if not self._previews or not re.fullmatch(r"case_[0-9a-f]{32}", database):
            raise SandboxError("Invalid preview destination")
        code = files("sqlgate").joinpath("_preview_worker.py").read_text(encoding="utf-8")
        payload = dict(statement, database=database, ip=self._ip,
                       project=self.project, major=int(self.version))
        raw = docker("exec", "-i", self._worker_id, "python3.12", "-I", "-B", "-c", code,
                     stdin=json.dumps(payload), timeout=90)
        try:
            result = json.loads(raw)
            if not isinstance(result, dict):
                raise ValueError
            return result
        except ValueError:
            raise SandboxError("Invalid worker response, rollback unconfirmed") from None

    def measure(self, query: str) -> tuple[int, str]:
        """Time execution through fetch in the restricted worker, excluding setup and plan."""
        if not self._previews:
            raise SandboxError("Measurement requires the Psycopg worker")
        statement = parse_statement(query)
        if statement.target:
            timings = []
            plans = []
            self.preview(query, on_plan=plans.append, on_timing=timings.append)
            elapsed, = timings
            plan, = plans
        else:
            with self.case() as case:
                response = self._run_worker(case.database, dict(
                    operation="select", original=statement.sql, max_rows=_reads.MAX_ROWS,
                ))
                sizes = dict(zip(Shop._fields, case.counts, strict=True))
                plan = decode_plan(json.dumps(response["plan"]), sizes)
                elapsed = response.get("elapsed_ns")
        if type(elapsed) is not int or elapsed <= 0:
            raise SandboxError("Missing execution time")
        return elapsed, str(plan.root_cost)

    def preview(
        self, query: str, *, on_plan: Callable[[Plan], None] | None = None,
        on_impact: Callable[[_writes.WritePreview], None] | None = None,
        on_timing: Callable[[int], None] | None = None,
    ) -> _writes.WritePreview:
        if not self._previews:
            raise SandboxError("Read-only stack cannot preview writes")
        request = _writes.prepare(query)
        with self.case() as case:
            self._grant_preview(case.database, request)
            try:
                outcome = self._run_preview(case.database, request)
            except SandboxError:
                # Keep the fresh fingerprint, but never infer rollback or zero
                # affected rows from a missing worker acknowledgement.
                outcome = {"error": "worker", "rolled_back": False}
            finally:
                # A separate observer connection also checks after a worker
                # failure or cancellation. A lost acknowledgement still fails.
                after = self._observe(case.database)
            if outcome.get("plan") is not None:
                plan = decode_plan(json.dumps(outcome["plan"]),
                                   dict(zip(Shop._fields, case.counts, strict=True)))
                if on_plan is not None:
                    on_plan(plan)
            index = Shop._fields.index(request.target)
            impact = _writes.evidence(
                request, outcome, (case.counts[index], case.digests[index]),
                (after.counts[index], after.digests[index]), case == after,
            )
            if on_impact is not None:
                on_impact(impact)
            failure = outcome.get("error")
            if impact.rollback != "verified":
                if failure == "worker":
                    raise SandboxError("Preview worker failed or timed out, rollback unconfirmed")
                raise SandboxError("Write rollback unconfirmed")
            if failure in ("identity", "planning", "execution", "capture"):
                raise SandboxError(f"Write preview failed during {failure}")
            if failure is not None or "error" not in outcome or outcome.get("plan") is None:
                raise SandboxError("Incomplete write preview")
            if on_timing is not None:
                on_timing(outcome["elapsed_ns"])
            return impact

    def _drop(self, name: str) -> None:
        self._admin(sql.SQL("DROP DATABASE {};").format(sql.Identifier(name)).as_string())
        if self._admin("SELECT datname FROM pg_database WHERE datname ~ '^case_';"):
            raise SandboxError("Copy removal unconfirmed")

    @contextmanager
    def case(self) -> Iterator[Case]:
        if self._closed or self._failed or not self._lock.acquire(blocking=False):
            raise SandboxError("Stack unavailable or busy")
        try:
            name = "case_" + uuid4().hex
            case = self._clone(name)
            try:
                yield case
            finally:
                self._drop(name)
        except BaseException:
            self._failed = True
            self.close()
            raise
        finally:
            self._lock.release()

    def close(self) -> None:
        if self._closed:
            return
        self._failed = True
        self._compose("down", "--volumes", "--timeout", "3")
        label = f"label=com.docker.compose.project={self.project}"
        for resource in ("container", "volume", "network"):
            flags = "-aq" if resource == "container" else "-q"
            if docker(resource, "ls", flags, "--filter", label):
                raise SandboxError(f"Stack {resource} removal unconfirmed")
        self._closed = True


def _terminate(signum: int, frame: FrameType | None) -> None:
    raise KeyboardInterrupt("Stack owner terminated")


@contextmanager
def sandbox(
    version: str, *, sample: str = "multi-item", target: str | None = None,
    previews: bool = False, timing: bool = False,
) -> Iterator[Stack]:
    if target is not None:
        raise ValueError("External targets are forbidden")
    stack = Stack(version, sample, previews=previews, timing=timing)
    main = threading.current_thread() is threading.main_thread()
    if main:
        previous = signal.signal(signal.SIGTERM, _terminate)
    try:
        stack.start()
        yield stack
    finally:
        try:
            stack.close()
        finally:
            if main:
                signal.signal(signal.SIGTERM, previous)
