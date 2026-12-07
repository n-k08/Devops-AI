import base64
import io
import os
import tarfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import docker
import requests
from docker.types import LogConfig

from app.core.config import get_settings
from app.repository.manager import safe_relative

OPERATIONS = {
    "compile": ["python", "-m", "compileall", "-q", "."],
    "lint": ["ruff", "check", "--no-cache", "."],
    "existing_tests": [
        "python",
        "-m",
        "pytest",
        "-q",
        "-p",
        "no:cacheprovider",
        "--ignore=.devopsai_tests",
        "--junitxml=/tmp/results.xml",
    ],
    "regression_tests": [
        "python",
        "-m",
        "pytest",
        ".devopsai_tests",
        "-q",
        "-p",
        "no:cacheprovider",
        "--junitxml=/tmp/results.xml",
    ],
}
MAX_OUTPUT = 128 * 1024


class SandboxUnavailable(Exception):
    pass


def source_tar(root: Path) -> bytes:
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w") as archive:
        for path in sorted(root.rglob("*")):
            if path.is_symlink():
                raise ValueError("Symlinks cannot enter the sandbox")
            if not path.is_file():
                continue
            relative = safe_relative(path.relative_to(root).as_posix())
            content = path.read_bytes()
            info = tarfile.TarInfo(relative)
            info.size, info.uid, info.gid, info.mode = len(content), 10001, 10001, 0o600
            archive.addfile(info, io.BytesIO(content))
    return output.getvalue()


def junit_results(stdout):
    try:
        marker = stdout.rsplit(b"DEVOPSAI_JUNIT:", 1)[1].splitlines()[0]
        if len(marker) > 100000:
            return None
        data = base64.b64decode(marker, validate=True)
        root = ET.fromstring(data)
        cases = []
        for case in root.iter("testcase"):
            status = (
                "failed"
                if case.find("failure") is not None or case.find("error") is not None
                else "skipped"
                if case.find("skipped") is not None
                else "passed"
            )
            cases.append(
                {"name": f"{case.get('classname', '')}::{case.get('name', '')}", "status": status}
            )
        return {
            "passed": sum(c["status"] == "passed" for c in cases),
            "failed": sum(c["status"] == "failed" for c in cases),
            "skipped": sum(c["status"] == "skipped" for c in cases),
            "cases": cases,
        }
    except (IndexError, KeyError, ET.ParseError, OSError, ValueError):
        return None


def run_operation(root: Path, operation: str) -> dict:
    if operation not in OPERATIONS:
        raise ValueError("Execution operation is not allowed")
    settings = get_settings()
    client, container = None, None
    start = time.monotonic()
    try:
        base_url = settings.docker_host or (
            "npipe:////./pipe/dockerDesktopLinuxEngine" if os.name == "nt" else None
        )
        client = docker.DockerClient(base_url=base_url) if base_url else docker.from_env()
        container = client.containers.create(
            settings.sandbox_python_image,
            command=["python", "/opt/devopsai-runner.py", operation],
            user="10001:10001",
            working_dir="/workspace",
            network_disabled=True,
            read_only=True,
            tmpfs={
                "/tmp": "rw,noexec,nosuid,size=64m",
                "/workspace": "rw,nosuid,size=150m,uid=10001,gid=10001",
            },
            mem_limit="384m",
            nano_cpus=1_000_000_000,
            pids_limit=128,
            cap_drop=["ALL"],
            security_opt=["no-new-privileges:true"],
            log_config=LogConfig(type="local", config={"max-size": "1m", "max-file": "2"}),
            labels={"devopsai": "sandbox"},
        )
        container.start()
        transfer = client.api.exec_create(
            container.id, ["python", "/opt/devopsai-load.py"], stdin=True, stdout=True, stderr=True
        )
        channel = client.api.exec_start(transfer["Id"], socket=True)
        try:
            pipe = getattr(channel, "_sock", channel)
            pipe.sendall(source_tar(root))
            deadline = time.monotonic() + 20
            while client.api.exec_inspect(transfer["Id"])["Running"]:
                if time.monotonic() > deadline:
                    raise SandboxUnavailable("Source transfer timed out")
                time.sleep(0.05)
            if client.api.exec_inspect(transfer["Id"])["ExitCode"] != 0:
                raise SandboxUnavailable("Source transfer failed validation")
        finally:
            channel.close()
        timed_out = False
        try:
            code = container.wait(timeout=settings.sandbox_timeout_seconds)["StatusCode"]
        except requests.exceptions.RequestException:
            timed_out = True
            container.kill()
            code = -1
        stdout = container.logs(stdout=True, stderr=False, tail=2000)
        stderr = container.logs(stdout=False, stderr=True, tail=2000)
        counts = junit_results(stdout) if "tests" in operation else None
        stdout = stdout.split(b"DEVOPSAI_JUNIT:")[0]
        return {
            "operation": operation,
            "command": OPERATIONS[operation],
            "status": "timeout"
            if timed_out
            else "unavailable"
            if code == 5
            else "passed"
            if code == 0
            else "failed",
            "exit_code": code,
            "duration_ms": int((time.monotonic() - start) * 1000),
            "stdout": stdout[:MAX_OUTPUT].decode(errors="replace"),
            "stderr": stderr[:MAX_OUTPUT].decode(errors="replace"),
            "truncated": len(stdout) > MAX_OUTPUT or len(stderr) > MAX_OUTPUT,
            "counts": counts,
            "coverage_percent": None,
            "image": settings.sandbox_python_image,
        }
    except (docker.errors.DockerException, requests.exceptions.RequestException) as error:
        raise SandboxUnavailable("Docker or the configured sandbox image is unavailable") from error
    finally:
        if container is not None:
            container.remove(force=True)
        if client is not None:
            client.close()
