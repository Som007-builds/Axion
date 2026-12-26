"""Local, read-only PDF evidence discovery. Results are review candidates."""

import math
import re
from collections import Counter
from decimal import Decimal
from pathlib import Path

import fitz

from ingestion.table_evidence import benchmark_tables
from utils.claim_verification import verify_claim
from utils.content_hash import sha256_file
from utils.source_text import normalize_text, segment_sentences


_COUNT = re.compile(
    r"(?<![\w.,])([1-9]\d{0,6})\s+((?:(?:independent|different|answer|reasoning|"
    r"sampled|candidate|generated)\s+){0,2}(?:outputs|samples|paths|generations|"
    r"completions|responses|solutions|chains|decodes|rollouts|candidates|frames))\b", re.I)
_SCOPE = re.compile(
    r"\b(?:per|for each|for every|in each|for all|from each)\s+"
    r"(?:(?:[\w]+-[\w-]+|teacher|student|generated|training|test)\s+)?"
    r"(question|problem|example|prompt|input|run|dataset|task|chain|video|sample|policy)s?\b", re.I)
_CHANGE = re.compile(r"\bfrom\s+(\d+(?:\.\d+)?)\s*%\s+to\s+(\d+(?:\.\d+)?)\s*%", re.I)
_REFERENCE = re.compile(r"\btable\s+(\d+)\b", re.I)
_STOP = set("a an the of on is how did were in by at to for and what which with does this are".split())


def _terms(text):
    return set(re.findall(r"\w+", normalize_text(text))) - _STOP


def _evidence(pid, number, text, start, end, kind, fields, claim):
    """Gate on the original PDF page, then require the exact occurrence we found."""
    span = text[start:end]
    result = verify_claim(paper_id=pid, claim_text=claim, section=f"PDF page {number}",
                          section_text=text, evidence_span=span)
    if not result.passed:
        return
    prov = result.provenance
    if (prov["evidence_char_start"], prov["evidence_char_end"]) != (start, end):
        return
    return {"arxiv_id": pid, "page": number, "kind": kind, "fields": fields,
            "provenance": prov, "reviewed": False}


def sampling(sentence):
    """Keep the unit as printed. A count per training question is not a run count."""
    flat = " ".join(sentence.split())
    counts = list(_COUNT.finditer(flat))
    scopes = list(_SCOPE.finditer(flat))
    if len(counts) != 1 or len(scopes) != 1:
        return
    count, scope = counts[0], scopes[0]
    if abs(count.start() - scope.start()) > 105:
        return
    if re.search(r"(?:\d\s*[-–]|[<>≤≥]|at least|up to|more than|less than)\s*$",
                 flat[:count.start()], re.I):
        return
    # Do not turn a temperature like "T = 1 samples" into a sample count.
    prefix = flat[:count.start()]
    if re.search(r"\btemperature\s*=\s*$", prefix, re.I):
        return
    unit = scope[1].lower()
    if re.search(r"\bT\s*=\s*$", prefix, re.I) and not (
            count[2].lower() == "frames" and unit == "video"):
        return
    # Do not borrow a denominator from an unrelated measurement in a later clause.
    if count.end() <= scope.start():
        between = flat[count.end():scope.start()]
        if re.search(r"[;,:.!?]|\d|\b(?:and|but|while|with|or)\b", between, re.I):
            return
    fields = {"count": int(count[1]), "object": count[2], "scope": scope[0],
              "unit": unit, "training_context": bool(re.search(r"\btraining\b", flat, re.I))}
    runs = re.search(r"\b(?:over|across)\s+(\d+)\s+runs\b", flat, re.I)
    if runs and unit == "run":
        fields["runs"] = int(runs[1])
    return fields


def _compatible(left, right):
    """Ignore differences explainable by the less precise printed rounding."""
    a, b = Decimal(left), Decimal(right)
    if a.as_tuple().exponent == b.as_tuple().exponent:
        return a == b
    quantum = Decimal(1).scaleb(max(a.as_tuple().exponent, b.as_tuple().exponent))
    return abs(a - b) <= quantum / 2


def _method_key(value):
    return re.sub(r"[\W_]+", " ", normalize_text(value)).strip()


