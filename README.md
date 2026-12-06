# Snowflake Cost Governance

Governance for a cloud data warehouse, built from production warehouse
administration practice: sizing warehouses to the work they actually run,
suspending them when idle, bounding spend with resource monitors, and
keeping access least-privilege with role-based access control, so cost
surprises are caught by policy before they become invoices.

Everything runs locally on the standard library against synthetic query
history. The SQL under `sql/` shows the warehouse-side statements the
same policies map to.

## Pipeline at a glance

```
query history + warehouse config -> policy checks -> sizing advice
                                  -> budget / RBAC findings -> report (JSON, exit code)
```

## What it does

- **Warehouse sizing advice** - classifies each warehouse from its queued
  and spilled query share and recommends a size step up, a step down, or
  no change, with the evidence kept on the finding.
- **Auto-suspend / resume policy** - flags warehouses with no auto-suspend,
  a suspend delay above the policy cap, or auto-resume disabled.
- **Resource monitors** - checks every warehouse is covered by a monitor
  with a credit quota and a suspend action at or below the policy limit.
- **Cost attribution** - rolls synthetic credit use up by warehouse and
  by team tag, and flags any warehouse over its share of total spend.
- **RBAC review** - flags overly broad grants (ownership or all-privileges
  outside admin roles) in a synthetic grants extract.
- **Report + gate** - writes a JSON report and exits non-zero when any
  high-severity finding fires, so it can gate a change in CI.

## Quick start

```bash
pip install -e .
python -m snowflake_cost --config config/governance.json --history examples/query_history.json --grants examples/grants.json
pytest -q
```

The sample data has five warehouses: one oversized and idle, one
undersized with heavy queueing, one missing a resource monitor, one
well governed, and one with a broad grant against it.

## Layout

```
config/governance.json        policy thresholds, size ladder, budgets
examples/query_history.json   synthetic per-warehouse query aggregates
examples/grants.json          synthetic RBAC grants extract
sql/                          warehouse, monitor and RBAC statements
src/snowflake_cost/
  config.py                   typed config loading
  governance.py               sizing, suspend, monitor, cost and RBAC checks
  cli.py                      command-line entry point
tests/                        pytest suite
docs/design.md                policy model and severity rules
```

## Design choices

- **Policy as config.** Thresholds live in one JSON file, so a team can
  tighten a budget without touching code.
- **Evidence on every finding.** Each finding carries the measured value
  and the policy limit, so a recommendation can be defended in review.
- **Advice, not automation.** The tool recommends size and suspend
  changes; a human applies them. Cost changes are easy to get wrong
  in the expensive direction.

Synthetic data only. No real datasets, credentials, or proprietary code.
