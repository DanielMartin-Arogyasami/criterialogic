#!/usr/bin/env python3
"""How large real criteria are (Chia), set beside the v3 accuracy curves.

    python scripts/chia_sizes.py --chia data/external/chia_with_scope.zip
    python scripts/chia_sizes.py --chia data/external/chia_with_scope.zip \
        --v3-report results/v3/report.json --plot results/chia_sizes.png

Download Chia first (CC BY 4.0): https://doi.org/10.6084/m9.figshare.11855817, file
chia_with_scope.zip. A directory of extracted .txt/.ann files works too. data/external/
is git-ignored, so the corpus is never committed.

Writes results/chia_sizes.json and results/chia_sizes.md: the number of domain entities
per criterion (the analogue of a CriteriaLogic leaf), its quantiles, and the share of
real criteria at or above each benchmark size; then the same per whole trial, adding up
both of its lists, because a patient's eligibility combines all of a trial's criteria
("trials" in the JSON). With --v3-report, the table adds each
model's v3 accuracy at that size (grid, averaged over depth; flat, both sides), so the
paper can say how much of real practice the failing sizes cover. --plot needs
matplotlib (pip install -e ".[plot]").

Sanity check: Chia's paper reports 12,409 annotated criteria. The count printed here
should be close; if it is far off, the files are not the released format.
"""
from __future__ import annotations

import argparse
import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from criterialogic.data.chia import load_chia, size_summary, trial_summary


def _pct(x: float | None) -> str:
    return "–" if x is None else f"{x:.1%}"


