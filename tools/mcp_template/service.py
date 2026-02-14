from __future__ import annotations

import os
from typing import Any

import jwt
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from infra.artifact_store import ArtifactStore
from infra.job_runner import JobRunner, JobLimits


app = FastAPI(title="mcp-template", version="0.1.0")


class RpcRequest(BaseModel):
    jsonrpc: str = Field(default="2.0")
    id: str | int
    method: str
    params: dict[str, Any] = Field(default_factory=dict)


class RpcError(BaseModel):
    code: int
    message: str
    data: dict[str, Any] | None = None


class RpcResponse(BaseModel):
    jsonrpc: str = Field(default="2.0")
    id: str | int
    result: dict[str, Any] | None = None
    error: RpcError | None = None


def _require_jwt(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer token")

    token = authorization.split(" ", 1)[1].strip()
    secret = os.getenv("MCP_JWT_SECRET", "")
    if not secret:
        raise HTTPException(status_code=500, detail="MCP_JWT_SECRET not configured")

    try:
        return jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["exp"]})
    except jwt.PyJWTError as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {e}")


def _get_runner() -> JobRunner:
    return JobRunner()


def _get_store() -> ArtifactStore:
    return ArtifactStore()


@app.post("/rpc", response_model=RpcResponse)
def rpc(
    req: RpcRequest,
    _claims: dict[str, Any] = Depends(_require_jwt),
    runner: JobRunner = Depends(_get_runner),
    store: ArtifactStore = Depends(_get_store),
) -> RpcResponse:
    if req.jsonrpc != "2.0":
        return RpcResponse(id=req.id, error=RpcError(code=-32600, message="Invalid JSON-RPC version"))

    if req.method != "tool.run":
        return RpcResponse(id=req.id, error=RpcError(code=-32601, message="Method not found"))

    tool = str(req.params.get("tool") or "")
    args = req.params.get("args")
    timeout = int(req.params.get("timeout") or 60)
    sandbox_id = req.params.get("sandbox_id")

    if not tool:
        return RpcResponse(id=req.id, error=RpcError(code=-32602, message="Missing params.tool"))
    if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
        return RpcResponse(id=req.id, error=RpcError(code=-32602, message="params.args must be list[str]"))

    # Default: tool is a docker image name.
    image = tool

    try:
        result = runner.run(
            image=image,
            args=args,
            timeout_s=timeout,
            sandbox_id=str(sandbox_id) if sandbox_id is not None else None,
            limits=JobLimits(mem_limit=os.getenv("MCP_MEM_LIMIT"), cpu_quota=None),
            network_disabled=(os.getenv("MCP_NETWORK_DISABLED", "true").lower() == "true"),
        )
    except Exception as e:
        return RpcResponse(id=req.id, error=RpcError(code=32000, message="Tool execution failed", data={"error": str(e)}))

    artifacts = store.put_dir(result.artifacts_dir, prefix=f"runs/{sandbox_id or req.id}")

    stdout = result.stdout
    summary = f"exit_code={result.exit_code}" + (" (timeout)" if result.exit_code == 124 else "")

    return RpcResponse(
        id=req.id,
        result={
            "stdout": stdout,
            "stderr": result.stderr,
            "exit_code": result.exit_code,
            "summary": summary,
            "artifacts": [a.__dict__ for a in artifacts],
        },
    )
