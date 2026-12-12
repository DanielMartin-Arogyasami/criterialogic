#!/usr/bin/env python3
"""Every number in the CMPB paper, recomputed from the released files.

    python scripts/cmpb_numbers.py            # writes results/cmpb/numbers.json and numbers.md
    python scripts/cmpb_numbers.py --verify   # recomputes, compares with the committed numbers.json

Reads results/v3/report.json (accuracies, regressions, equivalence and McNemar tests), the
per-item result files in results/v3/<design>/ (answer rates, run-to-run agreement, tokens and
cost, and the per-condition answers), data/processed/v3/<design>.json (to score each
per-condition answer with the oracle) and results/chia_sizes.json (sizes of real criteria).
No key, no network.

The per-condition setup answers true, false or null for every condition; "missing" is a
condition its answer left out (77 of 132,048). Error by size is given three ways: null and
missing counted wrong; null read as false, the prompt's own rule for an unlisted finding, with
missing counted wrong; and nulls left out. The item accuracy with null read as false
recombines the answers in code and was decided after the results were seen (post hoc).

Costs use list prices in USD per million tokens on 12 Dec 2026 (input, output): gpt-4o-mini
0.15 and 0.60, gpt-6-luna 0.10 and 0.50, gpt-6.2-sol 2.00 and 10.00. Completion tokens
include reasoning tokens.
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from criterialogic.eval.v3_report import load_items, model_key
from criterialogic.models.llm_api import distinct_conditions
from criterialogic.oracle import _eval_atom, evaluate_leaves

DESIGNS = ("grid", "flat", "not_pairs")
SIZES = (14, 28, 56, 112)
SETUPS = {  # report key -> name used in the paper
    "openai:gpt-4o-mini:p3": "gpt-4o-mini, prompt 3",
    "openai:gpt-4o-mini:p3-cot": "gpt-4o-mini, step by step",
    "openai_per_condition:gpt-4o-mini:p3-pc": "gpt-4o-mini, per condition",
    "openai:gpt-6-luna:p3:effort-none": "gpt-6-luna, reasoning off",
    "openai:gpt-6-luna:p3:effort-high": "gpt-6-luna, reasoning high",
    "openai:gpt-6.2-sol:p3:effort-low": "gpt-6.2-sol, reasoning low",
}
PER_CONDITION = "openai_per_condition:gpt-4o-mini:p3-pc"
PRICES = {"gpt-4o-mini": (0.15, 0.60), "gpt-6-luna": (0.10, 0.50), "gpt-6.2-sol": (2.00, 10.00)}
Z90 = 1.6448536269514722


def _r(x: float, nd: int = 3) -> float:
    return round(float(x), nd)


def frac(num: int, den: int, nd: int = 3) -> float:
    """num/den rounded half up from the exact ratio (0.3825 -> 0.383), not from a binary float."""
    return float((Decimal(num) / Decimal(den)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


def load_runs(root: Path) -> dict[str, dict[str, dict[int, dict]]]:
    """setup key -> design -> replicate -> {item_id: prediction record}."""
    runs: dict = defaultdict(lambda: defaultdict(dict))
    for design in DESIGNS:
        for path in sorted((root / "results" / "v3" / design).glob("*__r*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            key = model_key(data.get("model", {}))
            if key in SETUPS:
                rep = int(data.get("v3", {}).get("replicate", 0))
                runs[key][design][rep] = {p["item_id"]: p for p in data["per_item_predictions"]}
    for key in SETUPS:
        for design in DESIGNS:
            if sorted(runs[key][design]) != [0, 1]:
                raise SystemExit(f"{key} {design}: expected replicates 0 and 1, found {sorted(runs[key][design])}")
    return runs


def _right(p: dict) -> bool:
    return (not p.get("abstain")) and p["predicted"] == p["gold"]


def _size(item_id: str) -> int:
    return int(item_id.split(":L")[1].split(":")[0])


def _depth(item_id: str) -> int:
    return int(item_id.split(":d")[1].split(":")[0])


def from_report(report: dict) -> dict:
    """Accuracy, regression and test results for the six setups, as the paper's tables give them."""
    g, f, n = (report["designs"][d]["analysis"] for d in ("grid", "flat", "not_pairs"))
    out: dict = {"setups": {}, "flat_all_required_and": {}, "flat_all_required_or": {},
                 "not_pairs_versions": {}, "not_pairs_mcnemar_min_p": {}}
    for key, name in SETUPS.items():
        gm, fm, nm = g["models"][key], f["models"][key], n["models"][key]
        terms = gm["regression"]["terms"]

        def term(t: str, p: bool = True) -> list:
            row = [terms[t]["odds_ratio"], *terms[t]["or_ci95"]]
            return row + [terms[t]["p"]] if p else row

        de = gm["depth_equivalence"]
        lo, hi = de["ci"]
        se = (hi - lo) / (2 * Z90)
        mid = (lo + hi) / 2
        out["setups"][key] = {
            "name": name,
            "grid": [gm["overall"]["accuracy"], *gm["overall"]["wilson_95"]],
            "flat": [fm["overall"]["accuracy"], *fm["overall"]["wilson_95"]],
            "not_pairs": [nm["overall"]["accuracy"], *nm["overall"]["wilson_95"]],
            "size_or": term("log2 leaves"),
            "depth_or": term("depth"),
            # the report rounds odds ratios to 3 decimals; the 95% interval for depth is rebuilt
            # here from the unrounded 90% interval on the log scale, so it can be rounded again
            "depth_or_ci95_unrounded": [_r(math.exp(mid - 1.959963984540054 * se), 5),
                                        _r(math.exp(mid + 1.959963984540054 * se), 5)],
            "interaction": term("depth x log2 leaves"),
            "tost": [_r(math.exp(lo)), _r(math.exp(hi)), de["p_tost"], de["equivalent"]],
            "tost_ci90_unrounded": [_r(math.exp(lo), 5), _r(math.exp(hi), 5)],
        }
        cells = fm["by_size_operator_side"]
        for op in ("and", "or"):
            out[f"flat_all_required_{op}"][key] = {
                str(s): cells[f"{op} L{s:03d} all required"]["accuracy"] for s in (7, 14, 28, 56, 112)}
        out.setdefault("flat_settled_by_k", {})[key] = {k: v["accuracy"] for k, v in fm["settled_by_k"].items()}
        out.setdefault("flat_settled_by_position", {})[key] = {
            k: v["accuracy"] for k, v in fm["settled_by_position"].items()}
        out["not_pairs_versions"][key] = {v: a["accuracy"] for v, a in nm["by_version"].items()}
        out["not_pairs_mcnemar_min_p"][key] = min(t["mcnemar_exact_p"] for t in nm["mcnemar_whole_vs_pushed"])
        out.setdefault("not_pairs_mcnemar", {})[key] = nm["mcnemar_whole_vs_pushed"]
    pooled = g["pooled_llm"]
    pt, pe = pooled["regression"]["terms"], pooled["depth_equivalence"]
    out["pooled"] = {
        "depth_or": [pt["depth"]["odds_ratio"], *pt["depth"]["or_ci95"], pt["depth"]["p"]],
        "size_or": [pt["log2 leaves"]["odds_ratio"], *pt["log2 leaves"]["or_ci95"]],
        "interaction": [pt["depth x log2 leaves"]["odds_ratio"], *pt["depth x log2 leaves"]["or_ci95"],
                        pt["depth x log2 leaves"]["p"]],
        "tost_ci90": [_r(math.exp(pe["ci"][0])), _r(math.exp(pe["ci"][1]))],
        "tost_p": pe["p_tost"], "equivalent": pe["equivalent"], "n": pooled["regression"]["n"],
    }
    out["shortcut"] = {d: report["designs"][d]["shortcut_check"] for d in DESIGNS}
    out["depth_margin_or"] = report["depth_margin_or"]
    return out


