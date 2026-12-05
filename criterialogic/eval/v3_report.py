"""Analysis of the v3 designs: grid, flat and NOT pairs, for any number of models.

Reads the item sets written by ``scripts/run_v3.py`` and every result file under the v3
results directory, and writes one report. No network, no key, no randomness.

What it estimates
-----------------
grid
    Accuracy by depth and size for each model, and a logistic regression per model:
    correct ~ depth + log2(leaves) + depth x log2(leaves) + (root operator, label) cell,
    with standard errors clustered by item (replicates of an item are not independent).
    Depth and log2(leaves) are centred, so each main effect is the effect at the
    average of the other. The depth coefficient also gets a two one-sided tests (TOST)
    equivalence test against a margin fixed in advance: "no depth effect" is claimed
    only if the 90% interval lies inside the margin. A pooled fit over every LLM run
    adds one term per model.
flat
    Accuracy by size, by operator and by side (settled by some atoms versus every atom
    required), and on the settled side by how many atoms settle it (k) and where they
    sit, with a regression of correctness on log2(leaves), log2(k), position and
    operator.
not_pairs
    Accuracy on the three equivalent versions of each item, and McNemar's exact test of
    the whole-criterion NOT against each pushed-in version, per replicate.

The operator-shortcut baseline is reported beside every model; on v3 designs it must
score 0.5 in every cell, and the report says so if it does not.
"""
from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path

from criterialogic.metrics.regression import fit_logistic, mcnemar_exact, tost_equivalence
from criterialogic.metrics.stats import wilson_interval
from criterialogic.models import V3_OFFLINE_MODELS
from criterialogic.tasks.balanced import DESIGNS, NOT_PAIR_VERSIONS
from criterialogic.tasks.base import Item

CELLS = (("and", True), ("and", False), ("or", True), ("or", False))


def model_key(model: dict) -> str:
    """One label per configuration: adapter, model ID, prompt version, reasoning effort."""
    if not model.get("prompt_version"):
        return model.get("name", "?")
    key = f"{model.get('name')}:{model.get('model')}:p{model['prompt_version']}"
    if model.get("reasoning_effort"):
        key += f":effort-{model['reasoning_effort']}"
    return key


def load_items(path: Path) -> dict[str, Item]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return {d["item_id"]: Item.model_validate(d) for d in data}


def load_runs(results_dir: Path, design: str, items: dict[str, Item]) -> list[dict]:
    """Every result file for one design, checked against the item set."""
    runs = []
    for path in sorted((Path(results_dir) / design).glob("*.json")):
        result = json.loads(path.read_text(encoding="utf-8"))
        if "per_item_predictions" not in result:
            continue
        rows = {r["item_id"]: r for r in result["per_item_predictions"]}
        missing = [i for i in items if i not in rows]
        if missing:
            raise SystemExit(f"{path} has no prediction for {len(missing)} items, e.g. {missing[0]}")
        for iid, r in rows.items():
            if iid in items and (r["gold"] == "met") != items[iid].gold:
                raise SystemExit(f"{path}: gold label for {iid} disagrees with the item set")
        v3 = result.get("v3", {})
        runs.append({
            "file": str(path),
            "key": model_key(result.get("model", {})),
            "offline": result.get("model", {}).get("name") in V3_OFFLINE_MODELS,
            "replicate": int(v3.get("replicate", result.get("model", {}).get("replicate", 0)) or 0),
            "model": result.get("model", {}),
            "correct": {iid: bool(r["correct"]) and not r.get("abstain") for iid, r in rows.items()},
            "predicted_met": {iid: r["predicted"] == "met" for iid, r in rows.items()},
            "abstain": {iid: bool(r.get("abstain")) for iid, r in rows.items()},
        })
    return runs


def _acc(flags: list[bool]) -> dict:
    n, k = len(flags), sum(flags)
    if not n:
        return {"n": 0, "accuracy": None, "wilson_95": None}
    lo, hi = wilson_interval(k, n)
    return {"n": n, "accuracy": round(k / n, 3), "wilson_95": (round(lo, 3), round(hi, 3))}


