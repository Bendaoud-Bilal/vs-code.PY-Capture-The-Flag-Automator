from __future__ import annotations

import json

import pytest
import requests

from ctfd_client.client import CtfdError, _extract_csrf_token, fetch_challenge, list_challenges, login


class _Resp:
    def __init__(self, status_code: int = 200, text: str = "", json_data=None):
        self.status_code = status_code
        self.text = text
        self._json = json_data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code}")

    def json(self):
        return self._json


class _Sess:
    def __init__(self):
        self.headers = {}
        self._calls = []
        self._responses = {}

    def _key(self, method: str, url: str):
        return f"{method}:{url}"

    def add(self, method: str, url: str, resp: _Resp):
        self._responses[self._key(method, url)] = resp

    def get(self, url: str, **kwargs):
        self._calls.append(("GET", url))
        return self._responses[self._key("GET", url)]

    def post(self, url: str, data=None, **kwargs):
        self._calls.append(("POST", url, data))
        return self._responses[self._key("POST", url)]


def test_extract_csrf_token():
    html = '<input id="nonce" name="nonce" type="hidden" value="ABC123">'
    assert _extract_csrf_token(html) == "ABC123"


def test_login_success(monkeypatch):
    s = _Sess()
    base = "https://ctfd.local"
    s.add("GET", f"{base}/login", _Resp(text='<input name="nonce" type="hidden" value="N">'))
    s.add("POST", f"{base}/login", _Resp(text="<html>ok</html>"))

    monkeypatch.setattr(requests, "Session", lambda: s)

    out = login(base, "u", "p")
    assert out is s


def test_login_failure(monkeypatch):
    s = _Sess()
    base = "https://ctfd.local"
    s.add("GET", f"{base}/login", _Resp(text="<html>login</html>"))
    s.add("POST", f"{base}/login", _Resp(text="Invalid username or password"))

    monkeypatch.setattr(requests, "Session", lambda: s)

    with pytest.raises(CtfdError):
        login(base, "u", "p")


def test_list_challenges(monkeypatch):
    s = _Sess()
    base = "https://ctfd.local"
    s.add("GET", f"{base}/api/v1/challenges", _Resp(json_data={"data": [{"id": 1}]}, text=json.dumps({"data": [{"id": 1}]})))

    out = list_challenges(s, base)
    assert out == [{"id": 1}]


def test_fetch_challenge(monkeypatch):
    s = _Sess()
    base = "https://ctfd.local"
    s.add(
        "GET",
        f"{base}/api/v1/challenges/7",
        _Resp(
            json_data={
                "data": {
                    "id": 7,
                    "name": "x",
                    "description": "<p>hi</p>",
                    "files": ["https://ctfd.local/files/a.txt"],
                }
            },
            text="ok",
        ),
    )

    out = fetch_challenge(s, 7, base)
    assert out["id"] == 7
    assert out["attachments"][0]["filename"] == "a.txt"
