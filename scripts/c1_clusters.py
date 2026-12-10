#!/usr/bin/env python
# scripts/c1_clusters.py
"""
C1 falsification, Day 2 prep — proposition clusters over the FROZEN corpus.

What this is
------------
A $0, locally-computed grouping pass over the frozen V1 graph (52 papers /
2,451 claims). It answers one question before anyone spends money on C1's
contradiction logic: *when you group the frozen claims by what they are about
(normalised subject + metric), do propositions actually repeat across papers?*

It is **preparation for a human audit**, not the audit. Nothing here labels a
cluster pure / impure, estimates purity, or pronounces on C1.

Hard constraints honoured by this script
----------------------------------------
* **Zero LLM calls.** No hosted API is reachable from this file: it imports no
  provider SDK and no project LLM/agent module (``--verify-llm-free`` asserts
  that at runtime from ``sys.modules``). Both free tiers are exhausted today,
  and this step is designed to cost $0.
* **Read-only against the corpus.** One Cypher read per entity type. No
  ``CREATE``/``MERGE``/``SET``, no ingestion, no graph writes.
* **No invented fields.** Only the structured claim fields already in the graph
  are used. A claim without a usable subject/metric is *reported*, never
  guessed at — inventing them would need an LLM (forbidden) or a heuristic the
  task did not authorise.
* **No other merging.** Exact normalised grouping first; the only extra merges
  are same-subject groups whose metric labels have MiniLM cosine ≥ 0.90, and
  every one of those is recorded with its similarity.

Pipeline
--------
1. ``fetch_claims``      read all claims + structured fields from Neo4j.
2. ``coverage``          how many have subject AND metric (the clusterable set).
3. ``norm_label``        lowercase, NFKC, unify dash/underscore/slash, drop
                         unit tails and stray punctuation. No thesaurus, no
                         stemming, no LLM expansion.
4. exact groups          ``(subject_norm, metric_norm) -> claims``.
5. embedding merges      same subject, metric labels cosine ≥ 0.90 (local
                         all-MiniLM-L6-v2, already in the stack). Subject-label
                         variants are *measured and reported only* — merging
                         them is not authorised by the brief.
6. polarity split        direction → sign via an explicit word list; plus a
                         value check (two claims claiming magnitudes that
                         differ by > 10% relative).
7. DISPUTE CANDIDATE     ≥ 2 distinct known polarities, or a value conflict.
                         Single-polarity cluster = SETTLED for C1 purposes.
8. stats JSON + a deterministic 60-cluster audit sample for Soham.

Outputs
-------
``reports/c1-day2-cluster-stats.json``   the Day-2 evidence (committed).
``reports/c1-day2-audit-sample.md``      Soham's purity-audit sample (committed).

Usage
-----
    python scripts/c1_clusters.py
    python scripts/c1_clusters.py --seed 20261122 --sample-size 60 --dispute-cap 30
    python scripts/c1_clusters.py --no-embed          # exact grouping only
"""

from __future__ import annotations

import argparse
import json
import os
import random
import re
import sqlite3
import sys
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from neo4j import GraphDatabase  # noqa: E402

from config import (  # noqa: E402
    EMBEDDING_MODEL,
    NEO4J_DATABASE,
    NEO4J_PASSWORD,
    NEO4J_URI,
    NEO4J_USER,
)
from utils.cost_ledger import BASELINE  # noqa: E402  (constants only, no writes)

# ── Frozen corpus identity ──────────────────────────────────────────────────
# The figures every output must be read against (utils/cost_ledger.BASELINE —
# the restore-verified V1 baseline; the retired "48 / 2,389" figures are never
# used in V2 work).
EXPECTED_PAPERS = BASELINE["papers"]
EXPECTED_CLAIMS = BASELINE["claims"]

# The measured cost pass whose llm_calls rows prove this task spent nothing.
PROOF_RUN_ID = "v2step1-full-20261122"

# ── Paths ───────────────────────────────────────────────────────────────────
REPORTS_DIR = ROOT / "reports"
STATS_PATH = REPORTS_DIR / "c1-day2-cluster-stats.json"
AUDIT_PATH = REPORTS_DIR / "c1-day2-audit-sample.md"
LEDGER_PATH = ROOT / "data" / "db" / "llm_cost.db"

# ── Parameters (all printed into the stats file) ────────────────────────────
DEFAULT_SEED = 20261122          # YYYYMMDD of the frozen-pass run id
DEFAULT_SAMPLE_SIZE = 60         # clusters in Soham's audit sample
DISPUTE_CAP = 30                 # at most this many dispute candidates sampled
MERGE_THRESHOLD = 0.90           # MiniLM cosine needed to merge metric labels
VALUE_REL_DIFF = 0.10            # >10% relative gap = conflicting magnitudes
KILL_RULE = "purity < 80% on the human audit kills C1"

# ── Cypher: read-only, one statement, no writes ─────────────────────────────
CLAIMS_QUERY = """
MATCH (c:Claim)
OPTIONAL MATCH (c)-[:EXTRACTED_FROM]->(p:Paper)
RETURN elementId(c)   AS claim_id,
       c.text         AS text,
       c.section      AS section,
       c.subject      AS subject,
       c.predicate    AS predicate,
       c.metric       AS metric,
       c.direction    AS direction,
       c.object_val   AS object_val,
       c.conditions   AS conditions,
       c.evidence_span AS evidence_span,
       c.confidence   AS confidence,
       p.arxiv_id     AS paper_id
"""

# Structured fields whose population this corpus may or may not actually have.
STRUCTURED_FIELDS = ("subject", "predicate", "metric", "direction",
                     "object_val", "conditions", "evidence_span")


# ─────────────────────────────────────────────────────────────────────────────
# Zero-LLM-call proof
# ─────────────────────────────────────────────────────────────────────────────

# Root modules that would mean a hosted provider was in play. `google.protobuf`
# arrives with tokenizers/numpy and is not a provider client, so "google" is not
# listed on its own; only the generative client counts.
LLM_MODULE_ROOTS = ("llm", "agents", "groq", "anthropic", "google.generativeai",
                    "google.generativeai_v1", "openai")


def assert_llm_free() -> dict:
    """Fail loudly if any LLM/provider module is loaded in this process."""
    loaded = sorted(
        name for name in sys.modules
        if any(name == root or name.startswith(root + ".")
               for root in LLM_MODULE_ROOTS)
    )
    if loaded:
        raise RuntimeError(
            "zero-LLM guard tripped — provider/LLM modules imported: "
            f"{loaded}"
        )
    return {"provider_modules_loaded": [], "guard": "passed"}


