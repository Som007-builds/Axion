"""Build a self-contained, local review of one PDF. No server or model."""

import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import webbrowser

import fitz

from utils.source_text import segment_sentences, text_hash


ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "scripts/review"
OUTPUT = ROOT / "data/db/claim-reviews"
EXAMPLE = ROOT / "data/papers/2605.22818v1.pdf"
EXAMPLE_SHA = "6e160d8b83b9af698049a3a51fab2c29df7ce8a36dd3e61c513db788ee1821f0"


def encode(data):
    return base64.b64encode(data).decode("ascii")


def passage_boxes(page, text, words, spans):
    """Position each quote using the same TextPage as the reader. Never guess a box."""
    pos = 0
    boxes = [[] for _ in spans]
    index = 0
    for x, y, right, bottom, token, *_ in words:
        start = text.find(token, pos)
        if start < 0 or text[pos:start].strip():
            return [[] for _ in spans]
        pos = start + len(token)
        while index < len(spans) and spans[index][1] <= start:
            index += 1
        if index == len(spans):
            break
        if start < spans[index][0] or pos > spans[index][1]:
            continue
        rect = (fitz.Rect(x, y, right, bottom) * page.rotation_matrix) & page.rect
        if not rect.is_empty:
            boxes[index].append([round(100 * v / size, 3) for v, size in
                                 zip(rect, (page.rect.width, page.rect.height) * 2)])
    return boxes


def read_paper(path, example=False):
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if example and digest != EXAMPLE_SHA:
        raise ValueError("The practice paper does not match its expected version.")
    pages = []
    with fitz.open(stream=data, filetype="pdf") as doc:
        if not doc.is_pdf or doc.needs_pass or not doc.page_count:
            raise ValueError("Select a readable, unlocked PDF with at least one page.")
        for page in doc:
            source = page.get_textpage(flags=fitz.TEXTFLAGS_TEXT)
            text = source.extractText()
            spans = segment_sentences(text)
            boxes = passage_boxes(page, text, source.extractWORDS(), spans)
            scale = min(1440 / page.rect.width, 2200 / page.rect.height)
            image = page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
            pages.append({
                "sha": text_hash(text), "jpeg": encode(image.tobytes("jpeg", jpg_quality=82)),
                "passages": [[a, b, text[a:b], box] for (a, b), box in zip(spans, boxes)],
            })
    return {"name": path.name, "sha": digest, "pages": pages, "example": example}


def local_fonts():
    """Reuse Axion's compiled Latin fonts when the web client has been built."""
    static = ROOT / "axion/.next/static"
    for name in ("Newsreader", "Hanken Grotesk"):
        pattern = re.compile(r"font-family:" + name + r";font-style:normal;[^}]*?"
                             r"media/([\w.~-]+-s\.p\.[\w.~-]+\.woff2)")
        for sheet in (static / "chunks").glob("*.css"):
            match = pattern.search(sheet.read_text(encoding="utf-8"))
            if match and (font := static / "media" / match[1]).is_file():
                yield ("@font-face{font-family:'" + name + "';font-weight:200 800;"
                       "src:url(data:font/woff2;base64," + encode(font.read_bytes()) + ")}")
                break


def build(path, output=OUTPUT, example=False):
    paper = read_paper(path, example)
    html = (UI / "index.html").read_text(encoding="utf-8")
    html = html.replace("__LOGO__", encode((ROOT / "axion/public/axion-logo-mark.png").read_bytes()))
    html = html.replace("__STYLE__", "".join(local_fonts()) + (UI / "review.css").read_text(encoding="utf-8"))
    html = html.replace("__SCRIPT__", (UI / "review.js").read_text(encoding="utf-8"))
    # A paper may contain arbitrary text, including an HTML end-script tag.
    html = html.replace("__PAPER__", json.dumps(paper, separators=(",", ":")).replace("<", r"\u003c"))
    output.mkdir(parents=True, exist_ok=True)
    target = output / ("axion-review-" + text_hash(html)[:16] + ".html")
    if not target.exists():
        with target.open("x", encoding="utf-8", newline="\n") as out:
            out.write(html)
    elif target.read_text(encoding="utf-8") != html:
        raise ValueError("Review file changed. Choose a different output directory.")
    return target.resolve()


def choose_pdf():
    from tkinter import Tk, filedialog

    root = Tk()
    root.withdraw()
    try:
        return filedialog.askopenfilename(title="Review a paper in Axion", filetypes=[("PDF papers", "*.pdf")])
    finally:
        root.destroy()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", nargs="?", type=Path)
    parser.add_argument("--example", action="store_true")
    parser.add_argument("--open", action="store_true")
    parser.add_argument("--out", type=Path, default=OUTPUT)
    args = parser.parse_args()
    if args.example and args.pdf:
        parser.error("Choose either a PDF or the practice example.")
    selected = EXAMPLE if args.example else args.pdf or choose_pdf()
    if selected:
        try:
            target = build(Path(selected), args.out, args.example)
        except (ValueError, OSError, RuntimeError) as error:
            parser.error(str(error))
        print(target)
        if args.open:
            webbrowser.open(target.as_uri())
