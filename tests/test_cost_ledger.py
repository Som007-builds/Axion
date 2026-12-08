# tests/test_cost_ledger.py
"""
Cost ledger tests — schema, tiered pricing, recording, and the router hook.

All offline: a temporary SQLite file stands in for the ledger, and provider
callers are stubbed so nothing reaches a real API.
"""
from __future__ import annotations

import sqlite3

import pytest

import llm
from utils import cost_ledger as ledger
from utils import price_table_seed as seed


@pytest.fixture()
def ledger_db(tmp_path, monkeypatch):
    """A fresh ledger file per test, and a clean router cooldown state."""
    db = tmp_path / "llm_cost.db"
    monkeypatch.setenv("LLM_COST_DB", str(db))
    monkeypatch.setattr(ledger, "_initialised_paths", set())
    ledger.init_db(db, reseed=True)
    llm.reset_cooldowns()
    return db


def _rows(db):
    conn = sqlite3.connect(str(db))
    conn.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in conn.execute("SELECT * FROM llm_calls ORDER BY id")]
    finally:
        conn.close()


# ─── Price table ─────────────────────────────────────────────────────────────

class TestPriceTable:
    def test_seeded_rows_are_verified_with_source_and_date(self, ledger_db):
        rows = ledger.price_checked_dates(ledger_db)
        assert len(rows) == len(seed.PRICE_ROWS)
        for _provider, _model, checked, source in rows:
            assert checked == seed.CHECKED_DATE
            assert source.startswith("https://")

    def test_groq_price_matches_vendor_page(self, ledger_db):
        row = ledger.lookup_price("groq", "openai/gpt-oss-20b", 1000, ledger_db)
        assert row["tier"] == 1
        assert row["input_usd_per_mtok"] == pytest.approx(0.075)
        assert row["output_usd_per_mtok"] == pytest.approx(0.30)
        assert row["cached_input_usd_per_mtok"] == pytest.approx(0.037)

    def test_gemini_fallback_model_is_priced(self, ledger_db):
        """The configured fallback must never be invisible to the ledger."""
        import config

        row = ledger.lookup_price("gemini", config.GEMINI_MODEL, 500, ledger_db)
        assert row is not None
        assert row["input_usd_per_mtok"] == pytest.approx(0.75)
        assert row["output_usd_per_mtok"] == pytest.approx(3.75)

    def test_haiku_tier_is_chosen_by_prompt_length(self, ledger_db):
        low = ledger.lookup_price("claude", "claude-haiku-5-5", 99_999, ledger_db)
        boundary = ledger.lookup_price("claude", "claude-haiku-5-5", 100_000, ledger_db)
        high = ledger.lookup_price("claude", "claude-haiku-5-5", 100_001, ledger_db)
        assert low["tier"] == 1
        assert boundary["tier"] == 1          # 100K inclusive
        assert high["tier"] == 2              # never assume tier 1
        assert high["input_usd_per_mtok"] == pytest.approx(0.50)
        assert high["output_usd_per_mtok"] == pytest.approx(2.50)
        assert high["cached_input_usd_per_mtok"] == pytest.approx(0.05)

    def test_cost_uses_list_price_not_zero(self, ledger_db):
        """A free-tier provider still prices at list price."""
        row = ledger.lookup_price("groq", "openai/gpt-oss-20b", 1000, ledger_db)
        # 1M input + 1M output = $0.075 + $0.30
        assert ledger.compute_cost(row, 1_000_000, 1_000_000) == pytest.approx(0.375)

    def test_cached_tokens_are_discounted(self, ledger_db):
        row = ledger.lookup_price("groq", "openai/gpt-oss-20b", 1000, ledger_db)
        # 1M prompt of which 1M cached (0.037) + 0 output
        assert ledger.compute_cost(row, 1_000_000, 0, 1_000_000) == pytest.approx(0.037)

    def test_unknown_model_has_no_price(self, ledger_db):
        assert ledger.lookup_price("groq", "no-such-model", 10, ledger_db) is None


# ─── Stage / call-site mapping ───────────────────────────────────────────────

