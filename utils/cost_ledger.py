# utils/cost_ledger.py
"""
Cost ledger for AXION — the measurement layer for True V2.

Design constraints (Step 1):

* **Measure only.** Nothing here changes routing, prompts, ingestion, or any
  agent behaviour. ``record_llm_call`` is called from one place in the router
  (``llm.call_llm``) and cannot raise into the caller: a ledger failure logs and
  returns ``None`` so an LLM call never fails because accounting did.
* **List price, not feelings.** ``cost_usd`` is always computed from the
  verified price table (``utils/price_table_seed.py``) as list price per million
  tokens. A free-tier call still records its list-price cost, and the real spend
  lives in a separate nullable column (``spend_usd``) that is only ever written
  when someone measures it.
* **No number without a run.** Every row carries the ``run_id`` of the pass that
  produced it (one full corpus pass = one ``run_id``). Rows written outside a
  scoped run get ``run_id = NULL`` and are never mixed into a report.

Schema
------
``price_table`` — one row per (provider, model, tier) with source + checked date.
``llm_calls``   — one row per billable attempt the router makes, i.e. exactly the
                  points where the router already records a metrics call:
                  a call that succeeded, or a provider attempt that failed for
                  good. A retried attempt that later succeeds is not a separate
                  row, which keeps ledger rows aligned with
                  ``utils.metrics.metrics.llm_calls_total``.

Escalation
----------
``parent_call_id`` points at the attempt that caused this one: either the
upstream-provider failure that forced a transport fallback (Groq → Gemini) or
the primary attempt whose output tripped a stage's deterministic escalation
trigger (Step 2, Lever 4). ``escalation_reason`` is a machine-readable trigger
code and is set only on rows that belong to a stage-level model escalation, so
the two cases stay distinguishable in a report. The model-escalation rate is
``e = escalated / primary calls``, with cache hits excluded from both sides.

Coverage scope
--------------
The ledger sees the *router*. ``eval/judge_ablation.py`` calls the Groq and
Gemini SDKs directly (by design: the ablation is single-attempt, no retry, no
fallback) and is therefore **invisible** to this ledger. Those two call sites are
declared in ``COVERAGE_EXCLUSIONS`` and excluded from any "100% of calls" claim;
no eval run may be counted as covered.
"""

from __future__ import annotations

import logging
import os
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

logger = logging.getLogger(__name__)

# ── Frozen, restore-verified V1 baseline (Step 0, CLOSED) ────────────────────
# Do NOT use the retired "48 papers / 2,389 claims" figures anywhere in V2 work.
BASELINE = {
    "papers": 52,
    "claims": 2451,
    "gaps": 18,
    "relationships": 2900,
    "dump_sha256": (
        "e970f9ff7d4c626ee91a347801da68c01a446435c6acfbc0a1782bf6b78cfe86"
    ),
}

# Printed by every cost_report output so no figure can be read without the
# corpus it was measured on.
CORPUS_LINE = f"{BASELINE['papers']} papers / {BASELINE['claims']:,} claims"

# Canonical stage order for reports (matches the 10 production call sites).
STAGES = (
    "extraction",
    "check_pair",
    "gap_finder",
    "planner",
    "reflector",
    "synthesizer",
    "temporal",
    "experiment_recommender",
)

# Call sites that reach a provider without passing through llm.call_llm().
# Declared, not ignored: any coverage claim is scoped to the router.
COVERAGE_EXCLUSIONS = (
    {
        "call_site": "eval.judge_ablation.call_provider",
        "providers": ("groq", "gemini"),
        "count": 2,
        "reason": (
            "judge_ablation.py calls the Groq/Gemini SDKs directly so the "
            "ablation stays single-attempt with no retry or fallback. It is a "
            "research harness, not a production path, and is excluded from "
            "the router-coverage claim."
        ),
    },
)

