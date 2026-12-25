# utils/source_text.py
"""Deterministic sentence index over a paper's source text (Step 5, Phase 1b).

INSERT-TIME TEXT CONTRACT
  The semantic unit the extractor feeds to the LLM is one *section*:
  ``agents.reader.process_paper`` calls ``extract_sections(pdf_path)`` and
  extracts per section, so a claim is born inside one section's text. That is
  the text ``insert_claim`` verifies against, and it is what this index is
  built over. Every record is named by (paper_id, section, ...) so the same
  builder serves both sides: section text in, index out.

WHY THE FULL-PAPER FORM EXISTS
  ``extract_sections`` splits on header lines, so a paper's text can alternate
  between two readings (e.g. once the "III." number reaches the next line,
  "THE SA..." stops being a header and merges into the previous section).
  Offsets taken in one reading do not address the same spans in the other.
  The *cut-merge* view indexes the same paper with header lines REMOVED; a
  sentence whose occurrence count under that view is 1 is located by its
  text alone, whatever boundary the splitter draws. Multi-occurrence
  sentences need traceable section metadata to pick the canonical one.

Local string processing only: no LLM, no network, no graph access.
"""

import hashlib
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from config import PAPERS_DIR

# Bumped whenever segmentation, normalisation or the pointer rule change, so a
# stored provenance record can be tied to the exact code that produced it.
INDEX_VERSION = "step5-p1b-index-v1"


# ─── Normalisation ───────────────────────────────────────────────────────────
# The SAME rules the Phase 1 premise check used. No fuzzy matching anywhere.

_DASHES = dict.fromkeys(map(ord, "\u2010\u2011\u2012\u2013\u2014\u2015\u2212"), "-")
_QUOTES = dict.fromkeys(map(ord, "\u2018\u2019\u201a\u201b\u201c\u201d\u201e"), "'")
_SOFT_HYPHEN = "\u00ad"
_WS_RE = re.compile(r"\s+")


def normalize_text(value: str | None) -> str:
    """NFKC -> quote/dash unification -> whitespace collapse -> lowercase.

    Rules, stated because they decide what counts as "the same" text:
      case          lowercased
      unicode       NFKC (full-width punctuation folds to ASCII), curly quotes
                    -> ' , dash variants (U+2010..U+2015, U+2212) -> "-",
                    soft hyphens (U+00AD) removed
      whitespace    every run of whitespace -> one space, ends stripped
      hyphenation   NOT normalised: "state-of-the-art" and "state of the art"
                    stay distinct, so no match can be manufactured.

    Order matters: whitespace is collapsed and case-folded BEFORE the
    character translation. Compressing with re, then translating, can put a
    new homoglyph or dash variant back after it has been collapsed.
    """
    text = unicodedata.normalize("NFKC", value or "")
    text = _WS_RE.sub(" ", text).strip()
    text = text.translate(_DASHES).translate(_QUOTES).replace(_SOFT_HYPHEN, "")
    return text.lower()


def text_hash(value: str | None) -> str:
    """sha256 over the UTF-8 bytes of the raw (unnormalised) text."""
    return hashlib.sha256((value or "").encode("utf-8")).hexdigest()


# ─── Segmentation ───────────────────────────────────────────────────────────
# Rule-based, deterministic, no new dependency (the stack has no sentence
# segmenter, and PyMuPDF's text layer is not sentence-aware). The rule:
#   a boundary sits after a SINGLE . ! ? (plus closing quotes/brackets) when
#   whitespace then an alphanumeric character follows. A run of 2+ periods
#   (ellipsis, "et al.") is not a boundary, and neither is the period of a
#   given-name initial -- a single capital standing as its own word
#   ("G. Bonelli"). A boundary can never fall inside a number ("3.5").
# Surrounding whitespace is trimmed, so text[char_start:char_end] recovers the
# sentence byte-for-byte.

_SENT_END_RE = re.compile(r"[.!?]+['\"\)\]]*")
_TRAILING_END_RE = re.compile(r"([.!?]+)['\"\)\]]*$")
_WS_CHARS = " \t\n\r\f\v"

