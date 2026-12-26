# utils/claim_verification.py
"""Insert-time verification gate for claims (Step 5, Phase 1b).

``extraction was never verified on insert``: of the 2,451 claims in the frozen
corpus only 206 carry any ``evidence_span``, and a large share of the rest
state numbers that do not occur anywhere in their paper (the Phase 1 premise
check). This gate makes a NEW claim impossible to insert unless its evidence
is checkable against the source text. It FAILS CLOSED: every check either
passes or the claim is dropped with a reason code. There is no fuzzy
matching, no similarity threshold and no override flag.

APPROACH
  The check consumes ``section_text`` -- the exact string the extractor was
  given -- so the gate is pure: no graph access, no file access, no LLM.
  Callers load the section text and the document-level sentence index
  (``utils.source_text``) and pass both in. The gate version is stamped on
  every claim it lets through, so records can be re-checked or retired when
  the rules change.
"""

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Iterable

from utils.source_text import (
    IndexedSentence,
    normalize_text,
    segment_sentences,
    text_hash,
)

GATE_VERSION = "p2-gate-v2"


# ─── Reason codes ───────────────────────────────────────────────────────────

MISSING_SPAN = "MISSING_SPAN"
SECTION_TEXT_UNAVAILABLE = "SECTION_TEXT_UNAVAILABLE"
NON_SUBSTRING_SPAN = "NON_SUBSTRING_SPAN"
NUMERIC_NOT_IN_SPAN = "NUMERIC_NOT_IN_SPAN"
UNSUPPORTED_IDENTIFIER = "UNSUPPORTED_IDENTIFIER"
SPAN_REUSE = "SPAN_REUSE"

DROP_REASONS = (
    MISSING_SPAN,
    SECTION_TEXT_UNAVAILABLE,
    NON_SUBSTRING_SPAN,
    NUMERIC_NOT_IN_SPAN,
    UNSUPPORTED_IDENTIFIER,
    SPAN_REUSE,
)


# ─── Numeric tokens ───────────────────────────────────────────────────────
# Token rule (stated so it can be reviewed, not silently widened):
#   - integers and decimals: ``123``, ``3.5``; thousands separators folded
#     ("1,000" and "1000" are the same token); tens of thousands of words like
#     "3x" or "5-shot" yield ``3`` / ``5`` (a bare number is a claim anchor).
#   - percent forms ``45.2%``, ``45.2 %``, ``45 percent``, ``45.2 pct`` all
#     normalise to ``45.2%`` so that a unit written differently in the span
#     is not treated as a different number.
#   - ranges ``10-15``, ``10 to 15``, ``10~15`` are split into both
#     endpoints (``10``, ``15``); the range syntax itself is not a token.
#   - years (1900-2099) ARE tokens: a claim citing 2023 must cite it.
#   - a hyphen inside a word is left alone ("state-of-the-art"); a hyphen
#     between two numbers is a range.
# The check is membership in the NORMALISED span, never numeric equality:
# "15" does not match "150" and "3" does not match "3.5".

_NUM_RE = re.compile(r"(?<![\w.])\d{1,3}(?:,\d{3})+(?:\.\d+)?|(?<![\w.])\d+(?:\.\d+)?")
_PERCENT_AFTER_RE = re.compile(r"\s*(%|percent\b|pct\b)", re.IGNORECASE)
_FOLD_UNIT = re.compile(r"(?<=\d)\s+(?:%|percent\b|pct\b)")
# Only known, explicitly named designators. Bare sizes (540B), years,
# multipliers, shot counts and ranges must still occur in the quote.
_IDENTIFIER = re.compile(
    r"\b(?:grb\s*\d{6}[a-z]?|(?:palm|ul2|lamda)-\d+(?:\.\d+)?[bm]"
    r"|gpt-\d+(?:\.\d+)?|code-davinci-\d{3})\b"
)


def _identifiers(text: str) -> set[str]:
    return {m.group().replace(" ", "") for m in _IDENTIFIER.finditer(normalize_text(text))}


def _percent_suffixed(text: str, end: int) -> bool:
    """True when a percent unit follows the number ending at ``end``."""
    return bool(_PERCENT_AFTER_RE.match(text, end))


