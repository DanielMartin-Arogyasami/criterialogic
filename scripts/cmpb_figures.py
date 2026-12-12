#!/usr/bin/env python3
"""Figures 1 and 2 of the CMPB paper, drawn from the released files.

    pip install -e ".[plot]"
    python scripts/cmpb_figures.py --chia data/external/chia_with_scope.zip

Inputs are the grid runs in results/v3/grid/ (two runs for each of the six setups) and the
Chia corpus (CC BY 4.0, https://doi.org/10.6084/m9.figshare.11855817; data/external/ is
git-ignored, so it is not redistributed). Writes figure1_sizes_accuracy.png and
figure2_depth_by_size.png to results/cmpb/, or to --out. The committed PNGs were made by this
script; a rerun reproduces them pixel for pixel with matplotlib 3.11.

Methods, Figure 1:
 1. (a) Chia: domain entities per criterion line (10,735 lines with at least one) and summed
    per trial over its inclusion and exclusion lists (993 trials); curves show the share with
    at least x conditions. Grey verticals mark the four sizes of the grid design.
 2. (b) Grid design: 800 items, depth 2-6 x 14/28/56/112 conditions, labels balanced within
    each root operator; two runs per setup; failed or unreadable answers count as wrong.
 3. Each point is the accuracy over the 200 items of that size, each item's two runs averaged;
    bars are 95% bootstrap intervals over items (2,000 resamples, seed 29).
 4. Dotted line: 0.5, the score of the operator rule.
Methods, Figure 2:
 1. Grid design as above; each point is one cell, 40 items and two runs (80 answers).
 2. One line per size; dotted line: 0.5, the operator rule.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FixedFormatter, FixedLocator, NullLocator  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

# key in results/v3, model, setting, line colour, label colour (4.5:1 on white), marker, line style
SETUPS = [
    ("openai:gpt-4o-mini:p3", "gpt-4o-mini", "prompt 3", "#1f4e79", "#1f4e79", "o", "-"),
    ("openai:gpt-4o-mini:p3-cot", "gpt-4o-mini", "step by step", "#2e6fb0", "#2a64a0", "o", "--"),
    ("openai_per_condition:gpt-4o-mini:p3-pc", "gpt-4o-mini", "per condition", "#5a8cc6", "#3f6fa6", "o", ":"),
    ("openai:gpt-6-luna:p3:effort-none", "gpt-6-luna", "reasoning off", "#a64b00", "#a64b00", "s", "-"),
    ("openai:gpt-6-luna:p3:effort-high", "gpt-6-luna", "reasoning high", "#c96f10", "#9c5409", "s", "--"),
    ("openai:gpt-6.2-sol:p3:effort-low", "gpt-6.2-sol", "reasoning low", "#5b2a86", "#5b2a86", "D", "-"),
]
SIZES = [14, 28, 56, 112]
SIZE_COLOUR = {14: "#8c8c8c", 28: "#5f5f5f", 56: "#333333", 112: "#000000"}
SIZE_MARKER = {14: "o", 28: "s", 56: "^", 112: "D"}
GREY = "#6b6b6b"
STYLE = {
    "font.family": "sans-serif", "font.sans-serif": ["DejaVu Sans"], "font.size": 9,
    "axes.titlesize": 9, "axes.labelsize": 9, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "legend.fontsize": 8, "legend.frameon": False,
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6,
    "xtick.direction": "out", "ytick.direction": "out", "xtick.major.size": 3, "ytick.major.size": 3,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6, "axes.titlelocation": "left", "axes.titleweight": "normal",
    "savefig.dpi": 400, "savefig.bbox": "tight", "pdf.fonttype": 42, "ps.fonttype": 42,
}


def grid_items(repo: Path) -> dict[str, list[tuple[str, int, int, float]]]:
    """Per setup: (item id, size, depth, share of its two runs answered correctly)."""
    out = {}
    for key, *_ in SETUPS:
        stem = key.replace(":", "__")
        per: dict[str, list[float]] = {}
        for r in (0, 1):
            data = json.loads((repo / "results" / "v3" / "grid" / f"{stem}__r{r}.json").read_text(encoding="utf-8"))
            for p in data["per_item_predictions"]:
                per.setdefault(p["item_id"], []).append(float((not p["abstain"]) and p["predicted"] == p["gold"]))
        rows = []
        for iid in sorted(per):
            if len(per[iid]) != 2:
                raise SystemExit(f"{key}: item {iid} is not in both runs")
            rows.append((iid, int(re.search(r":L(\d+)", iid).group(1)), int(re.search(r":d(\d+)", iid).group(1)),
                         sum(per[iid]) / 2))
        out[key] = rows
    return out


def accuracy_by_size(items: dict, resamples: int = 2000, seed: int = 29) -> dict:
    """(setup, size) -> (accuracy, 2.5th and 97.5th bootstrap percentiles over items)."""
    rng = np.random.default_rng(seed)
    out = {}
    for key, *_ in SETUPS:
        for s in SIZES:
            v = np.array([m for _, size, _, m in items[key] if size == s])
            means = v[rng.integers(0, len(v), size=(resamples, len(v)))].mean(axis=1)
            out[(key, s)] = (v.mean(), *np.percentile(means, [2.5, 97.5]))
    return out


def chia_sizes(path: Path) -> tuple[np.ndarray, np.ndarray]:
    """Conditions per criterion line and per whole trial (both lists summed), lines with entities only."""
    from criterialogic.data.chia import load_chia, trial_of
    rows = [r for r in load_chia(path) if r["domain_entities"] > 0]
    per: dict[str, int] = {}
    for r in rows:
        per[trial_of(r["source"])] = per.get(trial_of(r["source"]), 0) + r["domain_entities"]
    return np.array([r["domain_entities"] for r in rows]), np.array(list(per.values()))


def panel_letter(ax, letter: str, dx: float = -0.18, dy: float = 1.02) -> None:
    ax.text(dx, dy, letter, transform=ax.transAxes, fontsize=10, fontweight="bold", ha="left", va="bottom")


def figure1(crit: np.ndarray, trial: np.ndarray, pts: dict):
    xs = np.arange(1, 257)
    def surv(v):
        return np.array([(v >= x).mean() for x in xs])
    fig, (axa, axb) = plt.subplots(1, 2, figsize=(6.66, 3.0), gridspec_kw=dict(width_ratios=[1, 1.0], wspace=0.30))
    for s in SIZES:
        axa.axvline(s, color="#c8c8c8", lw=0.8, zorder=0)
    axa.step(xs, surv(crit), where="post", color="#8a8a8a", lw=1.6)
    axa.step(xs, surv(trial), where="post", color="black", lw=1.6)
    axa.set_xscale("log", base=2)
    axa.set_xlim(1, 256)
    axa.set_ylim(-0.02, 1.02)
    axa.xaxis.set_major_locator(FixedLocator([1, 2, 4, 7, 14, 28, 56, 112]))
    axa.xaxis.set_major_formatter(FixedFormatter(["1", "2", "4", "7", "14", "28", "56", "112"]))
    axa.xaxis.set_minor_locator(NullLocator())
    axa.set_yticks([0, 0.25, 0.5, 0.75, 1])
    axa.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    axa.set_xlabel("Conditions (log scale)")
    axa.set_ylabel("Share with at least this many")
    axa.text(5.2, 0.20, "one criterion", color=GREY, fontsize=8)
    axa.text(30, 0.52, "one whole trial", color="black", fontsize=8, bbox=dict(facecolor="white", edgecolor="none", pad=0.5))
    axa.text(40, 0.90, "sizes tested", color=GREY, fontsize=7, ha="center", va="center",
             bbox=dict(facecolor="white", edgecolor="none", pad=1.0))
    axa.set_title("Criteria are small; trials are not", loc="left")
    panel_letter(axa, "a")
    for key, _, _, line, _, marker, ls in SETUPS:
        y = np.array([pts[(key, s)][0] for s in SIZES])
        lo = np.array([pts[(key, s)][1] for s in SIZES])
        hi = np.array([pts[(key, s)][2] for s in SIZES])
        axb.errorbar(SIZES, y, yerr=[y - lo, hi - y], color=line, ls=ls, marker=marker, ms=4.5, lw=1.4, capsize=0, elinewidth=0.8)
    axb.axhline(0.5, color=GREY, ls=(0, (1, 2)), lw=0.9, zorder=0)
    axb.text(14.5, 0.475, "operator rule", color=GREY, fontsize=7, va="top")
    axb.set_xscale("log", base=2)
    axb.set_xlim(12, 128)
    axb.xaxis.set_major_locator(FixedLocator(SIZES))
    axb.xaxis.set_major_formatter(FixedFormatter([str(s) for s in SIZES]))
    axb.xaxis.set_minor_locator(NullLocator())
    axb.set_ylim(0.42, 1.01)
    axb.set_xlabel("Conditions in the criterion (log scale)")
    axb.set_ylabel("Accuracy")
    ends = sorted((pts[(key, 112)][0], key) for key, *_ in SETUPS)   # labels from the lowest line up, kept 0.042 apart
    placed: list[float] = []
    info = {s[0]: s for s in SETUPS}
    for yv, key in ends:
        yl = max(yv, placed[-1] + 0.042) if placed else yv
        placed.append(yl)
        _, model, setting, line, text, _, _ = info[key]
        axb.annotate(f"{model}, {setting}", xy=(112, yv), xytext=(142, yl), color=text, fontsize=7, va="center",
                     annotation_clip=False, arrowprops=dict(arrowstyle="-", color=line, lw=0.6, shrinkA=0, shrinkB=3))
    axb.set_title("Accuracy falls as conditions double", loc="left")
    panel_letter(axb, "b")
    return fig


def figure2(items: dict):
    fig, axs = plt.subplots(2, 3, figsize=(8.25, 4.6), sharex=True, sharey=True, gridspec_kw=dict(hspace=0.42, wspace=0.14))
    for i, (ax, (key, model, setting, *_)) in enumerate(zip(axs.flat, SETUPS)):
        for s in SIZES:
            by_depth: dict[int, list[float]] = {}
            for _, size, depth, m in items[key]:
                if size == s:
                    by_depth.setdefault(depth, []).append(m)
            d = sorted(by_depth)
            ax.plot(d, [np.mean(by_depth[x]) for x in d], color=SIZE_COLOUR[s], marker=SIZE_MARKER[s], ms=3.8, lw=1.2, label=f"{s}")
        ax.axhline(0.5, color=GREY, ls=(0, (1, 2)), lw=0.8, zorder=0)
        ax.set_title(f"{model}, {setting}", loc="left")
        ax.set_xticks([2, 3, 4, 5, 6])
        ax.set_xlim(1.7, 6.3)
        ax.set_ylim(0.38, 1.03)
        panel_letter(ax, "abcdef"[i], dx=-0.12)
    for ax in axs[1]:
        ax.set_xlabel("Nesting depth")
    for ax in axs[:, 0]:
        ax.set_ylabel("Accuracy")
    axs[1, 0].text(2.0, 0.475, "operator rule", color=GREY, fontsize=7, va="top")
    h, lab = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, lab, title="Conditions in the criterion", ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.035),
               frameon=False, title_fontsize=8, fontsize=8, columnspacing=1.4, handlelength=2.2)
    return fig


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--chia", required=True, type=Path, help="chia_with_scope.zip, or a folder of .txt/.ann files")
    ap.add_argument("--repo", type=Path, default=ROOT, help="repository root")
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "cmpb", help="folder for the two PNG files")
    a = ap.parse_args()
    plt.rcParams.update(STYLE)
    items = grid_items(a.repo)
    crit, trial = chia_sizes(a.chia)
    print(f"Chia: {len(crit):,} criteria, {len(trial):,} trials; median {np.median(crit):g} and {np.median(trial):g} conditions")
    a.out.mkdir(parents=True, exist_ok=True)
    for name, fig in (("figure1_sizes_accuracy.png", figure1(crit, trial, accuracy_by_size(items))),
                      ("figure2_depth_by_size.png", figure2(items))):
        fig.savefig(a.out / name)
        plt.close(fig)
        print("wrote", a.out / name)


if __name__ == "__main__":
    main()
