#!/usr/bin/env python
# scripts/cost_report.py
"""
cost_report — read the LLM cost ledger.

Every output carries three pieces of context so no number can travel alone:

* the ``run_id`` it was computed from (one full corpus pass = one run_id),
* the price-table ``checked_date`` for each provider/model that priced the run,
* the corpus line it was measured on (``52 papers / 2,451 claims``).

Usage
-----
    python scripts/cost_report.py --by stage
    python scripts/cost_report.py --by paper
    python scripts/cost_report.py --by model
    python scripts/cost_report.py --escalations
    python scripts/cost_report.py --runs            # list recorded runs

    # any view can target an explicit run instead of the latest one
    python scripts/cost_report.py --by stage --run-id 20261122T101500Z-full-1a2b3c

Costs are **list price** from the verified price table. A free-tier call still
shows a non-zero list-price cost; real spend is not stored in this table and is
never inferred.
"""

from __future__ import annotations

import argparse
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import config  # noqa: E402
from utils import cost_ledger as ledger  # noqa: E402


def _money(value: float | None) -> str:
    if value is None:
        return "n/a"
    if value == 0:
        return "$0.000000"
    if abs(value) < 0.01:
        return f"${value:.6f}"
    return f"${value:.4f}"


def _int(value: float | None) -> str:
    return f"{int(value or 0):,}"


def _header(title: str, run_id: str) -> None:
    print()
    print("=" * 78)
    print(f"AXION cost report - {title}")
    print(f"run_id : {run_id}")
    print(f"corpus : {ledger.CORPUS_LINE}   (frozen V1 baseline, restore-verified)")
    print("basis  : list price, per the verified price table")
    print("-" * 78)
    print("price table (checked dates):")
    for provider, model, tier, checked, source in ledger.price_rows_summary():
        print(f"  {provider:<7} {model:<22} tier {tier}  checked {checked}")
        print(f"          source: {source}")
    print("=" * 78)


def _footer(run_id: str, totals: dict) -> None:
    print("-" * 78)
    print(
        f"totals  : {_int(totals.get('calls'))} calls | "
        f"{_int(totals.get('prompt_tokens'))} in / "
        f"{_int(totals.get('completion_tokens'))} out tokens | "
        f"{_money(totals.get('cost_usd'))} list-price total"
    )
    print(
        f"quality : {_int(totals.get('failed_calls'))} failed call(s), "
        f"{_int(totals.get('unpriced'))} unpriced (cost_usd NULL), "
        f"{_int(totals.get('model_escalations'))} model escalation(s) "
        f"({_int(totals.get('escalated'))} chained attempt(s))"
    )
    if totals.get("unpriced"):
        print("  !! unpriced calls exist - their cost is NOT included above.")
    print(f"run_id  : {run_id}   (every figure above belongs to this run)")
    print("coverage: router only (llm.call_llm). Declared exclusions:")
    for exclusion in ledger.COVERAGE_EXCLUSIONS:
        print(f"  - {exclusion['call_site']} ({exclusion['count']} sites): "
              f"{exclusion['reason']}")
    print()


def _resolve_run(run_id: str | None) -> str | None:
    if run_id:
        return run_id
    return ledger.latest_run_id()


def cmd_stage(run_id: str | None) -> int:
    run = _resolve_run(run_id)
    if not run:
        print("No runs in the ledger yet.")
        return 1
    rows = ledger.by_stage(run)
    totals = ledger.run_totals(run)
    _header("cost by stage", run)
    if not rows:
        print(f"no rows for run_id {run}")
        return 1

    total_cost = sum(float(r["cost_usd"] or 0) for r in rows) or 0.0
    print(
        f"{'stage':<24}{'calls':>7}{'ok':>6}{'tok in':>12}{'tok out':>11}"
        f"{'cost':>13}{'share':>8}"
    )
    print("-" * 78)
    for row in rows:
        cost = float(row["cost_usd"] or 0)
        share = (100.0 * cost / total_cost) if total_cost else 0.0
        print(
            f"{row['stage']:<24}{_int(row['calls']):>7}{_int(row['ok_calls']):>6}"
            f"{_int(row['prompt_tokens']):>12}{_int(row['completion_tokens']):>11}"
            f"{_money(cost):>13}{share:>7.1f}%"
        )
    _footer(run, totals)
    return 0


