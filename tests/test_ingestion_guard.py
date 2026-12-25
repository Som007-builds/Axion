# tests/test_ingestion_guard.py
"""Atomic dedupe guard, skip accounting, and contradiction scope."""
import threading
import time
from pathlib import Path
from unittest.mock import Mock

import pytest

from agents import reader
from ingestion import progress as progress_module
from ingestion import scheduler


META = {
    "arxiv_id": "2402.00001",
    "title": "A Concurrent Paper",
    "authors": "A. Author",
    "abstract": "An abstract.",
    "published": "2024-02-01",
}


def _wire_reader(monkeypatch):
    """Stateful fakes: the graph starts empty and fills on first insert."""
    state = {"papers": {}, "inserts": 0, "extraction_calls": 0}

    def get_paper_by_arxiv_id(arxiv_id):
        return state["papers"].get(arxiv_id)

    def insert_paper(arxiv_id, **kwargs):
        state["papers"][arxiv_id] = {"arxiv_id": arxiv_id, **kwargs}
        state["inserts"] += 1
        return arxiv_id

    def extract_sections(pdf_path):
        # Slow enough that a second thread that were allowed through the guard
        # would observe the paper missing and extract in parallel.
        time.sleep(0.2)
        state["extraction_calls"] += 1
        return {"Abstract": "Abstract text."}

    monkeypatch.setattr(reader, "get_paper_by_arxiv_id", get_paper_by_arxiv_id)
    monkeypatch.setattr(reader, "get_paper_by_content_hash", Mock(return_value=None))
    monkeypatch.setattr(reader, "sha256_file", Mock(return_value="hash"))
    monkeypatch.setattr(reader, "insert_paper", insert_paper)
    monkeypatch.setattr(reader, "extract_sections", extract_sections)
    monkeypatch.setattr(reader, "chunk_text", lambda text: [text])
    monkeypatch.setattr(reader, "extract_claims_from_section", Mock(return_value=[{
        "claim_text": "This is a sufficiently long test claim.",
        "confidence": 0.9,
    }]))
    monkeypatch.setattr(reader, "insert_claim", Mock(return_value="claim-1"))
    monkeypatch.setattr(reader, "add_chunk", Mock())
    monkeypatch.setattr(reader, "add_claim", Mock())
    monkeypatch.setattr(reader, "run_write", Mock())
    return state


def test_concurrent_calls_for_one_arxiv_id_extract_once_and_skip_once(monkeypatch):
    state = _wire_reader(monkeypatch)
    outcomes = []

    def worker():
        outcomes.append(reader.process_paper(META, Path("2402.00001.pdf")))

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=15)

    assert len(outcomes) == 2
    assert state["inserts"] == 1
    assert state["extraction_calls"] == 1
    assert sum(1 for o in outcomes if o is reader.SKIPPED_EXISTING) == 1
    assert sum(1 for o in outcomes if o == 1) == 1


def test_skip_paper_does_not_move_added_counters():
    tracker = progress_module.IngestionProgressTracker()
    tracker.start("topic", 2)
    tracker.update_status("processing")
    tracker.start_paper(1, "2402.00001", "T")
    tracker.skip_paper(1.5)

    snapshot = tracker.get_progress()
    assert snapshot["papers_added"] == 0
    assert snapshot["claims_added"] == 0


def _run_cycle(monkeypatch, results_by_id, papers):
    checked = {}

    monkeypatch.setattr(scheduler, "SCHEDULER_TOPICS", ["topic"])
    monkeypatch.setattr(scheduler, "SCHEDULER_PAPERS_PER_RUN", len(papers))
    monkeypatch.setattr(scheduler, "search_papers", lambda topic, max_results: papers)
    monkeypatch.setattr(scheduler, "download_pdf", lambda arxiv_id: Path(f"{arxiv_id}.pdf"))
    monkeypatch.setattr(
        scheduler,
        "process_paper",
        lambda paper, pdf_path: results_by_id[paper["arxiv_id"]],
    )

    def fake_run_query(cypher, params):
        # Only the ids the run actually inserted are ever queried.
        return [{"claim_id": f"claim-{arxiv_id}"} for arxiv_id in params["arxiv_ids"]]

    def fake_run_contradiction(limit_to_claim_ids=None):
        checked["ids"] = list(limit_to_claim_ids or [])
        return 0

    monkeypatch.setattr("graph.neo4j_client.run_query", fake_run_query)
    monkeypatch.setattr(
        scheduler, "run_contradiction_detection", fake_run_contradiction
    )
    monkeypatch.setattr(scheduler, "_log_run", lambda *args: None)
    return scheduler._run_ingestion_cycle(), checked


def test_skipped_paper_in_a_batch_is_not_re_judged(monkeypatch):
    papers = [
        {"arxiv_id": "2402.00001", "title": "Old"},
        {"arxiv_id": "2402.00002", "title": "New"},
    ]
    results = {"2402.00001": reader.SKIPPED_EXISTING,
               "2402.00002": reader.PaperResult(3, 2, 4)}

    result, checked = _run_cycle(monkeypatch, results, papers)

    assert checked["ids"] == ["claim-2402.00002"]
    assert result["papers_added"] == 1
    assert result["claims_added"] == 3
    assert (result["sections_matched"], result["sections_total"]) == (2, 4)


