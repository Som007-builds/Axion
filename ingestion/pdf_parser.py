import re

import fitz  # PyMuPDF
from pathlib import Path
from config import CHUNK_SIZE, CHUNK_OVERLAP


# Keep the original section label for provenance, normalise only for selection.
_NUMBERING = re.compile(r"^(?:\d+(?:\.\d+)*|[ivxlcdm]+)[.):]?\s+", re.I)
_TARGET = re.compile(
    r"(?:abstract|introduction|results?|experiments?|experimental (?:results|evaluation)"
    r"|evaluation|findings|discussion|conclusions?|concluding remarks)"
    r"(?: (?:and|&) (?:discussion|analysis|results|conclusions?|future work))?"
)
_OTHER = {"related work", "background", "method", "methods", "methodology",
          "limitations", "future work"}


def _heading(name: str) -> str:
    return _NUMBERING.sub("", " ".join(name.casefold().split())).rstrip(" .:")


def is_target_section(name: str) -> bool:
    return bool(_TARGET.fullmatch(_heading(name)))


def extract_text(pdf_path: Path) -> str:
    """Extract full text from a PDF."""
    doc = fitz.open(str(pdf_path))
    pages = []
    for page in doc:
        pages.append(page.get_text())
    doc.close()
    return "\n".join(pages)


def extract_sections(pdf_path: Path) -> dict[str, str]:
    """Split on complete heading lines and retain their labels for evidence links."""
    text = extract_text(pdf_path)

    sections = {}
    lines = text.split("\n")
    current_section = "preamble"
    current_lines = []

    def flush():
        body = "\n".join(current_lines)
        if body.strip():
            if current_section in sections:
                body = sections[current_section] + "\n" + body
            sections[current_section] = body

    for line in lines:
        label = line.strip()
        if len(label) < 60 and (is_target_section(label) or _heading(label) in _OTHER):
            flush()
            current_section = label
            current_lines = []
        else:
            current_lines.append(line)
    flush()

    return sections


def extract_sections_v1(pdf_path: Path) -> dict[str, str]:
    """Frozen Phase 1b splitter for reproducing the original audit offsets."""
    text = extract_text(pdf_path)

    section_markers = [
        "Abstract", "Introduction", "Related Work",
        "Background", "Method", "Methodology",
        "Experiments", "Results", "Discussion",
        "Conclusion", "Limitations", "Future Work"
    ]

    sections = {}
    lines = text.split("\n")
    current_section = "preamble"
    current_lines = []

    for line in lines:
        stripped = line.strip()
        matched = False
        for marker in section_markers:
            if stripped.lower().startswith(marker.lower()) and len(stripped) < 60:
                if current_lines:
                    sections[current_section] = "\n".join(current_lines)
                current_section = marker
                current_lines = []
                matched = True
                break
        if not matched:
            current_lines.append(line)

    if current_lines:
        sections[current_section] = "\n".join(current_lines)

    return sections


def chunk_text(text: str) -> list[str]:
    """
    Split text into overlapping chunks for embedding.
    """
    chunks = []
    start = 0
    while start < len(text):
        end = start + CHUNK_SIZE
        chunk = text[start:end]
        if chunk.strip():
            chunks.append(chunk)
        start += CHUNK_SIZE - CHUNK_OVERLAP
    return chunks
