import json
from pathlib import Path
from snowflake_cost.config import load_config
from snowflake_cost.governance import run, sizing_findings, rbac_findings

ROOT = Path(__file__).resolve().parents[1]
CFG = load_config(ROOT / "config/governance.json")
HIST = json.loads((ROOT / "examples/query_history.json").read_text())
GRANTS = json.loads((ROOT / "examples/grants.json").read_text())

def test_undersized_ml_warehouse_steps_up():
    f = [x for x in sizing_findings(CFG, HIST) if x["target"] == "ML_WH"]
    assert f and "Medium" in f[0]["message"]

def test_oversized_bi_warehouse_steps_down():
    f = [x for x in sizing_findings(CFG, HIST) if x["target"] == "BI_WH"]
    assert f and "Large" in f[0]["message"]

def test_well_governed_etl_has_no_sizing_finding():
    assert [x for x in sizing_findings(CFG, HIST) if x["target"] == "ETL_WH"] == []

def test_missing_monitor_is_high():
    r = run(CFG, HIST, GRANTS)
    f = [x for x in r["findings"] if x["check"] == "resource_monitor" and x["target"] == "ADHOC_WH"]
    assert f and f[0]["severity"] == "high"

def test_no_auto_suspend_is_high():
    r = run(CFG, HIST, GRANTS)
    assert any(x["check"] == "auto_suspend" and x["severity"] == "high" for x in r["findings"])

def test_broad_grant_flagged_admin_exempt():
    f = rbac_findings(GRANTS)
    assert [x["target"] for x in f] == ["ANALYST"]

def test_monitor_quota_over_limit_flagged():
    r = run(CFG, HIST, GRANTS)
    assert any(x["target"] == "BI_WH" and x["check"] == "resource_monitor" for x in r["findings"])

def test_cost_rollup_by_team():
    r = run(CFG, HIST, GRANTS)
    assert r["summary"]["total_credits"] == 5000.0
    assert r["summary"]["credits_by_team"]["analytics"] == 3070.0

def test_report_counts():
    r = run(CFG, HIST, GRANTS)
    assert r["summary"]["high"] >= 3 and r["summary"]["warehouses"] == 5
