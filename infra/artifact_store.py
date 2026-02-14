from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ArtifactRef:
    name: str
    url: str
    sha256: str


class ArtifactStore:
    """Uploads artifacts to S3/MinIO when configured; otherwise returns file:// refs."""

    def __init__(self) -> None:
        self._enabled = bool(os.getenv("S3_ENDPOINT_URL"))
        self._bucket = os.getenv("S3_BUCKET", "ctf-artifacts")

        if self._enabled:
            import boto3

            self._s3 = boto3.client(
                "s3",
                endpoint_url=os.getenv("S3_ENDPOINT_URL"),
                aws_access_key_id=os.getenv("S3_ACCESS_KEY"),
                aws_secret_access_key=os.getenv("S3_SECRET_KEY"),
                region_name=os.getenv("S3_REGION", "us-east-1"),
            )
        else:
            self._s3 = None

    def put_dir(self, dir_path: Path, *, prefix: str) -> list[ArtifactRef]:
        refs: list[ArtifactRef] = []
        if not dir_path.exists():
            return refs

        for p in sorted(dir_path.rglob("*")):
            if p.is_dir():
                continue
            refs.append(self.put_file(p, key=f"{prefix}/{p.name}"))
        return refs

    def put_file(self, path: Path, *, key: str) -> ArtifactRef:
        sha = _sha256_file(path)
        name = path.name

        if self._s3 is None:
            return ArtifactRef(name=name, url=path.as_uri(), sha256=sha)

        self._s3.upload_file(str(path), self._bucket, key)
        # Use path-style URL for MinIO-ish endpoints (simple, not presigned).
        base = os.getenv("S3_PUBLIC_BASE_URL") or os.getenv("S3_ENDPOINT_URL")
        url = f"{base.rstrip('/')}/{self._bucket}/{key}" if base else key
        return ArtifactRef(name=name, url=url, sha256=sha)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()