def test_all_skipped_batch_checks_no_pairs_at_all(monkeypatch):
    papers = [{"arxiv_id": "2402.00001", "title": "Old"}]
    results = {"2402.00001": reader.SKIPPED_DUPLICATE_CONTENT}

    result, checked = _run_cycle(monkeypatch, results, papers)

    assert checked["ids"] == []
    assert result["papers_added"] == 0


def test_custom_ingestion_excludes_skipped_papers_from_contradiction(monkeypatch):
    papers = [
        {"arxiv_id": "2402.00001", "title": "Old"},
        {"arxiv_id": "2402.00002", "title": "New"},
    ]
    results = {"2402.00001": reader.SKIPPED_EXISTING,
               "2402.00002": reader.PaperResult(2, 0, 3)}
    checked = {}

    monkeypatch.setattr(scheduler, "search_papers", lambda topic, max_results: papers)
    monkeypatch.setattr(scheduler, "download_pdf", lambda arxiv_id: Path(f"{arxiv_id}.pdf"))
    monkeypatch.setattr(
        scheduler,
        "process_paper",
        lambda paper, pdf_path: results[paper["arxiv_id"]],
    )
    monkeypatch.setattr(
        "graph.neo4j_client.run_query",
        lambda cypher, params: [{"claim_id": f"claim-{a}"} for a in params["arxiv_ids"]],
    )
    monkeypatch.setattr(
        scheduler,
        "run_contradiction_detection",
        lambda limit_to_claim_ids=None: checked.setdefault("ids", list(limit_to_claim_ids or [])) or 0,
    )
    monkeypatch.setattr(
        "agents.confidence_updater.recalculate_all", lambda: {"total_updated": 0}
    )

    scheduler.run_custom_ingestion("topic", 2)

    assert checked["ids"] == ["claim-2402.00002"]
    snapshot = progress_module.progress_tracker.get_progress()
    assert snapshot["papers_added"] == 1
    assert snapshot["claims_added"] == 2
    assert (snapshot["sections_matched"], snapshot["sections_total"]) == (0, 3)


@pytest.mark.parametrize("heading", [
    "3.1   RESULTS and Discussion", "IV. Experimental Evaluation",
    "conclusions:", "  evaluation  ", "2) Findings",
])
def test_section_selection_preserves_label_and_evidence_index(monkeypatch, heading):
    _wire_reader(monkeypatch)
    body = "This is a sufficiently long test claim."
    monkeypatch.setattr(reader, "extract_sections",
                        lambda _: {"Background": "Prior work.", heading: body})
    count = reader.process_paper(META, Path("ignored.pdf"))
    assert (count, count.sections_matched, count.sections_total) == (1, 1, 2)
    reader.extract_claims_from_section.assert_called_once_with(body, heading)
    args = reader.insert_claim.call_args.kwargs
    assert args["section"] == heading and args["section_text"] == body
    sentence, = args["sentence_index"]
    assert sentence.section == heading and sentence.sentence_idx == 1


def test_zero_match_fallback_logs_and_tries_every_readable_section(monkeypatch):
    _wire_reader(monkeypatch)
    sections = {"preamble": "Title", "Method": "Details", "Other": "More", "Blank": " "}
    monkeypatch.setattr(reader, "extract_sections", lambda _: sections)
    monkeypatch.setattr(reader.logger, "warning", Mock())
    reader.extract_claims_from_section.return_value = []
    result = reader.process_paper(META, Path("ignored.pdf"))
    assert not reader.is_skipped(result)
    assert (result, result.sections_matched, result.sections_total) == (0, 0, 4)
    calls = reader.extract_claims_from_section.call_args_list
    assert [c.args[1] for c in calls] == ["preamble", "Method", "Other"]
    assert "no target sections matched" in reader.logger.warning.call_args.args[0]


def test_empty_paper_does_not_invoke_extractor(monkeypatch):
    _wire_reader(monkeypatch)
    monkeypatch.setattr(reader, "extract_sections", lambda _: {})
    result = reader.process_paper(META, Path("ignored.pdf"))
    assert (result, result.sections_matched, result.sections_total) == (0, 0, 0)
    reader.extract_claims_from_section.assert_not_called()


def test_verification_receives_only_the_visible_excerpt(monkeypatch):
    _wire_reader(monkeypatch)
    visible = "a" * reader.SECTION_CHAR_LIMIT
    monkeypatch.setattr(reader, "extract_sections",
                        lambda _: {"Results": visible + " Invisible evidence."})
    reader.process_paper(META, Path("ignored.pdf"))
    reader.extract_claims_from_section.assert_called_once_with(visible, "Results")
    assert reader.insert_claim.call_args.kwargs["section_text"] == visible