def ledger_snapshot(label: str) -> dict:
    """llm_calls row counts, read through a READ-ONLY sqlite handle.

    No schema init, no seed, no write: the ledger file is opened ``mode=ro`` so
    this can only ever observe the table.
    """
    snapshot: dict = {"label": label, "table": "llm_calls"}
    if not LEDGER_PATH.exists():
        snapshot.update({"available": False})
        return snapshot
    conn = sqlite3.connect(f"file:{LEDGER_PATH}?mode=ro", uri=True)
    try:
        total = conn.execute("SELECT COUNT(*) FROM llm_calls").fetchone()[0]
        scoped = conn.execute(
            "SELECT COUNT(*) FROM llm_calls WHERE run_id = ?", (PROOF_RUN_ID,)
        ).fetchone()[0]
        max_id = conn.execute(
            "SELECT COALESCE(MAX(id), 0) FROM llm_calls"
        ).fetchone()[0]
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
# Data
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class Claim:
    claim_id: str
    paper_id: str
    text: str
    section: str
    subject: str
    predicate: str
    metric: str
    direction: str
    object_val: str
    conditions: str
    evidence_span: str
    confidence: float | None
    # filled after normalisation
    subject_norm: str = ""
    metric_norm: str = ""
    polarity: str = "unknown"          # increase | decrease | no_effect | unknown
    value: float | None = None

    @property
    def clusterable(self) -> bool:
        return bool(self.subject_norm) and bool(self.metric_norm)


def _text(value) -> str:
    return "" if value is None else str(value)


def fetch_corpus() -> tuple[list[Claim], int]:
    """Read every claim + its structured fields from the local Neo4j corpus."""
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    try:
        with driver.session(database=NEO4J_DATABASE) as session:
            papers = session.run("MATCH (p:Paper) RETURN count(p) AS n").single()["n"]
            rows = [dict(r) for r in session.run(CLAIMS_QUERY)]
    finally:
        driver.close()

    claims = [
        Claim(
            claim_id=_text(r.get("claim_id")),
            paper_id=_text(r.get("paper_id")),
            text=_text(r.get("text")),
            section=_text(r.get("section")),
            subject=_text(r.get("subject")),
            predicate=_text(r.get("predicate")),
            metric=_text(r.get("metric")),
            direction=_text(r.get("direction")),
            object_val=_text(r.get("object_val")),
            conditions=_text(r.get("conditions")),
            evidence_span=_text(r.get("evidence_span")),
            confidence=r.get("confidence"),
        )
        for r in rows
    ]
    return claims, int(papers)


# ─────────────────────────────────────────────────────────────────────────────
# Normalisation (local string processing only — no LLM, no thesaurus)
# ─────────────────────────────────────────────────────────────────────────────

_WS_RE = re.compile(r"\s+")
_DASHES = dict.fromkeys(map(ord, "\u2010\u2011\u2012\u2013\u2014\u2015\u2212"), "-")
_QUOTES = dict.fromkeys(map(ord, "\u2018\u2019\u201a\u201b\u201c\u201d\u201e"), "")

# Unit tails: "accuracy (%)", "error rate [percent]", "latency (ms)" — the unit
# is not part of the proposition, so it is stripped rather than grouped on.
_BRACKETED_UNIT_RE = re.compile(
    r"\s*[\(\[]\s*(?:%|percent|percentage|pct|pp|points?|percent(?:age)? points?"
    r"|ms|milliseconds?|s|secs?|seconds?|min|minutes?|hours?|h"
    r"|tokens?|words?|usd|dollars?|\$|x|times|×)"
    r"\s*[\)\]]\s*$",
    re.IGNORECASE,
)
# "in %", "in percent", "in points", "in milliseconds" — same idea, bare form.
_BARE_UNIT_RE = re.compile(
    r"\s+in\s+(?:%|percent|percentage|pct|points?|percentage points?"
    r"|ms|milliseconds?|seconds?|tokens?|words?)\s*$",
    re.IGNORECASE,
)
# A trailing bare unit without brackets: "accuracy %", "accuracy points".
_TRAILING_UNIT_RE = re.compile(r"\s+(?:%|percent|pct|pp|pp\.)\s*$", re.IGNORECASE)
_LEADING_ARTICLE_RE = re.compile(r"^(?:the|a|an)\s+", re.IGNORECASE)


def norm_label(value: str) -> str:
    """Normalise a subject/metric label for exact grouping.

    Lowercase + NFKC, unify dash/underscore/slash variants, strip unit tails,
    drop stray punctuation, collapse whitespace, drop a leading article.

    Deliberately conservative: no stemming, no synonym expansion, no LLM. Two
    labels that still differ after this are only merged later if their MiniLM
    cosine similarity is ≥ 0.90.
    """
    text = unicodedata.normalize("NFKC", value or "")
    text = text.translate(_DASHES).translate(_QUOTES)
    for _ in range(3):  # "[percent] (%)" style double tails
        before = text
        text = _BRACKETED_UNIT_RE.sub("", text)
        text = _BARE_UNIT_RE.sub("", text)
        text = _TRAILING_UNIT_RE.sub("", text)
        if text == before:
            break
    text = text.replace("_", " ")
    text = re.sub(r"[-/|,;:]+", " ", text)
    text = re.sub(r"[^\w\s%]+", " ", text, flags=re.UNICODE)
    text = text.replace("%", " ")
    text = _WS_RE.sub(" ", text).strip().lower()
    text = _LEADING_ARTICLE_RE.sub("", text)
    text = _WS_RE.sub(" ", text).strip(" .;:-–—")
    return text


# Direction → polarity. Explicit, printed word lists; anything else is
# "unknown" (never silently coerced into a polarity).
POLARITY_INCREASE = frozenset({
    "increases", "increase", "increased", "increasing", "higher", "up",
    "improves", "improve", "improved", "improvement", "gains", "gain",
    "rise", "rises", "positive", "outperformed", "outperforms", "outperform",
    "growth", "grows",
})
POLARITY_DECREASE = frozenset({
    "decreases", "decrease", "decreased", "decreasing", "lower", "down",
    "reduces", "reduce", "reduced", "reduction", "worse", "worsens",
    "worsened", "degrades", "degrade", "degraded", "drop", "drops", "falls",
    "negative", "underperforms", "underperform",
})
POLARITY_NEUTRAL = frozenset({
    "no_effect", "no effect", "none", "no change", "no_change", "unchanged",
    "neutral", "same", "equal", "no_impact", "stable", "flat",
})

