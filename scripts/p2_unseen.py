"""Offline, source-selected transfer check. Never train or tune on this report."""

import argparse
import csv
import json
import re
import tempfile
from pathlib import Path

import fitz

from ingestion.evidence_discovery import discover_pdf
from scripts.p2_preflight import PAPERS, ROOT, load_manifest
from utils.content_hash import sha256_file
from utils.source_text import text_hash


MANIFEST = ROOT / "eval/Data/p2_unseen_papers.csv"
OUT = ROOT / "data/db/p2-unseen-v1"

# Chosen from the papers before running discovery. Only the natural-language
# query is sent to search. No values, pages or filters enter structured discovery.
# Paper, page, query, source locator, count, unit.
SAMPLING = [
    ("2605.22817v1", 5, "candidates per multi-answer chain", "3 candidates per multi-answer chain", 3, "chain"),
    ("2605.22817v1", 17, "training rollouts per prompt generation temperature",
     "8 rollouts per prompt, generation temperature", 8, "prompt"),
    ("2605.22817v1", 17, "pass@k best@k candidates sampled per problem",
     "30 candidates per problem", 30, "problem"),
    ("2605.22823v1", 16, "frames per video training inference",
     "8 frames per video at both training and inference", 8, "video"),
    ("2612.15491v1", 9, "completions from each teacher policy", "4 completions from each teacher policy", 4, "policy"),
    ("2612.15491v1", 22, "completions per sample answer solution hints",
     "4 completions for each sample", 4, "sample"),
]
# Paper, page, query, source locator, table number, metric, two method/value pairs.
TABLES = [
    ("2605.22816v1", 7, "NaVILA AwareVLN corridor simple success",
     "AwareVLN 1.86 1.00", "2", "SR", "NaVILA", "0.33", "AwareVLN", "1.00"),
    ("2605.22817v1", 7, "MuSiQue GRPO VPO best@30",
     "VPO (ours) 0.742 0.780 0.809 0.832", "1", "best@30", "GRPO", "0.728", "VPO", "0.832"),
    ("2605.22818v1", 6, "MagicMotion MotiMotion photorealism",
     "MotiMotion 0.302 0.520 0.665", "1", "Photo", "MagicMotion", "0.550", "MotiMotion", "0.520"),
    ("2605.22821v1", 8, "BPE Det vocabulary utilisation 8k",
     "8k BPE 98.6%", "3", "Vocabulary Utilisation", "BPE", "98.6", "Det", "99.0"),
    ("2605.22823v1", 9, "LLaVA-Video-7B DeltaDirect MODIRECT-SYNBENCH average",
     "DeltaDirect 99.7 84.9 85.2 71.7 85.4", "1", "Avg.", "MODIRECT-INST", "78.9", "DeltaDirect", "85.4"),
    ("2612.15491v1", 9, "steering mode negative accuracy Qwen3-14B Qwen3-32B",
     "Qwen3-14B 75.95 75.32", "1", "Negative", "Qwen3-14B", "51.89", "Qwen3-32B", "45.26"),
]

# Five genuine, consistent comparisons against two grouped columns in Table 1.
# One digit is changed in prose only in a disposable PDF for each stress test.
MOTION = "2605.22823v1"
CHANGES = [(1, "25.9", "85.4"), (9, "78.9", "85.4"), (9, "43.1", "65.0"),
           (9, "77.7", "92.4"), (9, "44.9", "56.3")]


def sources():
    frozen = load_manifest()
    ids = {r["arxiv_id"].split("v")[0] for r in frozen}
    hashes = {r["pdf_sha256"] for r in frozen}
    with MANIFEST.open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            pid, digest = row["arxiv_id"], row["pdf_sha256"]
            if not re.fullmatch(r"\d{4}\.\d{5}v\d+", pid):
                raise ValueError("Invalid source ID")
            if pid.split("v")[0] in ids or digest in hashes or sha256_file(PAPERS / f"{pid}.pdf") != digest:
                raise ValueError(f"Changed or duplicate paper {pid}")
            ids.add(pid.split("v")[0])
            hashes.add(digest)
            yield pid, digest


def compact(text):
    return " ".join(text.split())


def check_offsets(doc, row):
    p = row["provenance"]
    text = doc[row["page"] - 1].get_text()
    if (text_hash(text) != p["source_text_hash"] or
            text[p["evidence_char_start"]:p["evidence_char_end"]] != p["evidence_span"]):
        raise ValueError("Invalid evidence reference")