def discrepancies(pid, page, text, tables):
    """Require explicit table reference, both methods and one corroborating score."""
    for change in _CHANGE.finditer(text):
        before = text[max(0, change.start()-430):change.start()]
        refs = list(_REFERENCE.finditer(before))
        if not refs:
            continue
        ref = refs[-1]
        context = before[ref.end():]
        if len(context) > 240 or re.search(r"\d\s*%|\b(?:not|never|instead)\b", context, re.I):
            continue
        clause = " " + _method_key(context) + " "
        agreements = []
        for table in tables:
            fields = table["fields"]
            if fields["table"] != ref[1] or not re.search(r"accurac(?:y|ies)", fields["caption"], re.I):
                continue
            mentioned = [row for row in fields["rows"]
                         if " " + _method_key(row["method"]) + " " in clause]
            if len(mentioned) != 2:
                continue
            for base, new in (mentioned, mentioned[::-1]):
                if _compatible(new["value"], change[2]) or _compatible(base["value"], change[1]):
                    agreements.append((table, base, new))
        if len(agreements) != 1:
            continue
        table, base, new = agreements[0]
        baseline_matches = _compatible(base["value"], change[1])
        if baseline_matches and _compatible(new["value"], change[2]):
            continue
        row = new if baseline_matches else base
        prose_value = change[2] if baseline_matches else change[1]
        start = max(0, change.start()-430) + ref.start()
        prose = _evidence(pid, page, text, start, change.end(), "prose",
                          {"baseline": change[1], "comparison": change[2]}, change[0])
        if prose:
            yield {"status": "needs_review", "page": page, "table": ref[1],
                   "benchmark": table["fields"]["benchmark"], "method": row["method"],
                   "prose_value": prose_value, "table_value": row["value"],
                   "difference_points": str(abs(Decimal(prose_value) - Decimal(row["value"]))),
                   "prose_evidence": prose, "table_evidence": table}


def _rank(pid, pages, passages, limit):
    frequencies = Counter(token for *_, tokens in passages for token in tokens)
    def score(item):
        number, start, end, terms = item
        weight = sum(math.log1p(len(passages) / frequencies[t]) for t in sorted(terms))
        return -weight / (1 + (end - start) / 500), number, start

    results = []
    for number, start, end, terms in sorted(passages, key=score):
        text = pages[number]
        row = _evidence(pid, number, text, start, end, "passage",
                        {"matched": sorted(terms)}, text[start:end])
        if row:
            results.append(row)
        if len(results) >= limit:
            break
    return results


def discover_pdf(path, *, paper_id=None, query="", benchmark=None, limit=5):
    """Search the full PDF. Only the optional column filter restricts structured results."""
    if limit < 1:
        raise ValueError("Positive result limit required")
    path = Path(path)
    pid = paper_id or path.stem
    terms = _terms(query)
    passages, findings, alerts, pages = [], [], [], {}
    with fitz.open(path) as doc:
        for page in doc:
            number = page.number + 1
            # Match page.get_text() in ingestion.pdf_parser. The TextPage
            # defaults can emit extra characters and shift citation offsets.
            raw = page.get_textpage(flags=fitz.TEXTFLAGS_TEXT)
            text = raw.extractText()
            pages[number] = text
            for start, end in segment_sentences(text):
                sentence = text[start:end]
                if terms and (matched := terms & _terms(sentence)):
                    passages.append((number, start, end, matched))
                fields = sampling(sentence)
                if fields:
                    row = _evidence(pid, number, text, start, end, "sampling", fields,
                                    f'{fields["count"]} {fields["object"]} {fields["scope"]}')
                    if row:
                        findings.append(row)
            tables = []
            if "table" in text.lower() and (not benchmark or benchmark.lower() in text.lower()):
                # A search filter must not erase ambiguity between columns.
                check_all = bool(_CHANGE.search(text))
                for fields in benchmark_tables(text, raw.extractWORDS(), None if check_all else benchmark):
                    start, end = fields.pop("start"), fields.pop("end")
                    claim = " ".join(r["printed"] for r in fields["rows"])
                    row = _evidence(pid, number, text, start, end, "table", fields, claim)
                    if row:
                        tables.append(row)
            findings.extend(t for t in tables if not benchmark or
                            t["fields"]["benchmark"].casefold() == benchmark.casefold())
            if tables:
                alerts.extend(a for a in discrepancies(pid, number, text, tables)
                              if not benchmark or a["benchmark"].casefold() == benchmark.casefold())
    return {"paper_id": pid, "pdf_sha256": sha256_file(path), "pages": len(pages),
            "passages": _rank(pid, pages, passages, limit), "findings": findings, "alerts": alerts}
