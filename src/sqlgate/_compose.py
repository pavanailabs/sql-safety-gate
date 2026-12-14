"""Docker boundaries for the disposable shop. No user-supplied Compose files."""

import json
import os
import subprocess
from ipaddress import IPv4Address

from sqlgate._seed import IMAGES


class SandboxError(RuntimeError):
    """A required sandbox operation or verification failed."""


def docker(*args: str, stdin: str | None = None, timeout: int = 30) -> str:
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PG", "COMPOSE_"))}
    try:
        result = subprocess.run(
            ["docker", *args], input=stdin, capture_output=True, text=True,
            timeout=timeout, env=env, check=True,
        )
    except (OSError, subprocess.SubprocessError):
        # Never propagate process arguments, input or daemon diagnostics.
        raise SandboxError(f"Docker {args[0]} failed or timed out") from None
    return result.stdout.strip()


DATA = "/var/lib/postgresql/data/shop"


def configuration(project: str, version: str) -> str:
    # The setup role can log in only by local peer authentication.
    # Only the limited role may connect over the two-service network.
    boot = f"""
initdb -D {DATA} --no-locale --encoding=UTF8 --auth-local=peer --auth-host=reject
printf '%s\\n' 'local all postgres peer' 'host all sqlgate all trust' > {DATA}/pg_hba.conf
exec postgres -D {DATA} -k {DATA} -c listen_addresses='*' -c cluster_name={project} \\
    -c timezone=UTC -c statement_timeout=30000 -c idle_in_transaction_session_timeout=30000
"""
    common = {
        "image": IMAGES[version],
        "user": "postgres",
        "read_only": True,
        "cpus": 1,
        "pids_limit": 80,
        "cap_drop": ["ALL"],
        "security_opt": ["no-new-privileges:true"],
    }
    # Override the image's declared volume on both services, including the client.
    tmpfs = "/var/lib/postgresql/data:rw,noexec,nosuid,size="
    return json.dumps({
        "networks": {"default": {"internal": True}},
        "services": {
            "db": {
                **common, "mem_limit": "1g",
                "tmpfs": [tmpfs + "640m,mode=1777"],
                "entrypoint": ["sh", "-ec", boot],
                "healthcheck": {
                    "test": ["CMD", "pg_isready", "-h", DATA, "-d", "postgres"],
                    "interval": "1s", "timeout": "3s", "retries": 30,
                },
            },
            "worker": {
                **common, "mem_limit": "128m",
                "tmpfs": [tmpfs + "1m,mode=1777"],
                "entrypoint": ["sleep", "infinity"],
            },
        },
    })


def inspect_stack(project: str, version: str) -> tuple[str, str, str]:
    """Return exact container IDs and the private database IP, or fail closed."""
    network, = json.loads(docker("network", "inspect", f"{project}_default"))
    members = network["Containers"]
    if not network["Internal"] or len(members) != 2:
        raise SandboxError("Expected a private two-service network")
    services = {}
    for info in json.loads(docker("inspect", *members)):
        config = info["Config"]
        labels = config["Labels"]
        host = info["HostConfig"]
        networks = info["NetworkSettings"]["Networks"]
        if (
            labels["com.docker.compose.project"] != project
            or config["Image"] != IMAGES[version]
            or config["User"] != "postgres"
            or not info["State"]["Running"]
            or list(networks) != [network["Name"]]
            or networks[network["Name"]]["NetworkID"] != network["Id"]
            or host["PortBindings"] or host["PublishAllPorts"] or host["Privileged"]
            or not host["ReadonlyRootfs"] or not host["NanoCpus"] or not host["Memory"]
            or any(m["Type"] != "tmpfs" for m in info["Mounts"])
        ):
            raise SandboxError("Container isolation check failed")
        services[labels["com.docker.compose.service"]] = info["Id"]
    if set(services) != {"db", "worker"}:
        raise SandboxError("Unexpected stack members")
    db = services["db"]
    ip = IPv4Address(members[db]["IPv4Address"].split("/")[0])
    return db, services["worker"], str(ip)
