# agents/contradiction.py
"""
PHASE 6 CHANGE:
  run_contradiction_detection() now calls recalculate_all() after every
  detection run so claim confidence scores are always up to date after
  new CONTRADICTS/SUPPORTS edges are created.
"""
import json
import logging
import re

from config import (
    CONTRADICTION_MAX_DISTANCE,
    ESCALATION_EMPTY_RESPONSE,
    ESCALATION_SCHEMA_VIOLATION,
    ESCALATION_UNPARSEABLE_OUTPUT,
)
from graph.neo4j_queries import get_all_claims, insert_relationship, get_contradictions
from embeddings.store import find_similar_claims
from llm import call_llm
from utils import cost_ledger as ledger

logger = logging.getLogger(__name__)


CONTRADICTION_PROMPT = """You are a strict research analyst deciding whether two scientific claims are in direct conflict.

Claim A (from paper: {paper_a}):
"{claim_a}"

Claim B (from paper: {paper_b}):
"{claim_b}"

A CONTRADICTION requires ALL THREE of the following to hold clearly:
  1. SAME PHENOMENON — both claims concern the same intervention or variable
     acting on the same outcome.
  2. COMPARABLE MEASUREMENT — both report the same metric or evaluation setup.
  3. OPPOSITE OUTCOME — one asserts a benefit/higher result where the other
     asserts no effect or a harmful/lower result.

If any of the three does not clearly hold, the claims are NOT contradictory.
Specifically, none of the following is a contradiction on its own:
  - different numbers, datasets, model sizes, or experimental setups
  - different metrics or evaluation protocols
  - a merely loose topical overlap, or the absence of agreement
  - one claim being broader or more specific than the other

Claims that both report a positive effect SUPPORT each other. Claims about
different phenomena, or with no logical interaction, are UNRELATED.

Worked example — this IS a contradiction:
  Claim A: "Retrieval augmentation improves factual accuracy on open-domain QA."
  Claim B: "Retrieval augmentation degrades factual accuracy on open-domain QA."
  Same intervention, same measured quantity, opposite directions, so all three
  booleans are true and the relationship is CONTRADICTS. A different dataset or
  model size would not change that: what matters is the quantity being measured
  and the direction claimed, not the exact experiment.

Be conservative: when the relationship is arguable, answer UNRELATED.

Return ONLY valid JSON, no other text:
{{
  "same_phenomenon": false,
  "comparable_measurement": false,
  "opposite_outcome": false,
  "relationship": "CONTRADICTS or SUPPORTS or UNRELATED",
  "confidence": 0.0,
  "explanation": "one sentence explaining your judgment"
}}

Set "relationship" to CONTRADICTS only when all three booleans are true.
"""

# Bump when the template text above changes: the content cache keys on this, so
# a prompt edit without a bump would serve stale answers as hits.
PROMPT_VERSION = "v1"


# Statuses reported through the optional ``diagnostics`` out-param of
# ``check_pair``. Without them, SAME_CLAIM, SAME_PAPER, UNRELATED and a JSON
# parse failure all collapse to ``None`` — which made it impossible to tell a
# model failure apart from a genuine "no relationship" verdict during eval.
STATUS_SAME_CLAIM = "SAME_CLAIM"
STATUS_SAME_PAPER = "SAME_PAPER"
STATUS_UNRELATED = "UNRELATED"
STATUS_PARSE_FAILURE = "PARSE_FAILURE"
# The model said CONTRADICTS but failed to justify it with the required
# decomposition (same phenomenon + comparable measurement + opposite outcome).
# Recorded separately so the eval harness can see over-calling being corrected.
STATUS_DEMOTED = "DEMOTED_BY_DECOMPOSITION"

# The three booleans the model must set for a CONTRADICTS verdict to count.
DECOMPOSITION_KEYS = ("same_phenomenon", "comparable_measurement", "opposite_outcome")


def _as_bool(value) -> bool:
    """Tolerant boolean coercion for LLM JSON (True/"true"/"yes"/1 → True)."""
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        return value.strip().lower() in ("true", "yes", "1")
    return False


