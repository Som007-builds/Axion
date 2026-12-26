"""Offline extraction of sampling statements and paired accuracy rows.

These rules support explicit per-run counts and left-aligned PDF tables with
printed deltas. Abstain on ambiguous layouts. No model outputs are inputs.
"""

import re
from dataclasses import dataclass
from decimal import Decimal

from ingestion.extraction_plan import full_text_windows
from utils.claim_verification import SpanLedger
from utils.source_text import index_sections


@dataclass(frozen=True)
class Finding:
    kind: str
    page: int
    claim: str
    span: str
    fields: dict
    anchors: dict


_SAMPLING = re.compile(
    r"^We report the results of (?P<method>[\w-]+) averaged over "
    r"(?P<runs>[1-9]\d*) runs,\s+where we sampled (?P<outputs>[1-9]\d*) outputs"
    r"\s+independently from the decoder in each run\.", re.MULTILINE | re.IGNORECASE,
)


def sampling_findings(text, page):
    for match in _SAMPLING.finditer(text):
        runs, outputs = int(match["runs"]), int(match["outputs"])
        yield Finding(
            "sampling", page,
            f'{match["method"]} results were averaged over {runs} runs with '
            f'{outputs} outputs sampled independently from the decoder per run.',
            match.group(), {"method": match["method"], "runs": runs, "outputs_per_run": outputs}, {},
        )


def _line(words, label):
    # PyMuPDF word tuples start with x0, y0, x1, y1, text. The printed
    # parenthesised deltas use a smaller font, displaced by about 1.5 pt.
    return sorted((w for w in words if abs(w[1] - label[1]) <= 2), key=lambda w: w[0])


def _quote(text, words):
    pattern = r"\s+".join(re.escape(w[4]) for w in words)
    hits = re.findall(r"(?<!\S)" + pattern + r"(?!\S)", text)
    return hits[0] if len(hits) == 1 else None


def paired_accuracy(text, words, page, *, model, benchmark):
    """Bind a query to one header, one model and two aligned method rows."""
    for header in (w for w in words if w[4] == "Method"):
        labels = _line(words, header)
        names = [w[4] for w in labels]
        if names[0] != "Method" or names.count(benchmark) != 1:
            continue
        # Stop at the first following table caption, even on multi-table pages.
        captions = sorted((w for w in words if w[4] == "Table" and w[1] > header[1]),
                          key=lambda w: w[1])
        if not captions:
            continue
        caption = _quote(text, _line(words, captions[0]))
        if not caption or not re.match(r"Table \d+: .*accuracy\b", " ".join(caption.split()), re.I):
            continue
        body = [w for w in words if header[1] < w[1] < captions[0][1]]
        models = [w for w in body if w[4] == model and w[2] < header[0]]
        if len(models) != 1:
            continue
        label = models[0]
        methods = sorted((w for w in body if abs(w[0] - header[0]) <= 2
                          and abs(w[1] - label[1]) <= 8), key=lambda w: w[1])
        if [w[4] for w in methods] != ["CoT-prompting", "Self-consistency"]:
            continue
        if not methods[0][1] < label[1] < methods[1][1]:
            continue
        baseline, comparison = (_line(body, w) for w in methods)
        if len(baseline) != len(labels) or len(comparison) != 2 * len(labels) - 1:
            continue
        if baseline[0] != methods[0] or comparison[0] != methods[1]:
            continue
        cells = {}
        for i, column in enumerate(labels[1:], 1):
            old, new, delta = baseline[i], comparison[2*i - 1], comparison[2*i]
            if any(abs(w[0] - column[0]) > 2 for w in (old, new)):
                break
            if not all(re.fullmatch(r"\d+(?:\.\d+)?", w[4]) for w in (old, new)):
                break
            if not re.fullmatch(r"\([+-]\d+(?:\.\d+)?\)", delta[4]):
                break
            if new[2] > delta[0] or (i+1 < len(labels) and delta[2] > labels[i+1][0]):
                break
            cells[column[4]] = old, new, delta
        if len(cells) != len(labels) - 1:
            continue
        old, new, delta = cells[benchmark]
        a, b, change = old[4], new[4], delta[4][1:-1]
        if not (0 <= Decimal(a) <= 100 and 0 <= Decimal(b) <= 100
                and Decimal(b) - Decimal(a) == Decimal(change)):
            continue
        span = _quote(text, [label, *baseline, *comparison])
        headings = _quote(text, labels[1:])
        if not span or not headings or not text.index(headings) < text.index(span) < text.index(caption):
            continue
        yield Finding(
            "accuracy", page,
            f"On {benchmark}, {model} accuracy was {a} with CoT-prompting and "
            f"{b} with self-consistency ({change} points).",
            span, {"model": model, "benchmark": benchmark, "baseline": a,
                   "comparison": b, "delta": change},
            {"header": headings, "caption": caption,
             "boxes": {"column": list(labels[names.index(benchmark)][:4]),
                       "model": list(label[:4]), "baseline_method": list(methods[0][:4]),
                       "comparison_method": list(methods[1][:4]), "baseline": list(old[:4]),
                       "comparison": list(new[:4]), "delta": list(delta[:4])}},
        )


def verify_findings(pid, sections, findings):
    """Locate unique original excerpts independently of the P1 probe offsets."""
    sentences = index_sections(pid, sections)
    windows = {name: full_text_windows(text) for name, text in sections.items()}
    ledger = SpanLedger()
    for finding in findings:
        locations = [(name, text, window) for name, text in sections.items()
                     for window in windows[name] if finding.span in text[window.start:window.end]]
        if len(locations) != 1:
            continue
        name, text, window = locations[0]
        if text.count(finding.span) != 1:
            continue
        excerpt = text[window.start:window.end]
        if finding.kind == "accuracy" and any(finding.anchors[k] not in excerpt
                                              for k in ("header", "caption")):
            continue
        result = window.verify(paper_id=pid, section=name, text=text, claim=finding.claim,
                               span=finding.span, sentences=sentences, ledger=ledger)
        if result.passed:
            prov = result.provenance
            if text[prov["evidence_char_start"]:prov["evidence_char_end"]] != finding.span:
                continue
            yield {"source": "offline_pdf", "arxiv_id": pid, "page": finding.page,
                   "kind": finding.kind, "claim": finding.claim, "fields": finding.fields,
                   "anchors": finding.anchors, "item_id": window.item_id(pid, name, text),
                   "provenance": prov}
