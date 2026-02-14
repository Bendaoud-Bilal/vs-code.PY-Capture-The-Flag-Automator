from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def render_writeup(
    *,
    slug: str,
    challenge_id: int,
    title: str | None,
    category: str | None,
    url: str | None,
    availability: dict[str, Any] | None,
    steps: list[dict[str, Any]] | None,
    tools_used: list[str] | None,
    artifacts: list[dict[str, Any]] | None,
    candidate_flags: list[str] | None,
    confidence: float | None,
    notes: str | None,
) -> str:
    now = datetime.now(timezone.utc).isoformat()

    def _section(name: str, body: str) -> str:
        return f"\n## {name}\n\n{body.strip()}\n"

    meta_lines = [
        "---meta",
        f"generated_at: {now}",
        f"slug: {slug}",
        f"challenge_id: {challenge_id}",
    ]
    if title:
        meta_lines.append(f"title: {title}")
    if category:
        meta_lines.append(f"category: {category}")
    if url:
        meta_lines.append(f"url: {url}")
    meta_lines.append("---")

    out = "\n".join(meta_lines) + "\n"

    out += _section("Summary", "Auto-generated writeup (draft).")

    if steps:
        step_lines = []
        for i, s in enumerate(steps, start=1):
            step_lines.append(f"{i}. {s.get('name','step')} — {s.get('summary','')}")
        out += _section("Steps", "\n".join(step_lines))

    if tools_used:
        out += _section("Tools Used", "\n".join(f"- {t}" for t in tools_used))

    if artifacts:
        lines = []
        for a in artifacts:
            name = a.get("name") or a.get("filename") or "artifact"
            url2 = a.get("url") or ""
            sha = a.get("sha256") or ""
            lines.append(f"- {name} {url2} {sha}".strip())
        out += _section("Artifacts & Links", "\n".join(lines))

    if candidate_flags:
        out += _section("Candidate Flags", "\n".join(f"- {f}" for f in candidate_flags))

    if confidence is not None:
        out += _section("Confidence", str(confidence))

    if notes:
        out += _section("Notes", notes)

    if availability:
        out += _section("Availability Check", _pretty_kv(availability))

    return out.strip() + "\n"


def _pretty_kv(d: dict[str, Any]) -> str:
    lines = []
    for k, v in d.items():
        lines.append(f"- {k}: {v}")
    return "\n".join(lines)
