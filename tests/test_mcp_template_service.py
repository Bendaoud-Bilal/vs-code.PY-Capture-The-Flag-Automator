from __future__ import annotations

import time

import jwt
from fastapi.testclient import TestClient

from tools.mcp_template import service


class _FakeRunner:
    def run(self, *, image: str, args: list[str], timeout_s: int, sandbox_id=None, limits=None, network_disabled=True, extra_env=None):
        from pathlib import Path
        import tempfile

        outdir = Path(tempfile.mkdtemp())
        # Create a dummy artifact file
        (outdir / "a.txt").write_text("hi", encoding="utf-8")
        from infra.job_runner import JobResult

        return JobResult(stdout=f"ran {image} {args}", stderr="", exit_code=0, artifacts_dir=outdir)


class _FakeStore:
    def put_dir(self, dir_path, *, prefix: str):
        return []


def _token(secret: str) -> str:
    now = int(time.time())
    return jwt.encode({"sub": "n8n", "exp": now + 3600}, secret, algorithm="HS256")


def test_rpc_requires_auth(monkeypatch):
    monkeypatch.setenv("MCP_JWT_SECRET", "s")
    client = TestClient(service.app)
    res = client.post("/rpc", json={"jsonrpc": "2.0", "id": 1, "method": "tool.run", "params": {}})
    assert res.status_code == 401


def test_rpc_tool_run_ok(monkeypatch):
    monkeypatch.setenv("MCP_JWT_SECRET", "s")
    service.app.dependency_overrides[service._get_runner] = lambda: _FakeRunner()
    service.app.dependency_overrides[service._get_store] = lambda: _FakeStore()

    client = TestClient(service.app)
    res = client.post(
        "/rpc",
        headers={"Authorization": f"Bearer {_token('s')}"},
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tool.run",
            "params": {"tool": "alpine:3", "args": ["echo", "hi"], "timeout": 10, "sandbox_id": "x"},
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["result"]["exit_code"] == 0
    assert "alpine:3" in body["result"]["stdout"]

    service.app.dependency_overrides = {}
