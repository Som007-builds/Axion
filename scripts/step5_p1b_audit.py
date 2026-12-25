# scripts/step5_p1b_audit.py
"""Offline dry-run of the Step 5 Phase 1b verification gate.

machine audit — derived from V1 stored claims, NOT human gold

Reads the stored claims (read-only Neo4j query) and replays the insert-time
gate over each one against its paper's source text. Nothing is written: no
graph writes, no claim is edited, no LLM call is made.

Usage:  python -m scripts.step5_p1b_audit [--out PATH] [--limit N]
        python scripts/step5_p1b_audit.py [--out PATH] [--limit N]
"""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from utils.claim_verification import DROP_REASONS, GATE_VERSION, SpanLedger, verify_claim
from utils.source_text import INDEX_VERSION, index_sections, load_sections

HEADER = "machine audit — derived from V1 stored claims, NOT human gold"


def fetch_claims(limit: int | None = None) -> list[dict]:
    """Read-only: every stored claim with the fields the gate needs."""
    from graph.neo4j_client import run_query

    rows = run_query(
        "MATCH (c:Claim)-[:EXTRACTED_FROM]->(p:Paper) "
        "RETURN c.text AS text, c.section AS section, "
        "       coalesce(c.evidence_span, '') AS evidence_span, "
        "       p.arxiv_id AS arxiv_id "
        "ORDER BY p.arxiv_id, c.section"
    )
    return rows[:limit] if limit else rows


def audit(claims: list[dict], papers_dir: Path | None = None) -> dict:
    """Replay the gate over ``claims``. Pure: no graph, no writes."""
    sections_by_paper: dict[str, dict | None] = {}
    index_by_paper: dict[str, list] = {}
    ledgers: dict[str, SpanLedger] = defaultdict(SpanLedger)
    per_paper = defaultdict(Counter)
    reasons = Counter()
    located = straddled = 0
    passed = 0

    for claim in claims:
        pid = claim["arxiv_id"]
        if pid not in sections_by_paper:
            sections_by_paper[pid] = load_sections(pid, papers_dir, frozen_v1=True)
            index_by_paper[pid] = index_sections(pid, sections_by_paper[pid] or {})
        sections = sections_by_paper[pid] or {}
        section = claim["section"]
        section_sentences = [s for s in index_by_paper[pid] if s.section == section]
        outcome = verify_claim(
            paper_id=pid,
            claim_text=claim["text"],
            section=section,
            evidence_span=claim.get("evidence_span"),
            section_text=sections.get(section),
            span_ledger=ledgers[pid],
            claim_ref=claim["text"][:60],
            section_sentences=section_sentences,
        )
        per_paper[pid]["total"] += 1
        if outcome.passed:
            passed += 1
            per_paper[pid]["passed"] += 1
            hits = [s for s in section_sentences
                    if s.char_start <= outcome.provenance["evidence_char_start"] < s.char_end]
            if len(hits) == 1:
                located += 1
            elif hits:
                straddled += 1
        else:
            reasons[outcome.reason] += 1
            per_paper[pid][outcome.reason] += 1

    total_sentences = sum(len(index_by_paper[p]) for p in index_by_paper)
    readable = [p for p, s in sections_by_paper.items() if s]
    checked = located + straddled
    return {
        "header": HEADER,
        "gate_version": GATE_VERSION,
        "index_version": INDEX_VERSION,
        "claims": len(claims),
        "passed": passed,
        "failed": len(claims) - passed,
        "pass_rate": round(passed / len(claims), 4) if claims else 0.0,
        "reasons": {r: reasons.get(r, 0) for r in DROP_REASONS},
        "papers_total": len(sections_by_paper),
        "papers_readable": len(readable),
        "papers_unreadable": sorted(p for p, s in sections_by_paper.items() if not s),
        "total_sentences": total_sentences,
        "sentences_per_paper": round(total_sentences / len(readable), 1) if readable else 0.0,
        "spans_located_to_one_sentence": located,
        "spans_straddling_sentences": straddled,
        "spans_located_pct": round(100 * located / checked, 2) if checked else 0.0,
        "per_paper": {p: dict(c) for p, c in sorted(per_paper.items())},
    }


def format_report(result: dict) -> str:
    lines = ["# " + result["header"],
             "# gate=" + result["gate_version"] + " index=" + result["index_version"],
             "",
             f"claims audited      : {result['claims']}",
             f"passed              : {result['passed']} ({100 * result['pass_rate']:.2f}%)",
             f"failed              : {result['failed']}",
             "",
             "fails by reason:"]
    for reason, count in result["reasons"].items():
        lines.append(f"  {reason:28} {count:6d}")
    lines += ["", "sentence index:"]
    for key in ("papers_readable", "papers_unreadable", "total_sentences",
                "sentences_per_paper", "spans_located_to_one_sentence",
                "spans_straddling_sentences", "spans_located_pct"):
        lines.append(f"  {key:32} {result[key]}")
    lines += ["", "paper             total  passed  pass%  top reason"]
    for paper, row in result["per_paper"].items():
        total = row.get("total", 0)
        ok = row.get("passed", 0)
        top = max((k for k in row if k not in ("total", "passed")),
                  key=lambda k: row[k], default="-")
        lines.append(f"{paper:16} {total:6d} {ok:7d} {100 * ok / total if total else 0:6.1f}%  {top}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args(argv)

    try:
        claims = fetch_claims(args.limit)
    except Exception as exc:  # driver raises ServiceUnavailable, not IOError
        print(f"[audit] cannot reach Neo4j: {exc}", file=sys.stderr)
        print("[audit] start it (`docker compose up -d neo4j`) and re-run; "
              "nothing was written.", file=sys.stderr)
        return 2
    result = audit(claims)
    print(format_report(result))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(f"\nwrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
