from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx


DEFAULT_MAINTENANCE_KEYWORDS = (
    "maintenance",
    "temporarily unavailable",
    "service unavailable",
    "down for maintenance",
)


@dataclass(frozen=True)
class UrlStatus:
    status_code: int | None
    final_url: str
    snippet: str
    error: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "status_code": self.status_code,
            "final_url": self.final_url,
            "snippet": self.snippet,
            "error": self.error,
        }


def _make_snippet(text: str | None, max_len: int = 500) -> str:
    if not text:
        return ""
    cleaned = " ".join(text.split())
    return cleaned[:max_len]


def check_url_status(
    url: str,
    *,
    timeout_s: float = 10.0,
    max_redirects: int = 3,
    user_agent: str = "ctf-automator/0.1",
) -> UrlStatus:
    """Fetch URL status using HEAD then GET fallback.

    Returns a UrlStatus with a short body snippet (from GET when possible).
    """

    headers = {"User-Agent": user_agent}

    try:
        with httpx.Client(
            follow_redirects=True,
            max_redirects=max_redirects,
            timeout=httpx.Timeout(timeout_s),
            headers=headers,
        ) as client:
            status_code: int | None = None
            final_url = url
            snippet = ""

            # HEAD first
            try:
                head = client.head(url)
                status_code = head.status_code
                final_url = str(head.url)
            except httpx.HTTPError:
                # Some servers don't support HEAD; fall back to GET below.
                pass

            # GET (always, to produce snippet and handle HEAD-blocking setups)
            try:
                get = client.get(url)
                status_code = get.status_code
                final_url = str(get.url)
                snippet = _make_snippet(get.text)
            except httpx.HTTPError as e:
                return UrlStatus(
                    status_code=status_code,
                    final_url=final_url,
                    snippet=snippet,
                    error=str(e),
                )

            return UrlStatus(status_code=status_code, final_url=final_url, snippet=snippet)

    except Exception as e:  # defensive
        return UrlStatus(status_code=None, final_url=url, snippet="", error=str(e))


def is_page_available(
    status: UrlStatus,
    *,
    content: str | None = None,
    maintenance_keywords: tuple[str, ...] = DEFAULT_MAINTENANCE_KEYWORDS,
) -> bool:
    if status.status_code is None:
        return False

    if 400 <= status.status_code:
        return False

    haystack = (content if content is not None else status.snippet).lower()
    for kw in maintenance_keywords:
        if kw.lower() in haystack:
            return False

    return True
