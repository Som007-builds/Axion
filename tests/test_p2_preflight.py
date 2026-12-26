"""Corpus safety, review sampling and evidence alignment. No real PDFs or APIs."""

import csv
import json
from dataclasses import replace

import pytest

from ingestion.extraction_plan import SECTION_CHAR_LIMIT, Window, full_text_windows
from scripts import p2_preflight as p2
from utils.claim_verification import NON_SUBSTRING_SPAN, SPAN_REUSE, SpanLedger
from utils.source_text import index_sections, text_hash


def test_frozen_manifest_tracks_papers_even_when_no_claims_were_written():
    rows = p2.load_manifest()
    assert len(rows) == 52
    assert sum(row["legacy_claims"] for row in rows) == 2451
    misses = {row["arxiv_id"] for row in rows if not row["legacy_claims"]}
    assert misses == {"2203.11171", "2605.23818v1"}
    assert misses <= p2.review_ids(rows) == p2.review_ids(rows[::-1])
    assert len(p2.review_ids(rows)) == 10


@pytest.mark.parametrize("field,value", [
    ("arxiv_id", "../not-a-paper"), ("legacy_claims", -1), ("pdf_sha256", "bad"),
    ("arxiv_id", "2203.11171"),
])
def test_rejects_invalid_manifest(tmp_path, field, value):
    rows = p2.load_manifest()
    rows[0][field] = value
    path = tmp_path / "bad.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    with pytest.raises(ValueError):
        p2.load_manifest(path)


def test_reader_coverage_separates_hidden_sentences_from_truncation():
    body = "Visible. " + "x" * SECTION_CHAR_LIMIT + ". Tail."
    sections = {"Result": body, "Method": "Hidden."}
    stats, sentences, groups, windows = p2.inspect_paper("a", sections)
    assert stats["reader_requests"] == 1
    assert stats["truncated_sections"] == 1
    assert list(groups.values()) == ["reader_visible", "past_limit", "past_limit",
                                     "outside_targets"]
    assert stats["full_text_visible"] == len(sentences) - 1
    assert all(w.end - w.start <= SECTION_CHAR_LIMIT for w in windows["Result"])


def test_packed_windows_keep_complete_sentences_and_skip_empty_sections():
    body = "One. Two. Three."
    windows = full_text_windows(body, limit=9)
    assert [body[w.start:w.end] for w in windows] == ["One. Two.", "Three."]
    assert full_text_windows("   ") == []
    with pytest.raises(ValueError):
        full_text_windows(body, limit=0)
    assert windows[0].item_id("a", "Results", body) != windows[0].item_id("b", "Results", body)


def test_offset_recovery_is_local_to_the_visible_window():
    text = "A control. Score 72. Score 72."
    start = text.rindex("Score")
    w = Window(start, len(text))
    args = dict(paper_id="a", section="Results", text=text, claim="The score was 72.",
                sentences=index_sections("a", {"Results": text}), ledger=SpanLedger())
    assert w.verify(**args, span="A control. Score 72.").reason == NON_SUBSTRING_SPAN
    result = w.verify(**args, span="Score 72.")
    assert result.passed
    prov = result.provenance
    assert prov["evidence_char_start"] == start and prov["evidence_char_end"] == len(text)
    assert prov["evidence_sentence_idx"] == 2
    assert prov["source_text_hash"] == text_hash(text)
    assert prov["excerpt_hash"] == text_hash(text[start:])
    assert Window(0, start).verify(**args, span="Score 72.").reason == SPAN_REUSE
    args["sentences"] = [replace(args["sentences"][0], section_text_hash="stale")]
    with pytest.raises(ValueError, match="stale"):
        w.verify(**args, span="Score 72.")


def test_review_is_stable_blinded_and_unlabelled():
    sections = {"Results": "Visible. " * 400, "Methods": "Hidden. " * 20}
    stats, sentences, coverage, _ = p2.inspect_paper("a", sections)
    items = list(p2.sample_for_review("a", sections, sentences, coverage))
    assert items == list(p2.sample_for_review("a", sections, sentences[::-1], coverage))
    assert len(items) == len({r["sentence_idx"] for r in items}) == 10
    assert {coverage[r["sentence_idx"]] for r in items} == {
        "reader_visible", "past_limit", "outside_targets",
    }
    assert all(not r["label"] and not r["reviewer"] and "group" not in r for r in items)
    assert stats["reader_visible"] < stats["sentences"]


def test_invalid_pdfs_prevent_partial_plan_and_overwrite(tmp_path):
    rows = p2.load_manifest()[:2]
    (tmp_path / f"{rows[0]['arxiv_id']}.pdf").write_bytes(b"changed")
    outputs = p2.build(rows, tmp_path)
    report = outputs[0]
    assert report["failures"] == [r["arxiv_id"] for r in rows]
    assert [r["error"] for r in report["papers"]] == ["PDF digest changed", "missing PDF"]
    out = tmp_path / "out"
    assert not p2.save(out, *outputs)
    assert sorted(p.name for p in out.iterdir()) == ["coverage.json"]
    assert json.loads((out / "coverage.json").read_text()) == report
    with pytest.raises(FileExistsError):
        p2.save(out, *outputs)


def test_pilot_locates_both_passages_and_fails_if_one_disappears():
    pid = "2203.11171"
    first = p2.PROBES[0][1]
    sections = {
        "EXPERIMENTS": "Intro. " * 500 + first,
        "Method": p2.PROBES[1][1],
    }
    _, sentences, _, windows = p2.inspect_paper(pid, sections)
    items = p2.pilot_items(pid, sections, sentences, windows)
    assert [i["purpose"] for i in items] == ["reader", "P1 evidence probe", "P1 evidence probe"]
    assert items[1]["evidence_start"] > SECTION_CHAR_LIMIT
    for item, (name, span, _) in zip(items[1:], p2.PROBES):
        assert sections[name][item["evidence_start"]:item["evidence_end"]] == span
    del windows["Method"]
    with pytest.raises(ValueError, match="probe failed"):
        p2.pilot_items(pid, sections, sentences, windows)
