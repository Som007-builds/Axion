"""Small regression fixtures derived from the two pilot papers. No providers."""

import json

import pytest

from scripts.p2_pilot import assess
from scripts.p2_replay import counts
from utils.claim_verification import (
    NON_SUBSTRING_SPAN, NUMERIC_NOT_IN_SPAN, SPAN_REUSE, UNSUPPORTED_IDENTIFIER,
    SpanLedger, missing_numeric_tokens, numeric_tokens, verify_claim,
)
from utils.llm_parser import complete_claims_prefix
from utils.source_text import index_sections


def check(text, quote, claim="The paper reports an improvement."):
    return verify_claim(paper_id="test", section="Results", section_text=text,
                        evidence_span=quote, claim_text=claim)


@pytest.mark.parametrize("original,quote", [
    ("signiﬁcant improvement", "significant improvement"),
    ("e\u0301vidence … ﬁrst", "évidence ... first"),
    ("15 \n percent", "15%"),
    ("15 pct", "15%"),
    ("15   %", "15%"),
    ("self‑consistency\n improves", "self-consistency improves"),
    ("verbatim match", "verbatim match"),
])
def test_raw_range_includes_complete_source_glyphs_and_units(original, quote):
    prefix = "ﬂat ﬁle … 30 percent in 2023. "
    result = check(prefix + original + " here", quote)
    assert result.passed
    assert result.provenance["evidence_char_start"] == len(prefix)
    assert result.provenance["evidence_char_end"] == len(prefix + original)


def test_partial_glyph_is_never_evidence():
    assert check("ﬁeld", "ield").reason == NON_SUBSTRING_SPAN
    assert check("ﬁeld and ield", "ield").provenance["evidence_char_start"] == 9
    assert check("15 percentage points", "15%").reason == NON_SUBSTRING_SPAN


def test_designators_do_not_supply_measurements():
    text = "GRB 260310A PaLM‑540B UL2-20B LaMDA-137B GPT-3 Code-davinci-002"
    assert numeric_tokens(text) == []
    assert missing_numeric_tokens("540 samples, 3 runs, 260310 events", text) == [
        "540", "3", "260310"]
    assert numeric_tokens("540B params in 2023, 3x, 5-shot, 12%-18%, 1,000") == [
        "540", "2023", "3", "5", "12%", "18%", "1000"]
    assert not missing_numeric_tokens("1000 runs, 15%", "1,000 runs, 15 percent")


def test_identifier_needs_source_support_and_measurements_still_need_quote():
    text = "GRB 260310A was monitored for 68 days. GRB 170817A peaked later."
    assert check(text, "monitored for 68 days", "GRB 260310A lasted 68 days").passed
    assert check(text, "monitored", "GRB 260310A lasted 68 days").reason == NUMERIC_NOT_IN_SPAN
    assert check(text, "monitored", "GRB 260311A was monitored").reason == UNSUPPORTED_IDENTIFIER
    assert check(text, "GRB 170817A peaked later", "GRB 260310A peaked later").reason == UNSUPPORTED_IDENTIFIER
    assert check("PaLM-540B gained 12%", "gained 12%", "PaLM‑540B gained 12%").passed
    assert check("PaLM-540B gained 12%", "gained 12%", "PaLM‑540B gained 18%").reason == NUMERIC_NOT_IN_SPAN


def test_length_cutoff_keeps_complete_objects_and_rechecks_every_one():
    prefix = "Not in the window. "
    text = prefix + "Classiﬁer. PaLM-540B\n91.9\nSelf-consistency 93.7 (+1.8)"
    item = {"arxiv_id": "test", "start": len(prefix), "end": len(text), "section": "Method"}
    good = {"claim_text": "PaLM‑540B improves from 91.9 to 93.7",
            "evidence_span": "91.9\nSelf‑consistency 93.7 (+1.8)",
            "conditions": {"dataset": "example } ] \" {"}}
    bad = {**good, "claim_text": "PaLM-540B improves to 94.7"}
    raw = '```json\n{"claims": [' + ", ".join(map(json.dumps, [good, bad, good])) + ', {"claim_text":"cut'
    result = assess(item, raw, text, index_sections("test", {"Method": text}),
                    SpanLedger(), finish="length")
    assert result["partial"] and not result["parsed"]
    assert [c["reason"] for c in result["claims"]] == [None, NUMERIC_NOT_IN_SPAN, SPAN_REUSE]
    assert counts({**item, **result}, text)["passed"] == 1
    prov = result["claims"][0]["provenance"]
    assert prov["evidence_char_start"] == text.index("91.9")
    assert prov["evidence_char_end"] == len(text)
    prov["evidence_char_start"] += 1
    with pytest.raises(RuntimeError, match="invalid_provenance"):
        counts({**item, **result}, text)


@pytest.mark.parametrize("raw", [
    '{"other": [{"claim": "unexpected"}], "claims": [',
    '{"claims": [{"claim": "cut before object end", "keywords": ["term"]',
    '[{"claim": broken}, {"claim": "must not skip ahead"}',
    '{"claims": [',
])
def test_cutoff_never_extracts_nested_or_incomplete_entries(raw):
    assert json.loads(complete_claims_prefix(raw)) == {"claims": []}
