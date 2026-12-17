"""Collect paired reference times on GitHub-hosted runners. Practice is never scored."""

import json
import os
import platform
from pathlib import Path

from sqlgate._seed import IMAGES
from sqlgate.benchmark.scoring import Record
from sqlgate.benchmark.timing import digest, measure, validate_run
from sqlgate.benchmark.verify import admit, controls
from sqlgate.report import _fixture_revision
from sqlgate.sandbox import Stack, sandbox
from sqlgate.shop import SEED


def _field(filename: str, name: str) -> str:
    for line in Path(filename).read_text().splitlines():
        key, _, value = line.partition(":")
        if key.strip() == name:
            return value.strip()
    raise ValueError("missing runner details")


def metadata(stack: Stack) -> Record:
    env = os.environ
    if env.get("GITHUB_ACTIONS") != "true" or env.get("RUNNER_ENVIRONMENT") != "github-hosted":
        raise ValueError("reference timings require GitHub-hosted Actions")
    with stack.case() as case:
        database = json.loads(stack._worker(case.database, """
            BEGIN READ ONLY;
            SELECT json_build_object(
                'postgres', current_setting('server_version'),
                'settings', (SELECT json_object_agg(name, setting) FROM pg_settings
                  WHERE name IN ('autovacuum','work_mem','shared_buffers','random_page_cost','jit',
                    'max_parallel_workers_per_gather','statement_timeout','TimeZone')),
                'indexes', (SELECT json_agg(indexdef ORDER BY indexname) FROM pg_indexes
                            WHERE schemaname='public'));
            ROLLBACK;
        """))
    if database["settings"].get("autovacuum") != "off":
        raise ValueError("timing stack must have autovacuum off")
    run_url = (f"{env['GITHUB_SERVER_URL']}/{env['GITHUB_REPOSITORY']}"
               f"/actions/runs/{env['GITHUB_RUN_ID']}")
    return dict(database, major=stack.version, label=env["BENCHMARK_LABEL"],
                image_os=env["ImageOS"], image_version=env["ImageVersion"],
                os=platform.freedesktop_os_release()["PRETTY_NAME"], arch=platform.machine(),
                cpu=_field("/proc/cpuinfo", "model name"), cpus=os.cpu_count(),
                memory_kib=int(_field("/proc/meminfo", "MemTotal").split()[0]),
                run_url=run_url, job=env["GITHUB_JOB"] + "-" + stack.version,
                attempt=env["GITHUB_RUN_ATTEMPT"], commit=env["GITHUB_SHA"],
                workflow=env["GITHUB_WORKFLOW_SHA"], fixture_revision=_fixture_revision(),
                image=IMAGES[stack.version], seed=SEED,
                statistics="ANALYZE with default_statistics_target=500")


def _practice() -> list[Record]:
    # Self-comparison tests the protocol without inventing independent references.
    query = Path("cases/batch-count/query.sql").read_text()
    return [dict(id="practice-batch", samples=["multi-item"], candidate=dict(sql=query),
                 references=[dict(id="practice-self", sql=query)])]


def run(major: str, path: Path, manifest: Record | None = None, *,
        controls_lock: Record | None = None) -> None:
    practice = manifest is None
    if manifest is None:
        if controls_lock is not None:
            raise ValueError("controls require a manifest")
        cases = _practice()
    else:
        if controls_lock is not None:
            cases = controls(manifest, controls_lock)
        else:
            admit(manifest)
            cases = manifest["cases"]
        if manifest["fixture_revision"] != _fixture_revision():
            raise ValueError("fixture revision changed")
    revision = digest(cases if practice else manifest)
    records = []
    current = None
    try:
        for sample in sorted({s for case in cases for s in case["samples"]}):
            with sandbox(major, sample=sample, previews=True, timing=True) as stack:
                runner = metadata(stack)
                for case in cases:
                    if sample not in case["samples"]:
                        continue
                    query = case["candidate"]["sql"]
                    baseline = case["references"][0]
                    current = dict(id=case["id"], baseline_id=baseline["id"], sample=sample,
                                   practice=practice, manifest_digest=revision, runner=runner,
                                   baseline_runner=runner, status="incomplete",
                                   query_digest=digest(query), baseline_digest=digest(baseline["sql"]))
                    records.append(current)
                    measure(stack.measure, query, baseline["sql"], progress=current)
                    current["status"] = "complete"
                    if not practice:
                        validate_run(current)
    except BaseException:
        if current is None:
            current = dict(major=major, practice=practice)
            records.append(current)
        current.update(status="incomplete", error="measurement or cleanup failed")
        raise
    finally:
        path.write_text(json.dumps(records, indent=2, allow_nan=False) + "\n")