def _meta(it: Item, key: str) -> str:
    return it.criterion.metadata.get(key, "")


def _cell(it: Item) -> tuple[str, bool]:
    return _meta(it, "root_operator"), it.gold


def _cell_dummies(it: Item) -> list[float]:
    # Reference cell: AND, not met (where gpt-4o-mini's v0.3 errors concentrated).
    op, gold = _cell(it)
    return [1.0 if (op, gold) == c else 0.0 for c in (("and", True), ("or", True), ("or", False))]


_CELL_NAMES = ["cell AND met", "cell OR met", "cell OR not met"]


def _by_key(runs: list[dict]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = defaultdict(list)
    for r in runs:
        out[r["key"]].append(r)
    return dict(out)


def _summarise_fit(fit: dict, keep: list[str]) -> dict:
    if not fit.get("estimable"):
        return {"estimable": False, "reason": fit.get("reason"), "n": fit.get("n")}
    c = fit["coefficients"]
    return {"estimable": True, "n": fit["n"], "se_type": fit["se_type"],
            "terms": {k: {"odds_ratio": round(c[k]["odds_ratio"], 3),
                          "or_ci95": tuple(round(v, 3) for v in c[k]["or_ci95"]),
                          "p": round(c[k]["p"], 4)} for k in keep if k in c}}


# --------------------------------------------------------------------------- #
# grid
# --------------------------------------------------------------------------- #
def analyse_grid(items: dict[str, Item], runs: list[dict], depth_margin_or: float) -> dict:
    depths = sorted({it.depth for it in items.values()})
    sizes = sorted({int(_meta(it, "n_leaves")) for it in items.values()})
    d_mean = sum(depths) / len(depths)
    s_mean = sum(math.log2(s) for s in sizes) / len(sizes)
    margin = math.log(1 / depth_margin_or) if depth_margin_or < 1 else math.log(depth_margin_or)
    out: dict = {"depths": depths, "sizes": sizes, "depth_margin_or": depth_margin_or, "models": {}}
    pooled_X, pooled_y, pooled_cl, llm_keys = [], [], [], []
    for key, reps in _by_key(runs).items():
        table = {f"d{d}:L{s:03d}": _acc([r["correct"][iid] for r in reps for iid, it in items.items()
                                         if it.depth == d and int(_meta(it, "n_leaves")) == s])
                 for d in depths for s in sizes}
        cells = {f"{op} {'met' if g else 'not met'}": _acc(
            [r["correct"][iid] for r in reps for iid, it in items.items() if _cell(it) == (op, g)])
            for op, g in CELLS}
        X, y, cl = [], [], []
        for r in reps:
            for iid, it in items.items():
                dc = it.depth - d_mean
                sc = math.log2(int(_meta(it, "n_leaves"))) - s_mean
                X.append([1.0, dc, sc, dc * sc, *_cell_dummies(it)])
                y.append(r["correct"][iid])
                cl.append(iid)
        names = ["intercept", "depth", "log2 leaves", "depth x log2 leaves", *_CELL_NAMES]
        fit = fit_logistic(X, y, names, clusters=cl)
        entry = {"replicates": sorted(r["replicate"] for r in reps),
                 "overall": _acc([r["correct"][iid] for r in reps for iid in items]),
                 "by_cell": table, "by_operator_and_label": cells,
                 "regression": _summarise_fit(fit, names[1:])}
        if fit.get("estimable"):
            c = fit["coefficients"]["depth"]
            entry["depth_equivalence"] = {k: (round(v, 4) if isinstance(v, float) else v)
                                          for k, v in tost_equivalence(c["beta"], c["se"], margin).items()}
            entry["depth_equivalence"]["or_ci90"] = tuple(
                round(math.exp(v), 3) for v in entry["depth_equivalence"]["ci"])
        out["models"][key] = entry
        if not reps[0]["offline"]:
            llm_keys.append(key)
            pooled_X.extend(X)
            pooled_y.extend(y)
            pooled_cl.extend(cl)
    if len(llm_keys) >= 2:
        ref, others = llm_keys[0], llm_keys[1:]
        rows_per_key = {k: sum(len(items) for _ in _by_key(runs)[k]) for k in llm_keys}
        dummies: list[list[float]] = []
        for k in llm_keys:
            for _ in range(rows_per_key[k]):
                dummies.append([1.0 if k == o else 0.0 for o in others])
        X = [row + d for row, d in zip(pooled_X, dummies)]
        names = ["intercept", "depth", "log2 leaves", "depth x log2 leaves", *_CELL_NAMES,
                 *[f"model {o}" for o in others]]
        fit = fit_logistic(X, pooled_y, names, clusters=pooled_cl)
        out["pooled_llm"] = {"reference_model": ref, "models": llm_keys,
                             "regression": _summarise_fit(fit, names[1:])}
        if fit.get("estimable"):
            c = fit["coefficients"]["depth"]
            out["pooled_llm"]["depth_equivalence"] = {
                k: (round(v, 4) if isinstance(v, float) else v)
                for k, v in tost_equivalence(c["beta"], c["se"], margin).items()}
    return out


# --------------------------------------------------------------------------- #
# flat
# --------------------------------------------------------------------------- #
def analyse_flat(items: dict[str, Item], runs: list[dict]) -> dict:
    sizes = sorted({int(_meta(it, "n_leaves")) for it in items.values()})
    out: dict = {"sizes": sizes, "models": {}}
    for key, reps in _by_key(runs).items():
        def acc(pred):
            return _acc([r["correct"][iid] for r in reps for iid, it in items.items() if pred(it)])
        settled = [it for it in items.values() if _meta(it, "position") != "all_required"]
        by_size = {f"{op} L{s:03d} {side}": acc(lambda it, op=op, s=s, side=side: (
            _meta(it, "root_operator") == op and int(_meta(it, "n_leaves")) == s
            and (_meta(it, "position") == "all_required") == (side == "all required")))
            for op in ("and", "or") for s in sizes for side in ("settled", "all required")}
        by_k = {f"k={k}": acc(lambda it, k=k: _meta(it, "k") == str(k)) for k in sorted(
            {int(_meta(it, "k")) for it in settled})}
        by_pos = {p: acc(lambda it, p=p: _meta(it, "position") == p) for p in ("start", "middle", "end")}
        X, y, cl = [], [], []
        for r in reps:
            for it in settled:
                pos = _meta(it, "position")
                X.append([1.0, math.log2(int(_meta(it, "n_leaves"))), math.log2(int(_meta(it, "k"))),
                          1.0 if pos == "middle" else 0.0, 1.0 if pos == "end" else 0.0,
                          1.0 if _meta(it, "root_operator") == "or" else 0.0])
                y.append(r["correct"][it.item_id])
                cl.append(it.item_id)
        names = ["intercept", "log2 leaves", "log2 k", "position middle", "position end", "operator OR"]
        out["models"][key] = {
            "replicates": sorted(r["replicate"] for r in reps),
            "overall": _acc([r["correct"][iid] for r in reps for iid in items]),
            "by_size_operator_side": by_size, "settled_by_k": by_k, "settled_by_position": by_pos,
            "settled_regression": _summarise_fit(fit_logistic(X, y, names, clusters=cl), names[1:]),
        }
    return out


# --------------------------------------------------------------------------- #
# NOT pairs
# --------------------------------------------------------------------------- #
def analyse_not_pairs(items: dict[str, Item], runs: list[dict]) -> dict:
    pairs: dict[str, dict[str, str]] = defaultdict(dict)
    for iid, it in items.items():
        pairs[_meta(it, "pair_id")][_meta(it, "twin")] = iid
    sizes = sorted({int(_meta(it, "n_leaves")) for it in items.values()})
    out: dict = {"sizes": sizes, "n_pairs": len(pairs), "models": {}}
    for key, reps in _by_key(runs).items():
        by_version = {v: _acc([r["correct"][iid] for r in reps for iid, it in items.items()
                               if _meta(it, "twin") == v]) for v in NOT_PAIR_VERSIONS}
        by_version_label = {f"{v} {'met' if g else 'not met'}": _acc(
            [r["correct"][iid] for r in reps for iid, it in items.items()
             if _meta(it, "twin") == v and it.gold == g]) for v in NOT_PAIR_VERSIONS for g in (True, False)}
        tests = []
        for r in sorted(reps, key=lambda x: x["replicate"]):
            for other in NOT_PAIR_VERSIONS[1:]:
                b = sum(1 for p in pairs.values() if r["correct"][p["whole"]] and not r["correct"][p[other]])
                c = sum(1 for p in pairs.values() if not r["correct"][p["whole"]] and r["correct"][p[other]])
                tests.append({"replicate": r["replicate"], "versus": other,
                              "whole_right_other_wrong": b, "whole_wrong_other_right": c,
                              "mcnemar_exact_p": round(mcnemar_exact(b, c), 4)})
        out["models"][key] = {"replicates": sorted(r["replicate"] for r in reps),
                              "overall": _acc([r["correct"][iid] for r in reps for iid in items]),
                              "by_version": by_version, "by_version_and_label": by_version_label,
                              "mcnemar_whole_vs_pushed": tests}
    return out


# --------------------------------------------------------------------------- #
# Driver and markdown
# --------------------------------------------------------------------------- #
def shortcut_check(items: dict[str, Item], runs: list[dict]) -> dict | None:
    """The operator rule must score exactly 0.5 in every (cell, operator) of a v3 design."""
    rs = [r for r in runs if r["key"] == "operator_shortcut"]
    if not rs:
        return None
    by: dict[tuple, list[bool]] = defaultdict(list)
    for iid, it in items.items():
        by[(_meta(it, "cell"), _meta(it, "root_operator"), _meta(it, "root_not"))].append(rs[0]["correct"][iid])
    worst = max(abs(sum(v) / len(v) - 0.5) for v in by.values())
    return {"cells": len(by), "max_abs_deviation_from_half": round(worst, 4), "ok": worst == 0}


def analyse_all(items_dir: Path, results_dir: Path, depth_margin_or: float = 0.85) -> dict:
    report: dict = {"depth_margin_or": depth_margin_or, "designs": {}}
    for design in DESIGNS:
        ipath = Path(items_dir) / f"{design}.json"
        if not ipath.is_file():
            continue
        items = load_items(ipath)
        runs = load_runs(Path(results_dir), design, items)
        if not runs:
            report["designs"][design] = {"n_items": len(items), "runs": 0}
            continue
        first = next(iter(items.values())).criterion.metadata
        entry = {"n_items": len(items), "runs": len(runs),
                 "atom_filter": first.get("atom_filter"), "atom_set_sha256": first.get("atom_set_sha256"),
                 "generator": f"{first.get('generator')} v{first.get('generator_version')}",
                 "served_models": {r["key"]: r["model"].get("served_models", []) for r in runs if not r["offline"]},
                 "shortcut_check": shortcut_check(items, runs)}
        if design == "grid":
            entry["analysis"] = analyse_grid(items, runs, depth_margin_or)
        elif design == "flat":
            entry["analysis"] = analyse_flat(items, runs)
        else:
            entry["analysis"] = analyse_not_pairs(items, runs)
        report["designs"][design] = entry
    return report


def _fmt_acc(a: dict) -> str:
    if not a or a.get("accuracy") is None:
        return "–"
    lo, hi = a["wilson_95"]
    return f"{a['accuracy']:.3f} [{lo:.2f}, {hi:.2f}]"


def _fmt_terms(fit: dict) -> list[str]:
    if not fit.get("estimable"):
        return [f"- not estimable: {fit.get('reason')}"]
    return [f"- {k}: OR {v['odds_ratio']:.3f} [{v['or_ci95'][0]:.3f}, {v['or_ci95'][1]:.3f}], p = {v['p']:.4f}"
            for k, v in fit["terms"].items()]


def to_markdown(report: dict) -> str:
    lines = ["# CriteriaLogic v3 designs: results", "",
             f"Depth equivalence margin (to be fixed in docs/V3_DESIGN.md before any model is run): "
             f"odds ratio per depth level within [{report['depth_margin_or']}, "
             f"{1 / report['depth_margin_or']:.3f}]. Abstentions count as errors.", ""]
    for design, entry in report["designs"].items():
        lines += [f"## {design}", "", f"{entry['n_items']} items; {entry['runs']} result files."]
        if not entry.get("runs"):
            lines.append("")
            continue
        lines.append(f"Atoms: filter {entry['atom_filter']}, set {entry['atom_set_sha256'][:12]}…; "
                     f"generator {entry['generator']}.")
        sc = entry.get("shortcut_check")
        if sc:
            lines.append(f"Operator-shortcut check: {'passed' if sc['ok'] else 'FAILED'} "
                         f"(largest deviation from 0.5 over {sc['cells']} cells: {sc['max_abs_deviation_from_half']}).")
        for k, served in entry["served_models"].items():
            if served:
                lines.append(f"Served model for {k}: {', '.join(served)}.")
        lines.append("")
        a = entry["analysis"]
        for key, m in a["models"].items():
            lines += [f"### {key}", "", f"Replicates: {m['replicates']}. Overall: {_fmt_acc(m['overall'])}.", ""]
            if design == "grid":
                lines.append("| depth \\ leaves | " + " | ".join(str(s) for s in a["sizes"]) + " |")
                lines.append("|---|" + "---|" * len(a["sizes"]))
                for d in a["depths"]:
                    lines.append(f"| {d} | " + " | ".join(_fmt_acc(m["by_cell"][f"d{d}:L{s:03d}"])
                                                          for s in a["sizes"]) + " |")
                lines += ["", "By root operator and label: " + "; ".join(
                    f"{k} {_fmt_acc(v)}" for k, v in m["by_operator_and_label"].items()), "",
                    "Regression (centred depth and log2 leaves; SEs clustered by item):"]
                lines += _fmt_terms(m["regression"])
                eq = m.get("depth_equivalence")
                if eq:
                    lines.append(f"- depth equivalence (TOST): 90% CI for OR per level "
                                 f"[{eq['or_ci90'][0]}, {eq['or_ci90'][1]}]; p = {eq['p_tost']}; "
                                 f"{'equivalent within the margin' if eq['equivalent'] else 'not shown equivalent'}.")
            elif design == "flat":
                lines.append("| operator, leaves, side | accuracy |")
                lines.append("|---|---|")
                for k, v in m["by_size_operator_side"].items():
                    lines.append(f"| {k} | {_fmt_acc(v)} |")
                lines += ["", "Settled side by k: " + "; ".join(f"{k} {_fmt_acc(v)}" for k, v in m["settled_by_k"].items()),
                          "Settled side by position: " + "; ".join(
                              f"{k} {_fmt_acc(v)}" for k, v in m["settled_by_position"].items()),
                          "", "Settled-side regression (SEs clustered by item):"]
                lines += _fmt_terms(m["settled_regression"])
            else:
                lines.append("By version: " + "; ".join(f"{k} {_fmt_acc(v)}" for k, v in m["by_version"].items()))
                lines.append("By version and label: " + "; ".join(
                    f"{k} {_fmt_acc(v)}" for k, v in m["by_version_and_label"].items()))
                for t in m["mcnemar_whole_vs_pushed"]:
                    lines.append(f"- replicate {t['replicate']}, whole vs {t['versus']}: whole right / other wrong "
                                 f"{t['whole_right_other_wrong']}, whole wrong / other right "
                                 f"{t['whole_wrong_other_right']}, exact McNemar p = {t['mcnemar_exact_p']}")
            lines.append("")
        if design == "grid" and a.get("pooled_llm"):
            p = a["pooled_llm"]
            lines += ["### All LLM runs pooled", "", f"Reference model: {p['reference_model']}.", ""]
            lines += _fmt_terms(p["regression"])
            eq = p.get("depth_equivalence")
            if eq:
                lines.append(f"- depth equivalence (TOST): p = {eq['p_tost']}; "
                             f"{'equivalent within the margin' if eq['equivalent'] else 'not shown equivalent'}.")
            lines.append("")
    return "\n".join(lines) + "\n"