def _half_up(num: int, den: int, nd: int = 3) -> float:
    """num/den rounded half up from the exact ratio."""
    return float((Decimal(num) / Decimal(den)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


def _accuracy_by_size(report: dict) -> dict[str, dict[int, float]]:
    """Per model: accuracy at each leaf count, from the grid (all depths) and flat designs.

    Pooled from the cells' counts (right answers recovered as n x accuracy, exact because a
    cell has at most a few hundred answers and the report keeps three decimals), not by
    averaging rounded cell accuracies, which could move the last digit.
    """
    out: dict[str, dict[int, list[int]]] = {}
    grid = report.get("designs", {}).get("grid", {}).get("analysis", {})
    for key, m in grid.get("models", {}).items():
        for cell, a in m.get("by_cell", {}).items():
            if a.get("accuracy") is not None:
                size = int(cell.split(":L")[1])
                c = out.setdefault(f"{key} (grid)", {}).setdefault(size, [0, 0])
                c[0] += round(a["accuracy"] * a["n"])
                c[1] += a["n"]
    flat = report.get("designs", {}).get("flat", {}).get("analysis", {})
    for key, m in flat.get("models", {}).items():
        for cell, a in m.get("by_size_operator_side", {}).items():
            if a.get("accuracy") is not None:
                size = int(cell.split(" L")[1].split(" ")[0])
                c = out.setdefault(f"{key} (flat)", {}).setdefault(size, [0, 0])
                c[0] += round(a["accuracy"] * a["n"])
                c[1] += a["n"]
    return {k: {s: _half_up(r, n) for s, (r, n) in d.items()} for k, d in out.items()}


def main() -> None:
    ap = argparse.ArgumentParser(description="Criterion sizes in Chia.")
    ap.add_argument("--chia", required=True, help="chia_with_scope.zip, or a directory of .txt/.ann files.")
    ap.add_argument("--v3-report", default=None, help="results/v3/report.json, to add accuracy by size.")
    ap.add_argument("--out", default="results/chia_sizes", help="Path stem for .json and .md.")
    ap.add_argument("--plot", default=None, help="PNG path for a figure (needs matplotlib).")
    args = ap.parse_args()

    rows = load_chia(args.chia)
    summary = size_summary(rows)
    trials = trial_summary(rows)
    summary["trials"] = trials
    acc = _accuracy_by_size(json.loads(Path(args.v3_report).read_text(encoding="utf-8"))) if args.v3_report else {}
    summary["accuracy_by_size"] = acc

    q = summary["quantiles"]
    tc, tn = trials["conditions_per_trial"], trials["criteria_per_trial"]
    lines = ["# Criterion size in Chia", "",
             f"{summary['n_criteria_with_entities']} criteria with at least one annotated domain entity, "
             f"from {summary['n_documents']} inclusion/exclusion lists "
             f"({summary['n_lines_without_entities']} lines with none). Chia's paper reports 12,409 criteria.", "",
             f"Domain entities per criterion: mean {summary['mean']}, median {q['p50']}, 75th percentile "
             f"{q['p75']}, 90th {q['p90']}, 95th {q['p95']}, 99th {q['p99']}, maximum {summary['max']}.",
             f"Criteria with an OR group: {_pct(summary['with_or_group'])}; with a negation: "
             f"{_pct(summary['with_negation'])}.", "",
             "## Whole trials", "",
             "A patient's eligibility combines all of a trial's criteria: each inclusion criterion holds "
             "and no exclusion criterion applies. Added up over both lists of each of the "
             f"{trials['n_trials']} trials with at least one annotated criterion:", "",
             f"- criteria per trial: median {tn['p50']} (interquartile range {tn['p25']}-{tn['p75']}), "
             f"90th percentile {tn['p90']}, maximum {tn['max']};",
             f"- domain entities per trial: mean {tc['mean']}, median {tc['p50']} (interquartile range "
             f"{tc['p25']}-{tc['p75']}), 90th percentile {tc['p90']}, 95th {tc['p95']}, maximum {tc['max']};",
             f"- inclusion list alone: median {trials['inclusion_conditions_per_trial']['p50']}; "
             f"exclusion list alone: median {trials['exclusion_conditions_per_trial']['p50']}.", ""]
    models = sorted(acc)
    lines.append("| leaves (benchmark size) | share of Chia criteria at least this size | "
                 "share of Chia trials at least this size | "
                 + " | ".join(models) + (" |" if models else ""))
    lines.append("|---|---|---|" + "---|" * len(models))
    for t, share in summary["share_at_least"].items():
        cells = [f"{acc[m][int(t)]:.3f}" if int(t) in acc[m] else "–" for m in models]
        lines.append(f"| {t} | {_pct(share)} | {_pct(trials['share_at_least'].get(t))} | "
                     + " | ".join(cells) + (" |" if models else ""))
    md = "\n".join(lines) + "\n"

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
    out.with_suffix(".md").write_text(md, encoding="utf-8", newline="\n")
    print(md)
    print(f"[wrote] {out.with_suffix('.md')} and {out.with_suffix('.json')}")

    if args.plot:
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
        except ImportError:
            raise SystemExit('--plot needs matplotlib: pip install -e ".[plot]"') from None
        sizes = sorted(int(k) for k in summary["histogram"])
        counts = [summary["histogram"][str(s)] for s in sizes]
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.bar(sizes, counts, color="0.75", width=0.8)
        ax.set_xscale("log", base=2)
        ax.set_xlabel("Domain entities per criterion (log scale)")
        ax.set_ylabel("Chia criteria")
        if acc:
            ax2 = ax.twinx()
            styles = ["o-", "s--", "^-.", "d:", "v-", "x--"]
            for i, m in enumerate(models):
                xs = sorted(acc[m])
                ax2.plot(xs, [acc[m][x] for x in xs], styles[i % len(styles)], color="black", label=m)
            ax2.set_ylim(0, 1)
            ax2.set_ylabel("Accuracy on v3 items")
            ax2.legend(fontsize=7, loc="lower left")
        fig.tight_layout()
        fig.savefig(args.plot, dpi=300)
        print(f"[wrote] {args.plot}")


if __name__ == "__main__":
    main()
