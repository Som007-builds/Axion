"""Offline P2 corpus checks and unlabelled sentence review packet.

Run from the repo root with python -m scripts.p2_preflight --out data/db/p2-preflight.
No graph, provider, embedding service or cost ledger is opened.
"""

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from ingestion.extraction_plan import SECTION_CHAR_LIMIT, Window, full_text_windows, reader_sections
from ingestion.pdf_parser import extract_sections
from utils.content_hash import sha256_file
from utils.claim_verification import SpanLedger
from utils.cost_ledger import BASELINE
from utils.source_text import index_sections, text_hash

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "eval/Data/p2_frozen_papers.csv"
PAPERS = ROOT / "data/papers"
REVIEW_SIZE = 10
PER_PAPER = 10

# P1 examples used for regression checks only. These are not human evaluation labels.
PROBES = (
    ("EXPERIMENTS", "40 outputs independently from the decoder in each run",
     "The researchers sampled 40 outputs in each run."),
    ("Method", "86.6 (+7.6) 74.4 (+17.9)",
     "The table reports a score of 74.4 and a gain of 17.9."),
)


def load_manifest(path: Path = MANIFEST) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != BASELINE["papers"]:
        raise ValueError("Wrong frozen paper count")
    for row in rows:
        if not re.fullmatch(r"\d{4}\.\d{4,5}(?:v\d+)?", row["arxiv_id"]):
            raise ValueError("Malformed arXiv ID")
        if not re.fullmatch(r"[a-f0-9]{64}", row["pdf_sha256"]):
            raise ValueError("Malformed PDF digest")
        row["legacy_claims"] = int(row["legacy_claims"])
        if row["legacy_claims"] < 0:
            raise ValueError("Negative legacy claim count")
    for key in ("arxiv_id", "pdf_sha256"):
        if len({row[key] for row in rows}) != len(rows):
            raise ValueError(f"Duplicate {key}")
    if (sum(row["legacy_claims"] for row in rows) != BASELINE["claims"]
            or sum(row["legacy_claims"] == 0 for row in rows) != 2):
        raise ValueError("Frozen claim totals do not reconcile")
    return sorted(rows, key=lambda row: row["arxiv_id"])


def review_ids(rows: list[dict]) -> set[str]:
    """Include both historical misses, then eight stable, content-independent IDs."""
    ordered = sorted(rows, key=lambda r: (bool(r["legacy_claims"]),
                                          text_hash("p2-review-v1/" + r["arxiv_id"])))
    return {row["arxiv_id"] for row in ordered[:REVIEW_SIZE]}


def inspect_paper(pid: str, sections: dict[str, str]):
    targets, matched = reader_sections(sections)
    sentences = index_sections(pid, sections)
    if not targets or not sentences:
        raise ValueError("no readable sentences")
    windows = {name: full_text_windows(body) for name, body in sections.items()}
    stats = {
        "sections": len(sections),
        "named_matches": matched,
        "fallback_papers": int(matched == 0),
        "reader_requests": len(targets),
        "truncated_sections": sum(len(sections[k]) > SECTION_CHAR_LIMIT for k in targets),
        "full_text_requests": sum(map(len, windows.values())),
        "sentences": len(sentences),
        "reader_visible": 0,
        "past_limit": 0,
        "outside_targets": 0,
        "full_text_visible": 0,
    }
    coverage = {}
    for sentence in sentences:
        name = sentence.section
        if name not in targets:
            group = "outside_targets"
        elif sentence.char_end > SECTION_CHAR_LIMIT:
            group = "past_limit"
        else:
            group = "reader_visible"
        stats[group] += 1
        coverage[sentence.sentence_idx] = group
        if any(w.contains(sentence) for w in windows[name]):
            stats["full_text_visible"] += 1
    return stats, sentences, coverage, windows


def sample_for_review(pid, sections, sentences, coverage):
    """Balance diagnostic strata, without exposing their names to the reviewer."""
    groups = defaultdict(list)
    for s in sentences:
        groups[coverage[s.sentence_idx]].append(s)
    for group in groups.values():
        group.sort(key=lambda s: text_hash(f"p2-v1/{pid}/{s.sentence_idx}"))
    chosen = []
    while len(chosen) < PER_PAPER and any(groups.values()):
        for key in sorted(groups):
            if groups[key] and len(chosen) < PER_PAPER:
                chosen.append(groups[key].pop())
    for s in sorted(chosen, key=lambda s: s.sentence_idx):
        yield {
            "arxiv_id": pid, "section": s.section, "sentence_idx": s.sentence_idx,
            "sentence_hash": s.text_hash, "char_start": s.char_start, "char_end": s.char_end,
            "text": sections[s.section][s.char_start:s.char_end],
            "label": "", "reviewer": "", "notes": "",
        }


