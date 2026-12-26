"""Replay the pinned P2 pilot locally with python -m scripts.p2_replay.

Default is read-only. --save writes a separate, new directory once.
"""

import argparse
import json
from collections import Counter, defaultdict

from scripts.p2_pilot import MAX_CALLS, OUT, assess, require, source_windows
from utils.claim_verification import NON_SUBSTRING_SPAN, SpanLedger, _normalized_span
from utils.content_hash import sha256_file
from utils.source_text import text_hash


REPLAY = OUT.with_name("p2-replay-v1")
INPUTS = {
    "requests.jsonl": "6b585912bfea161bd61d49c39492b0b99b6b5578a00303b6499b9565a9c1f074",
    "claims.jsonl": "747b801fdd3f5d790469d89e994ccd715c63629cf024019d1080bf1d013aac54",
}


def read_saved(name):
    path = OUT / name
    require(sha256_file(path) == INPUTS[name], "pilot_changed")
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def counts(row, text):
    excerpt = text[row["start"]:row["end"]]
    stats = Counter(candidates=len(row["claims"]), parsed=int(row["parsed"]))
    for candidate in row["claims"]:
        reason = candidate["reason"]
        target = _normalized_span(candidate["span"])
        if reason == NON_SUBSTRING_SPAN and target in _normalized_span(excerpt):
            reason = "offset_failure"
        if not reason:
            prov = candidate["provenance"]
            start, end = prov["evidence_char_start"], prov["evidence_char_end"]
            require(row["start"] <= start < end <= row["end"]
                    and prov["source_text_hash"] == text_hash(text)
                    and _normalized_span(text[start:end]) == target, "invalid_provenance")
            if candidate["probe_overlap"]:
                stats["probe_overlap"] += 1
        stats[reason or "passed"] += 1
    return stats


def replay():
    events, baseline = read_saved("requests.jsonl"), read_saved("claims.jsonl")
    require(len(events) == 2 * len(baseline) == 2 * MAX_CALLS, "incomplete_pilot")
    ledgers = defaultdict(SpanLedger)
    rows = []
    before, after = Counter(), Counter()
    for i, (item, text, sentences) in enumerate(source_windows()):
        reservation, response = events[2*i:2*i+2]
        old = baseline[i]
        require(reservation["event"] == "reserved" and response["event"] == "response"
                and response["item_id"] == item["item_id"]
                and all(reservation[k] == old[k] == v for k, v in item.items()), "order_changed")
        result = assess(item, response["content"], text, sentences,
                        ledgers[item["arxiv_id"]], finish=response["finish"])
        row = {**item, **result}
        if not result["partial"]:
            require([(c["claim"], c["span"]) for c in old["claims"]] ==
                    [(c["claim"], c["span"]) for c in row["claims"]], "candidates_changed")
        previous, current = counts(old, text), counts(row, text)
        before.update(previous)
        after.update(current)
        rows.append({**row, "before": previous, "after": current})
    return {"inputs": INPUTS, "responses": len(rows), "before": before, "after": after,
            "partial": sum(row["partial"] for row in rows)}, rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()
    summary, results = replay()
    if args.save:
        REPLAY.mkdir(exist_ok=False)
        (REPLAY / "claims.jsonl").write_text(
            "".join(json.dumps(row) + "\n" for row in results), encoding="utf-8")
        (REPLAY / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
