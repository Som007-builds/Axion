# utils/llm_cache.py
"""
In-process LRU cache for LLM calls.

Prevents duplicate API calls for identical prompts within a single process
lifetime (e.g. repeated contradiction checks on the same claim pair during
a batch run).

The cache is keyed by (provider, prompt_hash) so switching providers
produces independent cache entries.

Architecture note:
    Redis integration is the natural next step for cross-process / cross-worker
    caching. The interface here is designed to be drop-in replaceable:
    swap _store from an LRU dict to a Redis client without changing call sites.

Usage:
    from utils.llm_cache import get_cached, set_cached, cache_stats

    cached = get_cached(provider, prompt)
    if cached is not None:
        return cached
    result = actual_llm_call(...)
    set_cached(provider, prompt, result)
    return result
"""

from __future__ import annotations

import hashlib
import logging
import sqlite3
import threading
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)

_MAX_SIZE   = 512          # Maximum number of cached responses
_store: OrderedDict[str, str] = OrderedDict()
_lock   = threading.Lock()
_hits   = 0
_misses = 0


def _make_key(provider: str, prompt: str) -> str:
    """Deterministic cache key: provider + SHA-256 of prompt."""
    digest = hashlib.sha256(prompt.encode("utf-8", errors="replace")).hexdigest()[:32]
    return f"{provider}:{digest}"


def get_cached(provider: str, prompt: str) -> str | None:
    """
    Return cached LLM response, or None on cache miss.
    Moves the accessed entry to the end (LRU eviction order).
    """
    global _hits, _misses
    key = _make_key(provider, prompt)
    with _lock:
        if key in _store:
            _store.move_to_end(key)
            _hits += 1
            logger.debug(f"[llm_cache] HIT  {key[:20]}… (hits={_hits})")
            return _store[key]
        _misses += 1
        return None


def set_cached(provider: str, prompt: str, response: str) -> None:
    """
    Store an LLM response. Evicts the oldest entry if the cache is full.
    """
    key = _make_key(provider, prompt)
    with _lock:
        if key in _store:
            _store.move_to_end(key)
        _store[key] = response
        if len(_store) > _MAX_SIZE:
            evicted_key, _ = _store.popitem(last=False)
            logger.debug(f"[llm_cache] EVICT {evicted_key[:20]}…")


def invalidate(provider: str, prompt: str) -> bool:
    """Remove a specific entry. Returns True if it was present."""
    key = _make_key(provider, prompt)
    with _lock:
        if key in _store:
            del _store[key]
            return True
        return False


def clear() -> None:
    """Clear the entire cache (useful in tests)."""
    global _hits, _misses
    with _lock:
        _store.clear()
        _hits   = 0
        _misses = 0


# ── Content-addressed SQLite cache (Step 2, Lever 1) ─────────────────────────
# Off unless config.LLM_CACHE_SQLITE_ENABLED is true. The store is a table of
# its own in the ledger's SQLite file (beside `llm_calls`, never inside it):
# a cache entry is a response, not a billable attempt. Key = hash of
# (stage, model, prompt template version, normalised input), so a prompt edit
# or a template bump is a guaranteed miss instead of a stale answer.

_CONTENT_SCHEMA = """
CREATE TABLE IF NOT EXISTS llm_cache (
    key                TEXT PRIMARY KEY,
    stage              TEXT    NOT NULL,
    model              TEXT    NOT NULL,
    template_version   TEXT    NOT NULL,
    prompt_sha256      TEXT    NOT NULL,
    response           TEXT    NOT NULL,
    prompt_tokens      INTEGER NOT NULL DEFAULT 0,
    completion_tokens  INTEGER NOT NULL DEFAULT 0,
    created_at         TEXT    NOT NULL
);
"""

_content_initialised: set[str] = set()


def normalise_prompt(prompt: str) -> str:
    """Collapse whitespace so formatting-only edits do not change the key."""
    return " ".join(prompt.split())


def content_key(stage: str, model: str, template_version: str, prompt: str) -> str:
    """Deterministic cache key over exactly the inputs that define an answer."""
    material = "\x1f".join(
        [stage or "", model or "", template_version or "", normalise_prompt(prompt)]
    )
    return hashlib.sha256(material.encode("utf-8", errors="replace")).hexdigest()




def _content_path(path: Path | None = None) -> Path:
    """The ledger SQLite file: the cache lives beside it, not inside a row."""
    if path is not None:
        return Path(path)
    from utils import cost_ledger

    return cost_ledger.db_path()


def _content_connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def _ensure_content_table(conn: sqlite3.Connection, key: str) -> None:
    if key in _content_initialised:
        return
    conn.execute(_CONTENT_SCHEMA)
    conn.commit()
    _content_initialised.add(key)


def get_content_cached(
    stage: str,
    model: str,
    template_version: str,
    prompt: str,
    path: Path | None = None,
) -> dict | None:
    """Return the stored row for this exact key, or None on a miss."""
    target = _content_path(path)
    key = content_key(stage, model, template_version, prompt)
    conn = _content_connect(target)
    try:
        _ensure_content_table(conn, str(target))
        row = conn.execute(
            "SELECT key, stage, model, template_version, response, "
            "prompt_tokens, completion_tokens, created_at "
            "FROM llm_cache WHERE key = ?",
            (key,),
        ).fetchone()
    finally:
        conn.close()
    return dict(row) if row is not None else None




def set_content_cached(
    stage: str,
    model: str,
    template_version: str,
    prompt: str,
    response: str,
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
    path: Path | None = None,
) -> None:
    """Store one successful response under its content key (idempotent)."""
    target = _content_path(path)
    key = content_key(stage, model, template_version, prompt)
    digest = hashlib.sha256(prompt.encode("utf-8", errors="replace")).hexdigest()
    conn = _content_connect(target)
    try:
        _ensure_content_table(conn, str(target))
        conn.execute(
            "INSERT INTO llm_cache (key, stage, model, template_version, "
            "prompt_sha256, response, prompt_tokens, completion_tokens, "
            "created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT (key) DO UPDATE SET response = excluded.response, "
            "prompt_tokens = excluded.prompt_tokens, "
            "completion_tokens = excluded.completion_tokens",
            (
                key, stage, model, template_version, digest, response,
                int(prompt_tokens or 0),
                int(completion_tokens or 0),
                datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def content_cache_stats(path: Path | None = None) -> dict:
    """Row count per stage, for reporting why a pass was cheap."""
    target = _content_path(path)
    conn = _content_connect(target)
    try:
        _ensure_content_table(conn, str(target))
        rows = conn.execute(
            "SELECT stage, COUNT(*) AS entries FROM llm_cache GROUP BY stage"
        ).fetchall()
    finally:
        conn.close()
    return {row["stage"]: row["entries"] for row in rows}


def clear_content(path: Path | None = None) -> int:
    """Delete every cached entry (tests, throwaway runs). Returns rows removed."""
    target = _content_path(path)
    conn = _content_connect(target)
    try:
        _ensure_content_table(conn, str(target))
        cur = conn.execute("DELETE FROM llm_cache")
        conn.commit()
        return int(cur.rowcount or 0)
    finally:
        conn.close()


def cache_stats() -> dict:
    """Return cache statistics for the metrics endpoint."""
    with _lock:
        total = _hits + _misses
        hit_rate = (_hits / total) if total > 0 else 0.0
        return {
            "size":     len(_store),
            "max_size": _MAX_SIZE,
            "hits":     _hits,
            "misses":   _misses,
            "hit_rate": round(hit_rate, 4),
        }
