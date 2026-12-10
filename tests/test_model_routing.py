"""Model routing with measured escalation (Step 2, Lever 4).

Fixtures only: provider callers are stubbed, so nothing reaches a live LLM,
Neo4j, or Chroma. The tests exercise the real ``llm.call_llm`` path and inspect
the ledger rows it writes, plus the ``cost_report --escalations`` view.
"""
from __future__ import annotations

import copy
import json
import sqlite3

import pytest

import config
import llm
from agents.contradiction import (
    STATUS_PARSE_FAILURE,
    check_pair,
    escalation_trigger,
)
from scripts import cost_report
from utils import cost_ledger as ledger


VERDICT = json.dumps({
    "same_phenomenon": True,
    "comparable_measurement": True,
    "opposite_outcome": True,
    "relationship": "CONTRADICTS",
    "confidence": 0.95,
    "explanation": "fixture contradiction",
})
BAD = "not json at all"


@pytest.fixture()
def ledger_db(tmp_path, monkeypatch):
    """A fresh ledger file per test, with the router cooldowns cleared."""
    db = tmp_path / "llm_cost.db"
    monkeypatch.setenv("LLM_COST_DB", str(db))
    monkeypatch.setattr(ledger, "_initialised_paths", set())
    ledger.init_db(db, reseed=True)
    llm.reset_cooldowns()
    return db


def _claim(claim_id, arxiv_id, text):
    return {
        "id": claim_id,
        "arxiv_id": arxiv_id,
        "section": "Results",
        "text": text,
        "paper_title": f"Paper {arxiv_id}",
    }


def _pair():
    a = _claim("1", "2301.00001", "Claim A")
    b = _claim("2", "2302.00002", "Claim B")
    return a, b


