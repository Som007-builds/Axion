# tests/test_llm_cache_sqlite.py
"""
Step 2 Lever 1 — content-addressed SQLite cache for LLM calls.

Zero live provider calls: each test installs a fake provider that parks usage
exactly like the real callers do. The contract pinned here:

  * the same input twice makes exactly one provider call;
  * the repeat writes an audit row with cache_hit=1 and cost 0,
    recording the would-have-been tokens as saved, not spent;
  * a changed input misses;
  * a template version bump misses;
  * the cache is off unless config.LLM_CACHE_SQLITE_ENABLED is on.

The store is its own llm_cache table in the ledger SQLite file — never a row
inside llm_calls — so the cache and the billable ledger stay separable.
"""

from __future__ import annotations

import json

import pytest

import config
import llm
from utils import cost_ledger as ledger
from utils.llm_cache import content_key


@pytest.fixture
def cache_env(tmp_path, monkeypatch):
    """Isolated ledger DB, one fake provider, content cache switched on."""
    monkeypatch.setenv("LLM_COST_DB", str(tmp_path / "llm_cost.db"))
    monkeypatch.setattr(llm.config, "LLM_CACHE_SQLITE_ENABLED", True)
    monkeypatch.setattr(llm, "LLM_CACHE_ENABLED", False)
    monkeypatch.setattr(llm.config, "LLM_PROVIDER", "groq")
    monkeypatch.setattr(llm, "LLM_PROVIDER_CHAIN", ["groq"])

    calls: list[str] = []

    def groq(prompt: str, max_tokens: int) -> str:
        calls.append(prompt)
        llm._capture_usage(
            "groq", "openai/gpt-oss-20b",
            prompt_tokens=100, completion_tokens=20,
        )
        return "answer"

    monkeypatch.setitem(llm._PROVIDERS, "groq", groq)
    return calls


class TestContentCache:
    def test_length_limited_reader_retains_complete_entries_without_caching(self, cache_env, monkeypatch):
        entry = {"claim_text": "There were 64 radio events.", "evidence_span": "64 radio events"}
        raw = '{"claims": [' + json.dumps(entry) + ', {"claim_text": "cut'

        def truncated(prompt, max_tokens):
            cache_env.append(prompt)
            llm._capture_usage("groq", "openai/gpt-oss-20b", 100, 1500, finish_reason="length")
            return raw

        monkeypatch.setitem(llm._PROVIDERS, "groq", truncated)
        for _ in range(2):
            assert json.loads(llm.call_llm("test", context="reader.Method")) == {"claims": [entry]}
        assert cache_env == ["test", "test"]
        assert llm.call_llm("other", context="planner") == raw

    def test_same_input_twice_makes_one_provider_call(self, cache_env):
        calls = cache_env
        with ledger.run_scope("cache-run"):
            first = llm.call_llm("Summarise paper A.", context="reader.Abstract")
            second = llm.call_llm("Summarise paper A.", context="reader.Abstract")

        assert first == second == "answer"
        assert calls == ["Summarise paper A."]

        totals = ledger.run_totals("cache-run")
        assert totals["calls"] == 2
        assert totals["cache_hits"] == 1

        hits = ledger.cache_hit_rows("cache-run")
        assert len(hits) == 1
        assert hits[0]["prompt_tokens"] == 100
        assert hits[0]["completion_tokens"] == 20
        assert float(hits[0]["cost_usd"] or 0) == 0.0

    def test_changed_input_is_a_miss(self, cache_env):
        calls = cache_env
        with ledger.run_scope("miss-run"):
            llm.call_llm("prompt one", context="reader.Abstract")
            llm.call_llm("prompt two", context="reader.Abstract")

        assert calls == ["prompt one", "prompt two"]
        assert ledger.run_totals("miss-run")["cache_hits"] == 0

    def test_template_version_bump_is_a_miss(self, cache_env):
        calls = cache_env
        with ledger.run_scope("version-run"):
            llm.call_llm("same prompt", context="reader.Abstract", template_version="v1")
            llm.call_llm("same prompt", context="reader.Abstract", template_version="v2")

        assert calls == ["same prompt", "same prompt"]
        assert ledger.run_totals("version-run")["cache_hits"] == 0

    def test_stage_is_part_of_the_key(self, cache_env):
        calls = cache_env
        with ledger.run_scope("stage-run"):
            llm.call_llm("same prompt", stage="extraction", template_version="v1")
            llm.call_llm("same prompt", stage="check_pair", template_version="v1")

        assert calls == ["same prompt", "same prompt"]
        assert ledger.run_totals("stage-run")["cache_hits"] == 0


def test_disabled_flag_means_no_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_COST_DB", str(tmp_path / "llm_cost.db"))
    monkeypatch.setattr(llm.config, "LLM_CACHE_SQLITE_ENABLED", False)
    monkeypatch.setattr(llm, "LLM_CACHE_ENABLED", False)
    monkeypatch.setattr(llm.config, "LLM_PROVIDER", "groq")
    monkeypatch.setattr(llm, "LLM_PROVIDER_CHAIN", ["groq"])

    calls: list[str] = []

    def groq(prompt: str, max_tokens: int) -> str:
        calls.append(prompt)
        llm._capture_usage("groq", "openai/gpt-oss-20b", prompt_tokens=100, completion_tokens=20)
        return "answer"

    monkeypatch.setitem(llm._PROVIDERS, "groq", groq)
    with ledger.run_scope("off-run"):
        llm.call_llm("same prompt", context="reader.Abstract")
        llm.call_llm("same prompt", context="reader.Abstract")

    assert calls == ["same prompt", "same prompt"]
    assert ledger.run_totals("off-run")["cache_hits"] == 0


def test_content_key_normalises_whitespace_and_covers_inputs():
    a = content_key("extraction", "m", "v1", "Hello   world\n")
    b = content_key("extraction", "m", "v1", " Hello world ")
    assert a == b
    assert a != content_key("check_pair", "m", "v1", "Hello world")
    assert a != content_key("extraction", "m2", "v1", "Hello world")
    assert a != content_key("extraction", "m", "v2", "Hello world")


def test_flag_defaults_off():
    assert config.LLM_CACHE_SQLITE_ENABLED is False
