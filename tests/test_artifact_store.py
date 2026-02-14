from __future__ import annotations

from pathlib import Path

from infra.artifact_store import ArtifactStore


def test_artifact_store_file_uri(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("S3_ENDPOINT_URL", raising=False)
    p = tmp_path / "a.txt"
    p.write_text("x", encoding="utf-8")
    store = ArtifactStore()
    ref = store.put_file(p, key="k/a.txt")
    assert ref.url.startswith("file:")
    assert len(ref.sha256) == 64
