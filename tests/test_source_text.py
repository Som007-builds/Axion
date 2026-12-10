# tests/test_source_text.py
"""Step 5 Phase 1b -- deterministic sentence index and insert-time gate."""

import hashlib
from pathlib import Path

import pytest

from utils.claim_verification import (
    GATE_VERSION,
    MISSING_SPAN,
    NON_SUBSTRING_SPAN,
    NUMERIC_NOT_IN_SPAN,
    SECTION_TEXT_UNAVAILABLE,
    SPAN_REUSE,
    SpanLedger,
    numeric_tokens,
    verify_claim,
)
from utils.source_text import (
    segment_sentences,
    index_sections,
    normalize_text,
    text_hash,
)

SECTION = (
    "We construct a family of integrable 2d sigma models through 4d Chern-Simons "
    "theory and show\nthat their reduction is a Hitchin system. The sausage model "
    "improves accuracy by 15 %\nover the baseline, with 1,000 samples. "
    "G. Bonelli et al. report 3.5x speedups at the end."
)


def _index():
    return index_sections("2601.00001", {"Introduction": SECTION})


class TestSentenceIndex:
    def test_offsets_recover_sentence_exactly(self):
        expected = segment_sentences(SECTION)
        index = _index()
        assert [(s.char_start, s.char_end) for s in index] == expected
        for sentence, (start, end) in zip(index, expected):
            recovered = SECTION[sentence.char_start:sentence.char_end]
            assert recovered == SECTION[start:end]
            assert recovered.strip()
            assert not recovered.startswith(" ") and not recovered.endswith(" ")

    def test_rerun_is_byte_identical(self):
        first = [s.as_dict() for s in _index()]
        second = [s.as_dict() for s in _index()]
        assert first == second
        assert hashlib.sha256(repr(first).encode()).hexdigest() == hashlib.sha256(
            repr(second).encode()).hexdigest()

    def test_sentence_idx_is_document_order_and_dense(self):
        idx = [s.sentence_idx for s in _index()]
        assert idx == list(range(len(idx)))

    def test_text_hash_is_sha256_of_normalised_sentence(self):
        for sentence in _index():
            raw = SECTION[sentence.char_start:sentence.char_end]
            expected = hashlib.sha256(
                normalize_text(raw).encode("utf-8")).hexdigest()
            assert sentence.text_hash == expected

    def test_section_text_hash_is_sha256_of_raw_section(self):
        for sentence in _index():
            assert sentence.section_text_hash == text_hash(SECTION)

    @pytest.mark.parametrize("text,expected", [
        ("One. Two. Three.", 3),
        ("et al. showed 3.5x gains. Done.", 2),
        ("G. Bonelli reports results. Fine.", 2),
        ("No terminal punctuation here", 1),
    ])
    def test_segmenter_is_rule_based(self, text, expected):
        assert len(segment_sentences(text)) == expected


def _verified_claim(**overrides):
    kwargs = dict(
        paper_id="2601.00001",
        claim_text="Accuracy improves by 15% with more samples.",
        section="Introduction",
        evidence_span="improves accuracy by 15 %",
        section_text=SECTION,
        section_sentences=_index(),
    )
    kwargs.update(overrides)
    return verify_claim(**kwargs)


class TestGateDropReasons:
    def test_missing_span_drops(self):
        assert _verified_claim(evidence_span="").reason == MISSING_SPAN
        assert _verified_claim(evidence_span=None).reason == MISSING_SPAN
        assert _verified_claim(evidence_span="   ").reason == MISSING_SPAN

    def test_section_text_unavailable_drops(self):
        assert _verified_claim(section_text=None).reason == SECTION_TEXT_UNAVAILABLE
        assert _verified_claim(section_text="").reason == SECTION_TEXT_UNAVAILABLE

    def test_non_substring_span_drops(self):
        outcome = _verified_claim(evidence_span="accuracy jumps by 15 %")
        assert outcome.reason == NON_SUBSTRING_SPAN

    def test_numeric_token_absent_from_span_drops(self):
        outcome = _verified_claim(
            claim_text="Accuracy improves by 22%.",
            evidence_span="improves accuracy by 15 %",
        )
        assert outcome.reason == NUMERIC_NOT_IN_SPAN
        assert "22%" in outcome.detail

    def test_span_reuse_drops_second_claim(self):
        ledger = SpanLedger()
        first = _verified_claim(span_ledger=ledger)
        assert first.passed
        second = _verified_claim(span_ledger=ledger,
                                 evidence_span="improves   accuracy by 15 %")
        assert second.reason == SPAN_REUSE

    def test_span_reuse_is_scoped_per_paper(self):
        ledger = SpanLedger()
        assert _verified_claim(paper_id="p1", span_ledger=ledger).passed
        assert _verified_claim(paper_id="p2", span_ledger=ledger).passed


class TestVerifiedClaim:
    def test_pass_carries_every_provenance_field(self):
        outcome = _verified_claim()
        assert outcome.passed and outcome.reason is None
        prov = outcome.provenance
        for field in ("evidence_span", "evidence_char_start", "evidence_char_end",
                      "evidence_sentence_idx", "evidence_section_sentence_idx",
                      "source_text_hash", "span_verified", "gate_version",
                      "verified_section"):
            assert field in prov, field
        assert prov["span_verified"] is True
        assert prov["gate_version"] == GATE_VERSION
        assert prov["source_text_hash"] == text_hash(SECTION)
        assert isinstance(prov["evidence_char_start"], int)
        assert prov["evidence_char_end"] > prov["evidence_char_start"]

    def test_offsets_recover_the_span(self):
        prov = _verified_claim().provenance
        recovered = SECTION[prov["evidence_char_start"]:prov["evidence_char_end"]]
        assert normalize_text(recovered) == normalize_text("improves accuracy by 15 %")

    def test_sentence_idx_names_the_sentence_containing_the_span(self):
        prov = _verified_claim().provenance
        sentences = _index()
        assert prov["evidence_sentence_idx"] is not None
        holder = next(s for s in sentences
                      if s.sentence_idx == prov["evidence_sentence_idx"])
        assert holder.char_start <= prov["evidence_char_start"]
        assert prov["evidence_char_end"] <= holder.char_end


class TestNumericTokens:
    @pytest.mark.parametrize("text,expected", [
        ("3.5", ["3.5"]),
        ("1,000", ["1000"]),
        ("15%", ["15%"]),
        ("15 percent", ["15%"]),
        ("10-15", ["10", "15"]),
        ("no numbers", []),
    ])
    def test_token_rule(self, text, expected):
        assert numeric_tokens(text) == expected


class TestLegacyClaims:
    def test_legacy_claim_without_new_fields_still_loads(self):
        import sys
        from unittest.mock import patch

        legacy = [{"id": "4:abc:1", "text": "Legacy claim text",
                   "section": "Results", "confidence": 0.9,
                   "arxiv_id": "2112.00114", "paper_title": "Old",
                   "paper_year": 2021}]
        with patch("graph.neo4j_queries.run_query", return_value=legacy):
            from graph.neo4j_queries import get_all_claims

            loaded = get_all_claims()
        assert loaded == legacy
        assert "span_verified" not in loaded[0]
        assert "source_text_hash" not in loaded[0]
        assert sys.modules["graph.neo4j_queries"].get_all_claims is get_all_claims