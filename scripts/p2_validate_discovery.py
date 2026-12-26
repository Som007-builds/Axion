"""Score discovery on the frozen diagnostic cases. No targets enter the extractor."""

import argparse
import json
from collections import Counter

import fitz

from ingestion.evidence_discovery import discover_pdf
from scripts.p2_preflight import PAPERS, ROOT, load_manifest
from scripts.p2_transfer import PROBES
from utils.source_text import text_hash


OUT = ROOT / "data/db/p2-discovery-v1"
# Additional scope checks for the original probes. The same numbers also
# appear under other models, decoding strategies and training conditions.
SAMPLING = {
    ("2207.05221", 14): ("answer samples", "question", False),
    ("2210.11610", 6): ("reasoning paths", "question", True),
    ("2210.11610", 14): ("reasoning paths", "question", True),
    ("2301.13379", 6): ("generations", "dataset", False),
}
TABLES = {
    ("2201.11903", 20): ("PaLM 540B", "Standard", "Chain of thought"),
    ("2205.10625", 7): ("", "Chain-of-Thought", "Least-to-Most"),
    ("2210.11610", 7): ("LMSI", "CoT-Prompting", "Self-Consistency"),
    ("2301.13379", 7): ("Self-Consistency Decoding", "CoT", "Faithful CoT (ours)"),
}


def matches(probe, item):
    key = (probe.pid, probe.page)
    if (item["arxiv_id"], item["page"]) != key:
        return False
    evidence = item["provenance"]
    if not evidence["span_verified"] or probe.anchor not in " ".join(evidence["evidence_span"].split()):
        return False
    fields = item["fields"]
    if probe.kind == "sampling":
        return (item["kind"] == "sampling" and (str(fields["count"]),) == probe.values
                and (fields["object"], fields["unit"], fields["training_context"]) == SAMPLING[key])
    group, baseline, comparison = TABLES[key]
    if item["kind"] != "table" or fields["benchmark"] != "GSM8K" or fields["group"] != group:
        return False
    scores = {row["method"]: row["value"] for row in fields["rows"]}
    return (scores.get(baseline), scores.get(comparison)) == probe.values


def validate(reports):
    hits = Counter()
    cases = []
    for probe in PROBES:
        items = [r for r in reports[probe.pid]["findings"] if matches(probe, r)]
        if len(items) == 1:
            hits[probe.kind] += 1
        cases.append({"paper": probe.pid, "page": probe.page, "kind": probe.kind,
                      "matches": len(items), "evidence": items})
    alerts = [a for report in reports.values() for a in report["alerts"]]
    target = [a for a in reports["2205.10625"]["alerts"]
              if (a["page"], a["table"], a["benchmark"], a["method"],
                  a["prose_value"], a["table_value"]) ==
              (7, "11", "GSM8K", "Chain-of-Thought", "60.97", "60.87")]
    return {"summary": {"papers": len(reports), "pages": sum(r["pages"] for r in reports.values()),
                        "sampling": hits["sampling"], "tables": hits["accuracy"],
                        "targets": len(PROBES), "alerts": len(alerts), "target_alerts": len(target)},
            "cases": cases, "alerts": alerts,
            "pdf_hashes": {pid: r["pdf_sha256"] for pid, r in reports.items()}}


def verify_offsets(result):
    """Reopen the sources using the ordinary reader before saving any evidence."""
    items = [row for case in result["cases"] for row in case["evidence"]]
    for alert in result["alerts"]:
        items.extend([alert["table_evidence"], alert["prose_evidence"]])
    for row in items:
        with fitz.open(PAPERS / (row["arxiv_id"] + ".pdf")) as doc:
            text = doc[row["page"] - 1].get_text()
        p = row["provenance"]
        if (text_hash(text) != p["source_text_hash"] or
                text[p["evidence_char_start"]:p["evidence_char_end"]] != p["evidence_span"]):
            raise ValueError("Source page or quote offset changed")


def run():
    reports = {}
    for entry in load_manifest():
        pid = entry["arxiv_id"]
        # Run blind on every frozen PDF. No example-specific prompt,
        # caption, column filter, answer, page or span is supplied.
        report = discover_pdf(PAPERS / f"{pid}.pdf")
        if report["pdf_sha256"] != entry["pdf_sha256"]:
            raise ValueError(f"Changed PDF {pid}")
        reports[pid] = report
    result = validate(reports)
    verify_offsets(result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()
    result = run()
    if args.save:
        OUT.mkdir(exist_ok=False)
        (OUT / "validation.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result["summary"], indent=2))
    if any(c["matches"] != 1 for c in result["cases"]) or result["summary"]["target_alerts"] != 1:
        raise SystemExit(1)
