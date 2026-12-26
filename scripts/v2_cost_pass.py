#!/usr/bin/env python
# scripts/v2_cost_pass.py
"""
v2_cost_pass — the one measured LLM cost pass over the frozen V1 corpus.

What this does
--------------
Re-executes every production LLM call site against the frozen corpus
(52 papers / 2,451 claims) so the cost ledger can price a real pass, then
reports list-price cost per stage, per paper, and per provider/model/tier.

What this deliberately does NOT do
----------------------------------
* No graph writes. ``insert_relationship``, ``insert_gap`` and
  ``store_experiment`` are never reached (gap insertion is patched to a no-op),
  and ingestion (``reader.process_paper``) is not used — the extraction stage
  calls the same per-section LLM function on the same PDF sections and
  discards the parsed claims. The frozen baseline
  (52 / 2,451 / 18 / 2,900) therefore stays byte-identical.
* No new papers. Only arXiv ids already present in the local chunk index are
  processed, and every one of them already has a PDF in ``data/papers``.
* No prompt, routing, model, or agent-logic changes. The harness calls the
  production functions as-is.

Measured stages and the production call sites they cover
--------------------------------------------------------
extraction             reader.extract_claims_from_section   (10 sites → 1 stage)
check_pair             agents.contradiction.check_pair
gap_finder             gap_finder.extract_future_work_gaps / .find_cluster_gaps
planner/reflector/     agents.coordinator_v2.run (one Q&A cycle)
synthesizer
temporal               temporal.get_consensus_evolution / .get_contradiction_timeline
experiment_recommender experiment_recommender.design_experiment

Resume behaviour
----------------
Rows already in the ledger for a ``run_id`` are trusted: extraction skips a
paper that already has rows, cluster gaps skip the ordered prefix already
recorded, and experiments resume per contradiction — a contradiction is done
only once it has a successful design row, so failures are retried and finished
work is never re-billed. This makes a pass that
stops on a quota error resumable under the *same* run_id without double pricing.

Usage
-----
    python scripts/v2_cost_pass.py --smoke          # one paper, one call
    python scripts/v2_cost_pass.py --full           # the measured pass
    python scripts/v2_cost_pass.py --full --stages check_pair
    python scripts/v2_cost_pass.py --smoke --pdf 2201.11903 --section Abstract
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config  # noqa: E402
from config import CONTRADICTION_MAX_DISTANCE  # noqa: E402
from utils import cost_ledger as ledger  # noqa: E402

# Historical V2 section order. Do not apply it to P2 or reinterpret old resume rows.
READER_SECTIONS = ("Abstract", "Introduction", "Results", "Experiments",
                   "Conclusion", "preamble")

# One representative Q&A cycle. Deliberately free of temporal keywords so the
# planner/reflector/synthesizer cost is not mixed into the temporal stage.
PASS_QUESTION = "How does chain-of-thought prompting affect LLM reasoning accuracy?"
TEMPORAL_TOPIC = "chain of thought prompting"

ALL_STAGES = ("extraction", "check_pair", "gap_finder", "qa", "temporal",
              "experiment_recommender")


class ProviderExhausted(RuntimeError):
    """Every provider in the chain refused the call — treat as a hard stop."""


class QuotaGuard:
    """Stop a stage quickly when the provider chain is out of capacity.

    The router retries a rate-limited provider on a 5/15/45/120/300 s schedule,
    so a spent daily quota would make every remaining call cost ~8 minutes
    before failing. Production isolates this per section and keeps going; a
    measured pass must instead stop at the wall, keep the rows it already has,
    and be resumable under the same run_id.
    """

    def __init__(self, limit: int = 3) -> None:
        self.limit = limit
        self.consecutive = 0
        # Workers of the coalesced pair pool share one guard, so the
        # consecutive-exhaustion streak is updated under a lock.
        self._lock = threading.Lock()

    def ok(self) -> None:
        with self._lock:
            self.consecutive = 0

    def failure(self, exc: Exception, where: str) -> None:
        message = str(exc)
        exhausted = "All LLM providers exhausted" in message
        with self._lock:
            self.consecutive = self.consecutive + 1 if exhausted else 0
            consecutive = self.consecutive
        if exhausted:
            print(
                f"  !! provider chain exhausted ({consecutive}/{self.limit}) "
                f"at {where}"
            )
            if consecutive >= self.limit:
                raise ProviderExhausted(
                    f"stopped after {consecutive} consecutive all-provider "
                    f"failures at {where}: {message[:160]}"
                )
        else:
            print(f"  !! call failed at {where}: {type(exc).__name__}: {message[:160]}")


# ─── Corpus ──────────────────────────────────────────────────────────────────

def corpus_papers() -> list[str]:
    """The frozen corpus's 52 arXiv ids, read from the local chunk index.

    Read-only: the chunk collection was written when each paper was ingested,
    so its distinct ``arxiv_id`` values *are* the corpus. Papers with zero
    extracted claims still appear here, which is why this is used instead of
    the claim index.
    """
    from embeddings.store import _chunks_col

    data = _chunks_col().get(include=["metadatas"], limit=200_000)
    ids = {
        (meta or {}).get("arxiv_id")
        for meta in data.get("metadatas", [])
        if (meta or {}).get("arxiv_id")
    }
    return sorted(ids)


def pdf_path(arxiv_id: str) -> Path | None:
    path = Path(ROOT) / "data" / "papers" / f"{arxiv_id}.pdf"
    return path if path.exists() else None


# ─── Progress helpers ────────────────────────────────────────────────────────

def _papers_done(run_id: str, stage: str) -> set[str]:
    ledger.init_db()
    conn = ledger._connect()
    try:
        rows = conn.execute(
            "SELECT DISTINCT paper_id FROM llm_calls "
            "WHERE run_id = ? AND stage = ? AND paper_id IS NOT NULL",
            (run_id, stage),
        ).fetchall()
    finally:
        conn.close()
    return {r["paper_id"] for r in rows}


def _completed_calls_by_paper(run_id: str, stage: str) -> dict[str, int]:
    """Successful calls already recorded per paper for a stage."""
    ledger.init_db()
    conn = ledger._connect()
    try:
        rows = conn.execute(
            "SELECT paper_id, COUNT(*) AS n FROM llm_calls "
            "WHERE run_id = ? AND stage = ? AND ok = 1 "
            "AND paper_id IS NOT NULL GROUP BY paper_id",
            (run_id, stage),
        ).fetchall()
    finally:
        conn.close()
    return {r["paper_id"]: int(r["n"]) for r in rows}


def _section_progress(run_id: str, paper_id: str) -> tuple[set[int], int]:
    """Which of a paper's target sections are already done, and how many
    sections have been attempted at all.

    A section attempt may write more than one row: a failed provider attempt
    followed by the fallback that served it. Those rows are chained by
    ``parent_call_id``, so one *call* (one section) is one chain.

    Chains cannot be mapped to sections by position alone, because a section
    that failed for every provider is retried by the next pass while later
    sections were already consumed. The stage always measures owed sections in
    ascending order, so replaying that rule recovers the exact mapping:

        next new section gets the next free index; a retry takes the earliest
        still-owed index; a failed chain leaves its index owed.

    Returns ``(done_indices, attempted)`` where ``done_indices`` may be sparse
    and ``attempted`` counts distinct indices ever consumed.
    """
    ledger.init_db()
    conn = ledger._connect()
    try:
        rows = conn.execute(
            "SELECT id, parent_call_id, ok FROM llm_calls "
            "WHERE run_id = ? AND stage = 'extraction' AND paper_id = ? "
            "ORDER BY id ASC",
            (run_id, paper_id),
        ).fetchall()
    finally:
        conn.close()

    chains: list[bool] = []
    previous_id: int | None = None
    for row in rows:
        continuation = (
            row["parent_call_id"] is not None
            and previous_id is not None
            and int(row["parent_call_id"]) == previous_id
        )
        if continuation:
            chains[-1] = chains[-1] or bool(row["ok"])
        else:
            chains.append(bool(row["ok"]))
        previous_id = int(row["id"])

    done: set[int] = set()
    owed: list[int] = []
    next_new = 0
    for ok in chains:
        if owed:
            index = owed.pop(0)
        else:
            index = next_new
            next_new += 1
        if ok:
            done.add(index)
        else:
            owed.append(index)
    return done, next_new


def _rows_done(run_id: str, stage: str) -> int:
    conn = ledger._connect()
    try:
        row = conn.execute(
            "SELECT COUNT(*) AS n FROM llm_calls WHERE run_id = ? AND stage = ?",
            (run_id, stage),
        ).fetchone()
    finally:
        conn.close()
    return int(row["n"] or 0)


def _items_done(run_id: str, stage: str) -> set[str]:
    """Items of a per-item stage that already have at least one ok row.

    Resume must key on the item, never on the number of ledger rows: a
    fallback chain writes one row per provider attempt, and a failed item
    writes a row without ever producing a result. An item counts as done
    only when some row for it succeeded.
    """
    ledger.init_db()
    conn = ledger._connect()
    try:
        rows = conn.execute(
            "SELECT DISTINCT item_id FROM llm_calls "
            "WHERE run_id = ? AND stage = ? AND ok = 1 AND item_id IS NOT NULL",
            (run_id, stage),
        ).fetchall()
    finally:
        conn.close()
    return {r["item_id"] for r in rows}


class PassState:
    """Counters for the pass, including the C1 Day-1 measures."""

    def __init__(self) -> None:
        self.extraction_calls_by_paper: dict[str, int] = {}
        self.papers_extracted = 0
        self.claims_seen = 0
        self.claims_any_structured = 0
        self.claims_full_spo = 0
        self.pairs_retrieved = 0
        self.pairs_gated = 0
        self.pairs_same_paper = 0
        self.pairs_resolved = 0
        self.pairs_unresolvable = 0
        self.pairs_duplicate_resolved = 0
        self.pairs_judged = 0
        self.pairs_failed = 0
        self.pairs_flagged = 0

    def as_dict(self) -> dict:
        f_judged = (self.pairs_flagged / self.pairs_judged) if self.pairs_judged else None
        f_gated = (self.pairs_flagged / self.pairs_gated) if self.pairs_gated else None
        x_any = (self.claims_any_structured / self.claims_seen) if self.claims_seen else None
        x_spo = (self.claims_full_spo / self.claims_seen) if self.claims_seen else None
        return {
            "papers_extracted": self.papers_extracted,
            "extraction_calls_by_paper": self.extraction_calls_by_paper,
            "claims_seen": self.claims_seen,
            "claims_any_structured": self.claims_any_structured,
            "claims_full_spo": self.claims_full_spo,
            "pairs_retrieved": self.pairs_retrieved,
            "pairs_gated": self.pairs_gated,
            "pairs_same_paper": self.pairs_same_paper,
            "pairs_resolved": self.pairs_resolved,
            "pairs_unresolvable": self.pairs_unresolvable,
            "pairs_duplicate_resolved": self.pairs_duplicate_resolved,
            "pairs_judged": self.pairs_judged,
            "pairs_failed": self.pairs_failed,
            "pairs_flagged": self.pairs_flagged,
            "f_flagged_over_judged": f_judged,
            "f_flagged_over_gated": f_gated,
            "x_structured_any_field": x_any,
            "x_structured_full_spo": x_spo,
        }


# ─── Stage: extraction ───────────────────────────────────────────────────────

def stage_extraction(run_id: str, papers: list[str], state: PassState) -> None:
    from agents.reader import extract_claims_from_section
    from ingestion.pdf_parser import extract_sections_v1

    structured_fields = ("subject", "predicate", "object", "metric",
                         "direction", "evidence_span", "conditions")

    # Resume at section granularity: a finished paper is skipped entirely, a
    # half-finished one is resumed at the first section it never completed. A
    # section that was attempted and failed for every provider is still owed, so
    # its index is not skipped either.
    if _papers_done(run_id, "extraction"):
        print(f"  resume: {len(_papers_done(run_id, 'extraction'))} paper(s) "
              f"already have extraction rows")

    for arxiv_id in papers:
        path = pdf_path(arxiv_id)
        if path is None:
            print(f"  !! no PDF for {arxiv_id} — not measurable, skipped")
            continue

        sections = extract_sections_v1(path)
        present = [name for name in READER_SECTIONS if name in sections]
        done, attempted = _section_progress(run_id, arxiv_id)
        if attempted > len(present):
            print(
                f"  !! {arxiv_id}: {attempted} attempted call(s) but only "
                f"{len(present)} target section(s) — not re-measuring it"
            )
            continue
        owed = [index for index in range(len(present)) if index not in done]
        if not owed:
            continue  # finished in an earlier pass of this run
        if attempted:
            print(
                f"  resume: {arxiv_id} has {len(done)}/{len(present)} "
                f"section(s) done; measuring {len(owed)} owed section(s)"
            )

        calls = 0
        guard = QuotaGuard()
        measured_here = 0
        with ledger.paper_scope(arxiv_id):
            for index in owed:
                section = present[index]
                calls += 1
                # Production isolates faults per section (agents/reader.py); the
                # harness does the same, but a provider-wide outage stops the
                # stage instead of walking into it 50 more times.
                try:
                    claims = extract_claims_from_section(sections[section], section)
                except Exception as exc:  # noqa: BLE001
                    guard.failure(exc, f"{arxiv_id}/{section}")
                    continue
                guard.ok()
                measured_here += 1
                for claim in claims:
                    state.claims_seen += 1
                    if any(claim.get(f) for f in structured_fields):
                        state.claims_any_structured += 1
                    if all(claim.get(f) for f in ("subject", "predicate", "object")):
                        state.claims_full_spo += 1

        if not calls:
            continue
        state.papers_extracted += 1
        state.extraction_calls_by_paper[arxiv_id] = calls
        print(
            f"  {arxiv_id}: {calls} call(s) this pass "
            f"({measured_here} ok, {len(present)} target section(s) total)"
        )


# ─── Stage: check_pair ───────────────────────────────────────────────────────

def _pair_item_id(pair_key: tuple[str, str]) -> str:
    """Stable per-pair ledger identity for a resolved (unordered) pair."""
    return "pair::" + "::".join(pair_key)


def _apply_verdict(state: PassState, status: str | None) -> None:
    """Count one judged pair exactly once, by the status check_pair reported."""
    if status in ("SAME_PAPER", "SAME_CLAIM"):
        state.pairs_same_paper += 1
        return
    state.pairs_judged += 1
    if status == "CONTRADICTS":
        state.pairs_flagged += 1


def _iter_gated_pairs(claims, by_id, match_index, state: PassState):
    """Yield (claim, other, resolved pair key) for every gated, unique pair.

    Retrieval and dedupe run on the calling thread, in production order, so the
    pair list is identical whether the pairs are judged sequentially or through
    the bounded worker pool.
    """
    from agents.contradiction import resolve_neighbour_claim_id
    from embeddings.store import find_similar_claims

    checked: set[tuple[str, str]] = set()
    resolved: set[tuple[str, str]] = set()
    for claim in claims:
        similar = find_similar_claims(claim["text"], n_results=8)
        for sim in similar:
            # Retrieval dedupe stays keyed on the prefix-stripped doc id,
            # exactly as in Step 1, so ``pairs_retrieved``/``pairs_gated``
            # stay comparable and a pair reached from either direction is
            # counted once. Resolved-id dedupe happens below, after the gate:
            # one claim reached under a legacy id and under the current
            # elementId must not be judged twice.
            doc_id = str(sim["doc_id"])
            raw_id = (doc_id[len("claim_"):]
                      if doc_id.startswith("claim_") else doc_id)
            if raw_id == str(claim["id"]):
                continue
            pair_key = tuple(sorted([str(claim["id"]), raw_id]))
            if pair_key in checked:
                continue
            checked.add(pair_key)
            state.pairs_retrieved += 1

            if sim["distance"] > CONTRADICTION_MAX_DISTANCE:
                continue
            state.pairs_gated += 1

            other_id = resolve_neighbour_claim_id(sim, by_id, match_index)
            if other_id is None:
                # Explicit counter: an unresolved legacy id shows up in the
                # reported counts instead of vanishing as a silent drop.
                state.pairs_unresolvable += 1
                continue
            state.pairs_resolved += 1

            resolved_key = tuple(sorted([str(claim["id"]), other_id]))
            if resolved_key in resolved:
                state.pairs_duplicate_resolved += 1
                continue
            resolved.add(resolved_key)

            yield claim, by_id[other_id], resolved_key


def stage_check_pair(
    run_id: str, state: PassState, concurrency: int | None = None
) -> None:
    """Replay production's contradiction pass over the frozen claim set.

    ``concurrency`` defaults to ``config.CHECK_PAIR_CONCURRENCY`` (1 =
    sequential, today's behaviour). Above 1 the gated pairs are judged through
    a bounded worker pool: Groq and Gemini take one prompt per call, so this is
    request coalescing that cuts wall-clock, not tokens.
    """
    from agents.contradiction import build_claim_match_index, check_pair
    from graph.neo4j_queries import get_all_claims

    claims = get_all_claims()
    by_id = {str(c["id"]): c for c in claims}
    match_index = build_claim_match_index(claims)
    cap = config.CHECK_PAIR_CONCURRENCY if concurrency is None else concurrency
    cap = max(1, int(cap or 1))
    print(f"  {len(claims)} claims, gate {CONTRADICTION_MAX_DISTANCE}")

    pairs = list(_iter_gated_pairs(claims, by_id, match_index, state))
    guard = QuotaGuard()

    if cap == 1:
        # Sequential path: unchanged call order and scopes, so a cap-1 run
        # behaves exactly as the pre-lever-3 stage did.
        for claim, other, pair_key in pairs:
            diagnostics: dict = {}
            try:
                # One pair = one ledger item, in sequential mode too: the
                # pair identity and its verdict must be read back without
                # re-judging. A cap-1 run still writes no batch_id.
                with ledger.run_scope(run_id), \
                        ledger.paper_scope(claim.get("arxiv_id")), \
                        ledger.item_scope(_pair_item_id(pair_key)):
                    check_pair(claim, other, diagnostics=diagnostics)
            except Exception as exc:  # noqa: BLE001
                guard.failure(exc, f"pair {pair_key[0]}/{pair_key[1]}")
                state.pairs_failed += 1
                continue
            guard.ok()
            _apply_verdict(state, diagnostics.get("status"))
    else:
        batch_id = ledger.new_batch_id("check_pair")
        stop = threading.Event()
        print(
            f"  coalescing {len(pairs)} pair(s) over {cap} worker(s), "
            f"batch {batch_id}"
        )

        def judge(job):
            if stop.is_set():
                return None  # already past the wall: spend no further call
            claim, other, pair_key = job
            diagnostics: dict = {}
            try:
                # Worker threads start from the default context, so the
                # run id is re-established here: every concurrent row is
                # attributed to this run, its pair and the shared batch.
                with ledger.run_scope(run_id), \
                        ledger.paper_scope(claim.get("arxiv_id")), \
                        ledger.item_scope(_pair_item_id(pair_key)), \
                        ledger.batch_scope(batch_id):
                    check_pair(claim, other, diagnostics=diagnostics)
            except Exception as exc:  # noqa: BLE001
                try:
                    guard.failure(exc, f"pair {pair_key[0]}/{pair_key[1]}")
                except ProviderExhausted as stopped:
                    stop.set()
                    return ("stopped", stopped)
                return ("failed", None)
            guard.ok()
            return ("ok", diagnostics.get("status"))

        stopped: ProviderExhausted | None = None
        with ThreadPoolExecutor(
            max_workers=cap, thread_name_prefix="check-pair"
        ) as pool:
            futures = [pool.submit(judge, pair) for pair in pairs]
            # Consume in submission order so the counts are deterministic even
            # though the calls overlap.
            for future in futures:
                outcome = future.result()
                if outcome is None:
                    continue
                kind, payload = outcome
                if kind == "stopped":
                    stopped = stopped or payload
                elif kind == "failed":
                    state.pairs_failed += 1
                else:
                    _apply_verdict(state, payload)
        if stopped is not None:
            raise stopped

    print(
        f"  pairs: retrieved={state.pairs_retrieved} "
        f"gated={state.pairs_gated} same_paper={state.pairs_same_paper} "
        f"resolved={state.pairs_resolved} "
        f"unresolvable={state.pairs_unresolvable} "
        f"duplicate_resolved={state.pairs_duplicate_resolved} "
        f"judged={state.pairs_judged} failed={state.pairs_failed} "
        f"flagged={state.pairs_flagged}"
    )


# ─── Stage: gap_finder ───────────────────────────────────────────────────────

def _noop_insert_gap(*args, **kwargs):
    """Stand-in for insert_gap so gap discovery cannot write to the graph."""
    return "gap_dryrun"


def stage_gap_finder(run_id: str, papers: list[str], state: PassState) -> None:
    from agents.gap_finder import extract_future_work_gaps, find_cluster_gaps
    from ingestion.pdf_parser import extract_sections

    with patch("agents.gap_finder.insert_gap", _noop_insert_gap):
        # future-work call site (max_tokens=800). Present in production code and
        # in the call-site inventory, though main.py only calls run_gap_finding()
        # → find_cluster_gaps(). Measured here so the inventory stays complete.
        done = _papers_done(run_id, "gap_finder")
        for arxiv_id in papers:
            if arxiv_id in done:
                continue
            path = pdf_path(arxiv_id)
            if path is None:
                continue
            sections = extract_sections(path)
            targets = [
                name for name in sections
                if "future" in name.lower() or "limitation" in name.lower()
            ]
            if not targets:
                continue
            with ledger.paper_scope(arxiv_id):
                for name in targets:
                    extract_future_work_gaps(sections[name])

        # cluster call site (max_tokens=500) — papers are not attributed here,
        # matching production, which samples claims across the whole graph.
        already = _rows_done(run_id, "gap_finder")
        n_clusters = 10
        if already:
            print(f"  resume: {already} gap_finder row(s) already recorded")
        find_cluster_gaps(n_clusters=n_clusters)


# ─── Stage: QA cycle (planner / reflector / synthesizer) ─────────────────────

def stage_qa(run_id: str, state: PassState) -> None:
    from agents.coordinator_v2 import run as coordinator_run

    result = coordinator_run(PASS_QUESTION, verbose=False)
    print(
        f"  question: {PASS_QUESTION}\n"
        f"  iterations: {result.get('iterations')}, "
        f"report chars: {len(result.get('report') or '')}"
    )


# ─── Stage: temporal ─────────────────────────────────────────────────────────

def stage_temporal(run_id: str, state: PassState) -> None:
    from agents.temporal import get_consensus_evolution, get_contradiction_timeline

    evolution = get_consensus_evolution(TEMPORAL_TOPIC, year_start=2020, year_end=2025)
    print(f"  evolution status: {evolution.get('current_status')}")

    timeline = get_contradiction_timeline(TEMPORAL_TOPIC, year_start=2019, year_end=2026)
    print(
        f"  timeline disputes: {len(timeline.get('disputes') or [])}, "
        f"candidates: {timeline.get('candidate_claim_count')}"
    )


# ─── Stage: experiment_recommender ───────────────────────────────────────────

def stage_experiment_recommender(run_id: str, state: PassState) -> None:
 from agents.experiment_recommender import design_experiment
 from graph.neo4j_queries import get_contradictions

 contradictions = get_contradictions()
 done = _items_done(run_id, "experiment_recommender")
 pending = [c for c in contradictions if str(c.get("id")) not in done]
 if done:
  print(
   f" resume: {len(contradictions) - len(pending)} contradiction(s) "
   f"already designed, {len(pending)} left to attempt"
  )
 contradictions = pending

 print(f" {len(contradictions)} contradiction(s) to design for")
 designed = 0
 guard = QuotaGuard()
 for contradiction in contradictions:
  item_id = str(contradiction.get("id"))
  try:
   with ledger.item_scope(item_id):
    ok = bool(design_experiment(contradiction))
  except Exception as exc: # noqa: BLE001
   guard.failure(exc, f"contradiction {item_id}")
   continue
  guard.ok()
  designed += ok
 print(f" designs parsed: {designed}/{len(contradictions)}")


# ─── Fallback verification ────────────────────────────────────────────

def run_verify_fallback() -> int:
    """One minimal planner call through the router; read its row back.

    Used to prove the configured fallback provider is actually usable before
    resuming a pass that will run into the primary provider's daily cap. The
    call is a real production call site (``agents.planner.make_plan``) with a
    one-line question, recorded under its own run id so it never mixes into a
    measured pass.
    """
    from agents.planner import make_plan

    run_id = ledger.new_run_id("fallback-verify")
    print(f"verify: one planner call (run_id {run_id})")
    with ledger.run_scope(run_id):
        try:
            make_plan("test")
        except Exception as exc:  # noqa: BLE001
            print(f"  call failed: {type(exc).__name__}: {str(exc)[:200]}")

    rows = list(ledger._rows(run_id))
    if not rows:
        print("  !! no ledger row written - the hook did not fire")
        return 1

    print("  rows written:")
    priced = []
    for row in rows:
        print(
            f"    provider={row['provider']:<7} model={row['model']:<20} "
            f"tier={row['tier']} in={row['prompt_tokens']:<6} "
            f"out={row['completion_tokens']:<6} cost={row['cost_usd']} "
            f"ok={row['ok']} parent={row['parent_call_id']}"
        )
        if row["error"]:
            print(f"      error: {row['error'][:200]}")
        if row["ok"] and row["cost_usd"] not in (None, 0, 0.0):
            priced.append(row)

    if not priced:
        print("  !! VERIFY FAILED: no successful, priced call.")
        return 1

    best = priced[-1]
    print(
        f"  VERIFY OK: {best['provider']} / {best['model']} "
        f"priced at ${best['cost_usd']:.8f} "
        f"({best['prompt_tokens']} in / {best['completion_tokens']} out)"
    )
    return 0


# ─── Smoke test ──────────────────────────────────────────────────────────────

def run_smoke(arxiv_id: str | None, section: str) -> int:
    """One paper, one call through the hooked router, read the row back."""
    from agents.reader import extract_claims_from_section
    from ingestion.pdf_parser import extract_sections

    papers = corpus_papers()
    target = arxiv_id or papers[0]
    path = pdf_path(target)
    if path is None:
        print(f"no PDF for {target}")
        return 1

    run_id = ledger.new_run_id("smoke")
    sections = extract_sections(path)
    chosen = section if section in sections else (
        "Abstract" if "Abstract" in sections else next(iter(sections))
    )

    print(f"smoke: {target} / {chosen} (run_id {run_id})")
    started = time.perf_counter()
    with ledger.run_scope(run_id), ledger.paper_scope(target):
        claims = extract_claims_from_section(sections[chosen], chosen)
    elapsed = time.perf_counter() - started

    print(f"  {len(claims)} claim(s) parsed in {elapsed:.1f}s")
    rows = [r for r in ledger._rows(run_id)]
    if not rows:
        print("  !! NO LEDGER ROW WRITTEN — the hook did not fire. STOP.")
        return 1

    row = rows[-1]
    print("  row read back:")
    for key in ("id", "ts", "run_id", "stage", "call_site", "provider", "model",
                "tier", "prompt_tokens", "completion_tokens", "cached_tokens",
                "cost_usd", "paper_id", "parent_call_id", "latency_ms", "ok",
                "error"):
        print(f"    {key:<18} {row[key]}")

    problems = []
    if not row["prompt_tokens"] or not row["completion_tokens"]:
        problems.append("token counts are empty/zero")
    if row["cost_usd"] in (None, 0, 0.0):
        problems.append("cost_usd is 0 or NULL")
    if row["provider"] not in ("groq", "gemini", "claude"):
        problems.append(f"unexpected provider {row['provider']!r}")
    if not row["model"]:
        problems.append("model id missing")

    if problems:
        print("  !! SMOKE FAILED: " + "; ".join(problems) + " — do not run the full pass.")
        return 1
    print("  smoke OK: tokens, cost, provider and model all present.")
    return 0


# ─── Full pass ───────────────────────────────────────────────────────────────

def run_full(run_id: str | None, stages: tuple[str, ...]) -> int:
    from utils.metrics import metrics

    run_id = run_id or ledger.new_run_id("full")
    papers = corpus_papers()
    state = PassState()

    before = metrics.get_summary()["llm"]["calls_total"]
    credit_before = ledger.ledger_stats()
    started = time.perf_counter()

    print("=" * 78)
    print(f"v2_cost_pass | run_id {run_id}")
    print(f"corpus {ledger.CORPUS_LINE} | {len(papers)} arXiv ids with PDFs")
    print(f"stages: {', '.join(stages)}")
    print("=" * 78)

    failures: list[str] = []
    with ledger.run_scope(run_id):
        for stage in ALL_STAGES:
            if stage not in stages:
                continue
            t0 = time.perf_counter()
            print(f"\n[{stage}]")
            try:
                if stage == "extraction":
                    stage_extraction(run_id, papers, state)
                elif stage == "check_pair":
                    stage_check_pair(run_id, state)
                elif stage == "gap_finder":
                    stage_gap_finder(run_id, papers, state)
                elif stage == "qa":
                    stage_qa(run_id, state)
                elif stage == "temporal":
                    stage_temporal(run_id, state)
                elif stage == "experiment_recommender":
                    stage_experiment_recommender(run_id, state)
            except Exception as exc:  # noqa: BLE001
                failures.append(f"{stage}: {type(exc).__name__}: {exc}")
                print(f"  !! stage failed and stopped: {type(exc).__name__}: {exc}")
            print(f"  stage wall time: {time.perf_counter() - t0:.1f}s")

    elapsed = time.perf_counter() - started
    after = metrics.get_summary()["llm"]["calls_total"]
    credit_after = ledger.ledger_stats()

    _report(run_id, state, before, after, credit_before, credit_after,
            elapsed, failures)
    return 0 if not failures else 1


def _report(run_id, state, metrics_before, metrics_after, credit_before,
            credit_after, elapsed, failures) -> None:
    import llm

    totals = ledger.run_totals(run_id)
    by_stage = ledger.by_stage(run_id)
    cache_hits = int(totals.get("cache_hits") or 0)
    process_hits = int(llm.router_stats().get("cache_hits") or 0)
    process_rows = int(credit_after.get("rows") or 0)
    # A cache hit is not a provider call, so the metrics cross-check compares
    # metrics against process rows *minus* this process's hits.
    provider_rows = process_rows - process_hits
    metrics_delta = metrics_after - metrics_before
    gap = provider_rows - metrics_delta

    print("\n" + "=" * 78)
    print(f"PASS RESULT — run_id {run_id}")
    print(f"corpus {ledger.CORPUS_LINE}")
    print("=" * 78)
    print(f"wall time           : {elapsed / 60:.1f} min")
    print(f"ledger rows written : {totals.get('calls')} (run-wide)")
    print(f"  cache hits        : {cache_hits} "
          f"(cost 0 — would-have-been tokens recorded as saved)")
    print(f"metrics calls_total : {metrics_delta} "
          f"(delta over this process)")
    print(f"router   invocations: {llm.router_stats()}")
    print(f"ledger  rows/errors : {process_rows} / {credit_after['errors']}")
    print(f"reconcile (process) : provider rows {provider_rows} "
          f"vs metrics {metrics_delta} → gap {gap}")

    print("\nper stage (ledger):")
    for row in by_stage:
        print(
            f"  {row['stage']:<24} calls={row['calls']:<5} "
            f"in={row['prompt_tokens']:<8} out={row['completion_tokens']:<7} "
            f"cost=${float(row['cost_usd'] or 0):.6f} unpriced={row['unpriced']}"
        )

    print("\nC1 Day-1 measures (measured on this run):")
    for key, value in state.as_dict().items():
        if key != "extraction_calls_by_paper":
            print(f"  {key:<26} {value}")

    if failures:
        print("\nSTAGE FAILURES:")
        for failure in failures:
            print(f"  - {failure}")

    summary = {
        "run_id": run_id,
        "corpus": ledger.CORPUS_LINE,
        "wall_time_min": round(elapsed / 60.0, 2),
        "ledger_calls": totals.get("calls"),
        "cache_hits": cache_hits,
        "cache_saved_prompt_tokens": sum(
            int(r.get("prompt_tokens") or 0)
            for r in ledger.cache_hit_rows(run_id)
        ),
        "cache_saved_completion_tokens": sum(
            int(r.get("completion_tokens") or 0)
            for r in ledger.cache_hit_rows(run_id)
        ),
        "metrics_calls_delta": metrics_delta,
        "metrics_gap": gap,
        "router_stats": llm.router_stats(),
        "ledger_stats": credit_after,
        "by_stage": [
            {k: row[k] for k in ("stage", "calls", "ok_calls", "cache_hits",
                                 "prompt_tokens", "completion_tokens",
                                 "cached_tokens", "cost_usd", "unpriced")}
            for row in by_stage
        ],
        "measures": state.as_dict(),
        "failures": failures,
        "price_checked_dates": [
            {"provider": p, "model": m, "checked_date": d, "source": s}
            for p, m, d, s in ledger.price_checked_dates()
        ],
    }
    out = Path(ROOT) / "data" / "db" / f"v2_cost_pass_{run_id}.json"
    out.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\nmachine summary: {out}")


# ─── CLI ─────────────────────────────────────────────────────────────────────

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AXION V2 measured cost pass")
    parser.add_argument("--smoke", action="store_true",
                        help="one paper / one call, read the ledger row back")
    parser.add_argument("--verify-fallback", action="store_true",
                        help="one minimal planner call; prove the fallback is priced")
    parser.add_argument("--full", action="store_true", help="run the measured pass")
    parser.add_argument("--run-id", default=None,
                        help="reuse an existing run id (resume a stopped pass)")
    parser.add_argument("--stages", default=None,
                        help=f"comma-separated subset of {','.join(ALL_STAGES)}")
    parser.add_argument("--cache", action="store_true",
                        help="enable the SQLite content cache for this run "
                             "(default: off, see LLM_CACHE_SQLITE_ENABLED)")
    parser.add_argument("--pdf", default=None, help="smoke: arXiv id to use")
    parser.add_argument("--section", default="Abstract",
                        help="smoke: section name to use")
    args = parser.parse_args(argv)

    if args.verify_fallback:
        return run_verify_fallback()
    if args.smoke:
        return run_smoke(args.pdf, args.section)
    if args.full:
        if args.cache:
            config.LLM_CACHE_SQLITE_ENABLED = True
            print("[cache] content cache ENABLED for this run")
        stages = ALL_STAGES
        if args.stages:
            stages = tuple(s.strip() for s in args.stages.split(",") if s.strip())
            unknown = set(stages) - set(ALL_STAGES)
            if unknown:
                parser.error(f"unknown stage(s): {sorted(unknown)}")
        return run_full(args.run_id, stages)

    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
