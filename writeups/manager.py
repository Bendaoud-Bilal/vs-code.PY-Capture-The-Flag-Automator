from __future__ import annotations

import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from writeups.templates import render_writeup


_slug_re = re.compile(r"[^a-z0-9-]+")


def safe_slug(text: str, *, max_len: int = 80) -> str:
    s = (text or "").strip().lower()
    s = s.replace("_", "-")
    s = _slug_re.sub("-", s)
    s = re.sub(r"-+", "-", s).strip("-")
    if not s:
        s = "challenge"
    return s[:max_len]


def _safe_filename(slug: str, challenge_id: int) -> str:
    # Avoid Windows reserved device names.
    reserved = {"con", "prn", "aux", "nul"} | {f"com{i}" for i in range(1, 10)} | {f"lpt{i}" for i in range(1, 10)}
    if slug in reserved:
        slug = f"{slug}-x"
    return f"{slug}---{challenge_id}.txt"


@dataclass(frozen=True)
class WriteupResult:
    path: Path
    content: str


class WriteupManager:
    def __init__(self, base_dir: str | Path = "writeups") -> None:
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def create_or_update_writeup(
        self,
        *,
        challenge_id: int,
        title: str,
        category: str | None = None,
        url: str | None = None,
        availability: dict[str, Any] | None = None,
        steps: list[dict[str, Any]] | None = None,
        tools_used: list[str] | None = None,
        artifacts: list[dict[str, Any]] | None = None,
        candidate_flags: list[str] | None = None,
        confidence: float | None = None,
        notes: str | None = None,
        slug: str | None = None,
    ) -> WriteupResult:
        if slug is not None:
            if slug in (".", ".."):
                raise ValueError("Invalid slug")
            # Reject anything that would be altered by sanitization.
            if slug != safe_slug(slug):
                raise ValueError("Invalid slug")
            slug2 = slug
        else:
            slug2 = safe_slug(title)
        filename = _safe_filename(slug2, challenge_id)
        path = (self.base_dir / filename).resolve()

        # Prevent path traversal: ensure within base_dir.
        if self.base_dir.resolve() not in path.parents and path != self.base_dir.resolve():
            raise ValueError("Invalid writeup path")

        content = render_writeup(
            slug=slug2,
            challenge_id=challenge_id,
            title=title,
            category=category,
            url=url,
            availability=availability,
            steps=steps,
            tools_used=tools_used,
            artifacts=artifacts,
            candidate_flags=candidate_flags,
            confidence=confidence,
            notes=notes,
        )

        self._atomic_write(path, content)
        return WriteupResult(path=path, content=content)

    def _atomic_write(self, path: Path, content: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
                f.write(content)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_path, path)
        finally:
            try:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
            except OSError:
                pass
