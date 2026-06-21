"""Shared pytest fixtures. Requires the full dependency set (sqlalchemy, fastapi)."""

import os
import tempfile

import pytest


@pytest.fixture()
def temp_db(monkeypatch):
    """Isolated SQLite DB + frame dir per test, wired through Settings."""
    tmp = tempfile.mkdtemp()
    db_path = os.path.join(tmp, "test.db")
    frame_dir = os.path.join(tmp, "frames")
    monkeypatch.setenv("ANPR_DB_PATH", db_path)
    monkeypatch.setenv("ANPR_FRAME_DIR", frame_dir)
    monkeypatch.setenv("ANPR_API_TOKEN", "test-token")
    monkeypatch.setenv("ANPR_CONFIG_STORE_PATH", os.path.join(tmp, "config.json"))

    # reset cached settings + engine
    from anpr.config import get_settings
    get_settings.cache_clear()
    from anpr.persistence.db import init_engine
    init_engine(f"sqlite:///{db_path}", create_all=True)
    yield {"db_path": db_path, "frame_dir": frame_dir, "token": "test-token"}
