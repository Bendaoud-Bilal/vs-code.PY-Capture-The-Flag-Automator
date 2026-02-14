from __future__ import annotations

from fastapi.testclient import TestClient

from availability_checker import service


def test_post_check_ok(monkeypatch):
    def _fake_check(url: str, timeout_s: float = 10.0, max_redirects: int = 3, user_agent: str = "x"):
        from availability_checker.checker import UrlStatus

        return UrlStatus(status_code=200, final_url=url, snippet="hello")

    monkeypatch.setattr(service, "check_url_status", _fake_check)
    client = TestClient(service.app)
    res = client.post("/check", json={"url": "https://example.com"})
    assert res.status_code == 200
    data = res.json()
    assert data["available"] is True
    assert data["status_code"] == 200