def numeric_tokens(value: str | None) -> list[str]:
    """Numeric tokens of ``value`` in document order (see the token rule)."""
    text = _IDENTIFIER.sub(" ", normalize_text(value))
    tokens: list[str] = []
    for match in _NUM_RE.finditer(text):
        token = match.group(0).replace(",", "")
        tokens.append(token + "%" if _percent_suffixed(text, match.end()) else token)
    return tokens


def _normalized_span(span: str) -> str:
    """Normalised span, with numeric sequences also kept in a folded form so
    "15 %" still matches a claim saying "15%" (normalise_text keeps the space)."""
    return _FOLD_UNIT.sub("%", normalize_text(span))


def missing_numeric_tokens(claim_text: str | None, span: str | None) -> list[str]:
    """Tokens stated by the claim but absent from its evidence span."""
    present = set(numeric_tokens(span))
    return [t for t in numeric_tokens(claim_text) if t not in present]


# ─── Result ────────────────────────────────────────────────────────────────

@dataclass
class VerificationResult:
    passed: bool
    reason: str | None = None
    detail: str = ""
    provenance: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {"passed": self.passed, "reason": self.reason,
                "detail": self.detail, "provenance": self.provenance}


def _fail(reason: str, detail: str) -> VerificationResult:
    return VerificationResult(passed=False, reason=reason, detail=detail)


# ─── Span reuse ledger ─────────────────────────────────────────────────────

class SpanLedger:
    """One normalised span may evidence at most ONE claim per paper, per run.

    Conservative on purpose: the Phase 1 premise check found a single table
    caption ("Table 2: Physical-law adherence on PhyGround.") standing as the
    evidence_span of seven different claims. A span that is genuinely two
    claims is a curated, human decision -- not something this gate infers.
    """

    def __init__(self) -> None:
        self._seen: dict[tuple[str, str], str] = {}

    def __contains__(self, key: tuple[str, str]) -> bool:
        return key in self._seen

    def claim_for(self, paper_id: str, span_norm: str) -> str | None:
        return self._seen.get((paper_id, span_norm))

    def reserve(self, paper_id: str, span_norm: str, claim_ref: str) -> None:
        self._seen.setdefault((paper_id, span_norm), claim_ref)


# ─── The gate ──────────────────────────────────────────────────────────────

def _raw_ranges(text: str) -> list[tuple[int, int]]:
    """Trace normalisation back to half-open raw ranges, including expansions."""
    ranges = []
    space = False
    i = 0
    while i < len(text):
        start = i
        i += 1
        while i < len(text) and unicodedata.combining(text[i]):
            i += 1
        # Translation of dashes and quotes preserves length. One ligature
        # can emit several characters, each covering the same source glyph.
        for ch in unicodedata.normalize("NFKC", text[start:i]).lower():
            if ch.isspace():
                if not space and ranges:
                    ranges.append((start, i))
                space = True
            else:
                space = False
                if ch != "\u00ad":
                    ranges.append((start, i))
    if space and ranges:
        ranges.pop()
    flat = normalize_text(text)
    if len(ranges) != len(flat):
        return []
    folded = []
    cursor = 0
    for unit in _FOLD_UNIT.finditer(flat):
        folded.extend(ranges[cursor:unit.start()])
        folded.append((ranges[unit.start()][0], ranges[unit.end() - 1][1]))
        cursor = unit.end()
    folded.extend(ranges[cursor:])
    return folded


def _locate_span(
    section_text: str,
    span_norm: str,
    section_sentences: Iterable[IndexedSentence],
) -> tuple[int, int, IndexedSentence | None]:
    """Require an exact round trip, even at a boundary inside a ligature."""
    raw_pos = _raw_ranges(section_text)
    haystack = _normalized_span(section_text)
    if len(raw_pos) != len(haystack):
        return -1, -1, None
    target = span_norm
    at = haystack.find(target)
    while at != -1:
        start, end = raw_pos[at][0], raw_pos[at + len(target) - 1][1]
        middle = section_text[start:end]
        if _normalized_span(middle) == target:
            record = _sentence_covering(section_sentences, start, end)
            return start, end, record
        at = haystack.find(target, at + 1)
    return -1, -1, None


