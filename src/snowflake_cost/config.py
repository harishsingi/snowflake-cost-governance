from __future__ import annotations
import json
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class Policy:
    max_suspend_seconds: int
    target_suspend_seconds: int
    max_queued_share: float
    max_spill_share: float
    min_utilisation: float
    max_spend_share: float
    max_monitor_quota_credits: int

@dataclass(frozen=True)
class Config:
    size_ladder: tuple
    policy: Policy
    warehouses: tuple
    resource_monitors: dict

def load_config(path):
    raw = json.loads(Path(path).read_text())
    return Config(size_ladder=tuple(raw["size_ladder"]), policy=Policy(**raw["policy"]),
                  warehouses=tuple(raw["warehouses"]),
                  resource_monitors={m["name"]: m for m in raw["resource_monitors"]})
