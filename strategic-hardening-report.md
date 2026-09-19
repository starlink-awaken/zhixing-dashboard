# Strategic hardening report

Status: `READY`

## Scope

This bounded change hardens persisted strategic history and portfolio projection. It does not run a production refresh or server, mutate Workspace/Git/SSOT/memory, or change any other probe.

## Findings resolved

- Persisted history now receives whole-artifact semantic validation before retention or report processing. Every point must use the expected schema, a timezone-bearing timestamp, timestamp-derived Shanghai hour/day/ISO-week identities, a metrics mapping, string metric IDs, and mapping-valued metric records.
- A malformed point raises into `publish_strategy_artifacts`' existing degraded-publication path. The original history bytes are not overwritten; report history is `UNAVAILABLE`, publication is `DEGRADED`, and only the exception class is exposed.
- Valid hourly behavior is unchanged: the latest observation wins within an hour, including out-of-order input, and the existing retention bound still applies.
- BET projection now treats scalar declarations as bounded strings (with the existing credential redaction), constrains dependencies to bounded string references, and allowlists `portfolio_binding` and `retro` nested fields. `accepted_specifications`, completion axes, evidence references, and recursive traversal are type/budget bounded.
- Nonterminal BET rows now reuse `project_bet`; they no longer use a separate raw top-field copy.
- Vision, objective/KR, campaign, and milestone projection now uses bounded allowlists. Unknown nested fields are discarded; unexpected numeric values become `null`; current contract fields such as statements, refs, baseline/target, evidence refs, required flags, and exit gates remain available.

## TDD evidence

RED command:

```text
python3 -m unittest -v \
  test_strategy_reports.ReportsTests.test_corrupt_history_timestamp_is_rejected_not_dropped \
  test_strategy_reports.ReportsTests.test_corrupt_history_metric_mapping_and_period_identity_are_rejected \
  test_strategy_reports.ReportsTests.test_corrupt_history_metric_entry_is_rejected_before_change_processing \
  test_refresh.RefreshTests.test_bet_projection_sanitizes_nested_and_malformed_fields \
  test_refresh.RefreshTests.test_portfolio_nonterminal_uses_same_sanitized_projection \
  test_refresh.RefreshTests.test_semantically_invalid_history_is_preserved_without_raw_error_echo
```

Observed before implementation: exit 1, with malformed timestamps and period/metric shapes not rejected, list-valued metrics crashing `_changes`, nested projection data escaping, and nonterminal projection differing from the safe projector (`FAILED (failures=8, errors=2)`; subtests account for the expanded count).

Focused GREEN: the same six named regression tests passed (`Ran 6 tests ... OK`).

Full verification command:

```text
python3 -m unittest -v test_strategy_reports.py test_refresh.py
```

Observed after implementation: `Ran 39 tests in 0.036s` and `OK` (17 strategy-report tests and 22 refresh tests).

## Files changed

- `strategy_reports.py`
- `test_strategy_reports.py`
- `refresh.py` (portfolio/history publication boundary only)
- `test_refresh.py`
- `strategic-hardening-report.md`