def score(case, report):
    pid, page, query, anchor, *expected = case
    def located(row):
        return row["page"] == page and anchor in compact(row["provenance"]["evidence_span"])

    def structured(row):
        f = row["fields"]
        if len(expected) == 2:
            return row["kind"] == "sampling" and [f["count"], f["unit"]] == expected
        table, metric, first, a, second, b = expected
        if row["kind"] != "table" or f["table"] != table or f["benchmark"] != metric:
            return False
        return all(sum(name in r["method"] and value == r["value"] for r in f["rows"]) == 1
                   for name, value in [(first, a), (second, b)])

    ranked = discover_pdf(PAPERS / f"{pid}.pdf", query=query, limit=5)["passages"]
    with fitz.open(PAPERS / f"{pid}.pdf") as doc:
        if compact(doc[page-1].get_text()).count(anchor) != 1:
            raise ValueError(f"Ambiguous source anchor {pid} p{page} {query}")
        for row in ranked:
            check_offsets(doc, row)
    return {"pid": pid, "page": page, "query": query, "kind": "sampling" if len(expected) == 2 else "table",
            "rank": next((i for i, r in enumerate(ranked, 1) if located(r)), None),
            "structured": sum(located(r) and structured(r) for r in report["findings"]) == 1,
            "passages": ranked}


def stress_test(path, scratch, page, before, after):
    """Preserve PDF geometry and check that extracted text changed in exactly one place."""
    changed = str(int(before[:2]) + 1) + before[2:]
    with fitz.open(path) as doc:
        original = doc[page-1].get_text()
        if original.count(before + "%") != 1 or f"from {before}% to {after}%" not in compact(original):
            raise ValueError("Unexpected comparison")
        for xref in doc[page-1].get_contents():
            data = doc.xref_stream(xref)
            # The original typesets the decimal point in a separate font on p. 9.
            pattern = rb"(\(from\)[^(]{0,64}\()" + before[:2].encode() + rb"(?=[.)])"
            edit, n = re.subn(pattern, lambda m: m[1] + changed[:2].encode(), data)
            if n:
                doc.update_stream(xref, edit)
        doc.save(scratch)
    with fitz.open(scratch) as variant:
        if variant[page-1].get_text() != original.replace(before + "%", changed + "%"):
            raise ValueError("Unexpected edit in synthetic control")
    result = discover_pdf(scratch)
    detected = any(a["page"] == page and a["table"] == "1" and a["prose_value"] == changed
                   and a["table_value"] == before for a in result["alerts"])
    return {"page": page, "original": before, "synthetic": changed, "detected": detected}


def run():
    inputs = dict(sources())
    if len(inputs) != 11:
        raise ValueError("Incomplete transfer set")
    reports = {}
    for pid in inputs:
        path = PAPERS / f"{pid}.pdf"
        report = discover_pdf(path)
        with fitz.open(path) as doc:
            for row in report["findings"]:
                check_offsets(doc, row)
            for alert in report["alerts"]:
                check_offsets(doc, alert["table_evidence"])
                check_offsets(doc, alert["prose_evidence"])
        reports[pid] = report
    cases = [score(c, reports[c[0]]) for c in SAMPLING + TABLES]
    with tempfile.TemporaryDirectory(dir=ROOT / "data/db", prefix="p2-controls-") as temp:
        controls = [stress_test(PAPERS / f"{MOTION}.pdf", Path(temp) / f"control-{i}.pdf", *change)
                    for i, change in enumerate(CHANGES)]
    if dict(sources()) != inputs:
        raise ValueError("Source set changed")
    return {"originals": reports, "cases": cases, "synthetic_controls": controls}


def summary(result):
    reports = list(result["originals"].values())
    controls = result["synthetic_controls"]
    cases = result["cases"]
    stats = {
        "papers": len(reports), "pages": sum(r["pages"] for r in reports),
        "papers_with_candidates": sum(bool(r["findings"]) for r in reports),
        "candidates": sum(len(r["findings"]) for r in reports),
        "alerts_on_originals": sum(len(r["alerts"]) for r in reports),
        "synthetic_changes": len(controls),
        "detected_changes": sum(c["detected"] for c in controls),
    }
    for kind in ("sampling", "table"):
        group = [c for c in cases if c["kind"] == kind]
        stats[kind] = {"cases": len(group), "top_five": sum(c["rank"] is not None for c in group),
                       "structured": sum(c["structured"] for c in group)}
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()
    result = run()
    if args.save:
        OUT.mkdir(exist_ok=False)
        (OUT / "report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(summary(result), indent=2))
