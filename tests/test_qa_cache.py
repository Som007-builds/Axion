# tests/test_qa_cache.py
"""Q&A plan/report cache and durable graph revision."""
from pathlib import Path
from unittest.mock import Mock, patch

import pytest

import config
from agents import coordinator_v2
from agents import reader
from ingestion import scheduler
from utils import graph_revision


PLAN = {
    "sub_queries": ["chain of thought"],
    "fetch_contradictions": False,
    "fetch_gaps": False,
    "reasoning": "test plan",
}


def _retrieve_result():
    return {
        "claims": [{
            "id": "c1",
            "text": "A claim",
            "arxiv_id": "2401.00001",
            "section": "Results",
            "distance": 0.1,
            "weighted_confidence": 0.9,
        }],
        "contradictions": [],
        "gaps": [],
    }


def _synthesize_result():
    return {
        "consensus": [{"finding": "finding", "citations": ["2401.00001"]}],
        "disputed": [],
        "missing": [],
        "recommended_experiments": [],
        "confidence_in_answer": "high",
        "confidence_reason": "test",
    }


@pytest.fixture
def cache_db(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_COST_DB", str(tmp_path / "cache.db"))
    monkeypatch.setattr(config, "QA_CACHE_ENABLED", True)
    return tmp_path / "cache.db"


def _run_with_mocks(question="what has the literature found about CoT"):
    with patch.object(coordinator_v2, "make_plan", return_value=PLAN) as plan, \
         patch.object(coordinator_v2, "_retrieve", return_value=_retrieve_result()) as retrieve, \
         patch.object(coordinator_v2, "reflect", return_value={
             "score": 8, "sufficient": True,
             "assessment": "ok", "refined_query": None,
         }), \
         patch.object(coordinator_v2, "synthesize", return_value=_synthesize_result()), \
         patch.object(coordinator_v2, "_get_temporal_context", return_value=""):
        result = coordinator_v2.run(question, verbose=False)
    return result, plan, retrieve


def test_repeat_question_at_same_revision_makes_zero_llm_calls(cache_db):
    first, first_plan, first_retrieve = _run_with_mocks()
    assert first["report"]
    assert first_plan.call_count == 1
    assert first_retrieve.call_count == 1

    second, second_plan, second_retrieve = _run_with_mocks()

    assert second["report"] == first["report"]
    assert second_plan.call_count == 0
    assert second_retrieve.call_count == 0
    assert graph_revision.current(cache_db) == 0


def test_new_claims_bump_revision_and_force_a_fresh_run(cache_db):
    first, first_plan, _ = _run_with_mocks()
    graph_revision.bump(cache_db)

    second, second_plan, _ = _run_with_mocks()

    assert second_plan.call_count == 1
    assert second["report"] == first["report"]
    assert graph_revision.current(cache_db) == 1


def test_revision_is_durable_across_connections(cache_db):
    assert graph_revision.current(cache_db) == 0
    assert graph_revision.bump(cache_db) == 1
    assert graph_revision.bump(cache_db) == 2
    assert graph_revision.current(cache_db) == 2


def test_corpus_identity_changes_with_isolation_keys(monkeypatch):
    baseline = graph_revision.corpus_identity()
    monkeypatch.setattr(config, "CHROMA_PREFIX", "other_")
    assert graph_revision.corpus_identity() != baseline
    monkeypatch.setattr(config, "CHROMA_PREFIX", "")
    monkeypatch.setattr(config, "NEO4J_DATABASE", "otherdb")
    assert graph_revision.corpus_identity() != baseline


def _cycle(monkeypatch, outcome):
    papers = [{"arxiv_id": "2402.00001", "title": "Paper"}]
    monkeypatch.setattr(scheduler, "SCHEDULER_TOPICS", ["topic"])
    monkeypatch.setattr(scheduler, "SCHEDULER_PAPERS_PER_RUN", 1)
    monkeypatch.setattr(scheduler, "search_papers", lambda topic, max_results: papers)
    monkeypatch.setattr(scheduler, "download_pdf", lambda arxiv_id: Path(f"{arxiv_id}.pdf"))
    monkeypatch.setattr(scheduler, "process_paper", lambda paper, pdf: outcome)
    monkeypatch.setattr(scheduler, "run_contradiction_detection", lambda **kw: 0)
    monkeypatch.setattr("graph.neo4j_client.run_query", lambda *args, **kwargs: [])
    monkeypatch.setattr(scheduler, "_log_run", lambda *args: None)
    bump = Mock()
    monkeypatch.setattr(scheduler.graph_revision, "bump", bump)
    scheduler._run_ingestion_cycle()
    return bump


def test_skipped_only_ingestion_does_not_bump_revision(monkeypatch):
    bump = _cycle(monkeypatch, reader.SKIPPED_EXISTING)
    bump.assert_not_called()


def test_ingestion_that_inserts_claims_bumps_revision_once(monkeypatch):
    bump = _cycle(monkeypatch, 3)
    bump.assert_called_once_with()