def from_runs(runs: dict) -> dict:
    """Answer rates, agreement, accuracy by size and depth, abstentions and cost, from the per-item files."""
    out: dict = {"grid_by_size": {}, "grid_by_depth_size": {}, "met_share_grid": {}, "met_share_by_size": {},
                 "abstained": {}, "replicate_agreement": {}, "costs": {}, "flat_at_7": {}}
    for key in SETUPS:
        grid = runs[key]["grid"]
        ids = sorted(grid[0])
        right2 = {i: _right(grid[0][i]) + _right(grid[1][i]) for i in ids}   # 0, 1 or 2 runs right
        out["grid_by_size"][key] = {str(s): frac(sum(right2[i] for i in ids if _size(i) == s),
                                                2 * sum(1 for i in ids if _size(i) == s)) for s in SIZES}
        out["grid_by_depth_size"][key] = {
            str(s): {str(d): frac(sum(right2[i] for i in ids if _size(i) == s and _depth(i) == d),
                                  2 * sum(1 for i in ids if _size(i) == s and _depth(i) == d)) for d in range(2, 7)}
            for s in SIZES}
        answers = [grid[r][i] for r in (0, 1) for i in ids]
        out["met_share_grid"][key] = frac(sum(p["predicted"] == "met" and not p.get("abstain") for p in answers),
                                          len(answers))
        out["met_share_by_size"][key] = {
            str(s): frac(sum(p["predicted"] == "met" and not p.get("abstain") for p in answers
                             if _size(p["item_id"]) == s), sum(1 for p in answers if _size(p["item_id"]) == s))
            for s in SIZES}
        flat = runs[key]["flat"]
        at7 = [_right(flat[r][i]) for r in (0, 1) for i in flat[r] if _size(i) == 7]
        out["flat_at_7"][key] = frac(sum(at7), len(at7))
        same = both = 0
        for design in DESIGNS:
            a, b = runs[key][design][0], runs[key][design][1]
            for i in a:
                if not a[i].get("abstain") and not b[i].get("abstain"):
                    both += 1
                    same += a[i]["predicted"] == b[i]["predicted"]
            for r in (0, 1):
                n_abs = sum(bool(p.get("abstain")) for p in runs[key][design][r].values())
                if n_abs:
                    k = f"{key} | {design}"
                    out["abstained"][k] = out["abstained"].get(k, 0) + n_abs
        out["replicate_agreement"][key] = frac(same, both)
        calls = prompt = completion = reasoning = 0
        for design in DESIGNS:
            for r in (0, 1):
                for p in runs[key][design][r].values():
                    u = (p.get("call") or {}).get("usage")
                    if u:
                        calls += 1
                        prompt += u.get("prompt_tokens", 0)
                        completion += u.get("completion_tokens", 0)
                        reasoning += u.get("reasoning_tokens", 0) or 0
        price_in, price_out = PRICES[key.split(":")[1]]
        out["costs"][key] = {"calls": calls, "prompt_M": _r(prompt / 1e6), "output_M": _r(completion / 1e6),
                             "reasoning_tokens": reasoning, "output_per_call": frac(completion, calls, 1),
                             "reasoning_per_call": frac(reasoning, calls, 1),
                             "usd": round(prompt / 1e6 * price_in + completion / 1e6 * price_out, 2)}
    return out