POLARITY_WORDS = {
    "increase": POLARITY_INCREASE,
    "decrease": POLARITY_DECREASE,
    "no_effect": POLARITY_NEUTRAL,
}


def polarity_of(direction: str) -> str:
    """Map a raw ``direction`` value to a polarity bucket."""
    key = _WS_RE.sub(" ", (direction or "").strip().lower())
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


_NUM_RE = re.compile(r"(?<![\w.])-?\d{1,3}(?:,\d{3})+(?:\.\d+)?|-?(?<![\w.])\d+(?:\.\d+)?")
_YEAR_RE = re.compile(r"^(?:19|20)\d{2}$")


def first_value(claim: Claim) -> float | None:
    """The claim's claimed magnitude: ``object_val`` if numeric, else the first
    non-year number in its text. ``None`` when the claim states no number."""
    raw = (claim.object_val or "").strip()
    if raw:
        try:
            return float(raw.replace(",", ""))
        except ValueError:
            pass
    for match in _NUM_RE.finditer((claim.text or "").replace(",", "")):
        token = match.group(0)
        if _YEAR_RE.match(token):
            continue
        try:
            return float(token)
        except ValueError:
            continue
    return None


def relative_gap(a: float, b: float) -> float | None:
    hi = max(abs(a), abs(b))
    if hi == 0:
        return None
    return abs(a - b) / hi


# ─────────────────────────────────────────────────────────────────────────────
# Step 2 — grouping
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class Cluster:
    cluster_id: str = ""
    subject_norm: str = ""
    metric_norm: str = ""
    subject_raw: str = ""
    metric_raw: str = ""
    members: list[Claim] = field(default_factory=list)
    merged_from: list[dict] = field(default_factory=list)

    # derived
    polarity_split: dict = field(default_factory=dict)
    dispute: bool = False
    dispute_reasons: list[str] = field(default_factory=list)
    value_conflicts: list[dict] = field(default_factory=list)

    @property
    def size(self) -> int:
        return len(self.members)


def _modal(values) -> str:
    values = [v for v in values if v]
    if not values:
        return ""
    return Counter(values).most_common(1)[0][0]


def coverage(claims: list[Claim]) -> dict:
    """The clusterable set vs every way a claim can be missing a field."""
    total = len(claims)
    has_subject = sum(1 for c in claims if c.subject_norm)
    has_metric = sum(1 for c in claims if c.metric_norm)
    both = sum(1 for c in claims if c.clusterable)
    missing_subject_only = sum(
        1 for c in claims if not c.subject_norm and c.metric_norm
    )
    missing_metric_only = sum(
        1 for c in claims if c.subject_norm and not c.metric_norm
    )
    missing_both = sum(
        1 for c in claims if not c.subject_norm and not c.metric_norm
    )
    assert (
        both + missing_subject_only + missing_metric_only + missing_both == total
    ), "coverage partition does not add up to the corpus size"

    per_field = {}
    for name in STRUCTURED_FIELDS:
        raw_nonempty = sum(
            1 for value in getattr_pair(claims, name) if _text(value).strip()
        )
        normalised_nonempty = None
        if name in ("subject", "metric"):
            normalised_nonempty = sum(
                1 for c in claims if getattr(c, f"{name}_norm")
            )
        per_field[name] = {
            "raw_nonempty": raw_nonempty,
            "normalised_nonempty": normalised_nonempty,
        }

    return {
        "claims_total": total,
        "clusterable_subject_and_metric": both,
        "clusterable_share": round(both / total, 6) if total else 0.0,
        "has_subject": has_subject,
        "has_metric": has_metric,
        "missing_subject_only": missing_subject_only,
        "missing_metric_only": missing_metric_only,
        "missing_subject_and_metric": missing_both,
        "missing_any": total - both,
        "structured_field_population": per_field,
    }


def getattr_pair(claims: list[Claim], name: str):
    return [getattr(c, name) for c in claims]


def build_exact_groups(claims: list[Claim]) -> dict[tuple[str, str], list[Claim]]:
    groups: dict[tuple[str, str], list[Claim]] = defaultdict(list)
    for claim in claims:
        if claim.clusterable:
            groups[(claim.subject_norm, claim.metric_norm)].append(claim)
    return dict(groups)


