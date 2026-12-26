"""Offline discovery regressions. Synthetic examples intentionally use different labels and values."""

import fitz
import pytest

from ingestion.evidence_discovery import discover_pdf, sampling
from scripts.p2_transfer import PAPERS, PROBES
from scripts.p2_validate_discovery import validate, verify_offsets


def example(tmp_path, *, prose="43.19", result="47.21", caption="Accuracy (%)",
            ref="8", duplicate=False, shift=0, method="River", other="33.1", unit=""):
    path = tmp_path / "example.pdf"
    with fitz.open() as doc:
        doc.new_page().insert_text((30, 60), "The project measures river pollution.")
        page = doc.new_page()
        page.insert_text((30, 40), "For each prompt, we generated 17 candidate solutions.")
        page.insert_text((30, 65), f"See Table {ref}. Delta improves {method} from {prose}% to {result}%.")
        for y, labels in [(120, ("Model", "Brook", "Brook" if duplicate else "Forest")),
                          (140, ("River", other, "43.11" + unit)),
                          (160, ("Delta", "38.4", "47.21" + unit))]:
            for x, label in zip((30, 145, 225), labels):
                page.insert_text((x + (shift if y == 140 and x == 225 else 0), y), label)
        page.insert_text((30, 190), f"Table 8: {caption} of the two models.")
        doc.save(path)
    return path


def test_novel_paper_and_query_with_precise_page_evidence(tmp_path):
    path = example(tmp_path)
    report = discover_pdf(path, query="How did the project measure river pollution?", limit=1)
    assert report["passages"][0]["page"] == 1
    assert report["pages"] == 2 and len(report["pdf_sha256"]) == 64
    alert, = report["alerts"]
    assert (alert["benchmark"], alert["method"], alert["difference_points"]) == ("Forest", "River", "0.08")
    assert (alert["prose_value"], alert["table_value"]) == ("43.19", "43.11")
    assert alert["status"] == "needs_review"
    assert report["findings"][0]["fields"]["count"] == 17
    assert report["findings"][0]["fields"]["unit"] == "prompt"
    with fitz.open(path) as doc:
        for row in [*report["passages"], *report["findings"], alert["prose_evidence"]]:
            prov = row["provenance"]
            text = doc[row["page"]-1].get_text()
            assert text[prov["evidence_char_start"]:prov["evidence_char_end"]] == prov["evidence_span"]
            assert prov["span_verified"] and not row["reviewed"]
    assert discover_pdf(path, query="volcano")["passages"] == []
    assert discover_pdf(path, benchmark="brook")["alerts"] == []


@pytest.mark.parametrize("kwargs", [
    {"prose": "43.11"},       # agreement
    {"prose": "43.1"},        # compatible rounding
    {"result": "49.9"},       # neither score corroborates the link
    {"ref": "9"},             # another table
    {"caption": "Latency"},   # another metric
    {"method": "Another"},    # another method
    {"duplicate": True},      # ambiguous column labels
    {"shift": 16},            # displaced score
    {"other": "43.19"},       # two plausible benchmark columns
])
def test_abstains_on_ambiguous_or_consistent_results(tmp_path, kwargs):
    assert discover_pdf(example(tmp_path, **kwargs))["alerts"] == []


def test_can_flag_disagreement_in_second_value(tmp_path):
    alert, = discover_pdf(example(tmp_path, prose="43.11", result="47.22"))["alerts"]
    assert alert["method"] == "Delta" and alert["table_value"] == "47.21"


def test_filter_cannot_resolve_ambiguous_column(tmp_path):
    assert not discover_pdf(example(tmp_path, other="43.19"), benchmark="Forest")["alerts"]


def test_percent_units_are_preserved_in_numeric_gate(tmp_path):
    alert, = discover_pdf(example(tmp_path, unit="%"))["alerts"]
    assert "43.11%" in alert["table_evidence"]["provenance"]["evidence_span"]


@pytest.mark.parametrize("sentence", [
    "We drew 3-5 samples for each task.",
    "We generated at least 25 responses per prompt.",
    "We used T = 1 samples for each question.",
    "There were 27 generations.",
    "We used 10 samples and 20 outputs per question.",
    "We used 10 samples per run for each prompt.",
    "We selected 9 candidates, with 6 votes per problem.",
    "Temperature=8 frames per video.",
    "We sampled 6 frames and 4 rollouts per prompt.",
])
def test_counts_without_unambiguous_scope_are_not_extracted(sentence):
    assert sampling(sentence) is None


def test_training_scope_and_run_count_are_separate():
    a = sampling("We averaged over 6 runs and sampled 15 outputs independently in each run.")
    b = sampling("The training set contains 15 reasoning paths for each problem.")
    assert a["runs"] == 6 and a["unit"] == "run" and not a["training_context"]
    assert b["training_context"] and b["unit"] == "problem" and "runs" not in b


@pytest.mark.parametrize("text,count,unit", [
    ("We ran 13 rollouts per test input.", 13, "input"),
    ("We evaluated 17 candidates per long-form chain.", 17, "chain"),
    ("We record T=24 frames per video.", 24, "video"),
    ("We obtained 5 completions from each student policy.", 5, "policy"),
    ("We collect 2 responses for each sample.", 2, "sample"),
])
def test_sampling_preserves_the_printed_denominator(text, count, unit):
    result = sampling(text)
    assert (result["count"], result["unit"]) == (count, unit)


def test_table_header_and_method_qualifier(tmp_path):
    path = tmp_path / "layout.pdf"
    with fitz.open() as doc:
        page = doc.new_page()
        for x, y, token in [
            (90, 40, "Model builds on earlier work for this real test"),
            (90, 60, "Prompting Method"), (230, 60, "hit@7"), (315, 60, "Recall"),
            (25, 80, "Comparator (Base)"), (230, 80, "11"), (315, 80, "16"),
            (90, 100, "Elm"), (230, 100, "21"), (315, 100, "37"),
            (30, 120, "Table 5: Model comparison."),
        ]:
            page.insert_text((x, y), token)
        doc.save(path)
    items = [i["fields"] for i in discover_pdf(path)["findings"]]
    assert [i["benchmark"] for i in items] == ["hit@7", "Recall"]
    assert all(i["group"] == "" and i["rows"][0]["method"] == "Comparator (Base)" for i in items)


@pytest.mark.skipif(not all((PAPERS / f"{p.pid}.pdf").is_file() for p in PROBES),
                    reason="Frozen diagnostic PDFs only available locally")
def test_frozen_transfer_and_conflict():
    reports = {pid: discover_pdf(PAPERS / f"{pid}.pdf") for pid in sorted({p.pid for p in PROBES})}
    result = validate(reports)
    verify_offsets(result)
    assert all(case["matches"] == 1 for case in result["cases"])
    assert result["summary"]["target_alerts"] == 1
    alert, = result["alerts"]
    assert alert["difference_points"] == "0.10"
    assert "62.39%" in alert["prose_evidence"]["provenance"]["evidence_span"]
    assert "62.39" in alert["table_evidence"]["provenance"]["evidence_span"]
    alert["prose_evidence"]["provenance"]["evidence_char_start"] += 1
    with pytest.raises(ValueError, match="offset"):
        verify_offsets(result)