# Abbreviations that end in a period WITHOUT ending a sentence. Printed
# explicitly (no heuristic catches "et al." when the space after it is a
# real space): a citation-heavy corpus writes these constantly.
_ABBREVIATIONS = frozenset({
    "al", "etc", "e.g", "i.e", "cf", "vs", "fig", "figs", "eq", "eqs",
    "sec", "tab", "ref", "refs", "resp", "approx", "ca", "vol", "no", "pp",
    "dr", "mr", "ms", "prof", "inc", "ltd", "st", "jr", "sr",
})


def _trailing_word(text: str, dot: int) -> str:
    """The word immediately left of ``dot`` (letters/digits/dots only)."""
    i = dot
    while i > 0 and (text[i - 1].isalnum() or text[i - 1] == "."):
        i -= 1
    return text[i:dot]


def _punctuation_runs(text: str) -> list[tuple[int, int]]:
    """Maximal [.!?]+ runs with their trailing closers, as (run_start, match_end).

    ``run_start`` starts at the FIRST period of the run (so "et al." and "..."
    are two-or-more periods, i.e. not sentence ends) while ``match_end``
    includes closing quotes and brackets ("done." followed by '").
    """
    runs: list[tuple[int, int]] = []
    for m in _SENT_END_RE.finditer(text):
        # Start of the [.!?]+ run itself, so >= 2 means abbreviation/ellipsis.
        group_start = m.start()
        while group_start < m.end() and text[group_start] in ".!?":
            group_start += 1
        group_start -= 1
        runs.append((group_start, m.end()))
    return runs


def _is_boundary(text: str, dot: int) -> bool:
    """True when the final period of a word (at ``dot``) ends a sentence.

    The period must END its word -- "word." yes, "U.S." and the decimal
    "3.5" no -- it must not open a run of 2+ periods ("et al.", "..."), and
    the next character, after any whitespace, must be alphanumeric.
    """
    if dot + 1 < len(text) and not text[dot + 1].isspace():
        return False  # decimal, abbreviation or "U.S." -- not a word end
    if dot > 0 and text[dot - 1] == ".":
        return False  # "et al." / "..."
    nxt = dot + 1
    while nxt < len(text) and text[nxt] in _WS_CHARS:
        nxt += 1
    if nxt >= len(text) or not text[nxt].isalnum():
        return False
    word = _trailing_word(text, dot).lower()
    if word in _ABBREVIATIONS:
        return False  # explicit, reviewed list -- never a heuristic
    # An initial is a SINGLE capital standing as a word of its own:
    # "G. Bonelli" (capital at a word boundary) is not a sentence end,
    # "One." (the word is longer than one letter) is.
    i = dot - 1
    letters = 0
    while i >= 0 and text[i].isalpha():
        letters += 1
        i -= 1
    if letters == 1 and text[dot - 1].isupper():
        return False
    return True


def segment_sentences(text: str) -> list[tuple[int, int]]:
    """Split ``text`` into (char_start, char_end) pairs in document order."""
    spans: list[tuple[int, int]] = []
    start = 0
    for (group_start, match_end) in _punctuation_runs(text):
        if not _is_boundary(text, match_end - 1):
            continue
        piece = text[start:match_end]
        if piece.strip():
            lead = len(piece) - len(piece.lstrip())
            spans.append((start + lead, match_end))
        start = match_end
    tail = text[start:]
    if tail.strip():
        lead = len(tail) - len(tail.lstrip())
        spans.append((start + lead, len(text.rstrip())))
    return spans


# ─── Records ────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class IndexedSentence:
    """One sentence of one section. Offsets are into THAT SECTION's text."""

    paper_id: str
    section: str
    sentence_idx: int         # per paper, document order across sections
    section_sentence_idx: int # per section, document order
    char_start: int
    char_end: int
    text_hash: str            # sha256 of the normalised sentence text
    section_text_hash: str    # sha256 of the raw section text it was cut from

    def as_dict(self) -> dict:
        return {
            "paper_id": self.paper_id,
            "section": self.section,
            "sentence_idx": self.sentence_idx,
            "section_sentence_idx": self.section_sentence_idx,
            "char_start": self.char_start,
            "char_end": self.char_end,
            "text_hash": self.text_hash,
            "section_text_hash": self.section_text_hash,
        }