def pilot_items(pid, sections, sentences, windows):
    """Plan the two historical misses and check the two evidence spans from P1."""
    targets, _ = reader_sections(sections)

    def item(name, window, purpose):
        return {
            "arxiv_id": pid, "section": name, "start": window.start, "end": window.end,
            "item_id": window.item_id(pid, name, sections[name]), "purpose": purpose,
        }
    items = [item(name, Window(0, min(len(sections[name]), SECTION_CHAR_LIMIT)), "reader")
             for name in targets]
    if pid != "2203.11171":
        return items
    ledger = SpanLedger()
    for name, span, claim in PROBES:
        for window in windows.get(name, []):
            result = window.verify(paper_id=pid, section=name, text=sections[name],
                                   claim=claim, span=span, sentences=sentences, ledger=ledger)
            if result.passed:
                extra = item(name, window, "P1 evidence probe")
                extra["evidence_start"] = result.provenance["evidence_char_start"]
                extra["evidence_end"] = result.provenance["evidence_char_end"]
                items.append(extra)
                break
        else:
            raise ValueError(f"P1 evidence probe failed in {name}")
    return items


def build(rows, papers_dir: Path):
    chosen = review_ids(rows)
    totals = Counter()
    papers, packet, key, plan, pilot = [], [], [], [], []
    for row in rows:
        pid = row["arxiv_id"]
        path = papers_dir / f"{pid}.pdf"
        entry = dict(row)
        papers.append(entry)
        if not path.is_file():
            entry["error"] = "missing PDF"
            continue
        try:
            if sha256_file(path) != row["pdf_sha256"]:
                entry["error"] = "PDF digest changed"
                continue
            sections = extract_sections(path)
            stats, sentences, coverage, windows = inspect_paper(pid, sections)
            if not row["legacy_claims"]:
                pilot.extend(pilot_items(pid, sections, sentences, windows))
        except Exception as exc:
            entry["error"] = f"PDF, section or evidence check failed ({type(exc).__name__})"
            continue
        entry.update(stats)
        totals.update(stats)
        targets, _ = reader_sections(sections)
        for name, group in windows.items():
            body = sections[name]
            section_hash = text_hash(body)
            for window in group:
                plan.append({
                    "arxiv_id": pid, "section": name, "start": window.start, "end": window.end,
                    "item_id": window.item_id(pid, name, body),
                    "section_hash": section_hash, "target": name in targets,
                })
        if pid in chosen:
            for item in sample_for_review(pid, sections, sentences, coverage):
                packet.append(item)
                key.append({
                    "arxiv_id": pid, "sentence_idx": item["sentence_idx"],
                    "group": coverage[item["sentence_idx"]],
                })
    failures = [p["arxiv_id"] for p in papers if "error" in p]
    report = {
        "mode": "offline only", "section_char_limit": SECTION_CHAR_LIMIT,
        "papers_checked": len(rows), "failures": failures,
        "totals": dict(totals), "papers": papers, "review_items": len(packet),
        "packet_ready": len(packet) == REVIEW_SIZE * PER_PAPER,
        "pilot_requests": len(pilot),
    }
    return report, plan, packet, key, pilot


def save(out: Path, report, plan, packet, key, pilot):
    # Never overwrite a completed review or mix an invalid plan with a valid one.
    out.mkdir(parents=True, exist_ok=False)

    def write_json(name, obj):
        (out / name).write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")

    write_json("coverage.json", report)
    if report["failures"] or not report["packet_ready"]:
        return False
    write_json("full-text-windows.json", plan)
    write_json("pilot.json", pilot)
    write_json("review-strata.json", key)
    with (out / "review.jsonl").open("x", encoding="utf-8") as handle:
        for row in packet:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Choose a new output directory to preserve existing reviews")
    report, plan, packet, key, pilot = build(load_manifest(), PAPERS)
    ok = save(args.out, report, plan, packet, key, pilot)
    print(json.dumps({k: v for k, v in report.items() if k != "papers"}, indent=2))
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
