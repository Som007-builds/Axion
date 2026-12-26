"""Single-use, capped extraction on the approved P2 manifest. Default mode is offline."""

import argparse
import hashlib
import json
import logging
import time
from collections import defaultdict
from pathlib import Path

from ingestion.extraction_plan import Window
from ingestion.pdf_parser import extract_sections
from scripts.p2_preflight import PAPERS, ROOT, load_manifest
from utils.claim_verification import SpanLedger
from utils.content_hash import sha256_file
from utils.llm_parser import complete_claims_prefix, normalize_claim_output, safe_json_parse
from utils.source_text import index_sections


MODEL = "openai/gpt-oss-20b"
URL = "https://api.groq.com/openai/v1/chat/completions"
SOURCE = "https://console.groq.com/docs/model/openai/gpt-oss-20b"
# Integer nanodollars per token, checked on the model page for this pilot.
INPUT, CACHED, OUTPUT = 170, 90, 360
CAP = 10_000_000
MAX_IN, MAX_OUT, MAX_CALLS = 6000, 1500, 11
PIDS = {"2203.11171", "2605.23818v1"}
PLAN = ROOT / "data/db/p2-review-v1/pilot.json"
TOKENIZER = PLAN.with_name("tokenizer.json")
OUT = ROOT / "data/db/p2-pilot-v1"
PLAN_SHA = "f83ef5ee00cc5596e68ac53683c1de38f5facf424b92115465dc734cc64d4bc8"
TOKENIZER_SHA = "0614fe83cadab421296e664e1f48f4261fa8fef6e03e63bb75c20f38e37d07d3"


class StopPilot(RuntimeError):
    """Only fixed diagnostic codes may cross the reporting boundary."""


def require(condition, reason):
    if not condition:
        raise StopPilot(reason)


def reserve(attempts, spent):
    require(0 <= attempts < MAX_CALLS, "attempt_limit")
    require(0 < CACHED <= INPUT and OUTPUT > 0, "invalid_price")
    maximum = MAX_IN * INPUT + MAX_OUT * OUTPUT
    require(0 <= spent <= CAP - maximum, "spend_limit")
    return maximum


def cost(usage):
    require(isinstance(usage, dict), "missing_usage")
    n, m = usage.get("prompt_tokens"), usage.get("completion_tokens")
    details = usage.get("prompt_tokens_details") or {}
    cached = details.get("cached_tokens", 0)
    require(type(n) is int and 0 < n <= MAX_IN, "invalid_input_usage")
    require(type(m) is int and 0 <= m <= MAX_OUT, "invalid_output_usage")
    require(type(cached) is int and 0 <= cached <= n, "invalid_cached_usage")
    require(usage.get("total_tokens") == n + m, "inconsistent_usage")
    return (n - cached) * INPUT + cached * CACHED + m * OUTPUT


def source_windows():
    """Verify original inputs without importing a provider or building prompts."""
    require(sha256_file(PLAN) == PLAN_SHA, "plan_changed")
    items = json.loads(PLAN.read_text(encoding="utf-8"))
    require(len(items) == len({i["item_id"] for i in items}) == MAX_CALLS, "bad_plan")
    require({i["arxiv_id"] for i in items} == PIDS, "bad_papers")
    papers = {}
    for row in load_manifest():
        pid = row["arxiv_id"]
        if pid in PIDS:
            path = PAPERS / f"{pid}.pdf"
            require(sha256_file(path) == row["pdf_sha256"], "paper_changed")
            sections = extract_sections(path)
            papers[pid] = sections, index_sections(pid, sections)
    for item in items:
        pid, name = item["arxiv_id"], item["section"]
        sections, sentences = papers[pid]
        text = sections[name]
        w = Window(item["start"], item["end"])
        require(0 <= w.start < w.end <= len(text) and w.end - w.start <= 3000, "bad_window")
        require(w.item_id(pid, name, text) == item["item_id"], "window_changed")
        yield item, text, sentences


def prepare():
    from tokenizers import Tokenizer
    from agents.reader import EXTRACTION_PROMPT, MAX_CLAIMS_PER_PAPER

    require(sha256_file(TOKENIZER) == TOKENIZER_SHA, "tokenizer_changed")
    tokenizer = Tokenizer.from_file(str(TOKENIZER))
    prepared = []
    for item, text, sentences in source_windows():
        prompt = EXTRACTION_PROMPT.format(section=item["section"], text=text[item["start"]:item["end"]],
                                          max_claims=MAX_CLAIMS_PER_PAPER)
        tokens = len(tokenizer.encode(prompt, add_special_tokens=False).ids)
        # Conservative byte fallback plus framing allowance for a single user message.
        require(0 < tokens <= len(prompt.encode()) <= MAX_IN - 512, "prompt_limit")
        prepared.append((item, prompt, tokens, text, sentences))
    return prepared


