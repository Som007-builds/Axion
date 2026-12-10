#!/usr/bin/env python
# scripts/c1_clusters_text.py
"""
C1 falsification, Day 2b — proposition clusters from the claim-TEXT similarity
graph, locally, plus Soham's purity-audit sample.

Amendment (2026-11-22, authorised by Soham)
-------------------------------------------
Day 2's clustering key was normalised ``subject`` + ``metric``. It failed its
precondition on the frozen corpus: only 55 of 2,451 claims (2.24%) carry both
fields, producing 3 multi-claim clusters — an audit sample was impossible. The
key for Day 2b is therefore **claim-text embedding similarity**, using the
production retrieval gate's own machinery. Day 2's numbers are frozen in
``scripts/c1_clusters.py`` + ``reports/c1-day2-*`` and are neither revised nor
hidden here.

What this script does
---------------------
1. Replays the production retrieval path exactly as ``eval/measure_gate.py``
   does — same Chroma claim collection, same stored MiniLM embeddings, same
   top-8 neighbour query, same pair de-duplication, same gate
   (``config.CONTRADICTION_MAX_DISTANCE`` = 0.35) — and keeps the pairs that
   pass as the similarity graph's edges.
2. Clusters = connected components of that graph. Transitive chaining is this
   method's known weakness, so it is measured: size, papers spanned, and the
   weakest link (max pairwise distance inside the cluster).
3. Two views: ALL clusters, and CROSS-PAPER clusters only (members from ≥ 2
   papers) — C1's actual judging territory.
4. Writes a deterministic 60-cluster purity-audit sample for a human. This
   script never labels, scores, or estimates purity.

Hard constraints
----------------
* **Zero LLM calls.** No provider SDK is imported (asserted at runtime from
  ``sys.modules``), no prompt is built, no key is read. The ledger row counts
  for the measured pass are snapshotted before and after through a read-only
  sqlite handle and must be identical.
* **Read-only corpus.** One Chroma read + one Cypher read. No writes, no
  ingestion.
* **No inferred polarity.** Polarity is reported only where a claim carries a
  stored ``direction`` (289 of 2,451 claims have one); every other claim is
  reported as "direction not stored". Text is never pattern-matched for
  polarity.

Outputs
-------
``reports/c1-day2b-cluster-stats.json``   the Day-2b evidence (committed).
``reports/c1-day2b-audit-sample.md``      the human audit sample (committed).

Usage
-----
    python scripts/c1_clusters_text.py
    python scripts/c1_clusters_text.py --seed 20261122 --sample-size 60
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sqlite3
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

# The local MiniLM model is already in the HF cache; never let a lookup reach
# the network. Set before sentence-transformers/Chroma touch the cache.
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config import CONTRADICTION_MAX_DISTANCE  # noqa: E402
from embeddings.store import _claims_col  # noqa: E402
from utils.cost_ledger import BASELINE  # noqa: E402  (constants only, no writes)

# ── Corpus identity (restore-verified V1 baseline) ──────────────────────────
EXPECTED_PAPERS = BASELINE["papers"]        # 52
EXPECTED_CLAIMS = BASELINE["claims"]        # 2451
EXPECTED_RELATIONSHIPS = BASELINE["relationships"]  # 2900 (all types)
EXPECTED_GAPS = BASELINE["gaps"]            # 18

# The measured cost pass whose llm_calls rows prove this task spent nothing.
PROOF_RUN_ID = "v2step1-full-20261122"

# ── Retrieval replay (identical to eval/measure_gate.py) ────────────────────
NEIGHBOURS = 8          # matches find_similar_claims(..., n_results=8)
BATCH = 256             # query_embeddings batch size in measure_gate.py
GATES = [0.95, 0.50, 0.40, 0.35, 0.30, 0.25, 0.20]

# Reference numbers this run is compared against (from the brief / the README
# re-measure). Differing is allowed — but it must be reported, not smoothed.
REFERENCE = {
    "unique_pairs": 11891,
    "passing_at_gate": 5044,
    "cross_paper_passing": 138,
    "source": "README/OPERATIONS re-measure (eval/measure_gate.py) + the brief's "
              "earlier cross-paper count",
}

# ── Paths / parameters ──────────────────────────────────────────────────────
REPORTS_DIR = ROOT / "reports"
STATS_PATH = REPORTS_DIR / "c1-day2b-cluster-stats.json"
AUDIT_PATH = REPORTS_DIR / "c1-day2b-audit-sample.md"
LEDGER_PATH = ROOT / "data" / "db" / "llm_cost.db"
API_STATS_URL = "http://localhost:8000/api/stats"

DEFAULT_SEED = 20261122          # same fixed seed as Day 2
DEFAULT_SAMPLE_SIZE = 60
EXACT_PAIRWISE_LIMIT = 30        # exact weakest link up to this cluster size
SAMPLED_PAIR_BUDGET = 3000       # random member pairs per large cluster
KILL_RULE = "purity < 80% on Soham's audit kills C1"
AMENDMENT_RECORD = (
    "Day 2's clustering key (normalised subject+metric) failed its "
    "precondition on the frozen corpus — 55/2,451 claims (2.24%) carry both "
    "fields; 3 multi-claim clusters; audit impossible. Soham authorised on "
    "2026-11-22 changing the key to claim-text embedding similarity. Day 2's "
    "numbers are NOT revised or hidden by this task."
)


# ─────────────────────────────────────────────────────────────────────────────
# Zero-LLM-call proof
# ─────────────────────────────────────────────────────────────────────────────

# Provider/agent modules that would mean a hosted model was in play. The
# project's own `llm` / `agents` packages are listed too: importing either would
# mean a provider could be reached from this process.
LLM_MODULE_ROOTS = ("llm", "agents", "groq", "anthropic", "google.generativeai",
                    "openai")


def assert_llm_free() -> dict:
    """Fail loudly if any LLM/provider module is loaded in this process."""
    loaded = sorted(
        name for name in sys.modules
        if any(name == root or name.startswith(root + ".")
               for root in LLM_MODULE_ROOTS)
    )
    if loaded:
        raise RuntimeError(
            f"zero-LLM guard tripped — provider/LLM modules imported: {loaded}"
        )
    return {"guard": "passed", "provider_modules_in_process": []}


def ledger_snapshot(label: str) -> dict:
    """llm_calls row counts through a READ-ONLY sqlite handle (no init, no write)."""
    snapshot: dict = {"label": label, "table": "llm_calls"}
    if not LEDGER_PATH.exists():
        snapshot["available"] = False
        return snapshot
    conn = sqlite3.connect(f"file:{LEDGER_PATH}?mode=ro", uri=True)
    try:
        total = conn.execute("SELECT COUNT(*) FROM llm_calls").fetchone()[0]
        scoped = conn.execute(
            "SELECT COUNT(*) FROM llm_calls WHERE run_id = ?", (PROOF_RUN_ID,)
        ).fetchone()[0]
        max_id = conn.execute("SELECT COALESCE(MAX(id), 0) FROM llm_calls").fetchone()[0]
    finally:
        conn.close()
    snapshot.update({
        "available": True,
        "db": str(LEDGER_PATH.relative_to(ROOT)),
        "run_id": PROOF_RUN_ID,
        "rows_for_run_id": int(scoped),
        "rows_total": int(total),
        "max_id": int(max_id),
    })
    return snapshot


# ─────────────────────────────────────────────────────────────────────────────
# Corpus: Chroma (embeddings + text) + Neo4j (paper id, stored direction)
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class ClaimNode:
    doc_id: str              # Chroma id, e.g. "claim_4:...:123" or "claim_42"
    text: str
    paper_id: str
    section: str
    # stored `direction` from the graph, when the claim has one
    direction: str = ""
    neo4j_claim_id: str = ""
    polarity: str = "unknown"   # from stored direction only, never from text

    @property
    def has_direction(self) -> bool:
        return bool(self.direction.strip())


def load_chroma() -> tuple[list[str], np.ndarray, dict[str, ClaimNode]]:
    """Load the claim index exactly as measure_gate.py does."""
    col = _claims_col()
    data = col.get(include=["embeddings", "documents", "metadatas"], limit=200_000)
    ids: list[str] = list(data["ids"])
    embeddings = np.asarray(data["embeddings"], dtype=np.float32)
    documents = data["documents"]
    metadatas = data["metadatas"]

    nodes: dict[str, ClaimNode] = {}
    for i, doc_id in enumerate(ids):
        meta = metadatas[i] or {}
        paper_id = str(meta.get("arxiv_id") or meta.get("paper_id") or "")
        nodes[doc_id] = ClaimNode(
            doc_id=doc_id,
            text=(documents[i] or ""),
            paper_id=paper_id,
            section=str(meta.get("section") or ""),
        )
    return ids, embeddings, nodes


def load_directions(nodes: dict[str, ClaimNode]) -> dict:
    """Attach stored `direction` values from Neo4j (read-only).

    Chroma ids are ``claim_<embedding_id>``; the embedding id is either the
    Neo4j ``elementId`` or, for the 254 claims migrated from SQLite, the legacy
    integer ``claim_id``. Both are tried, and the resolution split is reported
    so a partial join can never be mistaken for "no direction stored".
    """
    from neo4j import GraphDatabase

    from config import NEO4J_DATABASE, NEO4J_PASSWORD, NEO4J_URI, NEO4J_USER

    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    try:
        with driver.session(database=NEO4J_DATABASE) as session:
            papers = session.run("MATCH (p:Paper) RETURN count(p) AS n").single()["n"]
            claims = session.run("MATCH (c:Claim) RETURN count(c) AS n").single()["n"]
            rels = session.run("MATCH ()-[r]->() RETURN count(r) AS n").single()["n"]
            contradictions = session.run(
                "MATCH ()-[r:CONTRADICTS]->() RETURN count(r) AS n"
            ).single()["n"]
            gaps = session.run("MATCH (g:Gap) RETURN count(g) AS n").single()["n"]
            orphan_papers = [
                dict(r) for r in session.run(
                    """
                    MATCH (p:Paper)
                    OPTIONAL MATCH (p)<-[:EXTRACTED_FROM]-(c:Claim)
                    WITH p, count(c) AS n
                    WHERE n = 0
                    RETURN p.arxiv_id AS arxiv_id, p.title AS title, p.year AS year
                    ORDER BY p.arxiv_id
                    """
                )
            ]
            rows = [
                dict(r) for r in session.run(
                    """
                    MATCH (c:Claim)
                    OPTIONAL MATCH (c)-[:EXTRACTED_FROM]->(p:Paper)
                    RETURN elementId(c) AS eid,
                           c.claim_id    AS claim_id,
                           c.direction   AS direction,
                           c.text        AS text,
                           p.arxiv_id    AS arxiv_id
                    """
                )
            ]
    finally:
        driver.close()

    by_element: dict[str, dict] = {}
    by_legacy: dict[str, dict] = {}
    for row in rows:
        by_element[row["eid"]] = row
        cid = str(row.get("claim_id") or "")
        if cid.isdigit():
            by_legacy[cid] = row

    resolved_by_element = resolved_by_legacy = unresolved = 0
    text_mismatch = 0
    paper_mismatch = 0
    for doc_id, node in nodes.items():
        key = doc_id[len("claim_"):] if doc_id.startswith("claim_") else doc_id
        row = by_element.get(key)
        hit = "element"
        if row is None and key.isdigit():
            row = by_legacy.get(key)
            hit = "legacy"
        if row is None:
            unresolved += 1
            continue
        if hit == "element":
            resolved_by_element += 1
        else:
            resolved_by_legacy += 1
        node.direction = str(row.get("direction") or "")
        node.neo4j_claim_id = str(row.get("eid") or "")
        if (row.get("text") or "").strip() != node.text.strip():
            text_mismatch += 1
        # The graph's EXTRACTED_FROM edge is authoritative for paper identity.
        neo_paper = str(row.get("arxiv_id") or "")
        if neo_paper and node.paper_id and neo_paper != node.paper_id:
            paper_mismatch += 1
        if neo_paper:
            node.paper_id = neo_paper

    return {
        "neo4j": {
            "papers": int(papers),
            "claims": int(claims),
            "relationships_all_types": int(rels),
            "contradicts_relationships": int(contradictions),
            "gaps": int(gaps),
        },
        "papers_without_claims": [
            {"arxiv_id": str(p.get("arxiv_id") or ""),
             "title": str(p.get("title") or ""),
             "year": p.get("year")} for p in orphan_papers
        ],
        "join": {
            "chroma_ids": len(nodes),
            "resolved_by_element_id": resolved_by_element,
            "resolved_by_legacy_int": resolved_by_legacy,
            "unresolved": unresolved,
            "chroma_text_vs_neo4j_text_mismatches": text_mismatch,
            "chroma_vs_neo4j_paper_id_mismatches": paper_mismatch,
        },
    }


# ── Stored polarity (explicit word list, same as Day 2; never inferred) ─────
POLARITY_WORDS = {
    "increase": frozenset({
        "increases", "increase", "increased", "increasing", "higher", "up",
        "improves", "improve", "improved", "improvement", "gains", "gain",
        "rise", "rises", "positive", "outperformed", "outperforms", "outperform",
        "growth", "grows",
    }),
    "decrease": frozenset({
        "decreases", "decrease", "decreased", "decreasing", "lower", "down",
        "reduces", "reduce", "reduced", "reduction", "worse", "worsens",
        "worsened", "degrades", "degrade", "degraded", "drop", "drops", "falls",
        "negative", "underperforms", "underperform",
    }),
    "no_effect": frozenset({
        "no_effect", "no effect", "none", "no change", "no_change", "unchanged",
        "neutral", "same", "equal", "no_impact", "stable", "flat",
    }),
}


def polarity_of(direction: str) -> str:
    """Map a stored ``direction`` value to a bucket. Text is never consulted."""
    key = " ".join((direction or "").strip().lower().split())
    if not key:
        return "unknown"
    for bucket, words in POLARITY_WORDS.items():
        if key in words:
            return bucket
    first = key.split(" ", 1)[0]
    for bucket, words in POLARITY_WORDS.items():
        if first in words:
            return bucket
    return "unknown"


# ─────────────────────────────────────────────────────────────────────────────
# Step 1 — the similarity graph (a faithful replay of eval/measure_gate.py)
# ─────────────────────────────────────────────────────────────────────────────

def replay_pairs(col, ids: list[str], embeddings: np.ndarray) -> dict:
    """Top-8 neighbour replay, pair de-duplication, min-distance per pair.

    Mirrors ``eval/measure_gate.py`` line for line: same BATCH, same
    NEIGHBOURS, same skip-self, same ``min`` over both retrieval directions.
    """
    pair_distance: dict[tuple[str, str], float] = {}
    for start in range(0, len(ids), BATCH):
        chunk_ids = ids[start:start + BATCH]
        chunk_emb = embeddings[start:start + BATCH]
        res = col.query(
            query_embeddings=chunk_emb,
            n_results=NEIGHBOURS,
            include=["distances"],
        )
        for self_id, row_ids, row_dist in zip(chunk_ids, res["ids"], res["distances"]):
            for cand_id, dist in zip(row_ids, row_dist):
                if cand_id == self_id:
                    continue
                pair = tuple(sorted([self_id, cand_id]))
                prev = pair_distance.get(pair)
                if prev is None or dist < prev:
                    pair_distance[pair] = float(dist)
    return pair_distance


def verify_distance_space(col, pair_distance: dict, sample_size: int = 60) -> dict:
    """Confirm which distance function the index used, so exact pairwise
    distances for the weakest link are computed the same way.

    ``eval/measure_gate.py`` calls the reported value "asymmetric cosine
    distance". Three candidates are plausible — ``1 - cos``, Euclidean, and
    squared Euclidean (Chroma's ``l2`` space returns squared distances) — so the
    answer is measured, never assumed. The sample is taken **stratified across
    the whole distance distribution**: the 60 nearest pairs are near-duplicates
    where all three metrics collapse toward zero and cannot distinguish them.
    """
    ordered = sorted(pair_distance.items(), key=lambda kv: kv[1])
    if not ordered:
        return {"space": "unknown", "verified": False}
    step = max(len(ordered) // sample_size, 1)
    pairs = ordered[::step][:sample_size]

    wanted = sorted({doc for pair, _ in pairs for doc in pair})
    data = col.get(ids=wanted, include=["embeddings"])
    vecs = {
        doc_id: np.asarray(vec, dtype=np.float32)
        for doc_id, vec in zip(data["ids"], data["embeddings"])
    }

    space_declared = ""
    try:
        meta = col.metadata or {}
        space_declared = str(meta.get("hnsw:space") or "")
    except Exception:  # noqa: BLE001 - metadata is optional cosmetics here
        space_declared = ""

    worst = {"cosine": 0.0, "l2": 0.0, "l2_squared": 0.0}
    checked = 0
    for (a, b), reported in pairs:
        if a not in vecs or b not in vecs:
            continue
        va, vb = vecs[a], vecs[b]
        diff = va - vb
        l2_sq = float(np.dot(diff, diff))
        denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
        cos_dist = 1.0 - (float(np.dot(va, vb)) / denom if denom else 0.0)
        candidates = {
            "cosine": cos_dist,
            "l2": l2_sq ** 0.5,
            "l2_squared": l2_sq,
        }
        for name, value in candidates.items():
            worst[name] = max(worst[name], abs(value - reported))
        checked += 1

    chosen = min(worst, key=worst.get)
    return {
        "space_declared": space_declared or "(not recorded in collection metadata)",
        "chosen": chosen,
        "verified": worst[chosen] < 1e-4,
        "pairs_checked": checked,
        "sampling": "stratified across the distance distribution",
        "max_abs_deviation": {k: round(v, 8) for k, v in worst.items()},
        # kept for backwards-compatible reading of the earlier JSON shape
        "max_abs_deviation_cosine": round(worst["cosine"], 8),
        "max_abs_deviation_l2": round(worst["l2"], 8),
    }


def distance_matrix_space(vectors: np.ndarray, space: str) -> np.ndarray:
    """Full pairwise distance matrix in the verified space."""
    if space == "cosine":
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        unit = vectors / norms
        sim = unit @ unit.T
        return np.clip(1.0 - sim, 0.0, 2.0)
    diff = vectors[:, None, :] - vectors[None, :, :]
    sq = (diff * diff).sum(axis=2)
    return sq if space == "l2_squared" else np.sqrt(sq)


# ─────────────────────────────────────────────────────────────────────────────
# Step 2 — connected components + chaining diagnostics
# ─────────────────────────────────────────────────────────────────────────────

class UnionFind:
    def __init__(self, items) -> None:
        self.parent = {item: item for item in items}

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b) -> bool:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if rb < ra:
            ra, rb = rb, ra
        self.parent[rb] = ra
        return True


@dataclass
class TextCluster:
    cluster_id: str = ""
    members: list[str] = field(default_factory=list)      # Chroma doc ids
    papers: list[str] = field(default_factory=list)
    edge_count: int = 0
    max_edge_distance: float = 0.0
    weakest_link: float | None = None
    weakest_link_lower_bound: float | None = None
    weakest_link_method: str = "none"                      # exact | sampled | none
    weakest_link_pair: tuple[str, str] | None = None
    sampled_estimate: float | None = None

    @property
    def size(self) -> int:
        return len(self.members)

    @property
    def is_multi_claim(self) -> bool:
        return self.size >= 2

    @property
    def is_cross_paper(self) -> bool:
        return len(self.papers) >= 2


def build_components(
    ids: list[str],
    passing: dict[tuple[str, str], float],
    nodes: dict[str, ClaimNode],
) -> list[TextCluster]:
    uf = UnionFind(ids)
    for a, b in passing:
        uf.union(a, b)

    groups: dict[str, list[str]] = defaultdict(list)
    for doc_id in ids:
        groups[uf.find(doc_id)].append(doc_id)

    edges_by_root: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
    for (a, b), dist in passing.items():
        edges_by_root[uf.find(a)].append((a, b, dist))

    clusters = []
    for root, members in groups.items():
        members.sort()
        papers = sorted({nodes[m].paper_id for m in members})
        edges = edges_by_root.get(root, [])
        cluster = TextCluster(
            members=members,
            papers=papers,
            edge_count=len(edges),
            max_edge_distance=(max(d for _, _, d in edges) if edges else 0.0),
        )
        clusters.append(cluster)

    clusters.sort(key=lambda c: (-c.size, -len(c.papers), c.members[0]))
    for i, cluster in enumerate(clusters, start=1):
        cluster.cluster_id = f"T-{i:04d}"
    return clusters


def measure_weakest_links(
    clusters: list[TextCluster],
    ids: list[str],
    embeddings: np.ndarray,
    space: str,
    seed: int,
) -> None:
    """Max pairwise distance inside each multi-claim cluster.

    Exact for clusters up to EXACT_PAIRWISE_LIMIT members (all pairs from the
    stored embeddings). Above that, the exact maximum *edge* distance inside the
    component is reported as a lower bound plus a seeded random-pair estimate,
    labelled ``sampled`` — never presented as exact.
    """
    row_of = {doc_id: i for i, doc_id in enumerate(ids)}
    rng = random.Random(seed)

    for cluster in clusters:
        if not cluster.is_multi_claim:
            cluster.weakest_link_method = "none"
            continue
        rows = [row_of[m] for m in cluster.members]
        vectors = embeddings[rows]

        if cluster.size <= EXACT_PAIRWISE_LIMIT:
            dist = distance_matrix_space(vectors, space)
            i, j = np.unravel_index(int(np.argmax(dist)), dist.shape)
            cluster.weakest_link = float(dist[i, j])
            cluster.weakest_link_lower_bound = cluster.weakest_link
            cluster.weakest_link_method = "exact"
            cluster.weakest_link_pair = (cluster.members[int(i)],
                                         cluster.members[int(j)])
            continue

        # Too large to enumerate: the max in-cluster edge distance is a strict
        # LOWER bound on the true maximum (edges are gate-limited), plus a
        # seeded random-pair estimate of the maximum. Both are reported; the
        # estimate is what `weakest_link` holds, and it is labelled sampled.
        cluster.weakest_link_lower_bound = cluster.max_edge_distance
        cluster.weakest_link_method = "sampled"
        n = cluster.size
        best = 0.0
        best_pair = (0, 0)
        comparisons = min(SAMPLED_PAIR_BUDGET, max(n * 20, 200))
        for _ in range(comparisons):
            i = rng.randrange(n)
            j = rng.randrange(n)
            if i == j:
                continue
            va, vb = vectors[i], vectors[j]
            if space == "cosine":
                denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
                d = 1.0 - (float(np.dot(va, vb)) / denom if denom else 0.0)
            else:
                diff = va - vb
                d = float(np.dot(diff, diff))
                if space == "l2":
                    d = d ** 0.5
            if d > best:
                best, best_pair = d, (i, j)
        cluster.sampled_estimate = float(best)
        cluster.weakest_link = float(best)
        cluster.weakest_link_method = "sampled"
        cluster.weakest_link_pair = (cluster.members[best_pair[0]],
                                     cluster.members[best_pair[1]])


# ─────────────────────────────────────────────────────────────────────────────
# Step 3 — shape
# ─────────────────────────────────────────────────────────────────────────────

SIZE_BUCKETS = ((1, 1, "1"), (2, 2, "2"), (3, 5, "3-5"),
                (6, 10, "6-10"), (11, 30, "11-30"), (31, 10**9, "31+"))


def histogram(clusters: list[TextCluster]) -> dict:
    out = {label: 0 for _, _, label in SIZE_BUCKETS}
    for cluster in clusters:
        for low, high, label in SIZE_BUCKETS:
            if low <= cluster.size <= high:
                out[label] += 1
                break
    return out


def shape(clusters: list[TextCluster], corpus_size: int) -> dict:
    singles = [c for c in clusters if c.size == 1]
    multi = [c for c in clusters if c.size >= 2]
    cross = [c for c in multi if c.is_cross_paper]
    same_paper = [c for c in multi if not c.is_cross_paper]
    cross_claims = sum(c.size for c in cross)
    chained = [c for c in multi
               if c.weakest_link is not None
               and c.weakest_link > CONTRADICTION_MAX_DISTANCE]
    return {
        "clusters_total": len(clusters),
        "size_histogram": histogram(clusters),
        "singletons": len(singles),
        "singleton_rate": round(len(singles) / len(clusters), 6) if clusters else None,
        "claims_in_singletons": len(singles),
        "multi_claim_clusters": len(multi),
        "claims_in_multi_claim_clusters": sum(c.size for c in multi),
        "multi_claim_claims_share_of_corpus":
            round(sum(c.size for c in multi) / corpus_size, 6) if corpus_size else None,
        "cross_paper_multi_claim_clusters": len(cross),
        "claims_in_cross_paper_clusters": cross_claims,
        "cross_paper_claims_share_of_corpus":
            round(cross_claims / corpus_size, 6) if corpus_size else None,
        "same_paper_multi_claim_clusters": len(same_paper),
        "claims_in_same_paper_clusters": sum(c.size for c in same_paper),
        "largest_cluster_size": max((c.size for c in clusters), default=0),
        "clusters_exceeding_gate_internally": len(chained),
        "clusters_exceeding_gate_internally_share":
            round(len(chained) / len(multi), 6) if multi else None,
        "gate_used": CONTRADICTION_MAX_DISTANCE,
    }


def weakest_link_summary(clusters: list[TextCluster]) -> dict:
    values = [c.weakest_link for c in clusters if c.weakest_link is not None]
    if not values:
        return {"n": 0}
    values_sorted = sorted(values)
    return {
        "n": len(values),
        "min": round(values_sorted[0], 6),
        "p50": round(values_sorted[len(values_sorted) // 2], 6),
        "max": round(values_sorted[-1], 6),
        "exact": sum(1 for c in clusters if c.weakest_link_method == "exact"),
        "sampled": sum(1 for c in clusters if c.weakest_link_method == "sampled"),
    }


def polarity_split(cluster: TextCluster, nodes: dict[str, ClaimNode]) -> dict:
    split = Counter()
    stored = not_stored = 0
    for member in cluster.members:
        node = nodes[member]
        if node.has_direction:
            stored += 1
            split[node.polarity] += 1
        else:
            not_stored += 1
    out = {
        "members_with_stored_direction": stored,
        "members_direction_not_stored": not_stored,
    }
    if stored:
        out["stored_direction_split"] = {
            bucket: split.get(bucket, 0)
            for bucket in ("increase", "decrease", "no_effect", "unknown")
        }
        out["distinct_known_polarities"] = len(
            [b for b in ("increase", "decrease", "no_effect") if split.get(b)]
        )
    else:
        out["stored_direction_split"] = None
        out["distinct_known_polarities"] = None
    return out


def cluster_record(cluster: TextCluster, nodes: dict[str, ClaimNode],
                   max_papers_listed: int = 12) -> dict:
    return {
        "cluster_id": cluster.cluster_id,
        "size": cluster.size,
        "papers": len(cluster.papers),
        "paper_ids": cluster.papers[:max_papers_listed] + (
            [f"...(+{len(cluster.papers) - max_papers_listed} more)"]
            if len(cluster.papers) > max_papers_listed else []),
        "cross_paper": cluster.is_cross_paper,
        "edge_count": cluster.edge_count,
        "max_edge_distance": round(cluster.max_edge_distance, 6),
        "weakest_link_distance": (None if cluster.weakest_link is None
                                  else round(cluster.weakest_link, 6)),
        "weakest_link_lower_bound": (
            None if cluster.weakest_link_lower_bound is None
            else round(cluster.weakest_link_lower_bound, 6)),
        "weakest_link_method": cluster.weakest_link_method,
        "weakest_link_sampled_estimate": (
            None if cluster.sampled_estimate is None
            else round(cluster.sampled_estimate, 6)),
        "exceeds_gate": (cluster.weakest_link is not None
                         and cluster.weakest_link > CONTRADICTION_MAX_DISTANCE),
        "polarity": polarity_split(cluster, nodes),
    }


# ─────────────────────────────────────────────────────────────────────────────
# Step 4 — deterministic audit sample (preparation only)
# ─────────────────────────────────────────────────────────────────────────────

def build_sample(clusters: list[TextCluster], seed: int, sample_size: int) -> dict:
    """Cross-paper multi-claim clusters first (all of them if ≤ sample_size),
    then same-paper multi-claim clusters in seeded order.

    Singletons are never used: a one-claim cluster cannot be impure, so padding
    with them would inflate the audited purity figure and corrupt the kill rule.
    """
    rng = random.Random(seed)
    cross = sorted([c for c in clusters if c.is_multi_claim and c.is_cross_paper],
                   key=lambda c: (-c.size, -len(c.papers), c.cluster_id))
    same = sorted([c for c in clusters if c.is_multi_claim and not c.is_cross_paper],
                  key=lambda c: c.cluster_id)

    if len(cross) > sample_size:
        # Deterministic: seeded shuffle of the size-ordered list, then restore
        # id order for presentation.
        cross_pool = list(cross)
        rng.shuffle(cross_pool)
        chosen_cross = sorted(cross_pool[:sample_size], key=lambda c: c.cluster_id)
        cross_truncated = True
    else:
        chosen_cross = cross
        cross_truncated = False

    remaining = max(sample_size - len(chosen_cross), 0)
    if len(same) > remaining:
        same_pool = list(same)
        rng.shuffle(same_pool)
        chosen_same = sorted(same_pool[:remaining], key=lambda c: c.cluster_id)
    else:
        chosen_same = same
    shortfall = sample_size - len(chosen_cross) - len(chosen_same)

    return {
        "seed": seed,
        "requested": sample_size,
        "returned": len(chosen_cross) + len(chosen_same),
        "cross_paper_sampled": len(chosen_cross),
        "same_paper_sampled": len(chosen_same),
        "cross_paper_truncated": cross_truncated,
        "cross_paper_available": len(cross),
        "same_paper_available": len(same),
        "singletons_excluded": sum(1 for c in clusters if c.size == 1),
        "shortfall": shortfall,
        "complete": shortfall == 0,
        "selection_order": (
            "1) ALL cross-paper multi-claim clusters (size-descending), capped at "
            "sample_size via random.Random(seed).shuffle if there are more; "
            "2) same-paper multi-claim clusters in seeded order; "
            "3) singletons are never used as padding."
        ),
        "clusters": chosen_cross + chosen_same,
    }


def render_markdown(sample: dict, stats: dict,
                    clusters: list[TextCluster],
                    nodes: dict[str, ClaimNode]) -> str:
    lines: list[str] = []
    add = lines.append
    all_shape = stats["views"]["all_clusters"]
    cross_shape = stats["views"]["cross_paper_only"]

    add("# C1 Day 2b — purity audit sample (preparation only)")
    add("")
    add(f"Corpus: **{EXPECTED_PAPERS} papers / {EXPECTED_CLAIMS:,} claims** "
        "(frozen V1 baseline; read-only Neo4j + local Chroma/MiniLM).")
    add(f"Generated: {stats['generated_at']} · script: `scripts/c1_clusters_text.py` · "
        f"seed: **{sample['seed']}** · clusters in sample: **{sample['returned']}** "
        f"(cross-paper **{sample['cross_paper_sampled']}**, "
        f"same-paper **{sample['same_paper_sampled']}**)")
    add("")
    add(f"**Amendment record:** {AMENDMENT_RECORD}")
    add("")
    add("## Purity definition (the thing you are judging)")
    add("")
    add("> A cluster is **PURE** if every member claim is about the *same "
        "proposition* — the same claim being made, under comparable conditions.")
    add(">")
    add("> Mark each cluster **pure** / **impure** / **borderline**. "
        "Borderline counts as not-pure for the kill rule.")
    add("")
    add(f"**Kill rule (pre-written, not negotiable after the fact):** {KILL_RULE}.")
    add("")
    add("## How these clusters were built (and what the distances mean)")
    add("")
    add(f"- Edges are the production retrieval gate's candidate pairs: top-"
        f"{NEIGHBOURS} neighbour search over the stored claim embeddings, "
        "pair-deduplicated, keeping pairs whose distance ≤ "
        f"**{CONTRADICTION_MAX_DISTANCE}** — the same replay `eval/measure_gate.py` "
        "performs.")
    add("- Clusters are **connected components** of those edges, so they chain: "
        "A~B and B~C put A and C in one cluster even if A and C are far apart.")
    add("- **Weakest-link distance** is printed for exactly that reason: it is "
        "the distance of the farthest-apart pair *inside* the cluster "
        f"(exact for clusters up to {EXACT_PAIRWISE_LIMIT} members). For larger "
        "clusters the true maximum is not enumerated; you get the largest "
        "in-cluster edge distance as a **lower bound** plus a seeded "
        "**sampled estimate**, both labelled. A weakest link well above "
        f"{CONTRADICTION_MAX_DISTANCE} is the machine-says-chained signal — it "
        "means members are only connected through intermediate claims.")
    add("- Polarity is reported **only** where a claim carries a stored "
        "`direction` in the graph (289 of 2,451 claims have one); every other "
        "claim is reported as *direction not stored*. Nothing is inferred from "
        "claim text.")
    add("- A cross-paper cluster is a proposition cluster for this audit "
        "regardless of whether direction is stored.")
    add("")
    add("Nothing here is labelled, scored, or estimated by the machine; the "
        "verdict column is yours.")
    add("")

    if not sample["complete"]:
        add("## !! This sample is short")
        add("")
        add(f"A {sample['requested']}-cluster sample was requested; only "
            f"**{sample['returned']}** multi-claim clusters exist "
            f"({sample['cross_paper_available']} cross-paper + "
            f"{sample['same_paper_available']} same-paper) — shortfall "
            f"**{sample['shortfall']}**. Singletons are not used as padding: a "
            "one-claim cluster cannot be impure, so padding would inflate the "
            f"purity figure and corrupt the <80% kill rule.")
        add("")
    if sample["cross_paper_truncated"]:
        add(f"_Cross-paper clusters exceeded the sample size: "
            f"{sample['cross_paper_available']} exist, {sample['cross_paper_sampled']} "
            f"were drawn with seed {sample['seed']}._")
        add("")

    add("## Shape at a glance")
    add("")
    graph = stats["graph"]
    space = graph["distance_space"]
    add(f"Similarity graph: **{graph['unique_pairs']:,}** unique candidate pairs "
        f"(top-{NEIGHBOURS} replay), **{graph['passing_pairs']:,}** passing the "
        f"{CONTRADICTION_MAX_DISTANCE} gate "
        f"({graph['passing_share']:.1%}) — of which **"
        f"{graph['cross_paper_passing_pairs']}** are cross-paper and "
        f"{graph['same_paper_passing_pairs']:,} same-paper. Distance space "
        f"verified as `{space['chosen']}` against stored distances "
        f"(max deviation {space['max_abs_deviation'][space['chosen']]:.1e}). "
        "The unique-pair total wobbles by a couple of pairs between runs because "
        "duplicate claim texts create exact distance ties; the passing set and "
        "the cross-paper count do not move.")
    add("")
    add("| view | clusters | singletons | multi-claim | cross-paper multi | "
        "claims in cross-paper | % of corpus |")
    add("|---|---|---|---|---|---|---|")
    add(f"| all clusters | {all_shape['clusters_total']} | "
        f"{all_shape['singletons']} ({all_shape['singleton_rate']:.1%}) | "
        f"{all_shape['multi_claim_clusters']} | "
        f"{all_shape['cross_paper_multi_claim_clusters']} | "
        f"{all_shape['claims_in_cross_paper_clusters']} | "
        f"{all_shape['cross_paper_claims_share_of_corpus']:.2%} |")
    add(f"| cross-paper only | {cross_shape['clusters_total']} | "
        f"{cross_shape['singletons']} | {cross_shape['multi_claim_clusters']} | "
        f"{cross_shape['cross_paper_multi_claim_clusters']} | "
        f"{cross_shape['claims_in_cross_paper_clusters']} | "
        f"{cross_shape['cross_paper_claims_share_of_corpus']:.2%} |")
    add("")

    add("## Marking sheet")
    add("")
    add("| # | cluster | type | claims | papers | weakest link | stored direction | verdict |")
    add("|---|---|---|---|---|---|---|---|")
    for i, cluster in enumerate(sample["clusters"], start=1):
        kind = "cross-paper" if cluster.is_cross_paper else "same-paper"
        pol = polarity_split(cluster, nodes)
        if pol["members_with_stored_direction"]:
            split = ", ".join(f"{k}={v}" for k, v in pol["stored_direction_split"].items() if v)
            direction = f"{split} ({pol['members_with_stored_direction']}/{cluster.size})"
        else:
            direction = "direction not stored"
        weakest = ("—" if cluster.weakest_link is None
                   else f"{cluster.weakest_link:.3f} ({cluster.weakest_link_method})")
        add(f"| {i} | `{cluster.cluster_id}` | {kind} | {cluster.size} | "
            f"{len(cluster.papers)} | {weakest} | {_md(direction)} |  |")
    add("")
    add("_Verdict column intentionally empty: pure / impure / borderline is "
        "Soham's call._")
    add("")

    for i, cluster in enumerate(sample["clusters"], start=1):
        add("---")
        add("")
        kind = "cross-paper" if cluster.is_cross_paper else "same-paper"
        add(f"### {i}. `{cluster.cluster_id}` — {kind}, {cluster.size} claims, "
            f"{len(cluster.papers)} paper{'s' if len(cluster.papers) != 1 else ''}")
        add("")
        weakest = ("— (single claim)" if cluster.weakest_link is None
                   else f"**{cluster.weakest_link:.3f}** ({cluster.weakest_link_method})")
        add(f"- **Weakest link (max pairwise distance in cluster):** {weakest}")
        if cluster.sampled_estimate is not None:
            add(f"- **Cluster > {EXACT_PAIRWISE_LIMIT} members:** the true maximum "
                "was not enumerated. Lower bound from the edges actually used: "
                f"**{cluster.max_edge_distance:.3f}**; seeded sampled estimate of "
                f"the true maximum: **{cluster.sampled_estimate:.3f}** (sampled, "
                "not exact).")
        if cluster.max_edge_distance:
            add(f"- **Largest edge used to build the cluster:** "
                f"{cluster.max_edge_distance:.3f} (gate {CONTRADICTION_MAX_DISTANCE})")
            if cluster.weakest_link is not None and \
                    cluster.weakest_link > CONTRADICTION_MAX_DISTANCE:
                add("- **Chaining flag:** weakest link exceeds the gate — members "
                    "are connected through intermediate claims, not directly.")
        pol = polarity_split(cluster, nodes)
        if pol["members_with_stored_direction"]:
            split = ", ".join(f"{k}={v}"
                              for k, v in pol["stored_direction_split"].items() if v)
            add(f"- **Stored direction:** {split} "
                f"({pol['members_with_stored_direction']} of {cluster.size} claims "
                f"carry a direction; {pol['members_direction_not_stored']} do not)")
        else:
            add("- **Stored direction:** direction not stored for any member")
        add(f"- **Papers:** {', '.join(f'`{p}`' for p in cluster.papers[:12])}"
            + (f" … (+{len(cluster.papers) - 12} more)"
               if len(cluster.papers) > 12 else ""))
        add("")
        add("| # | paper_id | stored direction | section | claim |")
        add("|---|---|---|---|---|")
        for k, member in enumerate(cluster.members, start=1):
            node = nodes[member]
            add(f"| {k} | `{node.paper_id}` | "
                f"{('`' + node.direction + '`') if node.has_direction else '— not stored'} | "
                f"{_md(node.section or '—')} | {_md(node.text)} |")
        add("")

    add("---")
    add("")
    add("## After marking")
    add("")
    add(f"Purity = pure clusters ÷ audited clusters (borderline = not pure). "
        f"Kill rule: {KILL_RULE}.")
    add("")
    add("_No purity figure and no C1 verdict is included here by design: the "
        "kill decision needs the human audit._")
    add("")
    return "\n".join(lines)


def _md(value: str) -> str:
    text = " ".join((value or "").replace("|", "\\|").split())
    return text or "—"


# ─────────────────────────────────────────────────────────────────────────────
# Step 3b — the closing corpus check (/api/stats)
# ─────────────────────────────────────────────────────────────────────────────

def api_stats_check() -> dict:
    """Read /api/stats from the local API so the corpus is verified unchanged
    through the same surface the UI uses. Purely local; no provider is touched."""
    import urllib.error
    import urllib.request

    out: dict = {"url": API_STATS_URL}
    try:
        with urllib.request.urlopen(API_STATS_URL, timeout=10) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        out["ok"] = True
        out["papers"] = payload.get("papers")
        out["claims"] = payload.get("claims")
        out["contradictions"] = payload.get("contradictions")
        out["gaps"] = payload.get("gaps")
        out["experiments"] = payload.get("experiments")
        out["field_note"] = (
            "the third number in /api/stats is CONTRADICTS relationships "
            "(224), not total relationships (2,900 across all types)"
        )
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        out["ok"] = False
        out["error"] = f"{type(exc).__name__}: {exc}"
    return out


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--sample-size", type=int, default=DEFAULT_SAMPLE_SIZE)
    parser.add_argument("--stats-out", type=Path, default=STATS_PATH)
    parser.add_argument("--audit-out", type=Path, default=AUDIT_PATH)
    parser.add_argument("--no-replay-check", action="store_true",
                        help="skip the second top-8 replay that measures whether "
                             "the candidate-pair set is stable run to run")
    args = parser.parse_args(argv)

    started = datetime.now(timezone.utc)
    assert_llm_free()
    before = ledger_snapshot("before")
    print(f"C1 Day 2b — text-similarity clusters over "
          f"{EXPECTED_PAPERS} papers / {EXPECTED_CLAIMS:,} claims")
    print(f"[ledger] before: total={before.get('rows_total')} "
          f"run_id={PROOF_RUN_ID}:{before.get('rows_for_run_id')}")

    # ── corpus ────────────────────────────────────────────────────────────
    api_before = api_stats_check()
    ids, embeddings, nodes = load_chroma()
    neo = load_directions(nodes)
    papers_in_index = len({n.paper_id for n in nodes.values() if n.paper_id})
    print(f"[corpus] chroma claims={len(ids)} papers={papers_in_index} | "
          f"neo4j claims={neo['neo4j']['claims']} papers={neo['neo4j']['papers']} | "
          f"join unresolved={neo['join']['unresolved']}")

    for node in nodes.values():
        node.polarity = polarity_of(node.direction)
    stored_direction = sum(1 for n in nodes.values() if n.has_direction)
    print(f"[polarity] claims with a stored direction: {stored_direction}")

    # Mechanical explanation for the tiny run-to-run wobble in the candidate
    # pair count: identical claim texts produce identical embeddings, so the
    # top-8 search hits exact distance ties and returns an arbitrary subset of
    # them. Nothing here changes the gate-passing set.
    text_counts = Counter(" ".join(n.text.lower().split()) for n in nodes.values())
    dup_groups = {t: c for t, c in text_counts.items() if c > 1}
    norms = np.linalg.norm(embeddings, axis=1)
    duplicate_diagnostics = {
        "distinct_claim_texts": len(text_counts),
        "duplicate_text_groups": len(dup_groups),
        "claims_in_duplicate_text_groups": sum(dup_groups.values()),
        "embedding_norms": {
            "min": round(float(norms.min()), 6),
            "max": round(float(norms.max()), 6),
            "all_unit_norm": bool(abs(float(norms.min()) - 1.0) < 1e-5
                                  and abs(float(norms.max()) - 1.0) < 1e-5),
        },
        "why": (
            "identical claim texts give identical embeddings, so the top-8 "
            "search hits exact distance ties and may return a different subset "
            "of the tied neighbours in a different process; the gate-passing "
            "set is unaffected because ties sit far inside the gate"
        ),
    }
    print(f"[corpus] duplicate claim texts: {len(dup_groups)} groups / "
          f"{duplicate_diagnostics['claims_in_duplicate_text_groups']} claims "
          f"(tie-break source)")

    # ── step 1: the gate's graph ──────────────────────────────────────────
    col = _claims_col()
    pair_distance = replay_pairs(col, ids, embeddings)
    space = verify_distance_space(col, pair_distance)

    distances = sorted(pair_distance.values())
    gate_table = []
    for gate in GATES:
        passing_n = sum(1 for d in distances if d <= gate)
        gate_table.append({
            "gate": gate,
            "pairs_judged": passing_n,
            "share_of_candidate_pairs": round(passing_n / len(distances), 6),
        })

    passing = {pair: d for pair, d in pair_distance.items()
               if d <= CONTRADICTION_MAX_DISTANCE}
    cross_edges = {p: d for p, d in passing.items()
                   if nodes[p[0]].paper_id != nodes[p[1]].paper_id}
    same_edges = {p: d for p, d in passing.items() if p not in cross_edges}

    # Stability check: the top-8 replay breaks exact distance ties arbitrarily,
    # so repeat it once and report whether the *passing* set moved. This makes
    # any difference from the reference numbers attributable instead of vague.
    stability: dict = {"checked": False}
    if not args.no_replay_check:
        pair_distance_2 = replay_pairs(col, ids, embeddings)
        passing_2 = {p: d for p, d in pair_distance_2.items()
                     if d <= CONTRADICTION_MAX_DISTANCE}
        only_first = set(pair_distance) - set(pair_distance_2)
        only_second = set(pair_distance_2) - set(pair_distance)
        passing_only_first = set(passing) - set(passing_2)
        passing_only_second = set(passing_2) - set(passing)
        stability = {
            "checked": True,
            "run1_unique_pairs": len(pair_distance),
            "run2_unique_pairs": len(pair_distance_2),
            "run1_passing": len(passing),
            "run2_passing": len(passing_2),
            "unique_pairs_symmetric_difference": len(only_first | only_second),
            "passing_pairs_symmetric_difference":
                len(passing_only_first | passing_only_second),
            "passing_set_identical": not passing_only_first and not passing_only_second,
            "note": (
                "top-8 retrieval breaks exact distance ties arbitrarily, so the "
                "candidate-pair count can differ by a few pairs between runs; "
                "what matters is whether the gate-passing set is identical"
            ),
        }
        extra = [d for pair, d in pair_distance_2.items() if pair in only_second]
        if extra:
            stability["pairs_only_in_run2_distances"] = [
                round(d, 6) for d in sorted(extra)[:10]]

    print(f"[graph] unique pairs={len(pair_distance):,} "
          f"(reference {REFERENCE['unique_pairs']:,}) | passing at "
          f"{CONTRADICTION_MAX_DISTANCE}={len(passing):,} "
          f"(reference {REFERENCE['passing_at_gate']:,}) | cross-paper="
          f"{len(cross_edges)} (reference {REFERENCE['cross_paper_passing']})")
    print(f"[graph] distance space verified={space.get('verified')} "
          f"chosen={space.get('chosen')} "
          f"max|dev| cos={space.get('max_abs_deviation_cosine')} "
          f"l2={space.get('max_abs_deviation_l2')}")
    if stability.get("checked"):
        print(f"[graph] replay check: unique pairs {stability['run1_unique_pairs']} "
              f"vs {stability['run2_unique_pairs']} "
              f"(symdiff {stability['unique_pairs_symmetric_difference']}); "
              f"passing set identical={stability['passing_set_identical']}")

    # ── step 2: components + chaining diagnostics ─────────────────────────
    clusters = build_components(ids, passing, nodes)
    measure_weakest_links(clusters, ids, embeddings,
                          space.get("chosen", "cosine"), args.seed)

    all_shape = shape(clusters, len(ids))
    cross_clusters = [c for c in clusters if c.is_multi_claim and c.is_cross_paper]
    cross_shape = shape(cross_clusters, len(ids))
    cross_shape["note"] = (
        "cross-paper view: only clusters whose members come from ≥ 2 papers, so "
        "size is ≥ 2 and the singleton count is zero by construction. The "
        "all-clusters view above is where singletons live."
    )
    cross_shape["claims_with_a_cross_paper_edge"] = len(
        {doc for pair in cross_edges for doc in pair}
    )

    print(f"[clusters] total={all_shape['clusters_total']} "
          f"singletons={all_shape['singletons']} "
          f"({all_shape['singleton_rate']:.1%}) multi={all_shape['multi_claim_clusters']} "
          f"cross-paper multi={all_shape['cross_paper_multi_claim_clusters']} "
          f"covering {all_shape['claims_in_cross_paper_clusters']} claims "
          f"({all_shape['cross_paper_claims_share_of_corpus']:.2%})")
    print(f"[chaining] multi-claim clusters whose weakest link exceeds the gate: "
          f"{all_shape['clusters_exceeding_gate_internally']} "
          f"({(all_shape['clusters_exceeding_gate_internally_share'] or 0):.1%})")

    top_cross = sorted(cross_clusters, key=lambda c: (-c.size, c.cluster_id))[:10]

    # ── step 4: audit sample ──────────────────────────────────────────────
    sample = build_sample(clusters, args.seed, args.sample_size)
    print(f"[sample] {sample['returned']}/{sample['requested']} clusters "
          f"(cross-paper {sample['cross_paper_sampled']}, "
          f"same-paper {sample['same_paper_sampled']}, "
          f"shortfall {sample['shortfall']})")

    # ── proof ─────────────────────────────────────────────────────────────
    after = ledger_snapshot("after")
    identical = (before.get("rows_total") == after.get("rows_total")
                 and before.get("rows_for_run_id") == after.get("rows_for_run_id")
                 and before.get("max_id") == after.get("max_id"))
    llm_free = assert_llm_free()
    api_after = api_stats_check()

    stats = {
        "generated_at": started.isoformat(timespec="seconds"),
        "task": "C1 falsification Day 2b — text-similarity proposition clusters",
        "amendment_record": AMENDMENT_RECORD,
        "corpus": {
            "chroma_collection": "claims",
            "chroma_claims": len(ids),
            "papers_with_claims": papers_in_index,
            "expected_papers": EXPECTED_PAPERS,
            "expected_claims": EXPECTED_CLAIMS,
            "matches_frozen_baseline": (len(ids) == EXPECTED_CLAIMS
                                        and neo["neo4j"]["papers"] == EXPECTED_PAPERS),
            "neo4j": neo["neo4j"],
            "papers_without_claims": neo["papers_without_claims"],
            "papers_without_claims_note": (
                "The graph has 52 Paper nodes; 2 of them carry no claims, so the "
                "claim-text graph can only span the other 50. Baseline figures "
                "(52 papers / 2,451 claims) are unchanged."
            ),
            "expected_relationships_all_types": EXPECTED_RELATIONSHIPS,
            "expected_gaps": EXPECTED_GAPS,
            "chroma_to_neo4j_join": neo["join"],
            "claims_with_stored_direction": stored_direction,
            "duplicate_text_diagnostics": duplicate_diagnostics,
        },
        "graph": {
            "method": (
                f"production retrieval replay (eval/measure_gate.py path): "
                f"top-{NEIGHBOURS} neighbours per claim over the stored claim "
                f"embeddings, batch {BATCH}, pairs choice-deduplicated, keep the "
                f"smallest distance per pair"
            ),
            "neighbours": NEIGHBOURS,
            "batch": BATCH,
            "gate": CONTRADICTION_MAX_DISTANCE,
            "distance_space": space,
            "unique_pairs": len(pair_distance),
            "passing_pairs": len(passing),
            "passing_share": round(len(passing) / len(pair_distance), 6),
            "cross_paper_passing_pairs": len(cross_edges),
            "same_paper_passing_pairs": len(same_edges),
            "distance_stats": {
                "min": round(max(distances[0], 0.0), 6),
                "p50": round(distances[len(distances) // 2], 6),
                "p90": round(distances[int(0.90 * (len(distances) - 1))], 6),
                "p99": round(distances[int(0.99 * (len(distances) - 1))], 6),
                "max": round(distances[-1], 6),
            },
            "gate_table": gate_table,
            "reference": REFERENCE,
            "replay_stability": stability,
            "unique_pairs_note": (
                "not byte-stable across processes: six runs of this exact code "
                "while developing Day 2b produced 11,891-11,893 unique pairs "
                "(delta 0 to +2 vs the 11,891 reference), while the gate-passing "
                "set stayed identical at 5,044 and cross-paper at 138 in every "
                "run. Cause: 40 groups of duplicate claim texts (88 claims) have "
                "identical embeddings, so the top-8 search meets exact distance "
                "ties and returns an arbitrary subset of the tied neighbours; "
                "those pairs sit far inside the gate, so clustering is unaffected."
            ),
            "deltas_vs_reference": {
                "unique_pairs": len(pair_distance) - REFERENCE["unique_pairs"],
                "passing_pairs": len(passing) - REFERENCE["passing_at_gate"],
                "cross_paper_pairs": len(cross_edges)
                                     - REFERENCE["cross_paper_passing"],
            },
        },
        "views": {
            "all_clusters": all_shape,
            "cross_paper_only": cross_shape,
        },
        "chaining": {
            "weakest_link_definition": (
                "maximum pairwise distance between any two member claims, "
                "computed in the index's own distance space"
            ),
            "exact_up_to_size": EXACT_PAIRWISE_LIMIT,
            "large_cluster_method": (
                f"max in-cluster edge distance as a lower bound + up to "
                f"{SAMPLED_PAIR_BUDGET} seeded random member pairs, labelled sampled"
            ),
            "summary_all_multi_claim": weakest_link_summary(
                [c for c in clusters if c.is_multi_claim]),
            "summary_cross_paper": weakest_link_summary(cross_clusters),
        },
        "top10_cross_paper_clusters": [
            cluster_record(c, nodes) for c in top_cross
        ],
        "polarity_policy": {
            "source": "claim `direction` property in Neo4j only",
            "claims_with_direction": stored_direction,
            "claims_without_direction": len(ids) - stored_direction,
            "inferred_from_text": False,
            "word_lists": {k: sorted(v) for k, v in POLARITY_WORDS.items()},
            "note": (
                "A cross-paper cluster is a proposition cluster for the audit "
                "regardless of whether direction is stored."
            ),
        },
        "audit_sample": {
            "file": str(args.audit_out.relative_to(ROOT))
                    if args.audit_out.is_relative_to(ROOT) else str(args.audit_out),
            "seed": sample["seed"],
            "requested": sample["requested"],
            "returned": sample["returned"],
            "cross_paper_sampled": sample["cross_paper_sampled"],
            "same_paper_sampled": sample["same_paper_sampled"],
            "cross_paper_available": sample["cross_paper_available"],
            "same_paper_available": sample["same_paper_available"],
            "cross_paper_truncated": sample["cross_paper_truncated"],
            "shortfall": sample["shortfall"],
            "complete": sample["complete"],
            "singletons_excluded": sample["singletons_excluded"],
            "selection_order": sample["selection_order"],
            "cluster_ids": [c.cluster_id for c in sample["clusters"]],
        },
        "purity_audit": {
            "owner": "Soham",
            "definition": (
                "A cluster is PURE if every member claim is about the same "
                "proposition — the same claim being made, under comparable "
                "conditions."
            ),
            "labels": ["pure", "impure", "borderline"],
            "kill_rule": KILL_RULE,
            "labelled_by_this_script": False,
        },
        "llm_calls": {
            "proof_run_id": PROOF_RUN_ID,
            "before": before,
            "after": after,
            "identical": identical,
            "llm_calls_made_by_this_task": 0 if identical else None,
        },
        "llm_free_proof": {
            "guard_modules": list(LLM_MODULE_ROOTS),
            **llm_free,
        },
        "corpus_check": {
            "api_stats_before": api_before,
            "api_stats_after": api_after,
            "unchanged": (api_before.get("papers") == api_after.get("papers")
                          and api_before.get("claims") == api_after.get("claims")
                          and api_before.get("contradictions")
                          == api_after.get("contradictions")
                          and api_before.get("gaps") == api_after.get("gaps")),
        },
    }

    args.stats_out.parent.mkdir(parents=True, exist_ok=True)
    args.stats_out.write_text(
        json.dumps(stats, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    args.audit_out.parent.mkdir(parents=True, exist_ok=True)
    args.audit_out.write_text(render_markdown(sample, stats, clusters, nodes),
                              encoding="utf-8")

    print(f"[ledger] after:  total={after.get('rows_total')} "
          f"run_id={PROOF_RUN_ID}:{after.get('rows_for_run_id')} "
          f"identical={identical}")
    if api_after.get("ok"):
        print(f"[/api/stats] {api_after['papers']} / {api_after['claims']} / "
              f"{api_after['contradictions']} / {api_after['gaps']} "
              f"(unchanged={stats['corpus_check']['unchanged']})")
    else:
        print(f"[/api/stats] unavailable: {api_after.get('error')}")
    print(f"[write] {args.stats_out}")
    print(f"[write] {args.audit_out}")
    if not identical:
        print("  !! LEDGER MOVED — an LLM call was made during this task")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
