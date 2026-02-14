from __future__ import annotations

from fastapi.testclient import TestClient

from ctfd_client import service


def test_list_endpoint_auth_failure(monkeypatch):
    def _bad_login(*args, **kwargs):
        from ctfd_client.client import CtfdError

        raise CtfdError("no")

    monkeypatch.setattr(service, "login", _bad_login)

    client = TestClient(service.app)
    res = client.post(
        "/list",
        json={"base_url": "https://example.com", "username": "u", "password": "p"},
    )
    assert res.status_code == 401