def assess(item, raw, text, sentences, ledger, finish=None):
    partial = finish == "length"
    if partial:
        raw = complete_claims_prefix(raw)
    parsed = safe_json_parse(raw, context="pilot")
    candidates = normalize_claim_output(raw, context="pilot")
    window = Window(item["start"], item["end"])
    results = []
    for candidate in candidates:
        claim = candidate["claim_text"]
        span = candidate.get("evidence_span", "")
        if len(claim) < 20:
            results.append({"claim": claim, "span": span, "reason": "SHORT_CLAIM"})
            continue
        outcome = window.verify(
            paper_id=item["arxiv_id"], section=item["section"], text=text,
            claim=claim, span=span, sentences=sentences, ledger=ledger,
        )
        prov = outcome.provenance
        overlaps = (outcome.passed and "evidence_start" in item
                    and prov["evidence_char_start"] < item["evidence_end"]
                    and prov["evidence_char_end"] > item["evidence_start"])
        results.append({"claim": claim, "span": span, "reason": outcome.reason,
                        "provenance": prov, "probe_overlap": overlaps})
    return {"parsed": not partial and isinstance(parsed, (list, dict)),
            "partial": partial, "claims": results}


def append(path, record):
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def run(prepared, send, out, wait=time.sleep):
    require(len(prepared) == MAX_CALLS, "bad_request_count")
    out.mkdir(exist_ok=False)
    history = out / "requests.jsonl"
    summary = {"model": MODEL, "plan_sha256": PLAN_SHA, "price_source": SOURCE,
               "rates_nano_usd": [INPUT, CACHED, OUTPUT], "cap_nano_usd": CAP,
               "attempts": 0, "completed": 0, "cost_nano_usd": 0, "status": "running"}
    ledgers = defaultdict(SpanLedger)
    recent = []
    try:
        for item, prompt, count, text, sentences in prepared:
            maximum = reserve(summary["attempts"], summary["cost_nano_usd"])
            # Pace new calls based on a rolling minute. Never retry a rejected call.
            while recent:
                elapsed = time.monotonic() - recent[0][0]
                if elapsed >= 61:
                    recent.pop(0)
                elif len(recent) >= 9 or sum(n for _, n in recent) + count + 512 + MAX_OUT > 7600:
                    wait(61 - elapsed)
                else:
                    break
            summary["attempts"] += 1
            append(history, {"event": "reserved", **item, "input_estimate": count,
                             "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
                             "reserved_nano_usd": maximum})
            response = send(prompt)
            require(response.status_code != 429, "quota_stop")
            require(response.status_code == 200, f"http_{response.status_code}")
            data = response.json()
            require(data.get("model") == MODEL, "unexpected_model")
            usage = data.get("usage")
            charged = cost(usage)
            summary["cost_nano_usd"] += charged
            summary["completed"] += 1
            recent.append((time.monotonic(), usage["total_tokens"]))
            choice = data["choices"][0]
            raw = choice["message"].get("content") or ""
            append(history, {"event": "response", "item_id": item["item_id"],
                             "usage": usage, "cost_nano_usd": charged,
                             "finish": choice["finish_reason"], "content": raw})
            result = assess(item, raw, text, sentences, ledgers[item["arxiv_id"]],
                            finish=choice["finish_reason"])
            append(out / "claims.jsonl", {**item, **result})
            print("completed", summary["completed"], "candidates", len(result["claims"]),
                  "verified", sum(not c["reason"] for c in result["claims"]),
                  "total USD", f'{summary["cost_nano_usd"] / 1e9:.9f}', flush=True)
            if summary["completed"] < MAX_CALLS:
                for key in ("requests", "tokens"):
                    remaining = response.headers.get(f"x-ratelimit-remaining-{key}")
                    if remaining is not None:
                        require(int(remaining) > 0, "quota_stop")
        summary["status"] = "complete"
    except Exception as exc:
        summary["status"] = str(exc) if isinstance(exc, StopPilot) else type(exc).__name__
        raise
    finally:
        (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf8")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    logging.disable(logging.CRITICAL)
    prepared = prepare()
    print("validated", len(prepared), "windows, local token count", sum(p[2] for p in prepared),
          flush=True)
    if not args.live:
        return
    import httpx
    from config import GROQ_API_KEY

    require(bool(GROQ_API_KEY), "missing_credentials")
    require(not OUT.exists() and OUT.parent.resolve() == ROOT / "data/db", "isolation_failed")
    # The default httpx transport performs no retries. Bypass the router's fallback ladder.
    with httpx.Client(timeout=90, follow_redirects=False) as client:
        def send(prompt):
            return client.post(URL, headers={"Authorization": f"Bearer {GROQ_API_KEY}"}, json={
                "model": MODEL, "max_completion_tokens": MAX_OUT, "reasoning_effort": "low",
                "messages": [{"role": "user", "content": prompt}],
            })
        run(prepared, send, OUT)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("STOP", str(error) if isinstance(error, StopPilot) else type(error).__name__)
        raise SystemExit(1)
