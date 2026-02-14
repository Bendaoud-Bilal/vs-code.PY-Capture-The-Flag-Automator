from __future__ import annotations

import os
import shutil
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class JobLimits:
    cpu_quota: int | None = None
    mem_limit: str | None = None  # docker format, e.g. "512m"


@dataclass(frozen=True)
class JobResult:
    stdout: str
    stderr: str
    exit_code: int
    artifacts_dir: Path


class JobRunner:
    """Runs tools inside ephemeral Docker containers.

    This is a thin wrapper around docker engine. Unit tests should mock this.
    """

    def __init__(self) -> None:
        try:
            import docker  # type: ignore

            self._docker = docker
        except Exception as e:  # pragma: no cover
            raise RuntimeError("docker SDK not available") from e

        self._client = self._docker.from_env()

    def run(
        self,
        *,
        image: str,
        args: list[str],
        timeout_s: int,
        sandbox_id: str | None = None,
        limits: JobLimits | None = None,
        network_disabled: bool = True,
        extra_env: dict[str, str] | None = None,
    ) -> JobResult:
        """Run image with args, capture stdout/stderr, and collect artifacts.

        The container gets a writable /work volume; rootfs is read-only.
        """

        limits = limits or JobLimits()
        extra_env = extra_env or {}

        artifacts_dir = Path(tempfile.mkdtemp(prefix=f"ctf-auto-{sandbox_id or 'run'}-"))
        work_dir = artifacts_dir / "work"
        out_dir = artifacts_dir / "out"
        work_dir.mkdir(parents=True, exist_ok=True)
        out_dir.mkdir(parents=True, exist_ok=True)

        volumes = {
            str(work_dir): {"bind": "/work", "mode": "rw"},
            str(out_dir): {"bind": "/out", "mode": "rw"},
        }

        # Security defaults (best-effort; host must support these).
        security_opt = ["no-new-privileges:true"]

        container = None
        try:
            container = self._client.containers.run(
                image=image,
                command=args,
                detach=True,
                remove=False,
                volumes=volumes,
                working_dir="/work",
                read_only=True,
                user="1000:1000",
                environment=extra_env,
                network_disabled=network_disabled,
                security_opt=security_opt,
                mem_limit=limits.mem_limit,
                cpu_quota=limits.cpu_quota,
            )

            try:
                res = container.wait(timeout=timeout_s)
            except Exception:
                container.kill()
                res = {"StatusCode": 124}

            stdout = _safe_decode(container.logs(stdout=True, stderr=False))
            stderr = _safe_decode(container.logs(stdout=False, stderr=True))
            exit_code = int(res.get("StatusCode", 1))

            return JobResult(stdout=stdout, stderr=stderr, exit_code=exit_code, artifacts_dir=out_dir)
        finally:
            if container is not None:
                try:
                    container.remove(force=True)
                except Exception:
                    pass


def _safe_decode(b: bytes | str | None) -> str:
    if b is None:
        return ""
    if isinstance(b, str):
        return b
    return b.decode("utf-8", errors="replace")