def _parse_json_object(raw: str) -> dict | None:
    """Best-effort extraction of a JSON object from a raw LLM response.

    Tolerates markdown fences and leading/trailing prose. Returns ``None``
    (never raises) when no usable object is present.
    """
    if not raw:
        return None

    # Strip markdown fences if present
    if "```" in raw:
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    candidates = [raw]
    start = raw.find("{")
    if start > 0:
        candidates.append(raw[start:])

    for candidate in candidates:
        try:
            data = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict):
            return data
    return None


def escalation_trigger(raw: str) -> str | None:
    """Classify a response into the stage's deterministic escalation trigger.

    These are the signals ``check_pair`` already inspects: an empty
    completion, JSON that cannot be parsed, or JSON that violates the verdict
    schema (missing/unknown relationship, or CONTRADICTS without its full
    decomposition). A valid UNRELATED/SUPPORTS/CONTRADICTS verdict never
    escalates. No model confidence and no extra LLM judge is involved — the
    router only retries on a signal the stage has already produced.
    """
    if not raw or not raw.strip():
        return ESCALATION_EMPTY_RESPONSE

    data = _parse_json_object(raw)
    if data is None:
        return ESCALATION_UNPARSEABLE_OUTPUT
    if not isinstance(data, dict) or "relationship" not in data:
        return ESCALATION_SCHEMA_VIOLATION

    relationship = str(data["relationship"]).strip().upper()
    if relationship not in (STATUS_UNRELATED, "SUPPORTS", "CONTRADICTS"):
        return ESCALATION_SCHEMA_VIOLATION
    if relationship == "CONTRADICTS" and not all(
        _as_bool(data.get(key)) for key in DECOMPOSITION_KEYS
    ):
        return ESCALATION_SCHEMA_VIOLATION
    return None


# ─── Neighbour id resolution ─────────────────────────────────────────────────
# ChromaDB stores claim embeddings under two id formats:
#   * claim_<elementId>  — current format: the suffix names a Neo4j claim;
#   * claim_<int>        — legacy rows migrated from SQLite: the suffix is
#                          the old integer claim_id, never a Neo4j elementId.
# Stripping the prefix and keeping only ids already present in the graph
# silently dropped every legacy neighbour (measured: 1,108 of 5,669 gated
# pairs in the Step 1 pass). Resolution now recovers the graph node from the
# embedding's own metadata (claim_id, arxiv_id, section) plus normalised
# claim text, and callers count whatever still cannot be resolved.

_CLAIM_PREFIX = "claim_"
_WS_RE = re.compile(r"\s+")


def normalise_claim_text(text) -> str:
    """Collapse whitespace and case so text identity is formatting-blind."""
    return _WS_RE.sub(" ", str(text or "")).strip().casefold()


def _claim_match_key(arxiv_id, section, text) -> tuple[str, str, str]:
    return (
        str(arxiv_id or "").strip(),
        str(section or "").strip(),
        normalise_claim_text(text),
    )


def build_claim_match_index(all_claims: list[dict]) -> dict[tuple[str, str, str], str]:
    """Index graph claims by (arxiv_id, section, normalised text) -> claim id.

    Duplicate texts are common (40 groups covering 88 claims at Step 1), so the
    first id in iteration order wins. Direct elementId resolution is tried
    before this index, and pairs are deduped by the unordered resolved-id rule
    at the call site, so the canonical choice never produces a second pair.
    """
    index: dict[tuple[str, str, str], str] = {}
    for claim in all_claims:
        claim_id = str(claim.get("id", "") or "").strip()
        key = _claim_match_key(claim.get("arxiv_id"), claim.get("section"),
                               claim.get("text"))
        if claim_id and key[0] and key[2]:
            index.setdefault(key, claim_id)
    return index