def per_condition(root: Path, runs: dict) -> dict:
    """Score every per-condition answer against the oracle (132,048 judgments in the paper)."""
    rows = []          # (design, size, kind, comparator, truth, answer, listed)
    recombined = defaultdict(list)
    for design in DESIGNS:
        items = load_items(root / "data" / "processed" / "v3" / f"{design}.json")
        for r in (0, 1):
            for iid, p in runs[PER_CONDITION][design][r].items():
                it = items[iid]
                conds = distinct_conditions(it.criterion.expression)
                answers = p["call"]["condition_answers"]
                for i, atom in enumerate(conds, 1):
                    if atom.numeric is not None:
                        kind, comp = "numeric", atom.numeric.operator.value
                    elif atom.temporal is not None:
                        kind, comp = "temporal " + atom.temporal.operator.value, None
                    else:
                        kind, comp = "plain", None
                    given = answers[str(i)] if str(i) in answers else "missing"
                    rows.append((design, len(conds), kind, comp, _eval_atom(atom, it.facts), given,
                                 atom.entity.text in it.facts.facts))
                index = {a.model_dump_json(): i for i, a in enumerate(conds, 1)}

                def as_false(a, answers=answers, index=index):
                    v = answers.get(str(index[a.model_dump_json()]))
                    return False if v is None else v

                value = evaluate_leaves(it.criterion.expression, as_false)
                recombined[design].append((bool(value) if value is not None else False) == it.gold)

    def wrong(given, truth) -> bool:              # null and missing are wrong
        return isinstance(given, str) or given is not truth

    def wrong_null_false(given, truth) -> bool:   # null read as false; missing still wrong
        return isinstance(given, str) or (False if given is None else given) is not truth

    def share(xs) -> float:
        xs = list(xs)
        return frac(sum(xs), len(xs), 4) if xs else float("nan")

    by_size = defaultdict(list)
    for row in rows:
        by_size[row[1]].append(row)
    out = {
        "n_judgments": len(rows),
        "truth_values": dict(Counter(str(t) for *_, t, _, _ in rows)),
        "answers": dict(Counter("missing" if isinstance(g, str) else str(g) for *_, g, _ in rows)),
        "error_rate": share(wrong(g, t) for *_, t, g, _ in rows),
        "by_size_three_ways": {
            str(s): {"n": len(v),
                     "nulls": sum(g is None for *_, t, g, _ in v),
                     "wrong_null_wrong_n": sum(wrong(g, t) for *_, t, g, _ in v),
                     "wrong_null_false_n": sum(wrong_null_false(g, t) for *_, t, g, _ in v),
                     "wrong_excl_null_n": sum(wrong(g, t) for *_, t, g, _ in v if g is not None),
                     "null_share": share(g is None for *_, t, g, _ in v),
                     "wrong_null_wrong": share(wrong(g, t) for *_, t, g, _ in v),
                     "wrong_null_false": share(wrong_null_false(g, t) for *_, t, g, _ in v),
                     "wrong_excl_null": share(wrong(g, t) for *_, t, g, _ in v if g is not None)}
            for s, v in sorted(by_size.items())},
        "errors_by_kind": {k: {"n": sum(1 for r in rows if r[2] == k),
                               "wrong": sum(wrong(r[5], r[4]) for r in rows if r[2] == k)}
                           for k in sorted({r[2] for r in rows})},
        "unlisted_plain": {"n": sum(1 for r in rows if r[2] == "plain" and not r[6]),
                           "answered_null": sum(1 for r in rows if r[2] == "plain" and not r[6] and r[5] is None)},
        "within_true": {"n": sum(1 for r in rows if r[2] == "temporal within" and r[4] is True),
                        "answered_false": sum(1 for r in rows if r[2] == "temporal within" and r[4] is True
                                              and r[5] is False)},
        "numeric_true_answered_false": {
            c: share(r[5] is False for r in rows if r[2] == "numeric" and r[3] == c and r[4] is True)
            for c in sorted({r[3] for r in rows if r[2] == "numeric"})},
        "numeric_true_n": {c: sum(1 for r in rows if r[2] == "numeric" and r[3] == c and r[4] is True)
                           for c in sorted({r[3] for r in rows if r[2] == "numeric"})},
        "null_as_false_accuracy": {d: frac(sum(v), len(v)) for d, v in sorted(recombined.items())},
    }
    return out


