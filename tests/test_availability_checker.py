from __future__ import annotations

import httpx
import pytest

from availability_checker.checker import UrlStatus, check_url_status, is_page_available


class _FakeResponse:
    def __init__(self, status_code: int, url: str, text: str = ""):
        self.status_code = status_code
        self.url = httpx.URL(url)
        self.text = text


class _FakeClient:
    def __init__(self, head_response: _FakeResponse | Exception | None, get_response: _FakeResponse | Exception):
        self._head = head_response
        self._get = get_response

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def head(self, url: str):
        if self._head is None:
            raise httpx.HTTPError("HEAD not supported")
        if isinstance(self._head, Exception):
            raise self._head
        return self._head

    def get(self, url: str):
        if isinstance(self._get, Exception):
            raise self._get
        return self._get


def test_is_page_available_hard_404():
    status = UrlStatus(status_code=404, final_url="https://x/", snippet="not found")
    assert is_page_available(status) is False


def test_is_page_available_503():
    status = UrlStatus(status_code=503, final_url="https://x/", snippet="Service Unavailable")
    assert is_page_available(status) is False


def test_is_page_available_soft_maintenance():
    status = UrlStatus(status_code=200, final_url="https://x/", snippet="Down for maintenance")
    assert is_page_available(status) is False


def test_is_page_available_ok():
    status = UrlStatus(status_code=200, final_url="https://x/", snippet="hello world")
    assert is_page_available(status) is True


def test_check_url_status_head_then_get(monkeypatch):
    head = _FakeResponse(200, "https://a/")
    get = _FakeResponse(200, "https://b/", text="Hello\nWorld")

    def _client_factory(*args, **kwargs):
        return _FakeClient(head, get)

    monkeypatch.setattr(httpx, "Client", _client_factory)

    out = check_url_status("https://a/")
    assert out.status_code == 200
    assert out.final_url == "https://b/"
    assert "Hello" in out.snippet


def test_check_url_status_head_fails_get_ok(monkeypatch):
    def _client_factory(*args, **kwargs):
        return _FakeClient(None, _FakeResponse(200, "https://b/", text="ok"))

    monkeypatch.setattr(httpx, "Client", _client_factory)

    out = check_url_status("https://a/")
    assert out.status_code == 200
    assert out.final_url == "https://b/"


def test_check_url_status_get_error(monkeypatch):
    def _client_factory(*args, **kwargs):
        return _FakeClient(_FakeResponse(200, "https://a/"), httpx.ReadTimeout("timeout"))

    monkeypatch.setattr(httpx, "Client", _client_factory)

    out = check_url_status("https://a/")
    assert out.error
    assert out.final_url
