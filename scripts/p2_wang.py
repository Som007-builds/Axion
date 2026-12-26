"""Check the two Wang misses from the frozen PDF offline. No model or graph."""

import argparse
import json

import fitz

from ingestion.pdf_parser import extract_sections
from ingestion.source_findings import paired_accuracy, sampling_findings, verify_findings
from scripts.p2_pilot import PLAN, PLAN_SHA
from scripts.p2_preflight import PAPERS, ROOT, load_manifest
from utils.content_hash import sha256_file


PID = "2203.11171"
OUTPUT = ROOT / "data/db/p2-wang-v1"


def extract(path, paper_id, model, benchmark):
    findings = []
    with fitz.open(path) as doc:
        for page in doc:
            text = page.get_text()
            findings.extend(sampling_findings(text, page.number + 1))
            if model in text and benchmark in text:
                findings.extend(paired_accuracy(text, page.get_text("words"), page.number + 1,
                                                model=model, benchmark=benchmark))
    return list(verify_findings(paper_id, extract_sections(path), findings))


def covers(row, probe):
    prov = row["provenance"]
    return (row["item_id"] == probe["item_id"]
            and prov["evidence_char_start"] <= probe["evidence_start"]
            and prov["evidence_char_end"] >= probe["evidence_end"])


def check_wang():
    path = PAPERS / f"{PID}.pdf"
    digest = next(r["pdf_sha256"] for r in load_manifest() if r["arxiv_id"] == PID)
    if sha256_file(path) != digest or sha256_file(PLAN) != PLAN_SHA:
        raise ValueError("Frozen PDF or pilot plan changed")
    rows = extract(path, PID, "PaLM-540B", "GSM8K")
    # Evaluate only after extraction. Neither the target values nor the
    # historical evidence offsets select the source passages.
    probes = [item for item in json.loads(PLAN.read_text(encoding="utf-8"))
              if item["arxiv_id"] == PID and item["purpose"] == "P1 evidence probe"]
    if len(rows) != 2 or {r["kind"] for r in rows} != {"sampling", "accuracy"}:
        raise ValueError("Expected one unambiguous finding of each kind")
    if len(probes) != 2 or any(sum(covers(r, p) for r in rows) != 1 for p in probes):
        raise ValueError("Findings do not cover both original probe spans")
    return {"pdf_sha256": digest, "plan_sha256": PLAN_SHA, "findings": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()
    report = check_wang()
    if args.save:
        OUTPUT.mkdir(exist_ok=False)
        (OUTPUT / "findings.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    for row in report["findings"]:
        print(f'Page {row["page"]} | {row["claim"]}')
