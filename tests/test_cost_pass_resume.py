# tests/test_cost_pass_resume.py
"""
Resume behaviour of the measured cost pass, stage by stage.

The experiment stage used to resume on the number of ledger rows, which
drifts as soon as a fallback chain adds a second row for one item. It now
resumes on the item identity: a contradiction is done only when one of its
rows is ok=1.
"""
from __future__ import annotations

import pytest

import llm
from utils import cost_ledger as ledger


@pytest.fixture()
def ledger_db(tmp_path, monkeypatch):
    """A fresh ledger file per test. Nothing here reaches a provider."""
    db = tmp_path / "llm_cost.db"
    monkeypatch.setenv("LLM_COST_DB", str(db))
    monkeypatch.setattr(ledger, "_initialised_paths", set())
    ledger.init_db(db, reseed=True)
    llm.reset_cooldowns()
    return db


def _design_row(ok: bool, *, item_id: str | None = None, parent: int | None = None) -> int:
    """One billable row, attributed the way the router attributes a design call."""
    return ledger.record_llm_call(
        provider="groq",
        model="openai/gpt-oss-20b",
        usage={"prompt_tokens": 120, "completion_tokens": 60},
        latency_ms=12.0,
        caller_module="agents.experiment_recommender",
        ok=ok,
        error=None if ok else "All LLM providers exhausted after retries.",
        parent_call_id=parent,
        item_id=item_id,
    )


def _rows(run_id: str) -> list[dict]:
    conn = ledger._connect()
    try:
        return [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM llm_calls WHERE run_id = ? ORDER BY id", (run_id,)
            )
        ]
    finally:
        conn.close()


def _run_stage(monkeypatch, run_id: str, contradictions: list[dict], attempts: list[str], failing: set[str]):
    import agents.experiment_recommender as recommender
    import graph.neo4j_queries as queries
    from scripts import v2_cost_pass as harness

    monkeypatch.setattr(queries, "get_contradictions", lambda: list(contradictions))

    def fake_design(contradiction):
        item = str(contradiction["id"])
        attempts.append(item)
        if item in failing:
            _design_row(False)  # inherits the stage's item scope
            raise RuntimeError("all providers exhausted")
        _design_row(True)
        return {"experiment": item}

    monkeypatch.setattr(recommender, "design_experiment", fake_design)
    with ledger.run_scope(run_id):
        harness.stage_experiment_recommender(run_id, harness.PassState())


class TestExperimentResume:
    def test_a_failed_contradiction_is_retried_and_a_designed_one_is_not_rebilled(
        self, ledger_db, monkeypatch
    ):
        run_id = "v2step1-resume-test"
        contradictions = [{"id": "c-A"}, {"id": "c-B"}, {"id": "c-C"}]
        attempts: list[str] = []
        failing = {"c-B"}

        _run_stage(monkeypatch, run_id, contradictions, attempts, failing)
        assert attempts == ["c-A", "c-B", "c-C"]

        rows = _rows(run_id)
        assert len(rows) == 3
        assert {r["item_id"] for r in rows} == {"c-A", "c-B", "c-C"}
        assert {r["item_id"] for r in rows if r["ok"] == 1} == {"c-A", "c-C"}

        # The provider recovers: only the contradiction without an ok row runs.
        attempts.clear()
        failing.clear()
        _run_stage(monkeypatch, run_id, contradictions, attempts, failing)

        assert attempts == ["c-B"], "a finished design must not be billed twice"
        rows = _rows(run_id)
        assert len(rows) == 4
        assert {r["item_id"] for r in rows if r["ok"] == 1} == {"c-A", "c-B", "c-C"}

        # Nothing is left: a third pass writes no row at all.
        attempts.clear()
        _run_stage(monkeypatch, run_id, contradictions, attempts, failing)

        assert attempts == []
        assert len(_rows(run_id)) == 4

    def test_a_successful_fallback_row_counts_as_done(self, ledger_db, monkeypatch):
        run_id = "v2step1-resume-chain-test"
        contradictions = [{"id": "c-A"}, {"id": "c-B"}]
        with ledger.run_scope(run_id):
            failed = _design_row(False, item_id="c-A")
            _design_row(True, item_id="c-A", parent=failed)  # the fallback that served it

        attempts: list[str] = []
        _run_stage(monkeypatch, run_id, contradictions, attempts, set())

        assert attempts == ["c-B"], "the chained success marks c-A done"
        assert {r["item_id"] for r in _rows(run_id) if r["ok"] == 1} == {"c-A", "c-B"}

    def test_resume_does_not_depend_on_row_count(self, ledger_db, monkeypatch):
        run_id = "v2step1-resume-count-test"
        contradictions = [{"id": f"c-{n}"} for n in range(4)]
        attempts: list[str] = []
        # c-0 succeeds, c-1 burns two failed rows (a fallback chain), c-2 never runs.
        with ledger.run_scope(run_id):
            _design_row(True, item_id="c-0")
            first = _design_row(False, item_id="c-1")
            _design_row(False, item_id="c-1", parent=first)

        _run_stage(monkeypatch, run_id, contradictions, attempts, set())

        assert attempts == ["c-1", "c-2", "c-3"], "row count would have skipped c-3"