class TestStageMapping:
    @pytest.mark.parametrize("context,stage,site", [
        ("reader.Abstract", "extraction", "reader.extract"),
        ("reader.Conclusion", "extraction", "reader.extract"),
        ("gap_finder.future_work", "gap_finder", "gap_finder.future_work"),
        ("gap_finder.cluster", "gap_finder", "gap_finder.cluster"),
        ("planner", "planner", "planner"),
        ("reflector", "reflector", "reflector"),
        ("synthesizer", "synthesizer", "synthesizer"),
        ("temporal.evolution", "temporal", "temporal.evolution"),
        ("temporal.timeline", "temporal", "temporal.timeline"),
    ])
    def test_context_tags(self, context, stage, site):
        assert ledger.resolve_stage_call_site(context, None) == (stage, site)

    @pytest.mark.parametrize("module,stage", [
        ("agents.contradiction", "check_pair"),
        ("agents.experiment_recommender", "experiment_recommender"),
    ])
    def test_untagged_call_sites_resolve_by_module(self, module, stage):
        assert ledger.resolve_stage_call_site("", module)[0] == stage

    def test_all_eight_stages_are_represented(self):
        mapped = {
            ledger.resolve_stage_call_site(context, None)[0]
            for context in (
                "reader.Abstract", "gap_finder.cluster", "planner", "reflector",
                "synthesizer", "temporal.evolution",
            )
        } | {
            ledger.resolve_stage_call_site("", "agents.contradiction")[0],
            ledger.resolve_stage_call_site("", "agents.experiment_recommender")[0],
        }
        assert mapped == set(ledger.STAGES)


# ─── Recording ───────────────────────────────────────────────────────────────

class TestRecording:
    def test_row_carries_run_paper_tokens_and_cost(self, ledger_db):
        with ledger.run_scope("run-1"), ledger.paper_scope("2201.11903"):
            row_id = ledger.record_llm_call(
                provider="groq",
                model="openai/gpt-oss-20b",
                usage={"prompt_tokens": 1000, "completion_tokens": 200,
                       "cached_tokens": 0},
                latency_ms=123.4,
                context="reader.Abstract",
            )
        rows = _rows(ledger_db)
        assert len(rows) == 1 and row_id == rows[0]["id"]
        row = rows[0]
        assert row["run_id"] == "run-1"
        assert row["paper_id"] == "2201.11903"
        assert row["stage"] == "extraction"
        assert row["call_site"] == "reader.extract"
        assert row["provider"] == "groq"
        assert row["model"] == "openai/gpt-oss-20b"
        assert row["tier"] == 1
        assert row["prompt_tokens"] == 1000
        assert row["completion_tokens"] == 200
        assert row["cached_tokens"] == 0
        assert row["cost_usd"] == pytest.approx((1000 * 0.075 + 200 * 0.30) / 1e6)
        assert row["spend_usd"] is None          # real spend is not inferred
        assert row["ok"] == 1
        assert row["ts"].endswith("+00:00")

    def test_unpriced_call_is_null_not_zero(self, ledger_db):
        with ledger.run_scope("run-2"):
            ledger.record_llm_call(
                provider="groq",
                model="mystery-model",
                usage={"prompt_tokens": 10, "completion_tokens": 5},
                latency_ms=1.0,
                context="planner",
            )
        row = _rows(ledger_db)[0]
        assert row["cost_usd"] is None
        assert "price_missing" in row["error"]

    def test_failed_attempt_costs_nothing_and_links_parent(self, ledger_db):
        with ledger.run_scope("run-3"):
            first = ledger.record_llm_call(
                provider="groq", model="openai/gpt-oss-20b", usage=None,
                latency_ms=5.0, context="check_pair",
                caller_module="agents.contradiction", ok=False,
                error="rate limit after 5 attempts",
            )
            second = ledger.record_llm_call(
                provider="gemini", model="gemini-3.8-flash",
                usage={"prompt_tokens": 900, "completion_tokens": 100},
                latency_ms=800.0, context="check_pair",
                caller_module="agents.contradiction", parent_call_id=first,
            )
        rows = _rows(ledger_db)
        assert rows[0]["parent_call_id"] is None
        assert rows[0]["ok"] == 0
        assert rows[0]["cost_usd"] == 0.0
        assert rows[1]["parent_call_id"] == first
        assert rows[1]["stage"] == "check_pair"

    def test_indexes_exist(self, ledger_db):
        conn = sqlite3.connect(str(ledger_db))
        try:
            names = {
                r[0] for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'index'"
                )
            }
        finally:
            conn.close()
        assert "idx_llm_calls_run_stage" in names
        assert "idx_llm_calls_paper" in names

    def test_missing_columns_match_spec(self, ledger_db):
        conn = sqlite3.connect(str(ledger_db))
        try:
            cols = {r[1] for r in conn.execute("PRAGMA table_info(llm_calls)")}
        finally:
            conn.close()
        for required in (
            "id", "ts", "run_id", "request_id", "actor_id", "stage",
            "call_site", "provider", "model", "tier", "prompt_tokens",
            "completion_tokens", "cached_tokens", "cost_usd", "paper_id",
            "parent_call_id", "latency_ms", "ok", "error",
        ):
            assert required in cols


