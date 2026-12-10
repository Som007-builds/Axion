# utils/content_hash.py
"""Stable SHA-256 identities for ingested files and claim text."""
from __future__ import annotations

import hashlib
import threading
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path


def sha256_file(path: str | Path, chunk_size: int = 1024 * 1024) -> str:
    """Return the SHA-256 of a file's exact bytes."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_text(text: str) -> str:
    """Return the SHA-256 of UTF-8 text, used for claim identity."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ─── Per-arXiv-id ingestion locks ─────────────────────────────
# The dedupe guard is read-then-write: two workers that both read "absent"
# both proceed. A unique property constraint would reject the second Paper
# node, but the loser has already paid for extraction, so the guard is
# serialised per arXiv id instead. These locks are process-local: the default
# inline job backend runs every ingestion inside one process, so this closes
# the race there. Across processes the Neo4j constraint (paper_arxiv_id) still
# prevents a duplicate node, and only the wasted extraction remains.

_locks_guard = threading.Lock()
_id_locks: dict[str, threading.Lock] = defaultdict(threading.Lock)


@contextmanager
def arxiv_claim_lock(arxiv_id: str):
    """Hold the exclusive ingestion lock for one arXiv id."""
    with _locks_guard:
        lock = _id_locks[arxiv_id]
    with lock:
        yield