def embedding_diagnostics(
    groups: dict[tuple[str, str], list[Claim]], threshold: float
) -> dict:
    """Local MiniLM comparison of near-duplicate labels.

    Two separate things are measured, and only the first may change the
    grouping:

    ``merges``
        **Applied.** Same normalised subject, two spellings of the metric,
        cosine ≥ ``threshold``. This is the only extra merging the brief
        authorises.

    ``subject_variants``
        **Reported, never applied.** Same metric, two spellings of the subject
        (e.g. ``OS-Shepherd (9B and 35B)`` vs ``OS-Shepherd (9B and 35B)
        models``). Merging these would change what a proposition cluster means,
        which is the user's call, not this script's — so they are counted and
        listed for the record only.

    Embeddings come from the local ``all-MiniLM-L6-v2`` model already used by
    the stack (``config.EMBEDDING_MODEL``), loaded offline from the local HF
    cache: no network, no hosted API.
    """
    metrics_by_subject: dict[str, list[str]] = defaultdict(list)
    subjects_by_metric: dict[str, list[str]] = defaultdict(list)
    for subject_norm, metric_norm in groups:
        if metric_norm not in metrics_by_subject[subject_norm]:
            metrics_by_subject[subject_norm].append(metric_norm)
        if subject_norm not in subjects_by_metric[metric_norm]:
            subjects_by_metric[metric_norm].append(subject_norm)

    metric_candidates = {
        subject: sorted(metrics)
        for subject, metrics in metrics_by_subject.items()
        if len(metrics) > 1
    }
    subject_candidates = {
        metric: sorted(subjects)
        for metric, subjects in subjects_by_metric.items()
        if len(subjects) > 1
    }

    empty = {
        "merges": [],
        "pairs_compared": 0,
        "max_observed_similarity": None,
        "labels_embedded": 0,
        "subjects_with_multiple_metric_labels": 0,
        "subject_variants": {
            "applied": False,
            "pairs_compared": 0,
            "above_threshold": 0,
            "max_observed_similarity": None,
            "examples": [],
        },
    }
    if not metric_candidates and not subject_candidates:
        return empty

    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
    from sentence_transformers import SentenceTransformer  # local model only

    model = SentenceTransformer(EMBEDDING_MODEL, local_files_only=True)
    labels = sorted(
        {m for metrics in metric_candidates.values() for m in metrics}
        | {s for subjects in subject_candidates.values() for s in subjects}
    )
    vectors = model.encode(labels, normalize_embeddings=True,
                           show_progress_bar=False, batch_size=32)
    index = {label: i for i, label in enumerate(labels)}

    def cosine(a: str, b: str) -> float:
        # normalised vectors → dot product is cosine similarity
        return float(vectors[index[a]] @ vectors[index[b]])

    merges = []
    pairs_compared = 0
    max_similarity = None
    for subject, metrics in sorted(metric_candidates.items()):
        for i in range(len(metrics)):
            for j in range(i + 1, len(metrics)):
                a, b = metrics[i], metrics[j]
                similarity = cosine(a, b)
                pairs_compared += 1
                max_similarity = (similarity if max_similarity is None
                                  else max(max_similarity, similarity))
                if similarity >= threshold:
                    merges.append({
                        "subject_norm": subject,
                        "metric_a": a,
                        "metric_b": b,
                        "cosine_similarity": round(similarity, 6),
                    })
    merges.sort(key=lambda m: (-m["cosine_similarity"], m["subject_norm"]))

    variant_pairs = 0
    variant_max = None
    variants = []
    for metric, subjects in sorted(subject_candidates.items()):
        for i in range(len(subjects)):
            for j in range(i + 1, len(subjects)):
                a, b = subjects[i], subjects[j]
                similarity = cosine(a, b)
                variant_pairs += 1
                variant_max = (similarity if variant_max is None
                               else max(variant_max, similarity))
                if similarity >= threshold:
                    variants.append({
                        "metric_norm": metric,
                        "subject_a": a,
                        "subject_b": b,
                        "cosine_similarity": round(similarity, 6),
                        "applied": False,
                    })
    variants.sort(key=lambda v: (-v["cosine_similarity"], v["metric_norm"]))

    return {
        "merges": merges,
        "pairs_compared": pairs_compared,
        "max_observed_similarity": (round(max_similarity, 6)
                                    if max_similarity is not None else None),
        "labels_embedded": len(labels),
        "subjects_with_multiple_metric_labels": len(metric_candidates),
        "subject_variants": {
            "applied": False,
            "pairs_compared": variant_pairs,
            "above_threshold": len(variants),
            "max_observed_similarity": (round(variant_max, 6)
                                        if variant_max is not None else None),
            "examples": variants[:10],
        },
    }


