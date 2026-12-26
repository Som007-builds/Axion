"""Offline regressions for targeted source extraction, including changed numbers."""

import pytest

from ingestion.source_findings import paired_accuracy, sampling_findings, verify_findings
from scripts.p2_wang import PAPERS, PID, PLAN, check_wang, covers


SAMPLE = ("We report the results of self-consistency averaged over 7 runs, where we sampled "
          "23 outputs\nindependently from the decoder in each run.")


def test_sampling_uses_source_counts_beyond_first_reader_window():
    text = "Earlier material. " * 200 + "\n" + SAMPLE
    candidates = list(sampling_findings(text, 4))
    row, = verify_findings("test", {"Results": text}, candidates)
    assert row["fields"]["runs"] == 7 and row["fields"]["outputs_per_run"] == 23
    assert row["provenance"]["evidence_span"] == SAMPLE
    assert row["provenance"]["evidence_char_start"] == text.index(SAMPLE) > 3000
    assert not list(sampling_findings(SAMPLE.replace("each run", "total"), 4))
    assert not list(verify_findings("test", {"Results": text, "Appendix": SAMPLE}, candidates))


def table():
    # Each tuple provides the left position, top and text of one PDF word.
    layout = [
        (100, 10, "Method"), (180, 10, "TaskA"), (250, 10, "TaskB"),
        (10, 35, "PaLM-8B"), (100, 30, "CoT-prompting"),
        (180, 30, "10.0"), (250, 30, "30.1"),
        (100, 40, "Self-consistency"), (180, 40, "11.2"), (205, 41, "(+1.2)"),
        (250, 40, "37.4"), (275, 41, "(+7.3)"),
        (10, 60, "Table"), (40, 60, "7:"), (60, 60, "Arithmetic"), (110, 60, "accuracy"),
    ]
    return [(x, y, x+20, y+8, token) for x, y, token in layout]


def read(words, benchmark="TaskB"):
    text = "\n".join(w[4] for w in words)
    return list(paired_accuracy(text, words, 9, model="PaLM-8B", benchmark=benchmark))


def test_table_binds_query_to_correct_column_and_source_rows():
    words = table()
    first, = read(words, "TaskA")
    second, = read(words)
    assert first.fields["delta"] == "+1.2"
    assert second.fields == {"model": "PaLM-8B", "benchmark": "TaskB",
                             "baseline": "30.1", "comparison": "37.4", "delta": "+7.3"}
    section = "\n".join(w[4] for w in words[1:])
    row, = verify_findings("test", {"Method": section}, [second])
    assert row["page"] == 9 and row["source"] == "offline_pdf"
    assert row["anchors"]["header"] == "TaskA\nTaskB"
    assert not list(verify_findings("test", {"Method": second.span}, [second]))
    probe = {"item_id": row["item_id"], "evidence_start": section.index("37.4"),
             "evidence_end": section.index("Table") - 1}
    assert covers(row, probe)
    assert not covers(row, {**probe, "evidence_end": len(section)})


@pytest.mark.parametrize("defect", ["wrong_delta", "shifted", "duplicate", "missing",
                                   "ambiguous_model", "wrong_caption", "wrong_order"])
def test_ambiguous_or_inconsistent_table_abstains(defect):
    words = table()
    if defect == "wrong_delta":
        words[11] = (*words[11][:4], "(+7.2)")
    elif defect == "shifted":
        words[10] = (240, *words[10][1:])
    elif defect == "duplicate":
        words[1] = (*words[1][:4], "TaskB")
    elif defect == "missing":
        words.pop(5)
    elif defect == "ambiguous_model":
        words.insert(3, words[3])
    elif defect == "wrong_caption":
        words[-1] = (*words[-1][:4], "latency")
    elif defect == "wrong_order":
        words[4], words[7] = (*words[4][:4], words[7][4]), (*words[7][:4], words[4][4])
    assert not read(words)


@pytest.mark.skipif(not (PAPERS / f"{PID}.pdf").is_file() or not PLAN.is_file(),
                    reason="Requires the local frozen Wang PDF and pilot plan")
def test_frozen_wang_regression():
    rows = check_wang()["findings"]
    assert all(r["page"] == 5 and r["provenance"]["span_verified"] for r in rows)
    fields = {r["kind"]: r["fields"] for r in rows}
    assert fields["sampling"] == {"method": "self-consistency", "runs": 10, "outputs_per_run": 40}
    assert fields["accuracy"] == {"model": "PaLM-540B", "benchmark": "GSM8K",
                                  "baseline": "56.5", "comparison": "74.4", "delta": "+17.9"}