def _rows(db, run_id, stage="check_pair"):
    conn = sqlite3.connect(str(db))
    conn.row_factory = sqlite3.Row
    try:
        if stage is None:
            rows = conn.execute(
                "SELECT * FROM llm_calls WHERE run_id = ? ORDER BY id",
                (run_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM llm_calls WHERE run_id = ? AND stage = ? "
                "ORDER BY id",
                (run_id, stage),
            ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def _provider(calls, name, response):
    """A stub provider that records its name and parks its usage."""
    def call(prompt, max_tokens):
        calls.append(name)
        llm._capture_usage(
            name,
            llm._MODELS[name],
            prompt_tokens=100,
            completion_tokens=20,
            cached_tokens=0,
        )
        return response

    return call


def _groq_lane():
    return f"groq:{config.GROQ_MODEL}"


def _gemini_lane():
    return f"gemini:{config.GEMINI_MODEL}"


def _claude_lane():
    return f"claude:{config.CLAUDE_MODEL}"


def _install(monkeypatch, providers):
    monkeypatch.setattr(llm, "_PROVIDERS", providers)
    # llm.py reads both cache flags as module globals imported from config
    monkeypatch.setattr(llm, "LLM_CACHE_ENABLED", False)
    monkeypatch.setattr(config, "LLM_CACHE_ENABLED", False)
    monkeypatch.setattr(config, "LLM_CACHE_SQLITE_ENABLED", False)
    llm.reset_cooldowns()


def _opt_in(monkeypatch, *, escalation=None, triggers=config.ESCALATION_TRIGGERS,
            fallback=()):
    """Replace the shipped table with an opt-in check_pair policy."""
    table = copy.deepcopy(config.DEFAULT_LLM_ROUTING)
    table["check_pair"].update({
        "primary": _groq_lane(),
        "fallback": tuple(fallback),
        "escalation": escalation,
        "triggers": tuple(triggers),
    })
    monkeypatch.setattr(config, "LLM_ROUTING", table)
    return table


class TestDefaultTable:
    def test_matches_todays_chain_and_configures_no_escalation(self):
        assert config.ROUTING_STAGES == ledger.STAGES
        assert config.LLM_ROUTING == config.DEFAULT_LLM_ROUTING
        for stage in ledger.STAGES:
            policy = config.LLM_ROUTING[stage]
            assert policy["primary"] == _groq_lane()
            assert policy["fallback"] == (_gemini_lane(),)
            assert policy["escalation"] is None
            assert policy["triggers"] == ()

    def test_fixture_run_reproduces_today_per_stage_with_zero_escalations(
            self, ledger_db, monkeypatch):
        calls = []
        _install(monkeypatch, {
            "groq": _provider(calls, "groq", "answer"),
            "gemini": _provider(calls, "gemini", "gemini answer"),
            "claude": _provider(calls, "claude", "claude answer"),
        })
        monkeypatch.setattr(llm, "LLM_PROVIDER_CHAIN",
                            list(config.LLM_PROVIDER_CHAIN))
        monkeypatch.setattr(config, "LLM_PROVIDER", config.LLM_PROVIDER)

        # The two stages that pass no context tag are identified from the
        # calling module, exactly as in production (utils.cost_ledger).
        caller = {"module": "agents.contradiction"}
        monkeypatch.setattr(llm, "_caller_module", lambda: caller["module"])

        # Feed each stage the context tag its production call site passes.
        contexts = {
            "extraction": "reader.extract_claims",
            "check_pair": (None, "agents.contradiction"),
            "gap_finder": "gap_finder.future_work",
            "planner": "planner",
            "reflector": "reflector",
            "synthesizer": "synthesizer",
            "temporal": "temporal.evolution",
            "experiment_recommender": (None, "agents.experiment_recommender"),
        }

        with ledger.run_scope("run-default"):
            for stage in ledger.STAGES:
                tag = contexts[stage]
                if isinstance(tag, tuple):
                    caller["module"] = tag[1]
                    tag = ""
                assert llm.call_llm("q", stage=stage, context=tag) == "answer"

        # Today's chain answers every stage on Groq; Gemini is never reached.
        assert calls == ["groq"] * len(ledger.STAGES)
        rows = _rows(ledger_db, "run-default", stage=None)
        assert len(rows) == len(ledger.STAGES)
        assert {row["stage"] for row in rows} == set(ledger.STAGES)
        assert {row["provider"] for row in rows} == {"groq"}
        assert all(row["parent_call_id"] is None for row in rows)
        assert all(row["escalation_reason"] is None for row in rows)


class TestEscalationTrigger:
    @pytest.mark.parametrize("raw,expected", [
        ("", config.ESCALATION_EMPTY_RESPONSE),
        ("   ", config.ESCALATION_EMPTY_RESPONSE),
        (BAD, config.ESCALATION_UNPARSEABLE_OUTPUT),
        ('{"same_phenomenon": true}', config.ESCALATION_SCHEMA_VIOLATION),
        ('{"relationship": "MAYBE"}', config.ESCALATION_SCHEMA_VIOLATION),
        (json.dumps({"relationship": "CONTRADICTS", "confidence": 1.0}),
         config.ESCALATION_SCHEMA_VIOLATION),
        (json.dumps({"relationship": "UNRELATED"}), None),
        (VERDICT, None),
    ])
    def test_deterministic_signals_only(self, raw, expected):
        assert escalation_trigger(raw) == expected


class TestEscalationMechanics:
    def test_parse_failure_retries_once_with_parent_and_reason(
            self, ledger_db, monkeypatch):
        calls = []
        _install(monkeypatch, {
            "groq": _provider(calls, "groq", BAD),
            "claude": _provider(calls, "claude", VERDICT),
        })
        _opt_in(monkeypatch, escalation=_claude_lane())
        a, b = _pair()

        with ledger.run_scope("run-escalated"):
            result = check_pair(a, b)

        assert result["relationship"] == "CONTRADICTS"
        assert calls == ["groq", "claude"]
        rows = _rows(ledger_db, "run-escalated")
        assert len(rows) == 2
        primary, escalated = rows
        assert primary["provider"] == "groq"
        assert primary["ok"] == 1
        assert primary["parent_call_id"] is None
        assert primary["escalation_reason"] is None
        assert escalated["provider"] == "claude"
        assert escalated["ok"] == 1
        assert escalated["parent_call_id"] == primary["id"]
        assert escalated["escalation_reason"] == (
            config.ESCALATION_UNPARSEABLE_OUTPUT
        )

    def test_clean_primary_response_writes_no_extra_row(
            self, ledger_db, monkeypatch):
        calls = []
        _install(monkeypatch, {
            "groq": _provider(calls, "groq", VERDICT),
            "claude": _provider(calls, "claude", VERDICT),
        })
        _opt_in(monkeypatch, escalation=_claude_lane())
        a, b = _pair()

        with ledger.run_scope("run-clean"):
            result = check_pair(a, b)

        assert result["relationship"] == "CONTRADICTS"
        assert calls == ["groq"]
        rows = _rows(ledger_db, "run-clean")
        assert len(rows) == 1
        assert rows[0]["parent_call_id"] is None
        assert rows[0]["escalation_reason"] is None

    def test_second_trigger_failure_does_not_escalate_again(
            self, ledger_db, monkeypatch):
        calls = []
        _install(monkeypatch, {
            "groq": _provider(calls, "groq", BAD),
            "claude": _provider(calls, "claude", BAD),
        })
        _opt_in(monkeypatch, escalation=_claude_lane())
        a, b = _pair()
        diag = {}

        with ledger.run_scope("run-twice"):
            assert check_pair(a, b, diagnostics=diag) is None

        assert diag["status"] == STATUS_PARSE_FAILURE
        assert calls == ["groq", "claude"]
        rows = _rows(ledger_db, "run-twice")
        assert len(rows) == 2
        assert rows[1]["parent_call_id"] == rows[0]["id"]
        assert rows[1]["escalation_reason"] == (
            config.ESCALATION_UNPARSEABLE_OUTPUT
        )

    def test_stage_without_escalation_configured_behaves_as_today(
            self, ledger_db, monkeypatch):
        calls = []
        _install(monkeypatch, {
            "groq": _provider(calls, "groq", BAD),
            "claude": _provider(calls, "claude", VERDICT),
        })
        # Opt in to routing overall (the table differs from the default) but
        # leave check_pair with no escalation lane.
        _opt_in(monkeypatch, escalation=None)
        a, b = _pair()
        diag = {}

        with ledger.run_scope("run-no-lane"):
            assert check_pair(a, b, diagnostics=diag) is None

        assert diag["status"] == STATUS_PARSE_FAILURE
        assert calls == ["groq"]
        rows = _rows(ledger_db, "run-no-lane")
        assert len(rows) == 1
        assert rows[0]["escalation_reason"] is None

    def test_trigger_not_listed_for_the_stage_does_not_escalate(
            self, ledger_db, monkeypatch):
        calls = []
        _install(monkeypatch, {
            "groq": _provider(calls, "groq", BAD),
            "claude": _provider(calls, "claude", VERDICT),
        })
        _opt_in(monkeypatch, escalation=_claude_lane(),
                triggers=(config.ESCALATION_SCHEMA_VIOLATION,))
        a, b = _pair()

        with ledger.run_scope("run-unlisted"):
            assert check_pair(a, b) is None

        assert calls == ["groq"]
        assert len(_rows(ledger_db, "run-unlisted")) == 1

    def test_schema_violation_escalates_with_its_own_reason(
            self, ledger_db, monkeypatch):
        calls = []
        bad_schema = json.dumps({"relationship": "CONTRADICTS",
                                 "confidence": 1.0})
        _install(monkeypatch, {
            "groq": _provider(calls, "groq", bad_schema),
            "claude": _provider(calls, "claude", VERDICT),
        })
        _opt_in(monkeypatch, escalation=_claude_lane())
        a, b = _pair()

        with ledger.run_scope("run-schema"):
            assert check_pair(a, b)["relationship"] == "CONTRADICTS"

        rows = _rows(ledger_db, "run-schema")
        assert rows[1]["escalation_reason"] == config.ESCALATION_SCHEMA_VIOLATION

    def test_escalation_lane_model_must_match_provider_configuration(
            self, ledger_db, monkeypatch):
        calls = []
        _install(monkeypatch, {
            "groq": _provider(calls, "groq", BAD),
            "claude": _provider(calls, "claude", VERDICT),
        })
        table = _opt_in(monkeypatch, escalation="claude:not-the-configured-model")
        assert table["check_pair"]["escalation"] == "claude:not-the-configured-model"
        a, b = _pair()

        with ledger.run_scope("run-bad-lane"):
            with pytest.raises(ValueError, match="configured for"):
                check_pair(a, b)

        # The lane is validated before any provider is billed, so the bad
        # config cannot quietly record a transport failure against Groq.
        assert calls == []
        assert _rows(ledger_db, "run-bad-lane") == []


class TestEscalationReport:
    def _seed(self):
        with ledger.run_scope("run-e"):
            with ledger.paper_scope("p1"):
                primary = ledger.record_llm_call(
                    provider="groq", model=config.GROQ_MODEL,
                    usage={"prompt_tokens": 100, "completion_tokens": 10},
                    latency_ms=1.0, context="check_pair", ok=True,
                )
                ledger.record_llm_call(
                    provider="claude", model=config.CLAUDE_MODEL,
                    usage={"prompt_tokens": 120, "completion_tokens": 12},
                    latency_ms=2.0, context="check_pair", ok=True,
                    parent_call_id=primary,
                    escalation_reason=config.ESCALATION_UNPARSEABLE_OUTPUT,
                )
                ledger.record_llm_call(
                    provider="groq", model=config.GROQ_MODEL,
                    usage={"prompt_tokens": 100, "completion_tokens": 10},
                    latency_ms=1.0, context="check_pair", ok=True,
                )
                ledger.record_llm_call(
                    provider="groq", model=config.GROQ_MODEL,
                    usage={"prompt_tokens": 100, "completion_tokens": 10},
                    latency_ms=0.0, context="check_pair", ok=True,
                    cache_hit=True,
                )
                ledger.record_llm_call(
                    provider="claude", model=config.CLAUDE_MODEL,
                    usage=None, latency_ms=3.0, context="check_pair", ok=False,
                    parent_call_id=primary,
                    escalation_reason=config.ESCALATION_SCHEMA_VIOLATION,
                    error="fixture escalation failure",
                )

    def test_ledger_reports_per_stage_e_without_cache_hits(self, ledger_db):
        self._seed()
        rows = ledger.escalations("run-e")
        check = next(row for row in rows if row["stage"] == "check_pair")
        assert check["calls"] == 5
        assert check["cache_hits"] == 1
        assert check["primary_calls"] == 2
        assert check["model_escalations"] == 1
        assert check["escalation_failures"] == 1
        assert check["e"] == pytest.approx(0.5)

    def test_report_prints_e_and_calls_gemini_last_resort(
            self, ledger_db, capsys):
        self._seed()
        assert cost_report.cmd_escalations("run-e") == 0
        out = capsys.readouterr().out
        assert "50.00%" in out
        assert "LAST-RESORT" in out
        assert "cache hits are excluded" in out


