#!/usr/bin/env python3
"""Analyse every v3 result file and write one report.

    python scripts/v3_report.py
    python scripts/v3_report.py --depth-margin-or 0.85

Reads data/processed/v3/<design>.json and results/v3/<design>/*.json. No key, no network.
Writes results/v3/report.md and results/v3/report.json.

--depth-margin-or is the smallest depth effect that counts as a real effect, as an odds
ratio per depth level: 0.85 means "no depth effect" is claimed only if the 90% interval
for the odds ratio lies inside [0.85, 1/0.85]. Fix it before running any model, write it
in docs/V3_DESIGN.md, and do not change it after seeing results.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from criterialogic.eval.v3_report import analyse_all, to_markdown


def main() -> None:
    ap = argparse.ArgumentParser(description="Analyse the v3 designs.")
    ap.add_argument("--items-dir", default="data/processed/v3")
    ap.add_argument("--results-dir", default="results/v3")
    ap.add_argument("--depth-margin-or", type=float, default=0.85)
    ap.add_argument("--out", default="results/v3/report", help="Path stem for .md and .json.")
    args = ap.parse_args()
    if not 0 < args.depth_margin_or < 1:
        raise SystemExit("--depth-margin-or must lie strictly between 0 and 1")

    report = analyse_all(Path(args.items_dir), Path(args.results_dir), args.depth_margin_or)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(json.dumps(report, indent=2, default=str) + "\n",
                                        encoding="utf-8", newline="\n")
    md = to_markdown(report)
    out.with_suffix(".md").write_text(md, encoding="utf-8", newline="\n")
    print(md)
    print(f"[wrote] {out.with_suffix('.md')} and {out.with_suffix('.json')}")


if __name__ == "__main__":
    main()
