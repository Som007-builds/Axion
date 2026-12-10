"""Request coalescing for check_pair (Step 2, lever 3).

Fixtures only: no live LLM, Neo4j, or Chroma call is made. The real
``check_pair`` runs against a patched provider dict, so the ledger rows these
tests inspect are produced by the production ``call_llm`` path. Groq/Gemini
take one prompt per call, so this lever is concurrency: it cuts wall-clock,
not tokens.
"""
import threading
import time
from unittest.mock import patch

import pytest

import config
import llm
from scripts.v2_cost_pass import PassState, ProviderExhausted, stage_check_pair
from utils import cost_ledger as ledger


VERDICT = (
    '{"same_phenomenon": true, "comparable_measurement": true, '
    '"opposite_outcome": true, "relationship": "CONTRADICTS", '
    '"confidence": 0.95, "explanation": "fixture contradiction"}'
)
UNRELATED = (
    '{"same_phenomenon": false, "comparable_measurement": false, '
    '"opposite_outcome": false, "relationship": "UNRELATED", '
    '"confidence": 0.9, "explanation": "fixture unrelated"}'
)


@pytest.fixture()
def ledger_db(tmp_path, monkeypatch):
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


def _neighbour(claim, distance=0.10):
    return {
        "doc_id": f"claim_{claim['id']}",
        "text": claim["text"],
        "metadata": {
            "arxiv_id": claim["arxiv_id"],
            "section": claim["section"],
        },
        "distance": distance,
    }


def _ring(n):
    """n claims whose k-th claim retrieves the (k+1)-th: exactly n pairs."""
    claims = [_claim(f"4:aa:{i}", f"2301.{i:05d}", f"Claim text {i}")
              for i in range(n)]
    by_text = {
        claim["text"]: [_neighbour(claims[(i + 1) % n])]
        for i, claim in enumerate(claims)
    }
    return claims, by_text


def _pair_item_key(pair_key) -> str:
    return "pair::" + "::".join(pair_key)


def _provider_factory(fail_when=None, delay=0.02, response_for=None):
    """Instrumented provider: counts in-flight calls, never leaves the process."""
    lock = threading.Lock()
    observed = {"in_flight": 0, "max_in_flight": 0, "calls": 0}

    def provider(prompt, max_tokens):
        with lock:
            observed["in_flight"] += 1
            observed["calls"] += 1
            observed["max_in_flight"] = max(
                observed["max_in_flight"], observed["in_flight"]
            )
        try:
            time.sleep(delay)
            if fail_when is not None and fail_when(prompt):
                raise RuntimeError("fixture provider boom")
            llm._capture_usage(
                "groq",
                config.GROQ_MODEL,
                prompt_tokens=11,
                completion_tokens=7,
            )
            return response_for(prompt) if response_for else VERDICT
        finally:
            with lock:
                observed["in_flight"] -= 1

    return provider, observed


def _run_stage(monkeypatch, ledger_db, run_id, claims, by_text, provider,
               cap, patch_cooldown=False):
    monkeypatch.setattr(config, "LLM_PROVIDER", "groq")
    monkeypatch.setattr(config, "LLM_PROVIDER_CHAIN", ["groq"])
    monkeypatch.setattr(config, "LLM_CACHE_ENABLED", False)
    monkeypatch.setattr(config, "LLM_CACHE_SQLITE_ENABLED", False)
    # llm.py imported the chain and cache flags by value: patch its globals.
    monkeypatch.setattr(llm, "LLM_PROVIDER_CHAIN", ["groq"])
    monkeypatch.setattr(llm, "LLM_CACHE_ENABLED", False)
    monkeypatch.setattr(llm, "_PROVIDERS", {"groq": provider})
    if patch_cooldown:
        # The provider-wide cooldown is exercised by the quota-guard test;
        # disabling it here keeps a single pair's exhausted ladder isolated,
        # which is what stage-level failure isolation is about.
        monkeypatch.setattr(llm, "_start_cooldown", lambda *a, **k: None)
    llm.reset_cooldowns()

    def fake_find(text, n_results=8):
        return list(by_text.get(text, []))

    with patch("embeddings.store.find_similar_claims", side_effect=fake_find), \
         patch("graph.neo4j_queries.get_all_claims", return_value=claims):
        with ledger.run_scope(run_id):
            state = PassState()
            stage_check_pair(run_id, state, concurrency=cap)
    return state