# ── Stage / call-site resolution ─────────────────────────────────────────────
# The router knows the `context` tag its caller passed. That tag is enough for
# 8 of the 10 production sites; the two that pass no context (contradiction
# check_pair and experiment_recommender.design_experiment) are identified from
# the calling module, so no agent code has to change to be measurable.
_CONTEXT_MAP: dict[str, tuple[str, str]] = {
    "planner": ("planner", "planner"),
    "reflector": ("reflector", "reflector"),
    "synthesizer": ("synthesizer", "synthesizer"),
    "gap_finder.future_work": ("gap_finder", "gap_finder.future_work"),
    "gap_finder.cluster": ("gap_finder", "gap_finder.cluster"),
    "temporal.evolution": ("temporal", "temporal.evolution"),
    "temporal.timeline": ("temporal", "temporal.timeline"),
}

_CALLER_MAP: dict[str, tuple[str, str]] = {
    "agents.contradiction": ("check_pair", "check_pair"),
    "agents.experiment_recommender": (
        "experiment_recommender",
        "experiment_recommender.design_experiment",
    ),
}


def resolve_stage_call_site(
    context: str | None, caller_module: str | None
) -> tuple[str, str]:
    """Map a router ``context`` tag (or caller module) to (stage, call_site)."""
    tag = (context or "").strip()
    if tag.startswith("reader.") or tag == "reader":
        return "extraction", "reader.extract"
    if tag in _CONTEXT_MAP:
        return _CONTEXT_MAP[tag]
    if "." in tag:
        # Unknown dotted tag: keep the family as the stage rather than dropping
        # the call into "unknown", and keep the tag as the call site.
        return tag.split(".")[0], tag
    if tag:
        return tag, tag
    if caller_module in _CALLER_MAP:
        return _CALLER_MAP[caller_module]
    return "unknown", (caller_module or "unknown")


# ── DB location ──────────────────────────────────────────────────────────────

_DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "db" / "llm_cost.db"

_write_lock = threading.Lock()
_initialised_paths: set[str] = set()
_stats = {"rows": 0, "errors": 0, "unpriced": 0}


def db_path() -> Path:
    """Ledger file. ``LLM_COST_DB`` overrides it (tests, throwaway runs)."""
    override = os.getenv("LLM_COST_DB", "").strip()
    return Path(override) if override else _DEFAULT_DB


def _connect(path: Path | None = None) -> sqlite3.Connection:
    target = path or db_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


