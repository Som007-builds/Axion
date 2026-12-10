# jobs/backend.py
"""Job submission: RQ when Redis is available, inline threads otherwise.

Both paths hand off to `jobs.tasks.run_job`, so the job API seen by clients is
identical either way — only durability and cross-process visibility differ.
"""
from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor

import config
from jobs import redis_conn
from jobs.store import (
    STATUS_FAILED,
    STATUS_QUEUED,
    STATUS_RUNNING,
    get_job_store,
    new_job_id,
)
from jobs.tasks import (
    JOB_CUSTOM_INGESTION,
    JOB_INGESTION,
    JOB_QUERY,
    run_job,
)

logger = logging.getLogger(__name__)

QUEUE_NAME = "axion"
RUN_JOB_PATH = "jobs.tasks.run_job"

INGESTION_KINDS = (JOB_INGESTION, JOB_CUSTOM_INGESTION)
ACTIVE_STATUSES = (STATUS_QUEUED, STATUS_RUNNING)

# Only a couple of inline workers: jobs are LLM/IO-bound and heavy, and
# ingestion must not run concurrently with itself.
_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="axion-job")


class JobConflictError(RuntimeError):
    """Raised when the same kind of job is already queued or running."""


class JobBackendUnavailable(RuntimeError):
    """JOB_BACKEND=rq was requested but Redis cannot take the job.

    Explicitly configured RQ is fail-closed: the job is not submitted and it is
    never quietly executed inline, because that would turn a durable queued job
    into one that dies with the API process.
    """


def backend_name() -> str:
    """Resolved backend: explicit config wins, otherwise Redis decides."""
    if config.JOB_BACKEND == "inline":
        return "inline"
    if config.JOB_BACKEND == "rq":
        return "rq"
    return "rq" if redis_conn.get_redis() is not None else "inline"


def announce_backend() -> str:
    """Log the resolved job backend loudly; never let the mode be implicit."""
    mode = config.JOB_BACKEND or "auto"
    if config.JOB_BACKEND == "rq":
        if redis_conn.get_redis() is None:
            logger.error(
                "Job queue: JOB_BACKEND=rq but Redis is unreachable at startup. "
                "Every submit will fail closed with JobBackendUnavailable; "
                "jobs will NOT run inline."
            )
        else:
            logger.info(
                "Job queue: JOB_BACKEND=rq (explicit) — jobs require Redis and "
                "fail closed when it is unreachable."
            )
    elif config.JOB_BACKEND == "inline":
        logger.warning(
            "Job queue: JOB_BACKEND=inline (explicit) — jobs run in this "
            "process and will NOT survive a restart."
        )
    elif not config.REDIS_URL:
        logger.warning(
            "Job queue: JOB_BACKEND unset and REDIS_URL unset — using the "
            "in-process backend. Jobs will NOT survive a restart. Set "
            "JOB_BACKEND=rq in production to fail closed instead."
        )
    elif redis_conn.get_redis() is None:
        logger.warning(
            "Job queue: JOB_BACKEND unset and Redis is unreachable — falling "
            "back to inline execution. Jobs will NOT survive a restart. Set "
            "JOB_BACKEND=rq to fail closed instead."
        )
    else:
        logger.info("Job queue: JOB_BACKEND unset — using Redis (auto).")
    return backend_name()


def sweep_orphaned_jobs() -> int:
    """Fail queued/running records left behind by a previous process.

    The sweep is deliberately visible: an interrupted job becomes `failed` with
    an explicit error, never disappears silently and never stays queued forever.
    Called once at startup, before this process accepts new work.
    """
    store = get_job_store()
    swept = 0
    for record in store.list_recent(1000):
        if record.get("status") not in ACTIVE_STATUSES:
            continue
        store.update(
            record["id"],
            status=STATUS_FAILED,
            finished_at=time.time(),
            error=(
                "Interrupted: the queue record was still queued or running when "
                "a new process started, so the previous process did not finish it."
            ),
        )
        swept += 1
        logger.warning(
            "Job queue: failed orphaned job %s (%s, was %s) at startup",
            record["id"], record.get("kind"), record.get("status"),
        )
    if swept:
        logger.warning("Job queue: startup sweep failed %s orphaned job(s).", swept)
    return swept