def index_sections(paper_id: str, sections: dict[str, str]) -> list[IndexedSentence]:
    """Index one reading of a paper (section name -> text), order preserved."""
    out: list[IndexedSentence] = []
    global_idx = 0
    for section, text in sections.items():
        if not isinstance(text, str) or not text:
            continue
        sec_hash = text_hash(text)
        for local_idx, (start, end) in enumerate(segment_sentences(text)):
            out.append(IndexedSentence(
                paper_id=paper_id, section=section,
                sentence_idx=global_idx, section_sentence_idx=local_idx,
                char_start=start, char_end=end,
                text_hash=text_hash(normalize_text(text[start:end])),
                section_text_hash=sec_hash,
            ))
            global_idx += 1
    return out


# ─── Paper access (local files only) ───────────────────────────────────────

def load_sections(paper_id: str, papers_dir: Path | None = None, *,
                  frozen_v1: bool = False) -> dict[str, str] | None:
    """Section split of the stored PDF, or None when it cannot be read.

    None is the caller's cue to fail closed (SECTION_TEXT_UNAVAILABLE). It is
    never silently replaced by an empty dict.
    """
    path = Path(papers_dir or PAPERS_DIR) / f"{paper_id}.pdf"
    if not path.exists():
        return None
    try:
        from ingestion.pdf_parser import extract_sections, extract_sections_v1

        sections = extract_sections_v1(path) if frozen_v1 else extract_sections(path)
    except Exception:
        return None
    return sections or None


def is_header_line(line: str) -> bool:
    """Exactly what ``extract_sections`` treats as a cut point."""
    stripped = line.strip()
    markers = ("Abstract", "Introduction", "Related Work", "Background",
               "Method", "Methodology", "Experiments", "Results",
               "Discussion", "Conclusion", "Limitations", "Future Work")
    return any(stripped.lower().startswith(m.lower()) and len(stripped) < 60
               for m in markers)


@lru_cache(maxsize=128)
def cut_merge_view(paper_id: str) -> tuple[str, ...] | None:
    """The paper with header lines removed: its sentence set is invariant to
    where the splitter draws boundaries. Cached; read-only filesystem access."""
    path = Path(PAPERS_DIR) / f"{paper_id}.pdf"
    if not path.exists():
        return None
    try:
        from ingestion.pdf_parser import extract_text

        full = extract_text(path)
    except Exception:
        return None
    kept = [line for line in full.split("\n") if not is_header_line(line)]
    merged = "\n".join(kept)
    return tuple(normalize_text(merged[s:e]) for (s, e) in segment_sentences(merged))


def locate_sentence(paper_id: str, section: str, sentence_text: str) -> IndexedSentence | None:
    """Canonical index record for one sentence, or None if it is not located.

    Candidate occurrence = a section sentence whose normalised text equals
    ``sentence_text`` normalised. If the cut-merge view sees it exactly once,
    the paper has one such sentence, and the *section metadata* decides where
    it is anchored; if two different papers can claim it, it is ambiguous and
    returns None (fail closed). If the cut-merge view sees it more than once,
    only an exact section-hash match disambiguates; otherwise None.
    """
    sections = load_sections(paper_id)
    if sections is None:
        return None
    target = normalize_text(sentence_text)
    if not target:
        return None
    candidates = [s for s in index_sections(paper_id, sections)
                  if normalize_text(_slice(sections, s)) == target]
    if not candidates:
        return None
    view = cut_merge_view(paper_id)
    occurrences = 0 if view is None else sum(1 for t in view if t == target)
    if view is not None and occurrences == 1:
        return candidates[0]
    same_section = [s for s in candidates if s.section == section]
    return same_section[0] if len(same_section) == 1 else None


def _slice(sections: dict[str, str], sentence: IndexedSentence) -> str:
    return sections[sentence.section][sentence.char_start:sentence.char_end]


@lru_cache(maxsize=128)
def sentence_index(paper_id: str) -> tuple[IndexedSentence, ...]:
    """Flat per-paper sentence index (document order), or () when unreadable."""
    sections = load_sections(paper_id)
    if sections is None:
        return tuple()
    return tuple(index_sections(paper_id, sections))
