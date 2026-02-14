from __future__ import annotations

import os

from fastapi.testclient import TestClient

from writeups import service


def test_writeup_requires_key(monkeypatch):
    monkeypatch.setenv("WRITEUP_API_KEY", "k")
    client = TestClient(service.app)
    res = client.post("/writeup", json={"challenge_id": 1, "title": "T"})
    assert res.status_code == 401


def test_writeup_ok(tmp_path, monkeypatch):
    monkeypatch.setenv("WRITEUP_API_KEY", "k")
    monkeypatch.setenv("WRITEUPS_DIR", str(tmp_path))
    client = TestClient(service.app)
    res = client.post(
        "/writeup",
        headers={"X-API-Key": "k"},
        json={"challenge_id": 1, "title": "T", "category": "web"},
    )
    assert res.status_code == 200
    path = res.json()["path"]
    assert "---1.txt" in path
