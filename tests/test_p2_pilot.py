"""Only local responses may be used here."""

import json
from unittest.mock import Mock

import pytest

from scripts import p2_pilot as pilot


def test_reserve_full_request_before_dispatch():
    assert pilot.reserve(0, 0) == 1_560_000
    assert pilot.reserve(10, 8_440_000) + 8_440_000 == pilot.CAP
    with pytest.raises(pilot.StopPilot, match="spend_limit"):
        pilot.reserve(10, 8_440_001)
    with pytest.raises(pilot.StopPilot, match="attempt_limit"):
        pilot.reserve(11, 0)


def test_ledger_uses_current_price_and_cached_discount():
    assert pilot.cost({"prompt_tokens": 1000, "completion_tokens": 100,
                       "prompt_tokens_details": {"cached_tokens": 200},
                       "total_tokens": 1100}) == 190000


@pytest.mark.parametrize("usage", [
    None, {}, {"prompt_tokens": 100}, {"prompt_tokens": 6001, "completion_tokens": 10},
    {"prompt_tokens": 3, "completion_tokens": 1501},
    {"prompt_tokens": 3, "completion_tokens": 1, "total_tokens": 6},
])
def test_unsafe_usage_fails_closed(usage):
    with pytest.raises(pilot.StopPilot):
        pilot.cost(usage)


def test_quota_stop_cannot_resume_or_overwrite(tmp_path):
    send = Mock(return_value=Mock(status_code=429))
    plan = [({"item_id": str(i)}, "test", 10, "", []) for i in range(11)]
    out = tmp_path / "run"
    with pytest.raises(pilot.StopPilot, match="quota_stop"):
        pilot.run(plan, send, out)
    with pytest.raises(FileExistsError):
        pilot.run(plan, send, out)
    send.assert_called_once()
    summary = json.loads((out / "summary.json").read_text())
    assert summary["attempts"] == 1 and summary["completed"] == 0
    assert summary["status"] == "quota_stop"


def test_missing_price_stops_before_network(monkeypatch, tmp_path):
    monkeypatch.setattr(pilot, "INPUT", 0)
    send = Mock()
    with pytest.raises(pilot.StopPilot, match="invalid_price"):
        pilot.run([({}, "", 1, "", [])] * 11, send, tmp_path / "run")
    send.assert_not_called()
