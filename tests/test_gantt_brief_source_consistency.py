"""Source identity and actual-date counterexamples, without host probes."""
import copy
import hashlib
from datetime import date, datetime, timezone
from pathlib import Path
import sys

import pytest
import yaml
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import refresh
from collectors.portfolio import PortfolioCollector
from orchestrator import RefreshOrchestrator

STAMP = "2026-01-01T00:00:00Z"


def portfolio(records=None):
    raw = b"meta: {total_bets: 2}\nbets: []\n"
    return {"actual": len(records or []), "bet_records": records or [], "sha": "a"*40,
        "ledger_sha256": hashlib.sha256(raw).hexdigest(), "observed_at": STAMP,
        "state": "OBSERVED", "source": "github://fixed/object"}


def test_yaml_dates_and_safe_management_fields_survive_collector(monkeypatch):
    raw = b"""meta: {total_bets: 9}
bets:
- id: BET-A
  track: T16-DRIFT-GUARD
  status: pending
  started_at: 2026-01-01
  done_at: 2026-01-02T03:04:05Z
  owner: owner-a
  depends_on: []
  done_when: [private criteria]
  verify: [private command]
  portfolio_binding: {campaign_ref: C, kr_refs: [KR], objective_refs: [O]}
objectives:
- id: O
  key_results: [{id: KR, baseline: {value: 0}, target: {operator: '>=', value: 1}, status: proven}]
milestones:
- {id: M, required_bets: [BET-A], required_krs: [KR]}
"""
    source = portfolio(); source.pop("actual"); source.pop("bet_records")
    monkeypatch.setattr("collectors.portfolio.read_portfolio_source", lambda: (raw, yaml.safe_load(raw), source))
    result = PortfolioCollector().collect()
    record = result["bet_records"][0]
    assert record["started_at"] == "2026-01-01" and record["done_at"] == "2026-01-02T03:04:05+00:00"
    assert record["owner"] == "owner-a" and record["depends_on_declared"] is True
    assert record["depends_on"] == [] and record["done_when_count"] == record["verify_count"] == 1
    assert "private command" not in str(result) and "private criteria" not in str(result)
    assert result["objectives"][0]["key_results"][0]["target"]["value"] == 1
    assert result["milestones"][0]["required_bets"] == ["BET-A"]


def test_unknown_dates_and_exact_track_do_not_invent_owner_gate_or_dependency():
    record = refresh.project_bet({"id": "BET-T16", "track": "T16-DRIFT-GUARD", "status": "pending"})
    result = refresh.generate_dynamic_gantt(portfolio([record]))
    assert result["total"] == 1 and result["current_as_of"] == STAMP
    lane = result["first_100_days"]["lanes"][0]; item = lane["items"][0]
    assert lane["lane_id"] == "T16-DRIFT-GUARD"
    assert result["first_100_days"]["window"] == {"start": None, "end": None}
    assert item["start"] is item["end"] is item["owner"] is item["depends_on"] is None
    assert item["depends_on_declared"] is False and "未核验" in item["readiness_gate"]


@pytest.mark.parametrize("dates,error", [({"started_at": "2026-13-01"}, "invalid_started_at"),
    ({"started_at": "2026-01-05", "done_at": "2026-01-02"}, "reversed_actual_dates")])
def test_invalid_and_reversed_dates_are_diagnosed_without_swapping(dates, error):
    record = refresh.project_bet({"id": "B", **dates})
    item = refresh.generate_dynamic_gantt(portfolio([record]))["first_100_days"]["lanes"][0]["items"][0]
    assert error in item["date_diagnostics"]
    if "done_at" in dates:
        assert item["start"] == dates["started_at"] and item["end"] == dates["done_at"]


@pytest.mark.parametrize("lane,status", [("REMOTE_MAIN", "OK"), ("BOUND_BASELINE", "PARTIAL")])
def test_actual_orchestrator_derives_gantt_and_keeps_source_clock(monkeypatch, lane, status):
    p = portfolio([refresh.project_bet({"id": "B", "status": "done", "done_at": date(2026, 1, 2)})])
    p.update(source_lane=lane, state="OBSERVED" if status == "OK" else "PARTIAL")
    monkeypatch.setattr(refresh, "publish_strategy_artifacts", lambda _: None)
    data = RefreshOrchestrator().merge_results({}, [("portfolio", p, None)])
    assert data["gantt"]["sha"] == p["sha"] and data["gantt"]["ledger_sha256"] == p["ledger_sha256"]
    assert data["gantt"]["current_as_of"] == data["source_states"]["gantt"]["observed_at"] == STAMP
    assert data["source_states"]["gantt"]["status"] == status
    assert data["generated_at"] != STAMP
    assert data["source_states"]["gantt"]["last_success_at"] == (STAMP if status == "OK" else None)


def test_source_failure_retains_previous_coherent_gantt_and_clock(monkeypatch):
    p = portfolio([refresh.project_bet({"id": "OLD"})])
    old = {"portfolio": p, "live_sources": {"portfolio": p}, "source_states": {"portfolio": {"status": "OK", "observed_at": STAMP}}}
    old["gantt"] = refresh.generate_dynamic_gantt(p)
    monkeypatch.setattr(refresh, "publish_strategy_artifacts", lambda _: None)
    data = RefreshOrchestrator().merge_results(old, [("portfolio", None, "timeout")])
    assert data["gantt"]["sha"] == p["sha"] and data["gantt"]["observed_at"] == STAMP
    assert data["source_states"]["gantt"]["status"] == "STALE_UNAVAILABLE"
    assert data["gantt"]["state"] == "STALE_UNAVAILABLE"
    assert data["gantt"]["first_100_days"] == old["gantt"]["first_100_days"]


@pytest.mark.parametrize("value", ["2026-01-01INVALID", "2026-01-01T99:99:99Z", "2026-01-01T00:00:00garbage"])
def test_complete_iso_value_is_required_not_only_valid_date_prefix(value):
    p = portfolio([refresh.project_bet({"id": "B", "started_at": value, "done_at": "2026-01-02"})])
    item = refresh.generate_dynamic_gantt(p)["first_100_days"]["lanes"][0]["items"][0]
    assert item["start"] is None and item["end"] == "2026-01-02"
    assert item["date_diagnostics"] == ["invalid_started_at"]
