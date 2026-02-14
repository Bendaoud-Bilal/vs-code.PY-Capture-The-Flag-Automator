from __future__ import annotations

from pathlib import Path

import pytest

from writeups.manager import WriteupManager, safe_slug


def test_safe_slug_basic():
    assert safe_slug("Warmup Web!!") == "warmup-web"


def test_writeup_atomic_create(tmp_path: Path):
    mgr = WriteupManager(tmp_path)
    res = mgr.create_or_update_writeup(challenge_id=1, title="Test")
    assert res.path.exists()
    txt = res.path.read_text(encoding="utf-8")
    assert "challenge_id: 1" in txt


def test_writeup_reject_path_traversal(tmp_path: Path):
    mgr = WriteupManager(tmp_path)
    with pytest.raises(ValueError):
        mgr.create_or_update_writeup(challenge_id=1, title="X", slug="..")
