# tests/test_content_identity.py
"""Content identity: duplicate PDFs skip; identical claims merge once."""
from pathlib import Path
from unittest.mock import Mock

from agents import reader
from graph import neo4j_queries


META = {
    "arxiv_id": "2401.00002",
    "title": "Another Paper",
    "authors": "A. Author",
    "abstract": "An abstract.",
    "published": "2024-01-01",
}


def _patch_reader(monkeypatch, **replacements):
    for name, value in replacements.items():
        monkeypatch.setattr(reader, name, value)


def test_same_pdf_bytes_under_a_new_arxiv_id_skips_before_extraction(monkeypatch):
    get_paper = Mock(return_value=None)
    get_by_hash = Mock(return_value={"arxiv_id": "2401.99999", "content_hash": "abc"})
    insert_paper = Mock()
    extract_sections = Mock()
    extract_claims = Mock()
    insert_claim = Mock()
    add_chunk = Mock()
    add_claim = Mock()
    call_llm = Mock()
    _patch_reader(
        monkeypatch,
        get_paper_by_arxiv_id=get_paper,
        get_paper_by_content_hash=get_by_hash,
        sha256_file=Mock(return_value="abc"),
        insert_paper=insert_paper,
        extract_sections=extract_sections,
        extract_claims_from_section=extract_claims,
        insert_claim=insert_claim,
        add_chunk=add_chunk,
        add_claim=add_claim,
        call_llm=call_llm,
    )

    outcome = reader.process_paper(META, Path("2401.00002.pdf"))

    assert outcome is reader.SKIPPED_DUPLICATE_CONTENT
    assert reader.is_skipped(outcome) is True
    get_by_hash.assert_called_once_with("abc")
    insert_paper.assert_not_called()
    extract_sections.assert_not_called()
    extract_claims.assert_not_called()
    insert_claim.assert_not_called()
    add_chunk.assert_not_called()
    add_claim.assert_not_called()
    call_llm.assert_not_called()


def test_new_content_records_the_hash_and_keeps_the_normal_path(monkeypatch):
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
    _patch_reader(
        monkeypatch,
        get_paper_by_arxiv_id=get_paper,
        get_paper_by_content_hash=get_by_hash,
        sha256_file=Mock(return_value="new-hash"),
        insert_paper=insert_paper,
        extract_sections=extract_sections,
        extract_claims_from_section=extract_claims,
        insert_claim=insert_claim,
        add_chunk=add_chunk,
        add_claim=add_claim,
        call_llm=call_llm,
    )

    outcome = reader.process_paper(META, Path("2401.00002.pdf"))

    assert outcome == 1
    assert insert_paper.call_args.kwargs["content_hash"] == "new-hash"
    insert_claim.assert_called_once()
    call_llm.assert_not_called()


def test_reinserting_the_same_claim_merges_one_node(monkeypatch):
    nodes = {}
    calls = []

    def fake_run_write(cypher, params):
        calls.append(cypher)
        key = (params["arxiv_id"], params["section"], params["text_hash"])
        nodes.setdefault(key, {"claim_id": f"claim-{len(nodes)}"})
        return [{"claim_id": nodes[key]["claim_id"]}]

    monkeypatch.setattr(neo4j_queries, "run_write", fake_run_write)

    # This test pins the MERGE identity key, not the Step 5 verification gate,
    # so it inserts with verify=False (the documented backfill path).
    first = neo4j_queries.insert_claim(
        "2301.00001", "The model improves accuracy by ten points.", "Results",
        verify=False,
    )
    second = neo4j_queries.insert_claim(
        "2301.00001", "The model improves accuracy by ten points.", "Results",
        verify=False,
    )

    assert first == second
    assert len(nodes) == 1
    assert "MERGE (c:Claim" in calls[0]
    assert "text_hash: $text_hash" in calls[0]
    identity = calls[0].split("MERGE (c:Claim {", 1)[1].split("}", 1)[0]
    keys = [field.split(":")[0].strip() for field in identity.split(",")]
    assert sorted(keys) == ["arxiv_id", "section", "text_hash"]
    assert "CREATE (c:Claim" not in calls[0]
