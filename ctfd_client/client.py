from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

import requests


@dataclass(frozen=True)
class CtfdAttachment:
    filename: str
    url: str


class CtfdError(RuntimeError):
    pass


def _extract_csrf_token(html: str) -> str | None:
    # CTFd typically uses: <input id="nonce" name="nonce" type="hidden" value="...">
    m = re.search(r'name="nonce"\s+type="hidden"\s+value="([^"]+)"', html)
    if m:
        return m.group(1)

    m = re.search(r'id="nonce"\s+name="nonce"\s+type="hidden"\s+value="([^"]+)"', html)
    if m:
        return m.group(1)

    return None


def login(base_url: str, username: str, password: str, *, timeout_s: float = 15.0) -> requests.Session:
    """Login to a CTFd instance and return an authenticated session.

    Note: CAPTCHA is not automatically solved; if login fails due to CAPTCHA,
    raise CtfdError so orchestration can trigger a human step.
    """

    s = requests.Session()
    s.headers.update({"User-Agent": "ctf-automator/0.1"})

    login_url = f"{base_url.rstrip('/')}/login"

    r = s.get(login_url, timeout=timeout_s)
    r.raise_for_status()
    nonce = _extract_csrf_token(r.text)

    data = {"name": username, "password": password}
    if nonce:
        data["nonce"] = nonce

    r2 = s.post(login_url, data=data, timeout=timeout_s, allow_redirects=True)

    # Heuristic: if we still see a login form or an error string, treat as failure.
    if ("Invalid username or password" in r2.text) or ("name=\"password\"" in r2.text):
        raise CtfdError("CTFd login failed (bad creds, CSRF mismatch, or CAPTCHA)")

    return s


def list_challenges(session: requests.Session, base_url: str, *, timeout_s: float = 15.0) -> list[dict[str, Any]]:
    """Return challenge listing.

    Prefers the CTFd API (`/api/v1/challenges`) when available.
    """

    api_url = f"{base_url.rstrip('/')}/api/v1/challenges"
    r = session.get(api_url, timeout=timeout_s)
    r.raise_for_status()
    payload = r.json()
    data = payload.get("data")
    if not isinstance(data, list):
        raise CtfdError("Unexpected CTFd challenge list response")
    return data


def fetch_challenge(
    session: requests.Session, challenge_id: int, base_url: str, *, timeout_s: float = 15.0
) -> dict[str, Any]:
    """Fetch a single challenge details (HTML-ish content and attachments).

    Uses `/api/v1/challenges/{id}` where possible.
    """

    api_url = f"{base_url.rstrip('/')}/api/v1/challenges/{challenge_id}"
    r = session.get(api_url, timeout=timeout_s)
    r.raise_for_status()
    payload = r.json()
    data = payload.get("data")
    if not isinstance(data, dict):
        raise CtfdError("Unexpected CTFd challenge response")

    # Normalize attachments: CTFd can return list of URLs or list of objects.
    attachments_out: list[dict[str, str]] = []
    attachments = data.get("files") or data.get("attachments") or []
    if isinstance(attachments, list):
        for a in attachments:
            if isinstance(a, str):
                attachments_out.append({"filename": a.split("/")[-1], "url": a})
            elif isinstance(a, dict):
                url = str(a.get("location") or a.get("url") or "")
                if url:
                    attachments_out.append({"filename": str(a.get("filename") or url.split("/")[-1]), "url": url})

    return {
        "id": data.get("id", challenge_id),
        "name": data.get("name"),
        "category": data.get("category"),
        "value": data.get("value"),
        "description": data.get("description") or data.get("html") or "",
        "attachments": attachments_out,
        "raw": data,
    }
