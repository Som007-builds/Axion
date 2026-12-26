"""Reader selection and offline alternatives. No model, graph or vector calls."""

from dataclasses import dataclass, replace

from ingestion.pdf_parser import is_target_section
from utils.claim_verification import SpanLedger, VerificationResult, verify_claim
from utils.source_text import IndexedSentence, segment_sentences, text_hash

SECTION_CHAR_LIMIT = 3000


def reader_sections(sections: dict[str, str]) -> tuple[list[str], int]:
    """Return production order and number of named matches before fallback."""
    readable = [name for name, text in sections.items() if text.strip()]
    matches = [name for name in readable if is_target_section(name)]
    if not matches:
        return readable, 0
    preamble = [name for name in readable if name.casefold() == "preamble"]
    return matches + preamble, len(matches)


@dataclass(frozen=True)
class Window:
    """Half-open character interval in the original parsed section."""

    start: int
    end: int

    def contains(self, sentence: IndexedSentence) -> bool:
        return self.start <= sentence.char_start and sentence.char_end <= self.end

    def item_id(self, paper_id: str, section: str, text: str) -> str:
        """Stable, content-bound work identifier, independent of execution order."""
        return text_hash(f"{paper_id}\0{section}\0{self.start}\0{self.end}\0"
                         f"{text[self.start:self.end]}")

    def verify(self, *, paper_id: str, section: str, text: str, claim: str,
               span: str, sentences: list[IndexedSentence],
               ledger: SpanLedger) -> VerificationResult:
        """Check only the visible excerpt, then recover section-relative provenance."""
        if not 0 <= self.start < self.end <= len(text) or self.end - self.start > SECTION_CHAR_LIMIT:
            raise ValueError("Invalid extraction window")
        section_hash = text_hash(text)
        local = []
        for s in sentences:
            if s.paper_id != paper_id or s.section != section:
                continue
            if s.section_text_hash != section_hash:
                raise ValueError("Sentence index is stale")
            if s.char_start < self.end and s.char_end > self.start:
                local.append(replace(s, char_start=s.char_start - self.start,
                                     char_end=s.char_end - self.start))
        result = verify_claim(
            paper_id=paper_id, section=section, claim_text=claim, evidence_span=span,
            section_text=text[self.start:self.end], section_sentences=local,
            span_ledger=ledger,
        )
        if result.passed:
            prov = result.provenance
            prov["evidence_char_start"] += self.start
            prov["evidence_char_end"] += self.start
            prov["excerpt_hash"] = prov["source_text_hash"]
            prov["source_text_hash"] = section_hash
        return result


def full_text_windows(text: str, limit: int = SECTION_CHAR_LIMIT) -> list[Window]:
    """Pack whole sentences for an offline coverage reference.

    Split oversized sentences explicitly. The report counts these separately
    because seeing each fragment does not mean seeing the entire sentence.
    """
    if limit <= 0:
        raise ValueError("Window limit must be positive")
    windows = []
    for start, end in segment_sentences(text):
        if windows and end - windows[-1].start <= limit:
            windows[-1] = Window(windows[-1].start, end)
            continue
        while start < end:
            stop = min(start + limit, end)
            if text[start:stop].strip():
                windows.append(Window(start, stop))
            start = stop
    return windows