def cmd_paper(run_id: str | None) -> int:
    run = _resolve_run(run_id)
    if not run:
        print("No runs in the ledger yet.")
        return 1
    rows = ledger.by_paper(run)
    totals = ledger.run_totals(run)
    _header("cost by paper", run)
    if not rows:
        print(f"no rows for run_id {run}")
        return 1

    papers = [r for r in rows if r["paper_id"]]
    unattributed = [r for r in rows if not r["paper_id"]]
    costs = [float(r["cost_usd"] or 0) for r in papers]

    print(
        f"{'paper (arXiv id)':<22}{'calls':>7}{'tok in':>12}{'tok out':>11}{'cost':>14}"
    )
    print("-" * 78)
    for row in papers:
        print(
            f"{row['paper_id']:<22}{_int(row['calls']):>7}"
            f"{_int(row['prompt_tokens']):>12}{_int(row['completion_tokens']):>11}"
            f"{_money(float(row['cost_usd'] or 0)):>14}"
        )
    for row in unattributed:
        print(
            f"{'(no paper_id)':<22}{_int(row['calls']):>7}"
            f"{_int(row['prompt_tokens']):>12}{_int(row['completion_tokens']):>11}"
            f"{_money(float(row['cost_usd'] or 0)):>14}"
        )

    print("-" * 78)
    if costs:
        print(f"papers with cost : {len(costs)}")
        print(f"mean cost/paper  : {_money(statistics.fmean(costs))}")
        print(f"median cost/paper: {_money(statistics.median(costs))}")
        print(f"max cost/paper   : {_money(max(costs))}")
        print(f"min cost/paper   : {_money(min(costs))}")
        print(
            "HEADLINE         : mean "
            f"{_money(statistics.fmean(costs))} / median "
            f"{_money(statistics.median(costs))} per paper "
            f"({ledger.CORPUS_LINE}) [run {run}]"
        )
    else:
        print("no per-paper rows (paper_id is NULL for every call)")
    if unattributed:
        non_paper_cost = sum(float(r["cost_usd"] or 0) for r in unattributed)
        print(
            f"non-paper calls  : {_int(sum(int(r['calls']) for r in unattributed))} "
            f"calls, {_money(non_paper_cost)} (Q&A / cross-paper stages)"
        )
    _footer(run, totals)
    return 0


def cmd_model(run_id: str | None) -> int:
    run = _resolve_run(run_id)
    if not run:
        print("No runs in the ledger yet.")
        return 1
    rows = ledger.by_model(run)
    totals = ledger.run_totals(run)
    _header("cost by provider / model / tier", run)
    if not rows:
        print(f"no rows for run_id {run}")
        return 1

    total_cost = sum(float(r["cost_usd"] or 0) for r in rows) or 0.0
    print(
        f"{'provider':<10}{'model':<24}{'tier':>5}{'calls':>7}{'tok in':>12}"
        f"{'tok out':>10}{'cost':>13}{'share':>8}"
    )
    print("-" * 78)
    for row in rows:
        cost = float(row["cost_usd"] or 0)
        share = (100.0 * cost / total_cost) if total_cost else 0.0
        print(
            f"{row['provider']:<10}{row['model']:<24}{int(row['tier']):>5}"
            f"{_int(row['calls']):>7}{_int(row['prompt_tokens']):>12}"
            f"{_int(row['completion_tokens']):>10}{_money(cost):>13}{share:>7.1f}%"
        )
    _footer(run, totals)
    return 0