# ─── Router hook ─────────────────────────────────────────────────────────────

class TestRouterHook:
    def test_call_llm_writes_one_row(self, ledger_db, monkeypatch):
        def fake_groq(prompt, max_tokens):
            llm._capture_usage("groq", "openai/gpt-oss-20b",
                               prompt_tokens=1200, completion_tokens=300,
                               cached_tokens=0)
            return '{"ok": true}'

        monkeypatch.setattr(llm, "LLM_CACHE_ENABLED", False)
        monkeypatch.setattr(llm, "_PROVIDERS", {"groq": fake_groq})
        monkeypatch.setattr(llm.config, "LLM_PROVIDER", "groq")
        monkeypatch.setattr(llm, "LLM_PROVIDER_CHAIN", ["groq"])

        with ledger.run_scope("run-hook"), ledger.paper_scope("2401.00001"):
            out = llm.call_llm("hello", max_tokens=100, context="reader.Abstract")

        assert out == '{"ok": true}'
        rows = _rows(ledger_db)
        assert len(rows) == 1
        row = rows[0]
        assert row["run_id"] == "run-hook"
        assert row["paper_id"] == "2401.00001"
        assert row["stage"] == "extraction"
        assert row["provider"] == "groq"
        assert row["model"] == "openai/gpt-oss-20b"
        assert row["prompt_tokens"] == 1200
        assert row["completion_tokens"] == 300
        assert row["cost_usd"] > 0
        assert row["ok"] == 1
        assert row["latency_ms"] >= 0

    def test_fallback_row_references_the_failed_attempt(self, ledger_db, monkeypatch):
        def failing_groq(prompt, max_tokens):
            raise RuntimeError("invalid api key")

        def working_gemini(prompt, max_tokens):
            llm._capture_usage("gemini", "gemini-3.8-flash",
                               prompt_tokens=800, completion_tokens=100)
            return "gemini answer"

        monkeypatch.setattr(llm, "LLM_CACHE_ENABLED", False)
        monkeypatch.setattr(llm, "_PROVIDERS",
                            {"groq": failing_groq, "gemini": working_gemini})
        monkeypatch.setattr(llm.config, "LLM_PROVIDER", "groq")
        monkeypatch.setattr(llm, "LLM_PROVIDER_CHAIN", ["groq", "gemini"])

        with ledger.run_scope("run-fallback"):
            out = llm.call_llm("q", max_tokens=64, context="check_pair")

        assert out == "gemini answer"
        rows = _rows(ledger_db)
        assert [r["provider"] for r in rows] == ["groq", "gemini"]
        assert rows[0]["ok"] == 0
        assert rows[1]["parent_call_id"] == rows[0]["id"]
        esc = ledger.escalations("run-fallback", ledger_db)
        assert esc[0]["escalated"] == 1
        assert esc[0]["rate"] == pytest.approx(0.5)

    def test_ledger_failure_never_breaks_the_call(self, ledger_db, monkeypatch):
        def boom(**kwargs):
            raise RuntimeError("disk on fire")

        monkeypatch.setattr(llm, "LLM_CACHE_ENABLED", False)
        monkeypatch.setattr(llm, "_PROVIDERS", {"groq": lambda p, m: "answer"})
        monkeypatch.setattr(llm.config, "LLM_PROVIDER", "groq")
        monkeypatch.setattr(llm, "LLM_PROVIDER_CHAIN", ["groq"])
        monkeypatch.setattr(ledger, "record_llm_call", boom)

        assert llm.call_llm("q", max_tokens=10) == "answer"


