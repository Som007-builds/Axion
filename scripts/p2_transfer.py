"""Offline transfer check for the fixed Wang rules on the frozen PDFs.

Run with python -m scripts.p2_transfer. These source-selected examples are
diagnostics, not human labels or a held-out recall estimate.
"""

import json
from collections import Counter
from dataclasses import dataclass

import fitz

from ingestion.pdf_parser import extract_sections
from ingestion.source_findings import paired_accuracy, sampling_findings, verify_findings
from scripts.p2_preflight import PAPERS, load_manifest
from utils.claim_verification import NUMERIC_NOT_IN_SPAN, numeric_tokens, verify_claim
from utils.content_hash import sha256_file


@dataclass(frozen=True)
class Probe:
    pid: str
    page: int
    kind: str
    anchor: str
    values: tuple[str, ...]


# Selected from PDF text independently of the extractor. A page hit alone
# cannot distinguish training from inference or two methods on one page.
PROBES = (
    Probe("2207.05221", 14, "sampling", "For each question, we generated 30 answer samples", ("30",)),
    Probe("2210.11610", 6, "sampling", "32 reasoning paths for each question in a training set", ("32",)),
    Probe("2210.11610", 14, "sampling", "40 reasoning paths for each question in a training set", ("40",)),
    Probe("2301.13379", 6, "sampling", "40 generations for all datasets", ("40",)),
    Probe("2201.11903", 20, "accuracy",
          "PaLM 540B Standard 17.9 69.4 72.1 25.2 79.2 Chain of thought 56.9 (+39.0)", ("17.9", "56.9")),
    Probe("2205.10625", 7, "accuracy", "60.87 Least-to-Most 82.45 73.42 62.39", ("60.87", "62.39")),
    Probe("2210.11610", 7, "accuracy",
          "CoT-Prompting 73.5 76.2 88.3 93.0 65.3 67.3 Self-Consistency 82.1", ("73.5", "82.1")),
    Probe("2301.13379", 7, "accuracy",
          "Self-Consistency Decoding CoT 78.0 86.8 100.0 84.2 52.0 89.3 79.8 63.8 98.0 45.7 "
          "LtM 38.8 80.5 74.0 76.3 44.9 76.7 71.9 77.2 99.4 50.9 Faithful CoT (ours) 80.0",
          ("78.0", "80.0")),
)


def matches(probe, row):
    if (row["arxiv_id"], row["page"], row["kind"]) != (probe.pid, probe.page, probe.kind):
        return False
    fields = row["fields"]
    if probe.kind == "sampling":
        values = (str(fields.get("outputs_per_run")),)
    else:
        if fields.get("benchmark") != "GSM8K":
            return False
        values = (fields.get("baseline"), fields.get("comparison"))
    return (values == probe.values and
            probe.anchor in " ".join(row["provenance"]["evidence_span"].split()))


def check_anchor(probe, text):
    """Separate supplied-quote matching from automatic discovery."""
    if " ".join(text.split()).count(probe.anchor) != 1:
        raise ValueError(f"Missing or ambiguous anchor in {probe.pid} p{probe.page}")
    args = dict(paper_id=probe.pid, section=f"page {probe.page}",
                section_text=text, evidence_span=probe.anchor)
    if not set(probe.values) <= set(numeric_tokens(probe.anchor)):
        raise ValueError("Expected values missing from the diagnostic anchor")
    found = verify_claim(**args, claim_text=probe.anchor)
    altered = verify_claim(**args, claim_text=probe.anchor.replace(probe.values[0], "987654321"))
    if not found.passed or altered.reason != NUMERIC_NOT_IN_SPAN:
        raise ValueError(f"Quote control failed in {probe.pid} p{probe.page}")


def scan(path, pid):
    candidates, pages = [], {}
    counts = Counter(papers=1, exact_label_pages=0, case_insensitive_label_pages=0)
    with fitz.open(path) as doc:
        for page in doc:
            number = page.number + 1
            textpage = page.get_textpage()
            text = textpage.extractText()
            pages[number] = text
            counts["pages"] += 1
            candidates.extend(sampling_findings(text, number))
            words = textpage.extractWORDS()
            tokens = {w[4] for w in words}
            # A necessary condition in the unchanged table reader, independent
            # of the requested model and benchmark. Record near misses too.
            if {"method", "cot-prompting", "self-consistency"} <= {t.lower() for t in tokens}:
                counts["case_insensitive_label_pages"] += 1
            if {"Method", "CoT-prompting", "Self-consistency"} <= tokens:
                counts["exact_label_pages"] += 1
            candidates.extend(paired_accuracy(text, words, number,
                                              model="PaLM-540B", benchmark="GSM8K"))
    counts["candidates"] = len(candidates)
    verified = list(verify_findings(pid, extract_sections(path), candidates)) if candidates else []
    counts["verified"] = len(verified)
    for probe in PROBES:
        if probe.pid == pid:
            check_anchor(probe, pages[probe.page])
            counts[probe.kind + "_probes"] += 1
            counts[probe.kind + "_hits"] += int(any(matches(probe, r) for r in verified))
    return counts, verified


def run():
    groups = {name: Counter() for name in ("wang", "second_pilot", "nonpilot")}
    for entry in load_manifest():
        pid = entry["arxiv_id"]
        path = PAPERS / f"{pid}.pdf"
        if sha256_file(path) != entry["pdf_sha256"]:
            raise ValueError(f"Changed source {pid}")
        counts, rows = scan(path, pid)
        group = {"2203.11171": "wang", "2605.23818v1": "second_pilot"}.get(pid, "nonpilot")
        if group == "wang" and {r["kind"] for r in rows} != {"sampling", "accuracy"}:
            raise ValueError("Wang positive control failed")
        groups[group].update(counts)
    other = groups["nonpilot"]
    if other["sampling_probes"] + other["accuracy_probes"] != len(PROBES):
        raise ValueError("Incomplete diagnostic sample")
    return groups


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
