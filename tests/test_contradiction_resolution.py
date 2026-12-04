"""Neighbour-id resolution + pair dedupe (Step 2, lever 2).

Fixtures only: no provider calls and no live Neo4j/ChromaDB writes. The
enumeration used by the cost pass is exercised with its three imports patched
at their source modules.
"""
from unittest.mock import patch

from agents.contradiction import (
    build_claim_match_index,
    resolve_neighbour_claim_id,
)
from scripts.v2_cost_pass import PassState, stage_check_pair


def _claim(claim_id, arxiv_id, text, section="Results"):
    return {
        "id": claim_id,
        "arxiv_id": arxiv_id,
        "section": section,
        "text": text,
        "paper_title": f"Paper {arxiv_id}",
    }


def _neighbour(doc_id, text, arxiv_id, section="Results", distance=0.10,
               claim_id=None):
    metadata = {"arxiv_id": arxiv_id, "section": section}
    if claim_id is not None:
        metadata["claim_id"] = claim_id
    return {"doc_id": doc_id, "text": text, "metadata": metadata,
            "distance": distance}


def _stage(claims, by_text):
    """Run the check_pair stage with local fakes; return (state, check mock)."""
    def fake_find(text, n_results=8):
        return by_text.get(text, [])

    with patch("embeddings.store.find_similar_claims", side_effect=fake_find), \
         patch("graph.neo4j_queries.get_all_claims", return_value=claims), \
         patch("agents.contradiction.check_pair", return_value=None) as mock_check:
        state = PassState()
        stage_check_pair("run_test", state)
    return state, mock_check


class TestNeighbourResolution:
    def test_legacy_id_resolves_via_metadata_and_normalised_text(self):
        claim = _claim("4:abc:1", "2301.00001",
                       "Retrieval augmentation\n improves accuracy.")
        neighbour = _neighbour("claim_101",
                              "retrieval AUGMENTATION improves accuracy.",
                              "2301.00001", claim_id="101")
        by_id = {claim["id"]: claim}
        index = build_claim_match_index([claim])
        assert resolve_neighbour_claim_id(neighbour, by_id, index) == "4:abc:1"

    def test_current_format_id_resolves_directly(self):
        claim = _claim("4:abc:1", "2301.00001", "Claim text")
        neighbour = _neighbour("claim_4:abc:1", "stale embedded text", "2309.99999")
        by_id = {claim["id"]: claim}
        assert resolve_neighbour_claim_id(
            neighbour, by_id, build_claim_match_index([claim])) == "4:abc:1"

    def test_unresolvable_neighbour_returns_none(self):
        claim = _claim("4:abc:1", "2301.00001", "Claim text")
        neighbour = _neighbour("claim_999", "a different claim", "2309.99999",
                              claim_id="999")
        by_id = {claim["id"]: claim}
        assert resolve_neighbour_claim_id(
            neighbour, by_id, build_claim_match_index([claim])) is None

    def test_duplicate_text_claims_share_one_match_key(self):
        first = _claim("4:aa:1", "2301.00001", "Identical claim text")
        second = _claim("4:aa:2", "2301.00001", "Identical   claim text")
        by_id = {first["id"]: first, second["id"]: second}
        index = build_claim_match_index([first, second])
        legacy = _neighbour("claim_501", "identical claim text", "2301.00001")
        assert len(index) == 1
        assert resolve_neighbour_claim_id(legacy, by_id, index) == "4:aa:1"


class TestUnresolvableReporting:
    def test_unresolvable_neighbour_is_counted_and_reported(self, capsys):
        a = _claim("4:aa:1", "2301.00001", "Claim A text")
        b = _claim("4:aa:2", "2302.00002", "Claim B text")
        lost = _neighbour("claim_999", "legacy text nobody can match",
                          "2309.99999")
        state, mock_check = _stage([a, b], {a["text"]: [lost]})
        out = capsys.readouterr().out
        assert state.pairs_retrieved == 1
        assert state.pairs_gated == 1
        assert state.pairs_resolved == 0
        assert state.pairs_unresolvable == 1
        assert state.as_dict()["pairs_unresolvable"] == 1
        assert "unresolvable=1" in out
        mock_check.assert_not_called()


class TestPairDedupe:
    def test_duplicate_text_neighbour_forms_yield_exactly_one_pair(self):
        """The same claim reached as claim_<elementId> and as a legacy id."""
        a = _claim("4:aa:1", "2301.00001", "Claim A text")
        b = _claim("4:aa:2", "2302.00002", "Shared claim text")
        by_text = {
            a["text"]: [
                _neighbour(f"claim_{b['id']}", b["text"], b["arxiv_id"]),
                _neighbour("claim_202", b["text"], b["arxiv_id"],
                           claim_id="202"),
            ]
        }
        state, mock_check = _stage([a, b], by_text)
        assert state.pairs_retrieved == 2
        assert state.pairs_gated == 2
        assert state.pairs_resolved == 2
        assert state.pairs_duplicate_resolved == 1
        assert mock_check.call_count == 1


class TestShortCircuitOrder:
    def test_same_paper_short_circuit_fires_before_any_llm_call(self):
        a = _claim("4:aa:1", "2301.00001", "Claim A text", section="Results")
        b = _claim("4:aa:2", "2301.00001", "Claim B text", section="Discussion")
        similar = [_neighbour(f"claim_{b['id']}", b["text"], b["arxiv_id"],
                             section="Discussion")]

        def fake_find(text, n_results=8):
            return similar if text == a["text"] else []

        with patch("embeddings.store.find_similar_claims", side_effect=fake_find), \
             patch("graph.neo4j_queries.get_all_claims", return_value=[a, b]), \
             patch("agents.contradiction.call_llm") as mock_llm:
            state = PassState()
            stage_check_pair("run_test", state)
        assert state.pairs_gated == 1
        assert state.pairs_same_paper == 1
        assert state.pairs_judged == 0
        mock_llm.assert_not_called()


class TestProductionDetection:
    def test_legacy_neighbour_is_judged_once_under_resolved_id(self):
        a = _claim("4:aa:1", "2301.00001", "Claim A text")
        b = _claim("4:aa:2", "2302.00002", "Claim B text")
        legacy = _neighbour("claim_202", b["text"], b["arxiv_id"],
                            claim_id="202")

        def fake_find(text, n_results=8):
            return [legacy] if text == a["text"] else []

        with patch("agents.contradiction.find_similar_claims",
                   side_effect=fake_find), \
             patch("agents.contradiction.get_all_claims",
                   return_value=[a, b]), \
             patch("agents.contradiction.check_pair", return_value=None) as mock_check, \
             patch("agents.contradiction.insert_relationship"), \
             patch("agents.confidence_updater.recalculate_all",
                   return_value={"total_updated": 0, "boosted": 0,
                                 "penalized": 0, "unchanged": 0}):
            from agents.contradiction import run_contradiction_detection
            run_contradiction_detection()
        assert mock_check.call_count == 1
        call_args = mock_check.call_args.args
        assert call_args[1]["id"] == "4:aa:2"
