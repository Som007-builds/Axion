"""Read benchmark columns from born-digital PDF tables, retaining source coordinates."""

import re
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Word:
    x: float
    y: float
    right: float
    bottom: float
    text: str
    start: int
    end: int

    @property
    def center(self):
        return (self.x + self.right) / 2

    @property
    def box(self):
        return [self.x, self.y, self.right, self.bottom]


def _lines(text, words):
    """Bind word geometry to exact page offsets before sorting by position."""
    positioned = []
    cursor = 0
    for x, y, right, bottom, token, *_ in words:
        start = text.find(token, cursor)
        if start < 0 or text[cursor:start].strip():
            return []
        cursor = start + len(token)
        positioned.append(Word(x, y, right, bottom, token, start, cursor))
    lines = []
    for word in sorted(positioned, key=lambda w: w.y):
        if not lines or word.y - lines[-1][0].y > 3:
            lines.append([])
        lines[-1].append(word)
    return [sorted(line, key=lambda w: w.x) for line in lines]


def _label(words):
    return " ".join(w.text for w in words)


_SCORE = re.compile(r"\d{1,3}(?:\.\d+)?%?")
_DELTA = re.compile(r"\(([+\-−]\d+(?:\.\d+)?)\)")
_CAPTION = re.compile(r"^Table\s+(\d+)[:.]\s+", re.I)
_TITLE = re.compile(r"^(?:prompting\s+)?(?:method|model|approach|system|prompting|strategy|variant|algorithm)s?$", re.I)


def _aligned(cell, header):
    return min(abs(cell.x - header.x), abs(cell.center - header.center),
               abs(cell.right - header.right)) <= 3


def _row(line, header, column):
    scores = [w for w in line if _SCORE.fullmatch(w.text)]
    if len(scores) < 2:
        return
    first = line.index(scores[0])
    labels = line[:first]
    if not labels or not all(_SCORE.fullmatch(w.text) or _DELTA.fullmatch(w.text)
                             for w in line[first:]):
        return
    hits = [w for w in scores if _aligned(w, column)]
    if len(hits) != 1 or any(Decimal(w.text.rstrip("%")) > 100 for w in scores):
        return
    target = hits[0]
    # A target must occupy the same ordered column in every row. Check
    # neighbouring scores too, so a shifted/missing cell cannot move the label.
    if not all(any(h.x - 4 <= score.center <= h.right + 4 for h in header)
               for score in scores):
        return
    split = 0
    while split < len(labels) and labels[split].right < header[0].x - 6:
        split += 1
    # A centred header may start to the right of a long method name. Keep
    # adjacent words and parenthetical qualifiers attached to that name.
    if 0 < split < len(labels) and (
            labels[split].text.startswith("(") or
            labels[split].x - labels[split-1].right < 0.65 * (target.bottom - target.y)):
        split = 0
    method = _label(labels[split:])
    if not method or not re.search(r"[a-z]", method, re.I):
        return
    following = line[line.index(target) + 1:][:1]
    delta = _DELTA.fullmatch(following[0].text) if following else None
    return {
        "method": method, "value": target.text.rstrip("%"), "printed": target.text, "box": target.box,
        "method_box": [labels[split].x, labels[split].y, labels[-1].right, labels[-1].bottom],
        "printed_change": delta[1].replace("−", "-") if delta else None,
        "shape": (len(scores), scores.index(target)),
        "start": min(w.start for w in line), "end": max(w.end for w in line),
        "y": target.y, "side": _label(labels[:split]),
    }


def _groups(lines, header, column):
    rows, sides = [], []
    banner = None
    height = column.bottom - column.y
    previous_y = column.y
    for line in lines:
        if line[0].y - previous_y > 3 * height or _CAPTION.match(_label(line)):
            break
        previous_y = line[0].y
        if line[0].text == "+" or all(_DELTA.fullmatch(w.text) for w in line):
            continue  # An add-on ablation or a separate line of typeset changes.
        row = _row(line, header, column)
        if row:
            if row["side"]:
                sides.append((row["y"], row["side"], row["start"]))
            row["banner"] = banner
            rows.append(row)
        elif line[-1].right < header[0].x:
            # Some PDFs vertically center a model name between two rows.
            sides.append((line[0].y, _label(line), min(w.start for w in line)))
        elif len(line) <= 5 and not any(_SCORE.fullmatch(w.text) for w in line):
            banner = (_label(line), min(w.start for w in line))
        elif rows:
            break
    groups = {}
    for row in rows:
        group, start = row["banner"] or ("", row["start"])
        if sides:
            near = sorted((abs(y - row["y"]), name, pos) for y, name, pos in sides)
            if near[0][0] > 1.7 * height or (len(near) > 1 and near[1][0] - near[0][0] < 1):
                continue
            _, name, pos = near[0]
            group = (group + " " + name).strip()
            start = min(start, pos)
        groups.setdefault((group, start if group else None), []).append(row)
    for (group, start), members in groups.items():
        if len(members) < 2 or len({m["shape"] for m in members}) != 1:
            continue
        if len({m["method"].casefold() for m in members}) != len(members):
            continue
        yield group, min(start or members[0]["start"], members[0]["start"]), members


def benchmark_tables(text, words, benchmark=None):
    """Yield grouped measurements, without selecting a winner or inventing a delta."""
    lines = _lines(text, words)
    for i, header in enumerate(lines):
        title = next((n for n in range(min(2, len(header) - 1), 0, -1)
                      if _TITLE.fullmatch(_label(header[:n]))), None)
        if not title:
            continue
        # Require a separate column after the title. Prose beginning with
        # "model ..." can otherwise line up by chance with later scores.
        if header[title].x - header[title-1].right < 0.45 * (header[0].bottom - header[0].y):
            continue
        # Parenthetical suffixes can qualify a metric, e.g. "Precision (macro)".
        columns = [w for w in header[title:] if not re.fullmatch(r"\([^()]+\)", w.text)]
        names = [w.text.casefold() for w in columns]
        for column in columns:
            name = column.text.casefold()
            if benchmark and name != benchmark.casefold():
                continue
            if names.count(name) != 1 or not re.fullmatch(r"[a-z][\w.-]*(?:@\d+)?", name):
                continue
            groups = list(_groups(lines[i+1:], header, column))
            if not groups:
                continue
            last = max(row["y"] for _, _, members in groups for row in members)
            nearby = []
            for line in lines:
                match = _CAPTION.match(_label(line))
                if match:
                    distance = max(column.y - line[0].y, line[0].y - last)
                    if 0 < distance < 80:
                        nearby.append((distance, _label(line), match[1]))
            if not nearby:
                continue
            _, caption, number = min(nearby)
            for group, start, members in groups:
                # This reader only models one header per measurement. A
                # merged or multi-word header needs human interpretation.
                if members[0]["shape"][0] != len(names):
                    continue
                yield {
                    "start": start, "end": max(m["end"] for m in members),
                    "benchmark": column.text, "column_box": column.box, "header": _label(header),
                    "table": number, "caption": caption, "group": group,
                    "rows": [{k: m[k] for k in ("method", "value", "printed", "box", "method_box", "printed_change")}
                             for m in members],
                }