class UnionFind:
    def __init__(self) -> None:
        self.parent: dict = {}

    def find(self, x):
        self.parent.setdefault(x, x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[max(ra, rb)] = min(ra, rb)


def build_clusters(
    groups: dict[tuple[str, str], list[Claim]], merges: list[dict]
) -> list[Cluster]:
    uf = UnionFind()
    for key in groups:
        uf.find(key)
    for merge in merges:
        uf.union(
            (merge["subject_norm"], merge["metric_a"]),
            (merge["subject_norm"], merge["metric_b"]),
        )

    merged_keys: dict[tuple[str, str], list[tuple[str, str]]] = defaultdict(list)
    for key in groups:
        merged_keys[uf.find(key)].append(key)

    clusters = []
    for root, keys in merged_keys.items():
        members: list[Claim] = []
        for key in sorted(keys):
            members.extend(groups[key])
        members.sort(key=lambda c: (c.paper_id, c.claim_id))
        cluster = Cluster(
            subject_norm=root[0],
            metric_norm=root[1],
            subject_raw=_modal(c.subject for c in members),
            metric_raw=_modal(c.metric for c in members),
            members=members,
        )
        if len(keys) > 1:
            cluster.merged_from = [
                m for m in merges
                if (m["subject_norm"], m["metric_a"]) in keys
                and (m["subject_norm"], m["metric_b"]) in keys
            ]
        clusters.append(cluster)

    clusters.sort(key=lambda c: (-c.size, c.subject_norm, c.metric_norm))
    for i, cluster in enumerate(clusters, start=1):
        cluster.cluster_id = f"C1-{i:04d}"
    return clusters


# ─────────────────────────────────────────────────────────────────────────────
# Step 2b — polarity split and dispute candidates
# ─────────────────────────────────────────────────────────────────────────────

def annotate_clusters(clusters: list[Cluster]) -> None:
    for cluster in clusters:
        split = Counter(c.polarity for c in cluster.members)
        cluster.polarity_split = {
            bucket: split.get(bucket, 0)
            for bucket in ("increase", "decrease", "no_effect", "unknown")
        }

        reasons = []
        known = [b for b in ("increase", "decrease", "no_effect")
                 if cluster.polarity_split[b] > 0]
        if cluster.size >= 2 and len(known) >= 2:
            reasons.append(
                "polarity_conflict:" + "+".join(
                    f"{b}={cluster.polarity_split[b]}" for b in known
                )
            )

        # Value check: only meaningful with ≥ 2 members that state a magnitude.
        valued = [(c, c.value) for c in cluster.members if c.value is not None]
        conflicts = []
        for i in range(len(valued)):
            for j in range(i + 1, len(valued)):
                (ca, va), (cb, vb) = valued[i], valued[j]
                gap = relative_gap(va, vb)
                if gap is not None and gap > VALUE_REL_DIFF:
                    conflicts.append({
                        "claim_a": ca.claim_id,
                        "paper_a": ca.paper_id,
                        "value_a": va,
                        "claim_b": cb.claim_id,
                        "paper_b": cb.paper_id,
                        "value_b": vb,
                        "relative_gap": round(gap, 6),
                    })
        conflicts.sort(key=lambda c: -c["relative_gap"])
        cluster.value_conflicts = conflicts
        if conflicts:
            reasons.append(f"value_conflict:{len(conflicts)}_pairs")

        cluster.dispute = bool(reasons)
        cluster.dispute_reasons = reasons


# ─────────────────────────────────────────────────────────────────────────────
# Step 3 — shape
# ─────────────────────────────────────────────────────────────────────────────

def histogram(clusters: list[Cluster]) -> dict:
    buckets = {"1": 0, "2": 0, "3-5": 0, "6+": 0}
    for cluster in clusters:
        if cluster.size == 1:
            buckets["1"] += 1
        elif cluster.size == 2:
            buckets["2"] += 1
        elif cluster.size <= 5:
            buckets["3-5"] += 1
        else:
            buckets["6+"] += 1
    return buckets


def shape_stats(clusters: list[Cluster], total_claims: int,
                clusterable: int) -> dict:
    multi = [c for c in clusters if c.size >= 2]
    single = [c for c in clusters if c.size == 1]
    disputes = [c for c in clusters if c.dispute]
    claims_in_multi = sum(c.size for c in multi)
    claims_in_disputes = sum(c.size for c in disputes)
    cross_paper = [c for c in multi if len({m.paper_id for m in c.members}) >= 2]
    return {
        "clusters_total": len(clusters),
        "cluster_size_histogram": histogram(clusters),
        "singletons": len(single),
        "singleton_rate": round(len(single) / len(clusters), 6) if clusters else None,
        "multi_claim_clusters": len(multi),
        "multi_claim_clusters_spanning_multiple_papers": len(cross_paper),
        "claims_in_multi_claim_clusters": claims_in_multi,
        "pct_claims_in_multi_claim_clusters_of_all":
            round(claims_in_multi / total_claims, 6) if total_claims else None,
        "pct_claims_in_multi_claim_clusters_of_clusterable":
            round(claims_in_multi / clusterable, 6) if clusterable else None,
        "dispute_candidates": len(disputes),
        "dispute_candidate_claims": claims_in_disputes,
        "dispute_share_of_all_claims":
            round(claims_in_disputes / total_claims, 6) if total_claims else None,
        "dispute_share_of_clusterable":
            round(claims_in_disputes / clusterable, 6) if clusterable else None,
        "settled_clusters": len(clusters) - len(disputes),
        "largest_cluster_size": max((c.size for c in clusters), default=0),
    }


def top_clusters(clusters: list[Cluster], n: int = 10) -> list[dict]:
    rows = []
    for cluster in clusters[:n]:
        rows.append({
            "cluster_id": cluster.cluster_id,
            "subject": cluster.subject_raw,
            "subject_norm": cluster.subject_norm,
            "metric": cluster.metric_raw,
            "metric_norm": cluster.metric_norm,
            "size": cluster.size,
            "papers": len({c.paper_id for c in cluster.members}),
            "polarity_split": cluster.polarity_split,
            "dispute_candidate": cluster.dispute,
            "dispute_reasons": cluster.dispute_reasons,
            "merged_from_metrics": [
                [m["metric_a"], m["metric_b"], m["cosine_similarity"]]
                for m in cluster.merged_from
            ],
        })
    return rows


# ─────────────────────────────────────────────────────────────────────────────
# Step 4 — deterministic audit sample (preparation only)
# ─────────────────────────────────────────────────────────────────────────────

def build_sample(clusters: list[Cluster], seed: int, sample_size: int,
                 dispute_cap: int, allow_singletons: bool = False) -> dict:
    """All dispute candidates up to ``dispute_cap``, filled with settled
    multi-claim clusters chosen by the seeded RNG.

    Singletons are **not** used to pad the sample by default. A one-claim
    cluster cannot be impure by construction, so padding a purity audit with
    them would manufacture a higher purity figure than the clusters deserve —
    exactly the sort of number the <80% kill rule is supposed to measure. When
    the multi-claim pool is too small to reach ``sample_size`` the shortfall is
    reported as a finding, not filled.
    """
    rng = random.Random(seed)

    disputes = sorted([c for c in clusters if c.dispute],
                      key=lambda c: (-c.size, c.cluster_id))
    settled_multi = sorted([c for c in clusters if not c.dispute and c.size >= 2],
                           key=lambda c: c.cluster_id)
    settled_single = sorted([c for c in clusters if not c.dispute and c.size == 1],
                            key=lambda c: c.cluster_id)

    chosen_disputes = (disputes if len(disputes) <= dispute_cap
                       else rng.sample(disputes, dispute_cap))
    chosen_disputes.sort(key=lambda c: c.cluster_id)

    remaining = max(sample_size - len(chosen_disputes), 0)
    chosen_settled = (rng.sample(settled_multi, remaining)
                      if len(settled_multi) > remaining else list(settled_multi))
    chosen_settled.sort(key=lambda c: c.cluster_id)

    shortfall = sample_size - len(chosen_disputes) - len(chosen_settled)
    chosen_singles: list[Cluster] = []
    if allow_singletons and shortfall > 0 and settled_single:
        take = min(shortfall, len(settled_single))
        chosen_singles = sorted(rng.sample(settled_single, take),
                                key=lambda c: c.cluster_id)
        shortfall -= take

    sample = chosen_disputes + chosen_settled + chosen_singles
    return {
        "seed": seed,
        "requested": sample_size,
        "dispute_cap": dispute_cap,
        "returned": len(sample),
        "dispute_candidates_available": len(disputes),
        "dispute_candidates_sampled": len(chosen_disputes),
        "settled_multi_available": len(settled_multi),
        "settled_multi_sampled": len(chosen_settled),
        "settled_singletons_sampled": len(chosen_singles),
        "singletons_allowed": allow_singletons,
        "unfilled": shortfall,
        "complete": shortfall == 0,
        "selection_order": (
            "1) ALL dispute candidates, size-descending by (size, cluster_id), "
            "capped at dispute_cap via random.Random(seed).sample; "
            "2) settled multi-claim clusters by seeded sample. "
            "Singletons are excluded by default because a one-claim cluster "
            "cannot be impure and would inflate the audited purity figure; "
            "pass --fill-with-singletons to pad anyway (the padding is then "
            "recorded and marked in the file)."
        ),
        "clusters": sample,
    }


def _polarity_line(cluster: Cluster) -> str:
    parts = [
        f"{bucket}={count}"
        for bucket, count in cluster.polarity_split.items() if count
    ]
    return ", ".join(parts) if parts else "nothing known"


def render_audit_markdown(sample: dict, stats: dict,
                          all_clusters: list[Cluster]) -> str:
    lines: list[str] = []
    add = lines.append
    shape = stats["clusters"]
    coverage_ = stats["coverage"]

    add("# C1 Day 2 — purity audit sample (preparation only)")
    add("")
    add(f"Corpus: **{EXPECTED_PAPERS} papers / {EXPECTED_CLAIMS:,} claims** "
        "(frozen V1 baseline, read-only from the local Neo4j graph).")
    add(f"Generated: {stats['generated_at']} · script: `scripts/c1_clusters.py` · "
        f"seed: **{sample['seed']}** · clusters in sample: **{sample['returned']}** "
        f"({sample['dispute_candidates_sampled']} dispute candidates, "
        f"{sample['settled_multi_sampled']} settled multi-claim, "
        f"{sample['settled_singletons_sampled']} settled singletons)")
    add("")
    add("## Purity definition (the thing you are judging)")
    add("")
    add("> A cluster is **PURE** if every member claim is about the *same "
        "proposition* — same subject, same metric, comparable conditions.")
    add(">")
    add("> Mark each cluster **pure** / **impure** / **borderline**. "
        "Borderline counts as not-pure for the kill rule.")
    add("")
    add(f"**Kill rule (pre-written, not negotiable after the fact):** "
        f"{KILL_RULE}.")
    add("")
    add("Nothing in this file is labelled or estimated by the machine. Grouping "
        "is normalised-string + local MiniLM only; polarity comes from the "
        "claim's stored `direction` field. No LLM was called to build it.")
    add("")

    # ── the honest headline about sample size ──────────────────────────────
    if not sample["complete"]:
        add("## !! This sample is short — read this before marking")
        add("")
        add(f"A {sample['requested']}-cluster sample was requested. Only "
            f"**{sample['returned']}** clusters could be drawn, because the "
            "frozen corpus does not contain enough multi-claim clusters:")
        add("")
        add(f"- claims with a usable subject *and* metric: "
            f"**{coverage_['clusterable_subject_and_metric']} of "
            f"{coverage_['claims_total']:,}** "
            f"({coverage_['clusterable_share']:.2%})")
        add(f"- clusters with ≥ 2 claims: "
            f"**{shape['multi_claim_clusters']}** "
            f"({shape['dispute_candidates']} dispute candidates + "
            f"{shape['multi_claim_clusters'] - shape['dispute_candidates']} settled)")
        add(f"- clusters with exactly 1 claim (singletons): "
            f"**{shape['singletons']} of {shape['clusters_total']}** "
            f"({shape['singleton_rate']:.1%} of all clusters)")
        add(f"- shortfall: **{sample['unfilled']}** clusters "
            "could not be filled.")
        add("")
        if not sample["singletons_allowed"]:
            add("Singletons are deliberately **not** used to pad this sample: a "
                "one-claim cluster cannot be impure, so padding would inflate "
                "the audited purity figure and corrupt the <80% kill rule. Every "
                "cluster in the corpus is still listed in the appendix below, "
                "so nothing is hidden.")
        else:
            add(f"**{sample['settled_singletons_sampled']} singletons were "
                "padded in** (`--fill-with-singletons`). A one-claim cluster "
                "cannot be impure; subtract them before reading a purity "
                "figure or the kill rule will be biased upward. Those clusters "
                "are marked `[singleton]` below.")
        add("")
        add(f"Statistically, {sample['returned']} auditable cluster(s) cannot "
            f"resolve an 80% threshold: each cluster is worth "
            f"{100 / max(sample['returned'], 1):.1f} purity points, so this "
            "file cannot decide C1 no matter how the markings land. That is a "
            "statement about sample size (this corpus's structured fields), "
            "not an estimate of purity.")
        add("")

    add("## How the sample was chosen")
    add("")
    add(f"- Seed: `{sample['seed']}` (fixed, recorded; `random.Random(seed)`).")
    add(f"- Step 1: all {sample['dispute_candidates_available']} dispute "
        f"candidates, ordered by size then cluster id, capped at "
        f"{sample['dispute_cap']} → **{sample['dispute_candidates_sampled']}** taken.")
    add(f"- Step 2: settled multi-claim clusters "
        f"({sample['settled_multi_available']} available) sampled with the seed "
        f"→ **{sample['settled_multi_sampled']}** taken.")
    add(f"- Step 3: settled singletons → "
        f"**{sample['settled_singletons_sampled']}** taken.")
    add("")
    add("## Marking sheet")
    add("")
    add("| # | cluster | subject | metric | claims | polarity split | dispute? | verdict |")
    add("|---|---|---|---|---|---|---|---|")
    for i, cluster in enumerate(sample["clusters"], start=1):
        tag = "" if cluster.size >= 2 else " `[singleton]`"
        add(
            f"| {i} | `{cluster.cluster_id}`{tag} | {_md(cluster.subject_raw)} | "
            f"{_md(cluster.metric_raw)} | {cluster.size} | "
            f"{_md(_polarity_line(cluster))} | "
            f"{'yes' if cluster.dispute else 'no'} |  |"
        )
    add("")
    add("_Verdict column intentionally empty: pure / impure / borderline is "
        "Soham's call._")
    add("")

    for i, cluster in enumerate(sample["clusters"], start=1):
        add("---")
        add("")
        add(f"### {i}. `{cluster.cluster_id}` — {_md(cluster.subject_raw)} · "
            f"{_md(cluster.metric_raw)}")
        add("")
        add(f"- **Subject (raw / normalised):** `{cluster.subject_raw}` / "
            f"`{cluster.subject_norm}`")
        add(f"- **Metric (raw / normalised):** `{cluster.metric_raw}` / "
            f"`{cluster.metric_norm}`")
        add(f"- **Claims:** {cluster.size} · **papers:** "
            f"{len({c.paper_id for c in cluster.members})}")
        add(f"- **Polarity split:** {_polarity_line(cluster)}")
        add(f"- **Dispute candidate:** {'YES — ' + '; '.join(cluster.dispute_reasons) if cluster.dispute else 'no (single polarity)'}")
        if cluster.merged_from:
            merges = "; ".join(
                f"`{m['metric_a']}` ↔ `{m['metric_b']}` "
                f"(cos {m['cosine_similarity']:.3f})"
                for m in cluster.merged_from
            )
            add(f"- **Metric-label merges (≥ {MERGE_THRESHOLD:.2f}):** {merges}")
        add("")
        add("| # | paper_id | direction | polarity | value | section | claim |")
        add("|---|---|---|---|---|---|---|")
        for k, claim in enumerate(cluster.members, start=1):
            value = "—" if claim.value is None else f"{claim.value:g}"
            add(
                f"| {k} | `{claim.paper_id}` | `{claim.direction or '—'}` | "
                f"{claim.polarity} | {value} | "
                f"{_md(claim.section or '—')} | {_md(claim.text)} |"
            )
        add("")
        if cluster.value_conflicts:
            add("Value disagreements inside the cluster (claimed magnitudes "
                f"differ by > {int(VALUE_REL_DIFF * 100)}% relative):")
            add("")
            add("_Review hints only. A number in a claim can be a condition "
                "parameter (pool size, batch size, year) rather than a result "
                "magnitude, so the extractor deliberately over-flags; whether "
                "this is a real disagreement is part of the audit._")
            add("")
            for conflict in cluster.value_conflicts[:5]:
                add(f"- `{conflict['claim_a']}` ({conflict['paper_a']}) says "
                    f"{conflict['value_a']:g} vs "
                    f"`{conflict['claim_b']}` ({conflict['paper_b']}) says "
                    f"{conflict['value_b']:g} — gap "
                    f"{conflict['relative_gap']:.1%}")
            add("")

    # ── appendix: every cluster, so nothing is hidden by the shortfall ─────
    add("---")
    add("")
    add(f"## Appendix — all {len(all_clusters)} clusters in the corpus")
    add("")
    variants = stats.get("merges", {}).get("subject_label_variants_NOT_merged") or {}
    if variants.get("above_threshold"):
        examples = "; ".join(
            f"`{v['subject_a']}` ↔ `{v['subject_b']}` ({v['cosine_similarity']:.3f})"
            for v in variants.get("examples", [])[:5]
        )
        add(f"**Not merged on purpose:** {variants['above_threshold']} of "
            f"{variants['pairs_compared']} same-metric subject-label pairs "
            f"{'is a near-duplicate' if variants['above_threshold'] == 1 else 'are near-duplicates'} "
            f"at cosine ≥ {MERGE_THRESHOLD:.2f} "
            f"(max {variants['max_observed_similarity']:.3f}) — e.g. {examples}. "
            "The brief authorises merging only *metric* spellings under an "
            "identical subject, so these stay separate clusters here. Merging "
            "them would raise the multi-claim count; that is a decision, not a "
            "cleanup, so it is left visible.")
        add("")
    add("Listed for completeness (the sample above is the auditable subset). "
        "`sampled` = the cluster is marked above; `dispute` = DISPUTE CANDIDATE "
        "for C1 purposes.")
    add("")
    sampled_ids = {c.cluster_id for c in sample["clusters"]}
    add("| cluster | subject | metric | claims | papers | polarity split | dispute | sampled |")
    add("|---|---|---|---|---|---|---|---|")
    for cluster in all_clusters:
        add(
            f"| `{cluster.cluster_id}` | {_md(cluster.subject_raw)} | "
            f"{_md(cluster.metric_raw)} | {cluster.size} | "
            f"{len({c.paper_id for c in cluster.members})} | "
            f"{_md(_polarity_line(cluster))} | "
            f"{'yes' if cluster.dispute else 'no'} | "
            f"{'yes' if cluster.cluster_id in sampled_ids else ''} |"
        )
    add("")

    add("---")
    add("")
    add("## After marking")
    add("")
    add(f"Purity = pure clusters ÷ audited clusters "
        f"(borderline = not pure). Kill rule: {KILL_RULE}.")
    add("")
    add("_No purity figure and no C1 verdict is included here by design: Day 2's "
        "kill decision needs the human audit._")
    add("")
    return "\n".join(lines)


def _md(value: str) -> str:
    """Escape a value for a Markdown table cell."""
    text = _WS_RE.sub(" ", (value or "").replace("|", "\\|")).strip()
    return text or "—"


# ─────────────────────────────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────────────────────────────

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--sample-size", type=int, default=DEFAULT_SAMPLE_SIZE)
    parser.add_argument("--dispute-cap", type=int, default=DISPUTE_CAP)
    parser.add_argument("--merge-threshold", type=float, default=MERGE_THRESHOLD)
    parser.add_argument("--no-embed", action="store_true",
                        help="skip MiniLM metric-label merging (exact groups only)")
    parser.add_argument("--fill-with-singletons", action="store_true",
                        help="pad the audit sample with one-claim clusters when the "
                             "multi-claim pool is too small (biases purity upward; "
                             "the padding is recorded and marked in the file)")
    parser.add_argument("--stats-out", type=Path, default=STATS_PATH)
    parser.add_argument("--audit-out", type=Path, default=AUDIT_PATH)
    args = parser.parse_args(argv)

    started = datetime.now(timezone.utc)
    assert_llm_free()
    before = ledger_snapshot("before")

    print(f"C1 Day 2 prep — corpus: {EXPECTED_PAPERS} papers / {EXPECTED_CLAIMS:,} claims")
    print(f"[ledger] before: total={before.get('rows_total')} "
          f"run_id={PROOF_RUN_ID}:{before.get('rows_for_run_id')}")

    claims, paper_count = fetch_corpus()
    if len(claims) != EXPECTED_CLAIMS or paper_count != EXPECTED_PAPERS:
        print(f"  !! corpus drift: {paper_count} papers / {len(claims)} claims "
              f"(expected {EXPECTED_PAPERS} / {EXPECTED_CLAIMS})")

    for claim in claims:
        claim.subject_norm = norm_label(claim.subject)
        claim.metric_norm = norm_label(claim.metric)
        claim.polarity = polarity_of(claim.direction)
        claim.value = first_value(claim)

    cov = coverage(claims)
    clusterable = cov["clusterable_subject_and_metric"]
    print(f"[coverage] clusterable (subject+metric): {clusterable} of {len(claims)} "
          f"({cov['clusterable_share']:.1%})")

    groups = build_exact_groups(claims)
    merge_info = ({"merges": [], "pairs_compared": 0,
                   "max_observed_similarity": None, "labels_embedded": 0,
                   "subjects_with_multiple_metric_labels": 0,
                   "subject_variants": {"applied": False, "pairs_compared": 0,
                                        "above_threshold": 0,
                                        "max_observed_similarity": None,
                                        "examples": []}}
                  if args.no_embed
                  else embedding_diagnostics(groups, args.merge_threshold))
    merges = merge_info["merges"]
    clusters = build_clusters(groups, merges)
    annotate_clusters(clusters)
    print(f"[clusters] exact groups: {len(groups)} -> after merges: {len(clusters)} "
          f"(merges: {len(merges)} of {merge_info['pairs_compared']} pairs compared "
          f"at >= {args.merge_threshold:.2f})")

    shape = shape_stats(clusters, len(claims), clusterable)
    multi_pct = shape["pct_claims_in_multi_claim_clusters_of_all"] or 0.0
    ceiling_note = (
        f"Most claims are singletons: only {multi_pct:.2%} of the "
        f"{len(claims):,} claims sit in a multi-claim proposition cluster "
        f"({shape['singleton_rate']:.1%} of clusters are size 1). "
        "That is evidence about C1's ceiling on this corpus, not a failure of "
        "this task."
        if multi_pct < 0.10 else
        f"{multi_pct:.2%} of claims sit in multi-claim clusters "
        f"({shape['singleton_rate']:.1%} of clusters are size 1)."
    )
    print(f"[shape] singletons {shape['singletons']}/{shape['clusters_total']}, "
          f"dispute candidates {shape['dispute_candidates']}, "
          f"claims in multi-claim clusters {shape['claims_in_multi_claim_clusters']} "
          f"({multi_pct:.2%})")
    print(f"[sanity] {ceiling_note}")

    sample = build_sample(clusters, args.seed, args.sample_size, args.dispute_cap,
                          allow_singletons=args.fill_with_singletons)
    print(f"[sample] {sample['returned']}/{sample['requested']} clusters "
          f"(dispute {sample['dispute_candidates_sampled']}, "
          f"settled multi {sample['settled_multi_sampled']}, "
          f"singletons {sample['settled_singletons_sampled']})")
    if not sample["complete"]:
        print(f"  !! sample short by {sample['unfilled']}: only "
              f"{shape['multi_claim_clusters']} multi-claim clusters exist in the "
              "corpus (singletons are not used as padding by default)")

    after = ledger_snapshot("after")
    identical = (
        before.get("rows_total") == after.get("rows_total")
        and before.get("rows_for_run_id") == after.get("rows_for_run_id")
        and before.get("max_id") == after.get("max_id")
    )
    llm_free = assert_llm_free()

    stats = {
        "generated_at": started.isoformat(timespec="seconds"),
        "task": "C1 falsification Day 2 prep — local proposition clusters",
        "corpus": {
            "source": f"neo4j (read-only): {NEO4J_URI}",
            "papers": paper_count,
            "claims": len(claims),
            "expected_papers": EXPECTED_PAPERS,
            "expected_claims": EXPECTED_CLAIMS,
            "matches_frozen_baseline": (paper_count == EXPECTED_PAPERS
                                        and len(claims) == EXPECTED_CLAIMS),
        },
        "coverage": cov,
        "normalisation": {
            "policy": (
                "NFKC + lowercase; unify dash/underscore/slash variants; strip "
                "unit tails ((%), [percent], 'in ms'), stray punctuation and a "
                "leading article; collapse whitespace. No stemming, no synonym "
                "expansion, no LLM."
            ),
            "polarity_source": "claim `direction` field via an explicit word list; "
                               "anything unmatched is 'unknown' (not coerced).",
            "polarity_word_lists": {
                bucket: sorted(words) for bucket, words in POLARITY_WORDS.items()
            },
            "value_rule": (
                "claimed magnitude = numeric `object_val` if present, else the "
                f"first non-year number in the claim text; two magnitudes that "
                f"differ by > {int(VALUE_REL_DIFF * 100)}% relative count as "
                "non-overlapping (the corpus has no explicit interval field). "
                "CAVEAT: a number in a claim may be a condition parameter (pool "
                "size, batch size, year) rather than a result magnitude, so this "
                "rule over-flags on purpose — every value flag is a review "
                "candidate, never an asserted contradiction."
            ),
        },
        "clusters": {
            **shape,
            "exact_groups_before_merges": len(groups),
            "distinct_normalised_subjects": len({k[0] for k in groups}),
            "distinct_normalised_metrics": len({k[1] for k in groups}),
            "sanity_note": ceiling_note,
        },
        "merges": {
            "enabled": not args.no_embed,
            "model": EMBEDDING_MODEL,
            "offline_note": "loaded offline from the local HF cache "
                              "(local_files_only=True, HF_HUB_OFFLINE=1)",
            "threshold": args.merge_threshold,
            "count": len(merges),
            "pairs_compared": merge_info["pairs_compared"],
            "max_observed_similarity": merge_info["max_observed_similarity"],
            "subjects_with_multiple_metric_labels":
                merge_info["subjects_with_multiple_metric_labels"],
            "metric_labels_embedded": merge_info["labels_embedded"],
            "similarity_range": (
                [merges[-1]["cosine_similarity"], merges[0]["cosine_similarity"]]
                if merges else None
            ),
            "pairs": merges,
            "subject_label_variants_NOT_merged": merge_info["subject_variants"],
        },
        "disputes": {
            "clusters": shape["dispute_candidates"],
            "claims": shape["dispute_candidate_claims"],
            "share_of_all_claims": shape["dispute_share_of_all_claims"],
            "share_of_clusterable": shape["dispute_share_of_clusterable"],
            "by_reason": dict(Counter(
                reason.split(":")[0]
                for cluster in clusters if cluster.dispute
                for reason in cluster.dispute_reasons
            )),
        },
        "top10_clusters": top_clusters(clusters, 10),
        "audit_sample": {
            "file": str(args.audit_out.relative_to(ROOT))
                    if args.audit_out.is_relative_to(ROOT) else str(args.audit_out),
            "seed": sample["seed"],
            "requested": sample["requested"],
            "returned": sample["returned"],
            "complete": sample["complete"],
            "unfilled": sample["unfilled"],
            "dispute_candidates_sampled": sample["dispute_candidates_sampled"],
            "settled_multi_sampled": sample["settled_multi_sampled"],
            "settled_singletons_sampled": sample["settled_singletons_sampled"],
            "singletons_allowed": sample["singletons_allowed"],
            "dispute_candidates_available": sample["dispute_candidates_available"],
            "settled_multi_available": sample["settled_multi_available"],
            "selection_order": sample["selection_order"],
            "cluster_ids": [c.cluster_id for c in sample["clusters"]],
        },
        "purity_audit": {
            "owner": "Soham",
            "definition": (
                "A cluster is PURE if every member claim is about the same "
                "proposition (same subject, same metric, comparable conditions)."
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
            "provider_modules_in_process": llm_free["provider_modules_loaded"],
        },
    }

    args.stats_out.parent.mkdir(parents=True, exist_ok=True)
    args.stats_out.write_text(json.dumps(stats, indent=2, ensure_ascii=False) + "\n",
                              encoding="utf-8")

    args.audit_out.parent.mkdir(parents=True, exist_ok=True)
    args.audit_out.write_text(render_audit_markdown(sample, stats, clusters),
                              encoding="utf-8")

    print(f"[ledger] after:  total={after.get('rows_total')} "
          f"run_id={PROOF_RUN_ID}:{after.get('rows_for_run_id')} "
          f"identical={identical}")
    print(f"[write] {args.stats_out}")
    print(f"[write] {args.audit_out}")
    if not identical:
        print("  !! LEDGER MOVED — an LLM call was made during this task")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
