# utils/graph_revision.py
"""Durable corpus revision and identity for Q&A cache keys.

The revision is the invalidation signal for cached research answers: it moves
only when an ingestion run actually inserts claims. It lives in the same
SQLite ledger file as the content cache (``LLM_COST_DB``), which is why the
cache and the counter survive restarts together without adding a Neo4j write
or read to every question. ``corpus_identity`` distinguishes isolated corpora
that share that file.
"""
from __future__ import annotations

import os
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

from utils.content_hash import sha256_text

_REVISION_KEY = "graph_revision"
_write_lock = threading.Lock()

_SCHEMA = """
CREATE TABLE IF NOT EXISTS graph_meta (
    key        TEXT PRIMARY KEY,
    value      TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


def _path(path: Path | None = None) -> Path:
    if path is not None:
        return Path(path)
    from utils import cost_ledger

    return cost_ledger.db_path()


def _connect(path: Path | None = None) -> sqlite3.Connection:
    target = _path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(_SCHEMA)
    conn.commit()
    return conn


def current(path: Path | None = None) -> int:
    """Current durable revision; 0 for a corpus that has no claims yet."""
    conn = _connect(path)
    try:
        row = conn.execute(
            "SELECT value FROM graph_meta WHERE key = ?", (_REVISION_KEY,)
        ).fetchone()
        return int(row["value"]) if row is not None else 0
    finally:
        conn.close()


def bump(path: Path | None = None, by: int = 1) -> int:
    """Atomically increment the revision and return the new value."""
    if by < 1:
        raise ValueError("revision increment must be positive")
    target = _path(path)
    with _write_lock:
        conn = _connect(target)
        try:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute(
                "SELECT value FROM graph_meta WHERE key = ?", (_REVISION_KEY,)
            ).fetchone()
            revision = (int(row["value"]) if row is not None else 0) + by
            conn.execute(
                "INSERT INTO graph_meta (key, value, updated_at) "
                "VALUES (?, ?, ?) ON CONFLICT (key) DO UPDATE SET "
                "value = excluded.value, updated_at = excluded.updated_at",
                (
                    _REVISION_KEY,
                    str(revision),
                    datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                ),
            )
            conn.commit()
            return revision
        finally:
            conn.close()


def corpus_identity() -> str:
    """Stable hash of the configured graph/vector corpus, not its contents."""
    from config import CHROMA_DIR, CHROMA_PREFIX, NEO4J_DATABASE

    material = "\x1f".join([
        NEO4J_DATABASE or "default",
        os.path.normcase(str(Path(CHROMA_DIR).resolve())),
        CHROMA_PREFIX or "",
    ])
    return sha256_text(material)