def _sentence_covering(
    sentences: Iterable[IndexedSentence], start: int, end: int,
) -> IndexedSentence | None:
    """The sentence holding most of the span, or None if the span straddles two.

    ``sentence_idx`` names exactly ONE sentence; reporting the first of two
    touched sentences would be a silent half-truth, so a genuine straddle
    (no single sentence holds most of the span) yields None.
    """
    hits = [(len(range(max(start, s.char_start), min(end, s.char_end))), s)
            for s in sentences
            if s.char_start < end and s.char_end > start]
    if not hits:
        return None
    wins = [s for (n, s) in hits if n == max(h[0] for h in hits)]
    return wins[0] if len(wins) == 1 else None


def verify_claim(
    *,
    paper_id: str,
    claim_text: str,
    section: str,
    evidence_span: str | None,
    section_text: str | None,
    span_ledger: SpanLedger | None = None,
    claim_ref: str | None = None,
    section_sentences: Iterable[IndexedSentence] | None = None,
    logger=None,
) -> VerificationResult:
    """Run every check in a fixed order; first failure wins.

    Pass -> ``provenance`` carries every field the insert path must store.
    Fail -> ``reason`` is one of DROP_REASONS and nothing is inserted.
    """
    result = _verify(paper_id, claim_text, section, evidence_span, section_text,
                     span_ledger, claim_ref, section_sentences)
    if not result.passed and logger is not None:
        logger.warning(
            f"[claim-gate] dropped ({result.reason}) paper={paper_id} "
            f"section={section} detail={result.detail}"
        )
    assert result.reason is None or result.reason in DROP_REASONS
    return result


def _verify(paper_id, claim_text, section, evidence_span, section_text,
            span_ledger, claim_ref, section_sentences) -> VerificationResult:
    span = (evidence_span or "").strip()
    if not span:
        return _fail(MISSING_SPAN, "evidence_span is absent or empty")

    if not isinstance(section_text, str) or not section_text.strip():
        return _fail(SECTION_TEXT_UNAVAILABLE,
                     f"no source text available for section {section!r}")

    span_norm = _normalized_span(span)
    if not span_norm:
        return _fail(MISSING_SPAN, "evidence_span has no text after normalisation")
    if span_norm not in _normalized_span(section_text):
        return _fail(NON_SUBSTRING_SPAN,
                     "evidence_span is not an exact normalised substring of "
                     f"section {section!r}")

    absent = missing_numeric_tokens(claim_text, span)
    if absent:
        return _fail(NUMERIC_NOT_IN_SPAN, "numeric tokens absent from span: "
                     + ", ".join(absent))

    identifiers = _identifiers(claim_text)
    if identifiers:
        quoted = _identifiers(span)
        if not identifiers <= _identifiers(section_text) or (quoted and not quoted <= identifiers):
            return _fail(UNSUPPORTED_IDENTIFIER, "identifier absent from excerpt or conflicting quote")

    ledger = span_ledger if span_ledger is not None else SpanLedger()
    owner = ledger.claim_for(paper_id, span_norm)
    ref = claim_ref or claim_text[:80]
    if owner is not None:
        return _fail(SPAN_REUSE, f"span already evidences claim {owner!r} "
                     f"in paper {paper_id}")

    char_start, char_end, sentence = _locate_span(
        section_text, span_norm, section_sentences or ())
    if char_start < 0:
        # Substring passed on the normalised form but the raw offsets could
        # not be recovered: do not insert offsets we cannot prove.
        return _fail(NON_SUBSTRING_SPAN,
                     "span located in normalised text but raw offsets unrecoverable")

    ledger.reserve(paper_id, span_norm, ref)
    provenance = {
        "evidence_span": span,
        "evidence_char_start": char_start,
        "evidence_char_end": char_end,
        "evidence_sentence_idx": getattr(sentence, "sentence_idx", None),
        "evidence_section_sentence_idx": getattr(sentence, "section_sentence_idx", None),
        "source_text_hash": text_hash(section_text),
        "span_verified": True,
        "gate_version": GATE_VERSION,
        "verified_section": section,
    }
    return VerificationResult(passed=True, provenance=provenance)