def resolve_neighbour_claim_id(
    neighbour: dict,
    claims_by_id: dict[str, dict],
    match_index: dict[tuple[str, str, str], str] | None = None,
) -> str | None:
    """Resolve a Chroma neighbour to a canonical Neo4j claim id.

    A current-format ``claim_<elementId>`` doc id (or the metadata
    ``claim_id``) resolves directly when it names a graph claim. A legacy
    ``claim_<int>`` id falls back to the (arxiv_id, section, normalised text)
    match built from the graph. ``None`` means unresolvable — callers must
    count it, never skip it silently.
    """
    metadata = neighbour.get("metadata") or {}
    doc_id = str(neighbour.get("doc_id") or "").strip()

    direct_candidates: list[str] = []
    if doc_id.startswith(_CLAIM_PREFIX):
        direct_candidates.append(doc_id[len(_CLAIM_PREFIX):])
    metadata_claim_id = str(metadata.get("claim_id") or "").strip()
    if metadata_claim_id and metadata_claim_id not in direct_candidates:
        direct_candidates.append(metadata_claim_id)
    for candidate in direct_candidates:
        if candidate in claims_by_id:
            return candidate

    if match_index is None:
        return None

    text = neighbour.get("text")
    if text is None:
        text = neighbour.get("document", "")
    key = _claim_match_key(metadata.get("arxiv_id"), metadata.get("section"),
                           text)
    if not key[0] or not key[2]:
        return None
    return match_index.get(key)


def check_pair(claim_a: dict, claim_b: dict, diagnostics: dict | None = None) -> dict | None:
    """Classify the relationship between two claims.

    Returns the parsed verdict dict for CONTRADICTS/SUPPORTS and ``None`` for
    every other outcome. When ``diagnostics`` is passed, ``diagnostics["status"]``
    is set to one of ``SAME_CLAIM``, ``SAME_PAPER``, ``UNRELATED``,
    ``PARSE_FAILURE`` or the relationship label — so callers (notably the eval
    harness) can distinguish a JSON parse failure from a genuine UNRELATED
    verdict.
    """
    def _mark(status: str, data: dict | None = None) -> None:
        # The verdict is only known after the provider call, so attach it to the
        # ledger row(s) that call already wrote. This is what lets a completed
        # run be read back as (pair, verdict) without re-judging. No-op outside
        # a run/item scope (e.g. the eval harness).
        ledger.record_verdict(status)
        if diagnostics is None:
            return
        diagnostics["status"] = status
        if data is not None:
            # Keep the decomposition visible for UNRELATED/demoted verdicts so
            # over- and under-calling can be told apart during evaluation.
            diagnostics["flags"] = {
                key: _as_bool(data.get(key)) for key in DECOMPOSITION_KEYS
            }

    id_a = str(claim_a.get("id", "") or "").strip()
    id_b = str(claim_b.get("id", "") or "").strip()
    if id_a and id_a == id_b:
        _mark(STATUS_SAME_CLAIM)
        return None

    arxiv_a = str(claim_a.get("arxiv_id", "") or "").strip()
    arxiv_b = str(claim_b.get("arxiv_id", "") or "").strip()
    # Only a *shared, known* paper qualifies: two claims whose arxiv id is
    # missing are not from the same paper merely because both are empty.
    if arxiv_a and arxiv_a == arxiv_b:
        _mark(STATUS_SAME_PAPER)
        return None

    prompt = CONTRADICTION_PROMPT.format(
        claim_a=claim_a["text"],
        paper_a=claim_a["paper_title"],
        claim_b=claim_b["text"],
        paper_b=claim_b["paper_title"],
    )

    raw = call_llm(
        prompt,
        max_tokens=1024,
        stage="check_pair",
        template_version=PROMPT_VERSION,
        trigger_check=escalation_trigger,
    )

    data = _parse_json_object(raw)
    if not isinstance(data, dict) or "relationship" not in data:
        _mark(STATUS_PARSE_FAILURE)
        return None

    relationship = str(data["relationship"]).strip().upper()
    if relationship == STATUS_UNRELATED:
        # Record the decomposition too: when a known contradiction is judged
        # UNRELATED this is the only way to see which criterion failed.
        _mark(STATUS_UNRELATED, data)
        return None

    # Deterministic guard: a CONTRADICTS verdict only counts when the model
    # actually justified it with all three decomposition booleans. Without this
    # the model over-calls CONTRADICTS at high confidence (96 of the 224
    # production edges carried confidence 1.0 while only 4 survived audit).
    if relationship == "CONTRADICTS" and not all(
        _as_bool(data.get(key)) for key in DECOMPOSITION_KEYS
    ):
        _mark(STATUS_DEMOTED, data)
        return None

    _mark(relationship, data)
    return data


