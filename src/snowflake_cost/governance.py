from __future__ import annotations

def _finding(check, target, severity, measured, limit, message):
    return {"check": check, "target": target, "severity": severity,
            "measured": measured, "limit": limit, "message": message}

def sizing_findings(cfg, history):
    out, ladder = [], list(cfg.size_ladder)
    by_name = {h["warehouse"]: h for h in history}
    for wh in cfg.warehouses:
        h = by_name.get(wh["name"])
        if not h or h["queries"] == 0:
            continue
        queued = h["queued_queries"] / h["queries"]
        spill = h["spilled_queries"] / h["queries"]
        total_hours = h["active_hours"] + h["idle_hours"]
        util = h["active_hours"] / total_hours if total_hours else 0.0
        idx = ladder.index(wh["size"])
        if (queued > cfg.policy.max_queued_share or spill > cfg.policy.max_spill_share) and idx + 1 < len(ladder):
            out.append(_finding("sizing", wh["name"], "medium", round(max(queued, spill), 4),
                                cfg.policy.max_queued_share,
                                f"queueing/spill high; step up to {ladder[idx+1]}"))
        elif util < cfg.policy.min_utilisation and queued <= cfg.policy.max_queued_share and idx > 0:
            out.append(_finding("sizing", wh["name"], "medium", round(util, 4),
                                cfg.policy.min_utilisation,
                                f"utilisation low; step down to {ladder[idx-1]}"))
    return out

def suspend_findings(cfg):
    out = []
    for wh in cfg.warehouses:
        if wh["auto_suspend"] is None:
            out.append(_finding("auto_suspend", wh["name"], "high", None,
                                cfg.policy.max_suspend_seconds, "no auto-suspend set"))
        elif wh["auto_suspend"] > cfg.policy.max_suspend_seconds:
            out.append(_finding("auto_suspend", wh["name"], "medium", wh["auto_suspend"],
                                cfg.policy.max_suspend_seconds, "suspend delay above policy cap"))
        elif wh["auto_suspend"] > cfg.policy.target_suspend_seconds:
            out.append(_finding("auto_suspend", wh["name"], "low", wh["auto_suspend"],
                                cfg.policy.target_suspend_seconds, "suspend delay above target"))
        if not wh["auto_resume"]:
            out.append(_finding("auto_resume", wh["name"], "medium", False, True,
                                "auto-resume disabled; scheduled work can stall"))
    return out

def monitor_findings(cfg):
    out = []
    for wh in cfg.warehouses:
        mon = wh["resource_monitor"]
        if not mon or mon not in cfg.resource_monitors:
            out.append(_finding("resource_monitor", wh["name"], "high", None, "present",
                                "warehouse has no resource monitor"))
            continue
        m = cfg.resource_monitors[mon]
        if m["credit_quota"] > cfg.policy.max_monitor_quota_credits:
            out.append(_finding("resource_monitor", wh["name"], "medium", m["credit_quota"],
                                cfg.policy.max_monitor_quota_credits, "monitor quota above policy limit"))
    return out

def cost_findings(cfg, history):
    total = sum(h["credits"] for h in history)
    out = []
    if total <= 0:
        return out
    for h in history:
        share = h["credits"] / total
        if share > cfg.policy.max_spend_share:
            out.append(_finding("cost_share", h["warehouse"], "medium", round(share, 4),
                                cfg.policy.max_spend_share, "warehouse share of spend above budget"))
    return out

def rbac_findings(grants):
    out = []
    for g in grants:
        broad = g["privilege"] in ("ALL", "OWNERSHIP") and g["grantee_role"] != "ACCOUNTADMIN"
        if broad:
            out.append(_finding("rbac", g["grantee_role"], "high", g["privilege"],
                                "least-privilege",
                                f"broad grant on {g['object_type']} {g['object_name']}"))
    return out

def run(cfg, history, grants):
    findings = (sizing_findings(cfg, history) + suspend_findings(cfg)
                + monitor_findings(cfg) + cost_findings(cfg, history) + rbac_findings(grants))
    by_team = {}
    wh_team = {w["name"]: w["team"] for w in cfg.warehouses}
    for h in history:
        by_team[wh_team.get(h["warehouse"], "unknown")] = by_team.get(wh_team.get(h["warehouse"], "unknown"), 0.0) + h["credits"]
    return {"findings": findings,
            "summary": {"warehouses": len(cfg.warehouses),
                        "total_credits": round(sum(h["credits"] for h in history), 2),
                        "credits_by_team": {k: round(v, 2) for k, v in sorted(by_team.items())},
                        "high": sum(1 for f in findings if f["severity"] == "high"),
                        "medium": sum(1 for f in findings if f["severity"] == "medium"),
                        "low": sum(1 for f in findings if f["severity"] == "low")}}