def startup_maintenance() -> int:
    """Announce the resolved backend and fail previous-process orphans."""
    announce_backend()
    return sweep_orphaned_jobs()


def active_ingestion_job() -> dict | None:
    """The queued/running ingestion job, if any. Shared across processes."""
    store = get_job_store()
    for record in store.list_recent(25):
        if record.get("kind") in INGESTION_KINDS and record.get("status") in ACTIVE_STATUSES:
            return record
    return None


def submit(
    kind: str, payload: dict | None = None, actor_id: str | None = None
) -> tuple[str, str]:
    """Enqueue one job. Returns ``(job_id, backend)``.

    ``actor_id`` is the authenticated user when the API has one, otherwise a
    per-request session id. It travels with the job so rows written by the
    worker can be attributed to the caller; ``None`` leaves them unattributed.

    Raises `JobConflictError` if an ingestion job is already in flight —
    concurrent ingestion cycles would double-write the graph.
    """
    payload = payload or {}

    if kind in INGESTION_KINDS and active_ingestion_job() is not None:
        raise JobConflictError("An ingestion pipeline is already running")

    # Resolve the backend before creating a record. With explicit rq an
    # unreachable Redis must fail the submit, not downgrade it.
    client = redis_conn.get_redis()
    if config.JOB_BACKEND == "rq" and client is None:
        raise JobBackendUnavailable(
            "JOB_BACKEND=rq requires Redis, but no Redis connection is "
            "available. The job was not submitted and will not run inline."
        )

    store = get_job_store()
    job_id = new_job_id()
    store.create(job_id, kind=kind, payload=payload)

    if client is not None:
        try:
            _enqueue_rq(client, kind, job_id, payload, actor_id)
            logger.info("Job %s (%s) queued on Redis", job_id, kind)
            return job_id, "rq"
        except Exception as exc:  # noqa: BLE001
            if config.JOB_BACKEND == "rq":
                store.update(
                    job_id,
                    status=STATUS_FAILED,
                    finished_at=time.time(),
                    error=f"Could not enqueue on Redis: {exc}",
                )
                raise JobBackendUnavailable(
                    f"JOB_BACKEND=rq: could not enqueue job {job_id} on Redis "
                    f"({exc}). The job was not run inline."
                ) from exc
            logger.warning(
                "Job %s (%s): could not enqueue on Redis (%s) — auto mode is "
                "falling back to inline; the job will not survive a restart.",
                job_id, kind, exc,
            )

    _executor.submit(_run_inline, kind, job_id, payload, actor_id)
    logger.info("Job %s (%s) started inline", job_id, kind)
    return job_id, "inline"


def _enqueue_rq(client, kind: str, job_id: str, payload: dict,
                actor_id: str | None) -> None:
    """Push one job onto the RQ queue; any failure propagates to submit()."""
    from rq import Queue

    queue = Queue(QUEUE_NAME, connection=client)
    queue.enqueue(
        RUN_JOB_PATH,
        kind,
        job_id,
        payload,
        actor_id,
        job_id=job_id,
        job_timeout=config.JOB_TIMEOUT_SECONDS,
        result_ttl=config.JOB_TTL_SECONDS,
        failure_ttl=config.JOB_TTL_SECONDS,
    )


def _run_inline(
    kind: str, job_id: str, payload: dict, actor_id: str | None
) -> None:
    try:
        run_job(kind, job_id, payload, actor_id)
    except Exception:  # noqa: BLE001 - already recorded by run_job
        pass


__all__ = [
    "JobConflictError",
    "JobBackendUnavailable",
    "JOB_INGESTION",
    "JOB_CUSTOM_INGESTION",
    "JOB_QUERY",
    "active_ingestion_job",
    "announce_backend",
    "backend_name",
    "startup_maintenance",
    "submit",
    "sweep_orphaned_jobs",
]