def chia(root: Path) -> dict:
    d = json.loads((root / "results" / "chia_sizes.json").read_text(encoding="utf-8"))
    hist = {int(k): v for k, v in d["histogram"].items()}
    keep = ("n_criteria_with_entities", "n_lines_without_entities", "mean", "quantiles", "max",
            "share_at_least", "with_or_group", "with_negation", "trials")
    return {**{k: d[k] for k in keep},
            "share_at_most_2": frac(sum(v for k, v in hist.items() if k <= 2), sum(hist.values()), 4)}


def compute(root: Path) -> dict:
    report = json.loads((root / "results" / "v3" / "report.json").read_text(encoding="utf-8"))
    runs = load_runs(root)
    return {**from_report(report), **from_runs(runs), "per_condition": per_condition(root, runs), "chia": chia(root)}


def to_markdown(n: dict) -> str:
    lines = ["# Numbers in the CMPB paper", "",
             "Recomputed by `scripts/cmpb_numbers.py` from the released files. Accuracy with 95% Wilson",
             "interval; odds ratios with 95% intervals (standard errors clustered by item).", "",
             "| Setup | Grid | Flat | NOT pairs | OR per doubling | OR per depth level | Depth, 90% CI |",
             "|---|---|---|---|---|---|---|"]
    for key, s in n["setups"].items():
        def acc(a):
            return f"{a[0]:.3f} ({a[1]:.3f}-{a[2]:.3f})"
        lo, hi = s["depth_or_ci95_unrounded"]
        eq = ", equivalent" if s["tost"][3] else ""
        lines.append(f"| {s['name']} | {acc(s['grid'])} | {acc(s['flat'])} | {acc(s['not_pairs'])} | "
                     f"{s['size_or'][0]:.2f} ({s['size_or'][1]:.2f}-{s['size_or'][2]:.2f}) | "
                     f"{s['depth_or'][0]:.2f} ({lo:.2f}-{hi:.2f}) | {s['tost'][0]:.3f}-{s['tost'][1]:.3f}{eq} |")
    p = n["pooled"]
    lines += ["", f"Pooled: OR per depth level {p['depth_or'][0]:.2f} ({p['depth_or'][1]:.2f}-{p['depth_or'][2]:.2f}), "
              f"90% CI {p['tost_ci90'][0]:.3f}-{p['tost_ci90'][1]:.3f} (equivalent: {p['equivalent']}); "
              f"OR per doubling {p['size_or'][0]:.2f} ({p['size_or'][1]:.2f}-{p['size_or'][2]:.2f}).", "",
              "Per-condition judgments, share misjudged by number of conditions (null read as false):", ""]
    for s, v in n["per_condition"]["by_size_three_ways"].items():   # percentages from the counts, not re-rounded
        lines.append(f"- {s}: {100 * frac(v['wrong_null_false_n'], v['n'], 3):.1f}% of {v['n']:,} "
                     f"(null share {100 * frac(v['nulls'], v['n'], 3):.1f}%)")
    lines += ["", "The full set is in `numbers.json`.", ""]
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description="Recompute every number in the CMPB paper.")
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1], help="repository root")
    ap.add_argument("--out", type=Path, default=None, help="folder for numbers.json and numbers.md (default results/cmpb)")
    ap.add_argument("--verify", action="store_true", help="compare with the committed numbers.json instead of writing")
    a = ap.parse_args()
    out = a.out or a.root / "results" / "cmpb"
    numbers = json.loads(json.dumps(compute(a.root)))   # normalise tuples and keys as JSON would
    if a.verify:
        committed = json.loads((out / "numbers.json").read_text(encoding="utf-8"))
        if committed != numbers:
            diff = [k for k in sorted(set(committed) | set(numbers)) if committed.get(k) != numbers.get(k)]
            raise SystemExit(f"numbers.json differs from a fresh computation in: {', '.join(diff)}")
        print(f"[ok] {out / 'numbers.json'} matches a fresh computation")
        return
    out.mkdir(parents=True, exist_ok=True)
    (out / "numbers.json").write_text(json.dumps(numbers, indent=1) + "\n", encoding="utf-8", newline="\n")
    (out / "numbers.md").write_text(to_markdown(numbers), encoding="utf-8", newline="\n")
    print(f"[wrote] {out / 'numbers.json'} and {out / 'numbers.md'}")


if __name__ == "__main__":
    main()
