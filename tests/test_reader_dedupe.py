# tests/test_reader_dedupe.py
"""Idempotency guard: an already-stored arXiv id must not be extracted twice."""
from pathlib import Path
from unittest.mock import Mock

from agents import reader


META = {
    "arxiv_id": "2401.00001",
    "title": "A Paper About Things",
    "authors": "A. Author",
    "abstract": "An abstract.",
    "published": "2024-01-01",
}


def _patch(monkeypatch, **replacements):
    for name, value in replacements.items():
        monkeypatch.setattr(reader, name, value)


def test_existing_arxiv_id_skips_before_any_extraction_or_write(monkeypatch):
    get_paper = Mock(return_value={"arxiv_id": META["arxiv_id"]})
    extract_sections = Mock(return_value={"Abstract": "already here"})
    extract_claims = Mock()
    insert_paper = Mock()
    insert_claim = Mock()
    add_chunk = Mock()
    add_claim = Mock()
    call_llm = Mock()
    run_write = Mock()
    _patch(
        monkeypatch,
        get_paper_by_arxiv_id=get_paper,
        extract_sections=extract_sections,
        extract_claims_from_section=extract_claims,
        insert_paper=insert_paper,
        insert_claim=insert_claim,
        add_chunk=add_chunk,
        add_claim=add_claim,
        call_llm=call_llm,
        run_write=run_write,
    )

    outcome = reader.process_paper(META, Path("2401.00001.pdf"))

    assert outcome is reader.SKIPPED_EXISTING
    get_paper.assert_called_once_with(META["arxiv_id"])
    extract_sections.assert_not_called()
    extract_claims.assert_not_called()
    insert_paper.assert_not_called()
    insert_claim.assert_not_called()
    add_chunk.assert_not_called()
    add_claim.assert_not_called()
    call_llm.assert_not_called()
    run_write.assert_not_called()


def test_new_arxiv_id_keeps_the_existing_extraction_and_write_path(monkeypatch):
    get_paper = Mock(return_value=None)
    get_by_hash = Mock(return_value=None)
    insert_paper = Mock(return_value=META["arxiv_id"])
    extract_sections = Mock(return_value={"Abstract": "Abstract text."})
    extract_claims = Mock(return_value=[{
        "claim_text": "This is a sufficiently long test claim.",
        "confidence": 0.9,
    }])
    insert_claim = Mock(return_value="claim-1")
    add_chunk = Mock()
    add_claim = Mock()
    call_llm = Mock()
    run_write = Mock()
    _patch(
        monkeypatch,
        get_paper_by_arxiv_id=get_paper,
        get_paper_by_content_hash=get_by_hash,
        sha256_file=Mock(return_value="test-hash"),
        extract_sections=extract_sections,
        extract_claims_from_section=extract_claims,
        insert_paper=insert_paper,
        insert_claim=insert_claim,
        add_chunk=add_chunk,
        add_claim=add_claim,
        call_llm=call_llm,
        run_write=run_write,
    )

    outcome = reader.process_paper(META, Path("2401.00001.pdf"))

    assert outcome == 1
    assert reader.is_skipped(outcome) is False
    get_paper.assert_called_once_with(META["arxiv_id"])
    insert_paper.assert_called_once()
    extract_sections.assert_called_once()
    extract_claims.assert_called_once()
    insert_claim.assert_called_once()
    add_chunk.assert_called_once()
    add_claim.assert_called_once()
    call_llm.assert_not_called()