_SCHEMA = """
CREATE TABLE IF NOT EXISTS price_table (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    provider                TEXT    NOT NULL,
    model                   TEXT    NOT NULL,
    tier                    INTEGER NOT NULL DEFAULT 1,
    max_prompt_tokens       INTEGER,            -- inclusive bound; NULL = unbounded
    input_usd_per_mtok      REAL    NOT NULL,
    output_usd_per_mtok     REAL    NOT NULL,
    cached_input_usd_per_mtok REAL,
    source                  TEXT    NOT NULL,
    checked_date            TEXT    NOT NULL,
    note                    TEXT,
    UNIQUE (provider, model, tier)
);

CREATE TABLE IF NOT EXISTS llm_calls (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    ts                TEXT    NOT NULL,
    run_id            TEXT,
    request_id        TEXT,   -- API/job request that caused this row
    actor_id          TEXT,   -- authenticated user or per-request session
    stage             TEXT    NOT NULL,
    call_site         TEXT    NOT NULL,
    provider          TEXT    NOT NULL,
    model             TEXT    NOT NULL,
    tier              INTEGER NOT NULL DEFAULT 1,
    prompt_tokens     INTEGER DEFAULT 0,
    completion_tokens INTEGER DEFAULT 0,
    cached_tokens     INTEGER DEFAULT 0,
    cost_usd          REAL,                      -- LIST price, always computed
    spend_usd         REAL,                      -- real spend; NULL = not measured
    paper_id          TEXT,
    item_id           TEXT, -- resume identity for stages measured per item
    batch_id          TEXT, -- shared id for a coalesced (concurrent) run
    parent_call_id    INTEGER REFERENCES llm_calls(id),
    escalation_reason TEXT,   -- trigger code; NULL = not a model escalation
    verdict           TEXT,   -- check_pair status attached after parsing
    latency_ms        REAL,
    ok                INTEGER NOT NULL DEFAULT 1,
    cache_hit         INTEGER NOT NULL DEFAULT 0, -- 1 = served from llm_cache, cost 0
    error             TEXT
);

CREATE INDEX IF NOT EXISTS idx_llm_calls_run_stage ON llm_calls (run_id, stage);
CREATE INDEX IF NOT EXISTS idx_llm_calls_paper     ON llm_calls (paper_id);

CREATE TABLE IF NOT EXISTS ledger_meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


def _ensure_columns(conn: sqlite3.Connection) -> None:
    """Additive upgrades so a ledger written by an older build keeps working.

    ``CREATE TABLE IF NOT EXISTS`` never adds a column to an existing table, so
    every column later code selects must be added here. Indexes over those
    columns are created here too, after the column is guaranteed to exist.
    """
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(llm_calls)")}
    if "request_id" not in columns:
        conn.execute("ALTER TABLE llm_calls ADD COLUMN request_id TEXT")
    if "actor_id" not in columns:
        conn.execute("ALTER TABLE llm_calls ADD COLUMN actor_id TEXT")
    if "item_id" not in columns:
        conn.execute("ALTER TABLE llm_calls ADD COLUMN item_id TEXT")
    if "cache_hit" not in columns:
        conn.execute(
            "ALTER TABLE llm_calls ADD COLUMN cache_hit INTEGER NOT NULL DEFAULT 0"
        )
    if "batch_id" not in columns:
        conn.execute("ALTER TABLE llm_calls ADD COLUMN batch_id TEXT")
    if "escalation_reason" not in columns:
        conn.execute("ALTER TABLE llm_calls ADD COLUMN escalation_reason TEXT")
    if "verdict" not in columns:
        conn.execute("ALTER TABLE llm_calls ADD COLUMN verdict TEXT")
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_llm_calls_run_item "
        "ON llm_calls (run_id, stage, item_id, ok)"
    )


def init_db(path: Path | None = None, *, reseed: bool = False) -> Path:
    """Create the schema and seed the verified price rows. Idempotent."""
    target = path or db_path()
    key = str(target)
    from utils import price_table_seed as seed

    with _write_lock:
        if key in _initialised_paths and not reseed:
            return target

        conn = _connect(target)
        try:
            conn.executescript(_SCHEMA)
            _ensure_columns(conn)
            row = conn.execute(
                "SELECT value FROM ledger_meta WHERE key = 'seed_version'"
            ).fetchone()
            seeded = row["value"] if row else None

            if reseed or seeded != seed.SEED_VERSION:
                for price in seed.PRICE_ROWS:
                    conn.execute(
                        """
                        INSERT INTO price_table (
                            provider, model, tier, max_prompt_tokens,
                            input_usd_per_mtok, output_usd_per_mtok,
                            cached_input_usd_per_mtok, source, checked_date, note
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT (provider, model, tier) DO UPDATE SET
                            max_prompt_tokens = excluded.max_prompt_tokens,
                            input_usd_per_mtok = excluded.input_usd_per_mtok,
                            output_usd_per_mtok = excluded.output_usd_per_mtok,
                            cached_input_usd_per_mtok = excluded.cached_input_usd_per_mtok,
                            source = excluded.source,
                            checked_date = excluded.checked_date,
                            note = excluded.note
                        """,
                        (
                            price["provider"],
                            price["model"],
                            price["tier"],
                            price["max_prompt_tokens"],
                            price["input_usd_per_mtok"],
                            price["output_usd_per_mtok"],
                            price["cached_input_usd_per_mtok"],
                            price["source"],
                            price["checked_date"],
                            price.get("note"),
                        ),
                    )
                conn.execute(
                    "INSERT INTO ledger_meta (key, value) VALUES ('seed_version', ?) "
                    "ON CONFLICT (key) DO UPDATE SET value = excluded.value",
                    (seed.SEED_VERSION,),
                )
                conn.commit()
        finally:
            conn.close()

        _initialised_paths.add(key)
    return target


# ── Run / paper / parent scope ───────────────────────────────────────────────
# A row belongs to the pass that produced it. The scope is a contextvar so
# concurrent callers cannot leak each other's attribution.

_run_id: ContextVar[str | None] = ContextVar("axion_run_id", default=None)
_request_id: ContextVar[str | None] = ContextVar("axion_request_id", default=None)
_actor_id: ContextVar[str | None] = ContextVar("axion_actor_id", default=None)
_paper_id: ContextVar[str | None] = ContextVar("axion_paper_id", default=None)
_item_id: ContextVar[str | None] = ContextVar("axion_item_id", default=None)
_batch_id: ContextVar[str | None] = ContextVar("axion_batch_id", default=None)
_parent_call_id: ContextVar[int | None] = ContextVar(
    "axion_parent_call_id", default=None
)
_stage: ContextVar[str | None] = ContextVar("axion_stage_hint", default=None)


def new_run_id(label: str = "run") -> str:
    """Fresh run id: sortable timestamp + label + short random suffix."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{label}-{uuid.uuid4().hex[:6]}"


def new_batch_id(label: str = "batch") -> str:
    """Fresh batch id shared by every row of one coalesced (concurrent) run."""
    return new_run_id(f"{label}-batch")


def current_run_id() -> str | None:
    return _run_id.get()


def current_request_id() -> str | None:
    return _request_id.get()


def current_actor_id() -> str | None:
    return _actor_id.get()


def current_paper_id() -> str | None:
    return _paper_id.get()


def set_run_id(run_id: str | None) -> None:
    _run_id.set(run_id)


@contextmanager
def run_scope(run_id: str) -> Iterator[str]:
    token = _run_id.set(run_id)
    try:
        yield run_id
    finally:
        _run_id.reset(token)


@contextmanager
def request_scope(request_id: str | None) -> Iterator[str | None]:
    """Attribute rows to the API/job request that caused them.

    This is deliberately separate from ``run_scope``: a request id identifies
    the caller-visible submission, while a run id may span several requests in
    a batch or cost pass. Rows written outside any request keep it NULL.
    """
    token = _request_id.set(request_id)
    try:
        yield request_id
    finally:
        _request_id.reset(token)


@contextmanager
def actor_scope(actor_id: str | None) -> Iterator[str | None]:
    """Attribute rows to the authenticated user or per-request session.

    Step 8 will supply a real per-user identity here. Until then the API
    boundary passes a generated session id; CLI and test rows stay NULL.
    """
    token = _actor_id.set(actor_id)
    try:
        yield actor_id
    finally:
        _actor_id.reset(token)


@contextmanager
def paper_scope(paper_id: str | None) -> Iterator[str | None]:
    token = _paper_id.set(paper_id)
    try:
        yield paper_id
    finally:
        _paper_id.reset(token)


def current_item_id() -> str | None:
    """Identity of the item being measured (e.g. a contradiction id)."""
    return _item_id.get()


def current_batch_id() -> str | None:
    """Shared id of the coalesced batch currently being measured."""
    return _batch_id.get()


@contextmanager
def item_scope(item_id: str | None) -> Iterator[str | None]:
    """Attribute rows written in this block to one measurable item.

    Per-item stages resume on this value, so it has to be set around the
    production call, not around the ledger write alone.
    """
    token = _item_id.set(item_id)
    try:
        yield item_id
    finally:
        _item_id.reset(token)


@contextmanager
def batch_scope(batch_id: str | None) -> Iterator[str | None]:
    """Attribute rows written in this block to one coalesced batch.

    Set inside each worker so every row of a concurrent run shares one batch
    id without the main thread's context leaking into sibling workers.
    """
    token = _batch_id.set(batch_id)
    try:
        yield batch_id
    finally:
        _batch_id.reset(token)


@contextmanager
def parent_call_scope(parent_call_id: int | None) -> Iterator[int | None]:
    token = _parent_call_id.set(parent_call_id)
    try:
        yield parent_call_id
    finally:
        _parent_call_id.reset(token)


# ── Pricing ──────────────────────────────────────────────────────────────────

def lookup_price(
    provider: str, model: str, prompt_tokens: int, path: Path | None = None
) -> sqlite3.Row | None:
    """
    Return the price row that applies to this call.

    Tier is chosen from the prompt length, never assumed: the first row whose
    ``max_prompt_tokens`` is NULL or ≥ prompt length wins, lowest tier first.
    """
    init_db(path)
    conn = _connect(path)
    try:
        rows = conn.execute(
            "SELECT * FROM price_table WHERE provider = ? AND model = ? "
            "ORDER BY tier ASC",
            (provider, model),
        ).fetchall()
    finally:
        conn.close()

    for row in rows:
        bound = row["max_prompt_tokens"]
        if bound is None or int(prompt_tokens or 0) <= int(bound):
            return row
    return None


def compute_cost(
    price_row: sqlite3.Row | dict | None,
    prompt_tokens: int,
    completion_tokens: int,
    cached_tokens: int = 0,
) -> float | None:
    """List-price cost in USD. ``None`` when there is no verified price row."""
    if price_row is None:
        return None

    get = price_row.__getitem__ if isinstance(price_row, sqlite3.Row) else price_row.get
    input_rate = float(get("input_usd_per_mtok") or 0.0)
    output_rate = float(get("output_usd_per_mtok") or 0.0)
    cached_rate = get("cached_input_usd_per_mtok")
    cached_rate = input_rate if cached_rate is None else float(cached_rate)

    prompt = max(int(prompt_tokens or 0), 0)
    cached = min(max(int(cached_tokens or 0), 0), prompt)
    uncached = prompt - cached
    completion = max(int(completion_tokens or 0), 0)

    return (
        uncached * input_rate
        + cached * cached_rate
        + completion * output_rate
    ) / 1_000_000.0


def price_checked_dates(path: Path | None = None) -> list[tuple[str, str, str, str]]:
    """(provider, model, checked_date, source) for every seeded price row."""
    init_db(path)
    conn = _connect(path)
    try:
        rows = conn.execute(
            "SELECT provider, model, checked_date, source FROM price_table "
            "ORDER BY provider, model, tier"
        ).fetchall()
    finally:
        conn.close()
    return [
        (r["provider"], r["model"], r["checked_date"], r["source"]) for r in rows
    ]


def price_rows_summary(
    path: Path | None = None,
) -> list[tuple[str, str, int, str, str]]:
    """(provider, model, tier, checked_date, source) for every seeded price row."""
    init_db(path)
    conn = _connect(path)
    try:
        rows = conn.execute(
            "SELECT provider, model, tier, checked_date, source FROM price_table "
            "ORDER BY provider, model, tier"
        ).fetchall()
    finally:
        conn.close()
    return [
        (r["provider"], r["model"], int(r["tier"]), r["checked_date"], r["source"])
        for r in rows
    ]


# ── Recording ────────────────────────────────────────────────────────────────

def _normalise_usage(usage: dict | None) -> tuple[int, int, int]:
    def as_int(value: Any) -> int:
        try:
            return max(int(value or 0), 0)
        except (TypeError, ValueError):
            return 0

    if not usage:
        return 0, 0, 0
    return (
        as_int(usage.get("prompt_tokens")),
        as_int(usage.get("completion_tokens")),
        as_int(usage.get("cached_tokens")),
    )


def record_llm_call(
    *,
    provider: str,
    model: str,
    usage: dict | None,
    latency_ms: float | None,
    context: str | None = None,
    caller_module: str | None = None,
    ok: bool = True,
    error: str | None = None,
    parent_call_id: int | None = None,
    escalation_reason: str | None = None,
    run_id: str | None = None,
    request_id: str | None = None,
    actor_id: str | None = None,
    paper_id: str | None = None,
    item_id: str | None = None,
    batch_id: str | None = None,
    cache_hit: bool = False,
    verdict: str | None = None,
    path: Path | None = None,
) -> int | None:
    """
    Write one ledger row for one billable router attempt.

    A ``cache_hit=True`` row is not a provider call: it records the tokens the
    call *would* have spent, with ``cost_usd`` forced to 0 — saved, not spent.
    ``batch_id`` groups the rows of one coalesced (concurrent) run; it is taken
    from the active batch scope when omitted. ``escalation_reason`` is set only
    on a stage-level model escalation (a deterministic trigger code), never on
    an ordinary transport fallback.

    Returns the row id (so a later fallback can point at it), or ``None`` when
    the row could not be written. Never raises: accounting must not be able to
    break an LLM call.
    """
    try:
        stage, call_site = resolve_stage_call_site(context, caller_module)
        prompt_tokens, completion_tokens, cached_tokens = _normalise_usage(usage)

        price_row = lookup_price(provider, model, prompt_tokens, path)
        tier = int(price_row["tier"]) if price_row is not None else 1
        if cache_hit:
            cost = 0.0  # hit: the would-have-been tokens were saved, not spent
        elif ok:
            cost = compute_cost(
                price_row, prompt_tokens, completion_tokens, cached_tokens
            )
        else:
            cost = 0.0  # a failed attempt consumed no billable tokens

        note = error
        if price_row is None:
            _stats["unpriced"] += 1
            missing = f"price_missing: no verified price row for {provider}/{model}"
            note = f"{note}; {missing}" if note else missing
            logger.warning(
                f"[cost_ledger] {missing} — call recorded with cost_usd = NULL "
                f"so it cannot be read as free."
            )

        init_db(path)
        conn = _connect(path)
        with _write_lock:
            cur = conn.execute(
                """
                INSERT INTO llm_calls (
                    ts, run_id, request_id, actor_id, stage, call_site, provider,
                    model, tier, prompt_tokens, completion_tokens, cached_tokens,
                    cost_usd, spend_usd, paper_id, item_id, batch_id, parent_call_id,
                    escalation_reason, verdict, latency_ms, ok, cache_hit, error
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
                    run_id if run_id is not None else current_run_id(),
                    request_id if request_id is not None else current_request_id(),
                    actor_id if actor_id is not None else current_actor_id(),
                    stage,
                    call_site,
                    provider,
                    model,
                    tier,
                    prompt_tokens,
                    completion_tokens,
                    cached_tokens,
                    cost,
                    None,  # spend_usd: real spend is measured separately, if ever
                    paper_id if paper_id is not None else current_paper_id(),
                    item_id if item_id is not None else current_item_id(),
                    batch_id if batch_id is not None else current_batch_id(),
                    parent_call_id if parent_call_id is not None else _parent_call_id.get(),
                    escalation_reason,
                    verdict,
                    float(latency_ms) if latency_ms is not None else None,
                    1 if ok else 0,
                    1 if cache_hit else 0,
                    note,
                ),
            )
            conn.commit()
            row_id = int(cur.lastrowid or 0)
            conn.close()

        _stats["rows"] += 1
        return row_id
    except Exception as exc:  # noqa: BLE001 - accounting must never break a call
        _stats["errors"] += 1
        logger.error(f"[cost_ledger] failed to record call: {exc}")
        return None


def record_verdict(
    status: str | None,
    *,
    stage: str = "check_pair",
    run_id: str | None = None,
    item_id: str | None = None,
    path: Path | None = None,
) -> int:
    """Attach a parsed verdict/status to the judge rows of one item.

    ``call_llm`` records a row before the caller can parse the answer, so the
    status is only known afterwards. This updates every successful
    (``ok=1``) row already written for ``(run_id, stage, item_id)`` that does
    not yet have a verdict. A provider-failed row (``ok=0``) returned no
    verdict and is deliberately left NULL. Returns the number of rows updated;
    no-ops outside a run/item scope and never raises.
    """
    if not status:
        return 0
    try:
        run = run_id if run_id is not None else current_run_id()
        item = item_id if item_id is not None else current_item_id()
        if not run or not item:
            return 0
        init_db(path)
        conn = _connect(path)
        with _write_lock:
            cur = conn.execute(
                "UPDATE llm_calls SET verdict = ? "
                "WHERE run_id = ? AND stage = ? AND item_id = ? "
                "AND ok = 1 AND verdict IS NULL",
                (str(status), run, stage, item),
            )
            conn.commit()
            updated = int(cur.rowcount or 0)
            conn.close()
        return updated
    except Exception as exc:  # noqa: BLE001 - accounting must never break a call
        _stats["errors"] += 1
        logger.error(f"[cost_ledger] failed to record verdict: {exc}")
        return 0


def ledger_stats() -> dict:
    """Process-local counters for the hook (rows written, errors, unpriced)."""
    return dict(_stats)


# ── Reporting ────────────────────────────────────────────────────────────────

def run_ids(path: Path | None = None) -> list[str]:
    init_db(path)
    conn = _connect(path)
    try:
        rows = conn.execute(
            "SELECT run_id, COUNT(*) AS n FROM llm_calls "
            "WHERE run_id IS NOT NULL GROUP BY run_id ORDER BY MAX(ts) DESC"
        ).fetchall()
    finally:
        conn.close()
    return [r["run_id"] for r in rows]


def latest_run_id(path: Path | None = None) -> str | None:
    ids = run_ids(path)
    return ids[0] if ids else None


def _rows(run_id: str, path: Path | None = None) -> list[sqlite3.Row]:
    init_db(path)
    conn = _connect(path)
    try:
        return conn.execute(
            "SELECT * FROM llm_calls WHERE run_id = ? ORDER BY id ASC", (run_id,)
        ).fetchall()
    finally:
        conn.close()


def by_stage(run_id: str, path: Path | None = None) -> list[dict]:
    """Calls, tokens in/out, list-price cost per stage."""
    init_db(path)
    conn = _connect(path)
    try:
        rows = conn.execute(
            """
            SELECT stage,
                   COUNT(*)                        AS calls,
                   SUM(ok)                         AS ok_calls,
                   COALESCE(SUM(prompt_tokens), 0)     AS prompt_tokens,
                   COALESCE(SUM(completion_tokens), 0) AS completion_tokens,
                   COALESCE(SUM(cached_tokens), 0)     AS cached_tokens,
                   COALESCE(SUM(cost_usd), 0.0)        AS cost_usd,
                   COALESCE(SUM(cache_hit), 0)         AS cache_hits,
                   SUM(CASE WHEN cost_usd IS NULL THEN 1 ELSE 0 END) AS unpriced,
                   MIN(ts) AS first_ts, MAX(ts) AS last_ts
            FROM llm_calls WHERE run_id = ?
            GROUP BY stage
            """,
            (run_id,),
        ).fetchall()
    finally:
        conn.close()

    order = {name: i for i, name in enumerate(STAGES)}
    out = [dict(r) for r in rows]
    out.sort(key=lambda r: order.get(r["stage"], 99))
    return out


def cache_hit_rows(run_id: str, path: Path | None = None) -> list[dict]:
    """Rows served from the content cache: cost 0, tokens saved not spent."""
    init_db(path)
    conn = _connect(path)
    try:
        rows = conn.execute(
            "SELECT stage, provider, model, prompt_tokens, completion_tokens, "
            "cost_usd FROM llm_calls WHERE run_id = ? AND cache_hit = 1",
            (run_id,),
        ).fetchall()
    finally:
        conn.close()
    return [dict(r) for r in rows]


def by_paper(run_id: str, path: Path | None = None) -> list[dict]:
    """Cost per paper (rows with a paper_id) plus a non-paper bucket."""
    init_db(path)
    conn = _connect(path)
    try:
        rows = conn.execute(
            """
            SELECT paper_id,
                   COUNT(*)                        AS calls,
                   COALESCE(SUM(prompt_tokens), 0)     AS prompt_tokens,
                   COALESCE(SUM(completion_tokens), 0) AS completion_tokens,
                   COALESCE(SUM(cost_usd), 0.0)        AS cost_usd
            FROM llm_calls WHERE run_id = ?
            GROUP BY paper_id ORDER BY cost_usd DESC
            """,
            (run_id,),
        ).fetchall()
    finally:
        conn.close()
    return [dict(r) for r in rows]


def by_model(run_id: str, path: Path | None = None) -> list[dict]:
    """Cost split by provider / model / tier."""
    init_db(path)
    conn = _connect(path)
    try:
        rows = conn.execute(
            """
            SELECT provider, model, tier,
                   COUNT(*)                            AS calls,
                   COALESCE(SUM(prompt_tokens), 0)     AS prompt_tokens,
                   COALESCE(SUM(completion_tokens), 0) AS completion_tokens,
                   COALESCE(SUM(cached_tokens), 0)     AS cached_tokens,
                   COALESCE(SUM(cost_usd), 0.0)        AS cost_usd,
                   SUM(CASE WHEN cost_usd IS NULL THEN 1 ELSE 0 END) AS unpriced
            FROM llm_calls WHERE run_id = ?
            GROUP BY provider, model, tier
            ORDER BY cost_usd DESC
            """,
            (run_id,),
        ).fetchall()
    finally:
        conn.close()
    return [dict(r) for r in rows]


def escalations(run_id: str, path: Path | None = None) -> list[dict]:
    """Per-stage chained-attempt and model-escalation rates.

    ``rate`` keeps the Step 1 meaning: every chained attempt (a row with a
    parent_call_id, e.g. a Groq → Gemini transport fallback) over all rows.
    ``e`` is the Step 2 model-escalation rate: rows carrying a
    ``escalation_reason`` and a successful output over primary calls
    (non-cache rows that are not themselves escalations). Cache hits are
    excluded from both sides of ``e``; a cache hit is not a billable primary
    call and cannot be escalated, because trigger-failing responses are never
    cached. ``escalation_failures`` counts escalated attempts that did not
    produce a response, so a failed escalation is visible without inflating e.
    """
    init_db(path)
    conn = _connect(path)
    try:
        rows = conn.execute(
            """
            SELECT stage,
                   COUNT(*) AS calls,
                   SUM(CASE WHEN parent_call_id IS NOT NULL THEN 1 ELSE 0 END)
                       AS escalated,
                   COALESCE(SUM(cache_hit), 0) AS cache_hits,
                   SUM(CASE WHEN escalation_reason IS NOT NULL AND ok = 1
                             AND cache_hit = 0 THEN 1 ELSE 0 END)
                       AS model_escalations,
                   SUM(CASE WHEN escalation_reason IS NOT NULL AND ok = 0
                             AND cache_hit = 0 THEN 1 ELSE 0 END)
                       AS escalation_failures,
                   SUM(CASE WHEN escalation_reason IS NULL AND cache_hit = 0
                             THEN 1 ELSE 0 END) AS primary_calls
            FROM llm_calls WHERE run_id = ?
            GROUP BY stage
            """,
            (run_id,),
        ).fetchall()
    finally:
        conn.close()

    order = {name: i for i, name in enumerate(STAGES)}
    out = []
    for r in rows:
        calls = int(r["calls"] or 0)
        escalated = int(r["escalated"] or 0)
        cache_hits = int(r["cache_hits"] or 0)
        model_escalations = int(r["model_escalations"] or 0)
        escalation_failures = int(r["escalation_failures"] or 0)
        primary_calls = int(r["primary_calls"] or 0)
        out.append(
            {
                "stage": r["stage"],
                "calls": calls,
                "escalated": escalated,
                "rate": (escalated / calls) if calls else 0.0,
                "cache_hits": cache_hits,
                "model_escalations": model_escalations,
                "escalation_failures": escalation_failures,
                "primary_calls": primary_calls,
                "e": (model_escalations / primary_calls) if primary_calls else 0.0,
            }
        )
    out.sort(key=lambda r: order.get(r["stage"], 99))
    return out


def run_totals(run_id: str, path: Path | None = None) -> dict:
    """One-row summary of a run, including data-quality flags."""
    init_db(path)
    conn = _connect(path)
    try:
        row = conn.execute(
            """
            SELECT COUNT(*)                                AS calls,
                   SUM(ok)                                 AS ok_calls,
                   SUM(CASE WHEN ok = 0 THEN 1 ELSE 0 END) AS failed_calls,
                   COALESCE(SUM(prompt_tokens), 0)         AS prompt_tokens,
                   COALESCE(SUM(completion_tokens), 0)     AS completion_tokens,
                   COALESCE(SUM(cached_tokens), 0)         AS cached_tokens,
                   COALESCE(SUM(cost_usd), 0.0)            AS cost_usd,
                   COALESCE(SUM(cache_hit), 0)             AS cache_hits,
                   SUM(CASE WHEN cost_usd IS NULL THEN 1 ELSE 0 END) AS unpriced,
                   SUM(CASE WHEN parent_call_id IS NOT NULL THEN 1 ELSE 0 END)
                                                           AS escalated,
                   SUM(CASE WHEN escalation_reason IS NOT NULL AND ok = 1
                             AND cache_hit = 0 THEN 1 ELSE 0 END)
                                                           AS model_escalations,
                   SUM(CASE WHEN escalation_reason IS NOT NULL AND ok = 0
                             AND cache_hit = 0 THEN 1 ELSE 0 END)
                                                           AS escalation_failures,
                   COUNT(DISTINCT paper_id)                AS papers,
                   MIN(ts) AS first_ts, MAX(ts) AS last_ts
            FROM llm_calls WHERE run_id = ?
            """,
            (run_id,),
        ).fetchone()
    finally:
        conn.close()
    return dict(row) if row else {}
