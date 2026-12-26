"""Local claim review bundles use PDF pages and original reader offsets."""

import base64
import json
import re

import fitz
import pytest

from scripts.p2_review import build, read_paper
from utils.content_hash import sha256_file
from utils.source_text import text_hash


def paper(tmp_path):
    path = tmp_path / "study.pdf"
    with fitz.open() as doc:
        doc.new_page().insert_text((40, 50), "A score of 18 was observed. Another study reported 17.")
        page = doc.new_page()
        page.insert_text((40, 50), "Input </script><script>alert(1)</script> is paper text.")
        page.set_rotation(90)
        doc.new_page()
        doc.save(path)
    return path


def test_review_quotes_and_positions_roundtrip(tmp_path):
    path = paper(tmp_path)
    sha = sha256_file(path)
    result = read_paper(path)
    assert result["sha"] == sha and not result["example"]
    assert result["name"] == "study.pdf"
    assert result["pages"][2]["passages"] == []
    with fitz.open(path) as doc:
        for page, packed in zip(doc, result["pages"], strict=True):
            text = page.get_text()
            assert packed["sha"] == text_hash(text)
            assert base64.b64decode(packed["jpeg"]).startswith(b"\xff\xd8")
            for start, end, quote, boxes in packed["passages"]:
                assert text[start:end] == quote
                assert boxes
                for x, y, right, bottom in boxes:
                    assert 0 <= x < right <= 100 and 0 <= y < bottom <= 100
    assert sha256_file(path) == sha


def test_offline_html_escapes_pdf_and_protects_existing_output(tmp_path):
    path = paper(tmp_path)
    target = build(path, tmp_path)
    html = target.read_text(encoding="utf-8")
    payload = re.search(r'id="paper">(.*?)</script>', html).group(1)
    assert "<script>alert" not in html
    assert "</script>" in json.loads(payload)["pages"][1]["passages"][0][2]
    assert "default-src 'none'" in html
    assert str(tmp_path) not in html
    assert build(path, tmp_path) == target
    target.write_text("existing review", encoding="utf-8")
    with pytest.raises(ValueError, match="changed"):
        build(path, tmp_path)
    assert target.read_text() == "existing review"


def test_example_cannot_be_substituted_or_mixed_with_private_paper(tmp_path):
    with pytest.raises(ValueError, match="practice paper"):
        read_paper(paper(tmp_path), example=True)
