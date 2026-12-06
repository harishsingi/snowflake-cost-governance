from __future__ import annotations
import argparse, json
from pathlib import Path
from .config import load_config
from .governance import run

def main(argv=None):
    p = argparse.ArgumentParser(prog="snowflake_cost")
    p.add_argument("--config", required=True)
    p.add_argument("--history", required=True)
    p.add_argument("--grants", required=True)
    p.add_argument("--out", default=None)
    a = p.parse_args(argv)
    report = run(load_config(a.config), json.loads(Path(a.history).read_text()),
                 json.loads(Path(a.grants).read_text()))
    text = json.dumps(report, indent=2)
    if a.out:
        Path(a.out).write_text(text + "\n")
    print(text)
    return 1 if report["summary"]["high"] else 0

if __name__ == "__main__":
    raise SystemExit(main())
