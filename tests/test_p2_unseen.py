"""Guard the evaluation protocol independently of current model performance."""

import csv

import pytest

from scripts import p2_unseen as unseen


def test_cohort_is_disjoint_by_version_family_and_hash():
    with unseen.MANIFEST.open(encoding="utf-8") as handle:
        new = list(csv.DictReader(handle))
    old = unseen.load_manifest()
    assert len(new) == 11
    for field in ("arxiv_id", "pdf_sha256"):
        values = [row[field].split("v")[0] for row in new + old]
        assert len(set(values)) == len(values)


def test_ranking_and_structured_evidence_cannot_be_conflated():
    stats = unseen.summary({
        "originals": {"paper": {"pages": 2, "findings": [], "alerts": []}},
        "cases": [{"kind": "sampling", "rank": 1, "structured": False},
                  {"kind": "table", "rank": None, "structured": True}],
        "synthetic_controls": [{"detected": True}],
    })
    assert stats["sampling"] == {"cases": 1, "top_five": 1, "structured": 0}
    assert stats["table"] == {"cases": 1, "top_five": 0, "structured": 1}
    assert stats["alerts_on_originals"] == 0 and stats["detected_changes"] == 1


@pytest.mark.skipif(not (unseen.PAPERS / f"{unseen.MOTION}.pdf").exists(),
                    reason="Requires the original local paper")
def test_control_keeps_original_pdf_intact(tmp_path):
    source = unseen.PAPERS / f"{unseen.MOTION}.pdf"
    original = unseen.sha256_file(source)
    target = tmp_path / "control.pdf"
    result = unseen.stress_test(source, target, *unseen.CHANGES[1])
    assert result["original"] == "78.9" and result["synthetic"] == "79.9"
    assert unseen.sha256_file(source) == original != unseen.sha256_file(target)