# ─── Reporting ───────────────────────────────────────────────────────────────

class TestReporting:
    def _seed_run(self, ledger_db):
        with ledger.run_scope("run-r"):
            with ledger.paper_scope("2201.11903"):
                ledger.record_llm_call(
                    provider="groq", model="openai/gpt-oss-20b",
                    usage={"prompt_tokens": 1000, "completion_tokens": 100},
                    latency_ms=10.0, context="reader.Abstract")
                ledger.record_llm_call(
                    provider="groq", model="openai/gpt-oss-20b",
                    usage={"prompt_tokens": 2000, "completion_tokens": 100},
                    latency_ms=10.0, context="reader.Results")
            with ledger.paper_scope("2301.00002"):
                ledger.record_llm_call(
                    provider="groq", model="openai/gpt-oss-20b",
                    usage={"prompt_tokens": 3000, "completion_tokens": 100},
                    latency_ms=10.0, context="check_pair",
                    caller_module="agents.contradiction")
            with ledger.paper_scope(None):
                ledger.record_llm_call(
                    provider="groq", model="openai/gpt-oss-20b",
                    usage={"prompt_tokens": 4000, "completion_tokens": 100},
                    latency_ms=10.0, context="synthesizer")

    def test_by_stage(self, ledger_db):
        self._seed_run(ledger_db)
        rows = {r["stage"]: r for r in ledger.by_stage("run-r", ledger_db)}
        assert rows["extraction"]["calls"] == 2
        assert rows["extraction"]["prompt_tokens"] == 3000
        assert rows["check_pair"]["calls"] == 1
        assert rows["synthesizer"]["calls"] == 1
        assert rows["extraction"]["cost_usd"] > 0

    def test_by_paper_excludes_cross_paper_calls(self, ledger_db):
        self._seed_run(ledger_db)
        rows = {r["paper_id"]: r for r in ledger.by_paper("run-r", ledger_db)}
        assert rows["2201.11903"]["calls"] == 2
        assert rows["2301.00002"]["calls"] == 1
        assert rows[None]["calls"] == 1

    def test_by_model(self, ledger_db):
        self._seed_run(ledger_db)
        rows = ledger.by_model("run-r", ledger_db)
        assert rows[0]["provider"] == "groq"
        assert rows[0]["model"] == "openai/gpt-oss-20b"
        assert rows[0]["tier"] == 1
        assert rows[0]["calls"] == 4

    def test_run_totals(self, ledger_db):
        self._seed_run(ledger_db)
        totals = ledger.run_totals("run-r", ledger_db)
        assert totals["calls"] == 4
        assert totals["unpriced"] == 0
        assert totals["papers"] == 2

    def test_runs_are_isolated(self, ledger_db):
        self._seed_run(ledger_db)
        with ledger.run_scope("run-other"):
            ledger.record_llm_call(
                provider="groq", model="openai/gpt-oss-20b",
                usage={"prompt_tokens": 1, "completion_tokens": 1},
                latency_ms=1.0, context="planner")
        assert ledger.run_totals("run-r", ledger_db)["calls"] == 4
        assert ledger.run_totals("run-other", ledger_db)["calls"] == 1
        assert set(ledger.run_ids(ledger_db)) == {"run-r", "run-other"}


# ─── Coverage manifest ───────────────────────────────────────────────────────

class TestCoverageManifest:
    def test_eval_bypass_is_declared(self):
        sites = {e["call_site"] for e in ledger.COVERAGE_EXCLUSIONS}
        assert "eval.judge_ablation.call_provider" in sites

    def test_frozen_baseline_constants(self):
        assert ledger.BASELINE["papers"] == 52
        assert ledger.BASELINE["claims"] == 2451
        assert ledger.CORPUS_LINE == "52 papers / 2,451 claims"