def _rows(ledger_db, run_id):
    conn = ledger._connect(ledger_db)
    try:
        rows = conn.execute(
            "SELECT * FROM llm_calls WHERE run_id = ? AND stage = 'check_pair' "
            "ORDER BY id",
            (run_id,),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


class TestSequentialDefault:
    def test_cap_one_writes_pair_identity_and_verdict_without_batch_identity(
            self, ledger_db, monkeypatch, capsys):
        monkeypatch.setattr(config, "CHECK_PAIR_CONCURRENCY", 1)
        claims, by_text = _ring(4)
        provider, observed = _provider_factory()
        state = _run_stage(monkeypatch, ledger_db, "run-seq", claims, by_text,
                           provider, None)

        assert state.pairs_retrieved == 4
        assert state.pairs_gated == 4
        assert state.pairs_resolved == 4
        assert state.pairs_same_paper == 0
        assert state.pairs_judged == 4
        assert state.pairs_failed == 0
        assert state.pairs_flagged == 4
        assert observed["max_in_flight"] == 1

        rows = _rows(ledger_db, "run-seq")
        assert len(rows) == 4
        assert all(row["batch_id"] is None for row in rows)
        assert all(row["ok"] == 1 for row in rows)
        expected = {
            _pair_item_key(tuple(sorted([
                claims[i]["id"], claims[(i + 1) % 4]["id"]
            ])))
            for i in range(4)
        }
        assert {row["item_id"] for row in rows} == expected
        assert all(row["verdict"] == "CONTRADICTS" for row in rows)
        out = capsys.readouterr().out
        assert "judged=4 failed=0 flagged=4" in out


class TestCoalescedRun:
    def test_one_ledger_row_per_pair_under_one_shared_batch(
            self, ledger_db, monkeypatch):
        claims, by_text = _ring(5)
        provider, observed = _provider_factory()
        state = _run_stage(monkeypatch, ledger_db, "run-batch", claims,
                           by_text, provider, 4)

        assert state.pairs_judged == 5
        assert state.pairs_failed == 0
        assert state.pairs_flagged == 5
        assert observed["max_in_flight"] <= 4

        rows = _rows(ledger_db, "run-batch")
        assert len(rows) == 5
        assert all(row["ok"] == 1 for row in rows)
        batch_ids = {row["batch_id"] for row in rows}
        assert len(batch_ids) == 1
        assert None not in batch_ids

        expected = {
            _pair_item_key(tuple(sorted([claims[i]["id"], claims[(i + 1) % 5]["id"]])))
            for i in range(5)
        }
        item_ids = [row["item_id"] for row in rows]
        assert len(item_ids) == len(set(item_ids)) == 5
        assert set(item_ids) == expected
        assert all(row["verdict"] == "CONTRADICTS" for row in rows)
        assert all(row["paper_id"] for row in rows)

    def test_cap_bounds_the_number_of_in_flight_calls(
            self, ledger_db, monkeypatch):
        claims, by_text = _ring(10)
        provider, observed = _provider_factory(delay=0.03)
        state = _run_stage(monkeypatch, ledger_db, "run-cap", claims,
                           by_text, provider, 3)

        assert state.pairs_judged == 10
        assert 1 < observed["max_in_flight"] <= 3
        assert len(_rows(ledger_db, "run-cap")) == 10

    def test_many_pairs_lose_and_duplicate_no_row(self, ledger_db, monkeypatch):
        claims, by_text = _ring(16)
        provider, observed = _provider_factory(delay=0.01)
        state = _run_stage(monkeypatch, ledger_db, "run-many", claims,
                           by_text, provider, 8)

        assert state.pairs_judged == 16
        rows = _rows(ledger_db, "run-many")
        assert len(rows) == 16
        item_ids = [row["item_id"] for row in rows]
        assert len(item_ids) == len(set(item_ids)) == 16
        assert len({row["batch_id"] for row in rows}) == 1
        assert observed["max_in_flight"] <= 8


class TestParityWithSequential:
    def test_concurrent_counts_and_verdicts_match_sequential(
            self, ledger_db, monkeypatch):
        claims, by_text = _ring(6)

        seq_provider, _ = _provider_factory(delay=0.0)
        seq_state = _run_stage(monkeypatch, ledger_db, "run-seq", claims,
                               by_text, seq_provider, 1)
        con_provider, _ = _provider_factory(delay=0.005)
        con_state = _run_stage(monkeypatch, ledger_db, "run-con", claims,
                               by_text, con_provider, 3)

        assert con_state.as_dict() == seq_state.as_dict()
        seq_rows = _rows(ledger_db, "run-seq")
        con_rows = _rows(ledger_db, "run-con")
        assert [row["ok"] for row in con_rows] == [row["ok"] for row in seq_rows]
        assert [row["verdict"] for row in con_rows] == [row["verdict"] for row in seq_rows]
        assert all(row["verdict"] == "CONTRADICTS" for row in seq_rows)
        assert {row["error"] for row in con_rows} == {None}
        assert all(row["batch_id"] is None for row in seq_rows)
        assert all(row["batch_id"] is not None for row in con_rows)


class TestVerdictReadback:
    @pytest.mark.parametrize("cap", [1, 4])
    def test_each_row_reads_back_as_pair_and_status(
            self, ledger_db, monkeypatch, cap):
        """A persisted row must decode to (pair identity, check_pair status).

        Covers the sequential and coalesced writers, including a None-returning
        UNRELATED and a JSON parse failure (both would otherwise be invisible).
        """
        claims, by_text = _ring(4)

        def response_for(prompt):
            if claims[0]["text"] in prompt and claims[1]["text"] in prompt:
                return UNRELATED
            if claims[1]["text"] in prompt and claims[2]["text"] in prompt:
                return "not JSON"
            return VERDICT

        provider, _ = _provider_factory(delay=0.0, response_for=response_for)
        state = _run_stage(monkeypatch, ledger_db, "run-readback", claims,
                           by_text, provider, cap)

        assert state.pairs_judged == 4
        assert state.pairs_failed == 0
        assert state.pairs_flagged == 2

        rows = _rows(ledger_db, "run-readback")
        assert len(rows) == 4
        assert all(row["item_id"] for row in rows)
        assert all(row["ok"] == 1 for row in rows)
        read_back = {row["item_id"]: row["verdict"] for row in rows}
        expected = {}
        for i, status in enumerate(
                ("UNRELATED", "PARSE_FAILURE", "CONTRADICTS", "CONTRADICTS")):
            pair = tuple(sorted([
                claims[i]["id"], claims[(i + 1) % 4]["id"]
            ]))
            expected[_pair_item_key(pair)] = status
        assert read_back == expected


class TestFailureIsolation:
    def test_one_failed_pair_does_not_stop_the_others(
            self, ledger_db, monkeypatch):
        claims, by_text = _ring(6)
        failing = frozenset({claims[2]["text"], claims[3]["text"]})
        provider, observed = _provider_factory(
            fail_when=lambda prompt: all(text in prompt for text in failing)
        )
        state = _run_stage(monkeypatch, ledger_db, "run-fail", claims,
                           by_text, provider, 3, patch_cooldown=True)

        assert state.pairs_judged == 5
        assert state.pairs_failed == 1
        assert state.pairs_flagged == 5
        assert state.pairs_gated == (state.pairs_same_paper + state.pairs_judged
                                     + state.pairs_failed)

        rows = _rows(ledger_db, "run-fail")
        assert len(rows) == state.pairs_judged + state.pairs_failed == 6
        failures = [row for row in rows if row["ok"] == 0]
        assert len(failures) == 1
        assert failures[0]["error"] and "boom" in failures[0]["error"]
        assert failures[0]["item_id"] == _pair_item_key(
            tuple(sorted([claims[2]["id"], claims[3]["id"]]))
        )
        assert len({row["batch_id"] for row in rows}) == 1


class TestQuotaGuard:
    def test_provider_wide_exhaustion_trips_the_run_stop(
            self, ledger_db, monkeypatch):
        claims, by_text = _ring(12)
        provider, observed = _provider_factory(
            fail_when=lambda prompt: True, delay=0.0
        )
        with pytest.raises(ProviderExhausted):
            _run_stage(monkeypatch, ledger_db, "run-stop", claims,
                       by_text, provider, 3)

        assert observed["max_in_flight"] <= 3
        assert observed["calls"] <= 3 * 3
        assert observed["calls"] < 12
        rows = _rows(ledger_db, "run-stop")
        assert len(rows) == observed["calls"]
        assert all(row["ok"] == 0 for row in rows)
        assert len({row["batch_id"] for row in rows}) == 1