def run_contradiction_detection(limit_to_claim_ids: list[str] = None) -> int:
    all_claims = get_all_claims()
    
    if limit_to_claim_ids is not None:
        limit_set = set(str(cid) for cid in limit_to_claim_ids)
        target_claims = [c for c in all_claims if str(c["id"]) in limit_set]
        logger.info(f"Running contradiction detection on {len(target_claims)} target claims (out of {len(all_claims)} total)...")
    else:
        target_claims = all_claims
        logger.info(f"Running contradiction detection on all {len(all_claims)} claims...")

    relationships_found = 0
    pairs_checked: set[tuple[str, str]] = set()
    claims_by_id = {str(c["id"]): c for c in all_claims}
    match_index = build_claim_match_index(all_claims)
    unresolved_neighbours = 0

    for claim in target_claims:
        similar = find_similar_claims(claim["text"], n_results=8)

        for sim in similar:
            if sim["distance"] > CONTRADICTION_MAX_DISTANCE:
                continue

            # Resolve the neighbour to a canonical Neo4j id. Legacy claim_<int>
            # ids do not name graph nodes; they are matched through the
            # embedding metadata and normalised text instead of being dropped.
            other_claim_id = resolve_neighbour_claim_id(sim, claims_by_id, match_index)
            if other_claim_id is None:
                unresolved_neighbours += 1
                continue

            # The vector search can return the claim's own embedding; skip it
            # rather than burning an iteration on a guaranteed no-op.
            if other_claim_id == str(claim["id"]):
                continue

            # A pair is unique by the unordered pair of RESOLVED ids: the same
            # neighbour reached under a legacy id and the current elementId
            # must not be judged twice.
            pair_key = tuple(sorted([str(claim["id"]), other_claim_id]))
            if pair_key in pairs_checked:
                continue
            pairs_checked.add(pair_key)

            other_claim = claims_by_id[other_claim_id]

            result = check_pair(claim, other_claim)
            if result is None:
                continue

            insert_relationship(
                claim_a_id=claim["id"],
                claim_b_id=other_claim_id,
                rel_type=result["relationship"],
                explanation=result["explanation"],
                confidence=result["confidence"],
            )

            relationships_found += 1

            if result["relationship"] == "CONTRADICTS":
                logger.info(
                    f"\n  CONTRADICTION (confidence: {result['confidence']:.2f})\n"
                    f"  A: {claim['text'][:80]}\n"
                    f"  B: {other_claim['text'][:80]}\n"
                    f"  Reason: {result['explanation']}"
                )

    if unresolved_neighbours:
        logger.info(
            f"  {unresolved_neighbours} gated neighbour id(s) could not be "
            f"resolved to a Neo4j claim and were counted, not silently dropped."
        )

    logger.info(f"\nDone. Found {relationships_found} relationships.")

    # Phase 6: recalculate confidence scores now that new edges exist
    logger.info("\nRecalculating claim confidence scores...")
    try:
        from agents.confidence_updater import recalculate_all
        summary = recalculate_all()
        logger.info(
            f"  Updated {summary['total_updated']} claims: "
            f"{summary['boosted']} boosted, "
            f"{summary['penalized']} penalized, "
            f"{summary['unchanged']} unchanged"
        )
        if summary.get("most_penalized"):
            mp = summary["most_penalized"]
            logger.info(f"  Most penalized: {mp['text'][:60]}... "
                        f"({mp['base']:.2f} → {mp['new']:.2f})")
    except Exception as e:
        logger.warning(f"  Warning: confidence recalculation failed — {e}")

    return relationships_found


if __name__ == "__main__":
    run_contradiction_detection()