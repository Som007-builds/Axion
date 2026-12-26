"""The transfer check must distinguish evidence presence from discovery."""

import pytest

from scripts.p2_transfer import PROBES, check_anchor, matches


@pytest.mark.parametrize("probe", PROBES)
def test_controls_bind_all_numbers_and_require_unique_text(probe):
    check_anchor(probe, "Before. " + probe.anchor.replace(" ", "\n") + " After.")
    with pytest.raises(ValueError, match="ambiguous"):
        check_anchor(probe, probe.anchor + " " + probe.anchor)
    with pytest.raises(ValueError, match="Missing"):
        check_anchor(probe, probe.anchor.replace(probe.values[0], "0"))


@pytest.mark.parametrize("probe", PROBES)
def test_hitting_the_correct_page_alone_is_insufficient(probe):
    fields = ({"outputs_per_run": int(probe.values[0])} if probe.kind == "sampling" else
              {"benchmark": "GSM8K", "baseline": probe.values[0], "comparison": probe.values[1]})
    row = {"arxiv_id": probe.pid, "page": probe.page, "kind": probe.kind,
           "fields": fields, "provenance": {"evidence_span": probe.anchor}}
    assert matches(probe, row)
    assert not matches(probe, {**row, "page": probe.page + 1})
    assert not matches(probe, {**row, "fields": {}})
    assert not matches(probe, {**row, "provenance": {"evidence_span": "Other result"}})
    if probe.kind == "accuracy":
        assert not matches(probe, {**row, "fields": {**fields, "benchmark": "SVAMP"}})
