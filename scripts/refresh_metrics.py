#!/usr/bin/env python3
"""Recompute the Wilson intervals stored in released result files. No model calls.

    python scripts/refresh_metrics.py

Result files written before 0.3.2 stored intervals rounded to four decimals, and the
reports printed those to three, so a bound such as 0.552544 came out as 0.552. This
script recomputes each stored interval from the per-item predictions at six decimals
and re-renders the report beside the file. Predictions are not touched.
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from criterialogic.eval.report import render_report
from criterialogic.metrics.stats import wilson_interval

FILES = {
    "results/compositional__openai.json": None,
    "results/real_criteria__openai.json": None,
    "results/mixed_v2/compositional__openai.json": "results/mixed_v2/report.md",
    "results/size_matched/compositional__openai.json": "results/size_matched/report__openai.md",
    "results/size_sweep/compositional__openai.json": "results/size_sweep/report__openai.md",
}


def _ci(k: int, n: int) -> list[float]:
    return [round(v, 6) for v in wilson_interval(k, n)]


def refresh(path: Path) -> dict:
    res = json.loads(path.read_text(encoding="utf-8"))
    preds = res["per_item_predictions"]
    m = res["metrics"]
    m["overall_wilson_95"] = _ci(sum(p["correct"] for p in preds), len(preds))
    by: dict = defaultdict(lambda: [0, 0])
    for p in preds:
        if p.get("depth") is not None:
            by[str(p["depth"])][0] += bool(p["correct"])
            by[str(p["depth"])][1] += 1
    for d, block in (m.get("by_depth") or {}).items():
        k, n = by[str(d)]
        if n != block["n"]:
            raise SystemExit(f"{path}: depth {d} has {n} predictions, metrics say {block['n']}")
        block["wilson_95"] = _ci(k, n)
    for row in (m.get("trend") or {}).get("per_depth", []):
        k, n = by[str(row["depth"])]
        row["wilson_95"] = _ci(k, n)
    path.write_text(json.dumps(res, indent=2, default=str), encoding="utf-8", newline="\n")
    return res


def main() -> None:
    for name, report in FILES.items():
        res = refresh(Path(name))
        if report:
            for pair in (res["metrics"].get("trend") or {}).get("pairwise", []):
                pair["depths"] = tuple(pair["depths"])  # printed as (1, 2), as at run time
            Path(report).write_text(render_report([res]), encoding="utf-8", newline="\n")
        print(f"[refreshed] {name}" + (f" and {report}" if report else ""))


if __name__ == "__main__":
    main()
