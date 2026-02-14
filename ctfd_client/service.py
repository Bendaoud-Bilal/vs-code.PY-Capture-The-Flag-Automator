from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, HttpUrl

from ctfd_client.client import CtfdError, fetch_challenge, list_challenges, login


app = FastAPI(title="ctfd-client", version="0.1.0")


class LoginRequest(BaseModel):
    base_url: HttpUrl
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class ListRequest(LoginRequest):
    pass


class FetchRequest(LoginRequest):
    challenge_id: int = Field(ge=1)


@app.post("/list")
def api_list(req: ListRequest):
    try:
        s = login(str(req.base_url), req.username, req.password)
        return {"data": list_challenges(s, str(req.base_url))}
    except CtfdError as e:
        raise HTTPException(status_code=401, detail=str(e))


@app.post("/fetch")
def api_fetch(req: FetchRequest):
    try:
        s = login(str(req.base_url), req.username, req.password)
        return fetch_challenge(s, req.challenge_id, str(req.base_url))
    except CtfdError as e:
        raise HTTPException(status_code=401, detail=str(e))