def _routing_block() -> None:
    """Print the live routing table and name Gemini's role explicitly.

    The table is live config, not a per-run record: ledger rows show which
    provider actually answered, but not what policy was in force. Printing the
    table next to the measured rate keeps both in view. The shipped default
    keeps Gemini in the fallback slot, so the report labels it last-resort
    rather than silently presenting it as an equal lane.
    """
    table = getattr(config, "LLM_ROUTING", None) or {}
    default = getattr(config, "DEFAULT_LLM_ROUTING", None)
    stages = getattr(config, "ROUTING_STAGES", tuple(table))
    print("routing table (live config; a run opts in by replacing config.LLM_ROUTING):")
    print(f"  {'stage':<24}{'primary':<26}{'fallback (last-resort)':<26}"
          f"escalation / triggers")
    for stage in stages:
        policy = table.get(stage) or {}
        primary = str(policy.get("primary") or "-")
        fallback = ", ".join(
            str(lane) for lane in (policy.get("fallback") or ())
        ) or "-"
        escalation = str(policy.get("escalation") or "-")
        triggers = ",".join(policy.get("triggers") or ())
        if triggers:
            escalation = f"{escalation} [{triggers}]"
        print(f"  {stage:<24}{primary:<26}{fallback:<26}{escalation}")
    if default is not None and table == default:
        print("  default table: gemini is a LAST-RESORT fallback only, never an equal")
        print("  primary lane (Step 1 measured 39 calls / 2 ok at 20 req/day + 503s).")
    elif default is not None:
        print("  !! config.LLM_ROUTING is an opt-in table, not the shipped default.")
    print("-" * 78)


def cmd_escalations(run_id: str | None) -> int:
    run = _resolve_run(run_id)
    if not run:
        print("No runs in the ledger yet.")
        return 1
    rows = ledger.escalations(run)
    totals = ledger.run_totals(run)
    _header("escalation rate by stage", run)
    if not rows:
        print(f"no rows for run_id {run}")
        return 1

    _routing_block()
    print("e = model escalations / primary calls, from ledger rows.")
    print("    cache hits are excluded from both sides: a hit is not a billable")
    print("    primary call and trigger-failing responses are never cached.")
    print("-" * 78)
    print(f"{'stage':<24}{'primary':>9}{'escalated':>11}{'failed':>8}{'e':>9}")
    print("-" * 78)
    for row in rows:
        print(
            f"{row['stage']:<24}{_int(row['primary_calls']):>9}"
            f"{_int(row['model_escalations']):>11}"
            f"{_int(row['escalation_failures']):>8}{row['e'] * 100:>8.2f}%"
        )
    all_primary = sum(int(r["primary_calls"]) for r in rows)
    all_escalated = sum(int(r["model_escalations"]) for r in rows)
    all_failed = sum(int(r["escalation_failures"]) for r in rows)
    all_calls = sum(int(r["calls"]) for r in rows)
    chained = sum(int(r["escalated"]) for r in rows)
    overall = (all_escalated / all_primary) if all_primary else 0.0
    chained_rate = (chained / all_calls) if all_calls else 0.0
    print("-" * 78)
    print(
        f"{'ALL STAGES':<24}{_int(all_primary):>9}{_int(all_escalated):>11}"
        f"{_int(all_failed):>8}{overall * 100:>8.2f}%"
    )
    print(
        f"chained attempts (any parent_call_id): {_int(chained)} / "
        f"{_int(all_calls)} calls ({chained_rate * 100:.2f}%) - transport "
        f"fallbacks + model escalations"
    )
    _footer(run, totals)
    return 0


def cmd_runs(_: str | None) -> int:
    runs = ledger.run_ids()
    if not runs:
        print("No runs in the ledger yet.")
        return 1
    print("\nAXION cost ledger - recorded runs")
    print(f"corpus : {ledger.CORPUS_LINE}")
    print("-" * 78)
    for run in runs:
        totals = ledger.run_totals(run)
        print(
            f"{run:<48}{_int(totals.get('calls')):>7} calls  "
            f"{_money(totals.get('cost_usd'))}"
        )
    print()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="cost_report",
        description="Report LLM list-price cost from the AXION cost ledger.",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--by", choices=["stage", "paper", "model"],
                       help="group cost by stage, paper, or provider/model/tier")
    group.add_argument("--escalations", action="store_true",
                       help="escalation rate per stage")
    group.add_argument("--runs", action="store_true", help="list recorded runs")
    parser.add_argument("--run-id", default=None,
                        help="run to report on (default: the most recent run)")
    args = parser.parse_args(argv)

    if args.runs:
        return cmd_runs(args.run_id)
    if args.escalations:
        return cmd_escalations(args.run_id)
    if args.by == "stage":
        return cmd_stage(args.run_id)
    if args.by == "paper":
        return cmd_paper(args.run_id)
    if args.by == "model":
        return cmd_model(args.run_id)

    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
