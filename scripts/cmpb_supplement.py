#!/usr/bin/env python3
"""Supplementary material S1-S8 of the CMPB paper, assembled from files in this repository.

    python scripts/cmpb_supplement.py        # writes supplement/cmpb/supplement.md

Every table is generated from a released file, named under the table; the prose describes
the code and data it sits beside. No key, no network. The journal's Word file is built from
this Markdown.
"""
from __future__ import annotations

import argparse
import json
import re
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from types import SimpleNamespace

from criterialogic.data.atom_filters import FILTER_VERSION, filtered_atoms
from criterialogic.data.atom_pool import load_pool
from criterialogic.eval.v3_report import load_items, model_key
from criterialogic.models.llm_api import OpenAILLMModel, PerConditionMixin, system_prompt
from criterialogic.oracle import _TO_DAYS
from criterialogic.schema.logical_form import Comparator, EntityType, TemporalOp, TimeUnit
from criterialogic.tasks import balanced

ROOT = Path(__file__).resolve().parents[1]
SETUPS = {
    "openai:gpt-4o-mini:p3": "gpt-4o-mini, prompt 3",
    "openai:gpt-4o-mini:p3-cot": "gpt-4o-mini, step by step",
    "openai_per_condition:gpt-4o-mini:p3-pc": "gpt-4o-mini, per condition",
    "openai:gpt-6-luna:p3:effort-none": "gpt-6-luna, reasoning off",
    "openai:gpt-6-luna:p3:effort-high": "gpt-6-luna, reasoning high",
    "openai:gpt-6.2-sol:p3:effort-low": "gpt-6.2-sol, reasoning low",
}
SIZES = (14, 28, 56, 112)
FLAT_SIZES = (7, 14, 28, 56, 112)
EXAMPLE_ITEM = "grid:d2:L014:000"


# --------------------------------------------------------------------------- helpers
def load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def frac(num: int, den: int, nd: int = 3) -> str:
    """num/den rounded half up from the exact ratio."""
    q = (Decimal(num) / Decimal(den)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP)
    return f"{q:.{nd}f}"


def pct(num: int, den: int, nd: int = 1) -> str:
    q = (Decimal(100) * num / Decimal(den)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP)
    return f"{q:.{nd}f}%"


def f3(x: float | None) -> str:
    return "–" if x is None else f"{x:.3f}"


def num(x: float, nd: int = 3) -> str:
    return f"{x:.{nd}f}".replace("-", "\u2212")


def ci(a: list[float], nd: int = 3) -> str:
    return f"{num(a[0], nd)}–{num(a[1], nd)}"


def acc_ci(acc: float, lo_hi: list[float]) -> str:
    return f"{acc:.3f} ({ci(lo_hi)})"


def p_fmt(p: float) -> str:
    if p < 0.001:
        return "< 0.001"
    nd = 3 if p < 0.1 else 2
    return f"{Decimal(repr(p)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP):.{nd}f}"


def table(caption: str, header: list[str], rows: list[list], source: str) -> str:
    def cell(x) -> str:
        return str(x).replace("|", "\\|")
    out = [f"**{caption}**", "", "| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(cell(x) for x in r) + " |" for r in rows]
    out += ["", f"Source: {source}", ""]
    return "\n".join(out)


def code(text: str) -> str:
    return "```\n" + text.rstrip("\n") + "\n```\n"


def demote(md: str, levels: int) -> str:
    """Push a Markdown document's headings down, so it fits under a supplement section."""
    out = []
    in_code = False
    for line in md.splitlines():
        if line.startswith("```"):
            in_code = not in_code
        if not in_code and re.match(r"^#{1,4} ", line):
            line = "#" * levels + line
        out.append(line)
    return "\n".join(out)


# --------------------------------------------------------------------------- S1
def s1() -> str:
    pool = load_pool()
    kept, removed = filtered_atoms(pool)
    reasons: dict[str, set[str]] = {}
    for r in removed:
        reasons.setdefault(r["reason"], set()).add(r["text"])
    items = {d: load_items(ROOT / f"data/processed/v3/{d}.json") for d in balanced.DESIGNS}
    meta = next(iter(items["grid"].values())).criterion.metadata
    counts = {d: len(v) for d, v in items.items()}
    temporal_ops = sorted({a.temporal.operator.value for its in items.values() for it in its.values()
                           for a in _atoms(it.criterion.expression) if a.temporal is not None})
    comparators = sorted({a.numeric.operator.value for its in items.values() for it in its.values()
                          for a in _atoms(it.criterion.expression) if a.numeric is not None})
    s = ["## S1. Logical-form schema, item generators and the evaluator's rules", ""]
    s += ["### S1.1 The logical form", "",
          "A criterion is a `LogicalForm` (`criterialogic/schema/logical_form.py`): an identifier, its source "
          "(`ctgov` or a synthetic example), a polarity (inclusion or exclusion, kept separate from logical "
          "negation), the verbatim registry text where there is one, and an expression tree. The tree has three "
          "node types.", ""]
    s.append(table("Table S1.1. Node types of the expression tree.", ["Node", "Fields", "Meaning"], [
        ["Atom (condition)", "entity (text, type, optional codes); optional numeric constraint; optional temporal constraint",
         "One predicate about one entity. With neither constraint it asks whether the finding is present."],
        ["NOT", "one operand", "Logical negation of the operand."],
        ["AND / OR group", "operator; two or more operands", "Conjunction or disjunction of its operands."],
    ], "`criterialogic/schema/logical_form.py`."))
    s.append(table("Table S1.2. Values the schema allows.", ["Field", "Values"], [
        ["Entity type", ", ".join(e.value for e in EntityType)],
        ["Numeric comparator", ", ".join(c.value for c in Comparator) + " (between has a lower and an upper bound, each inclusive or not)"],
        ["Temporal operator", ", ".join(t.value for t in TemporalOp) + " (windows are measured from an anchor, by default enrolment)"],
        ["Time unit", ", ".join(u.value if _TO_DAYS[u] == 1 else f"{u.value} ({_TO_DAYS[u]:g} days)" for u in TimeUnit)],
    ], "`criterialogic/schema/logical_form.py`; day lengths from `criterialogic/oracle.py`."))
    s += [f"In the v3 items, numeric conditions use the comparators {', '.join(comparators)}, and temporal conditions "
          f"the operators {', '.join(temporal_ops)}.", "",
          "**Depth and size.** Depth is the number of AND/OR groups on the longest path from the root to a condition; "
          "size is the number of conditions (atoms). In the v3 grid, AND and OR alternate along every path, so a "
          "group never has an operand of its own kind and depth cannot be reduced by merging groups.", ""]
    s += ["### S1.2 Patient records", "",
          "A patient record (`PatientFacts`) maps entity texts to facts. A fact records whether the finding is present, "
          "and optionally a measured value, the recency of the most recent occurrence in days, and whether the finding "
          "is currently active. Renderer v3 writes one line per listed entity: \"absent / negative\", or \"present\" "
          "followed by the value, \"currently active\" or \"not currently active\" (only where currency is recorded), "
          "and the recency, worded as \"most recent occurrence ~N days ago\" or, for a duration condition, as \"has "
          "lasted ~N days\". An entity that is not listed is absent.", ""]
    s += ["### S1.3 The evaluator", "",
          "The evaluator (`criterialogic/oracle.py`) computes every label with three-valued (Kleene) logic: true, false "
          "or unknown. Table S1.3 gives its rule for one condition. AND is false if any operand is false, true if all "
          "are true and unknown otherwise; OR is true if any operand is true, false if all are false and unknown "
          "otherwise; NOT maps unknown to unknown. An outcome that is still unknown at the top counts as \"not met\". "
          "The v3 generators list every measurement a condition needs and a recency for every listed windowed "
          "finding, so no v3 label depends on an unknown.", ""]
    s.append(table("Table S1.3. Value of one condition.", ["Situation", "Value"], [
        ["Entity not listed, condition without a numeric constraint", "false (an unlisted finding is absent)"],
        ["Entity not listed, numeric condition", "unknown (an unlisted measurement is unknown)"],
        ["Entity listed as absent / negative", "false"],
        ["Numeric condition, value listed", "the comparison against the bound"],
        ["Numeric condition, value not recorded", "unknown"],
        ["Temporal: current", "the recorded currency (unknown if not recorded)"],
        ["Temporal: any_history", "true (the finding is present)"],
        ["Temporal: within, before, for_at_most", "recency in days ≤ window (unknown if no recency is recorded)"],
        ["Temporal: after, for_at_least", "recency in days ≥ window (unknown if no recency is recorded)"],
        ["Numeric and temporal constraint together", "AND of the two"],
    ], "`criterialogic/oracle.py` (`_eval_atom`, `evaluate`, `is_met`)."))
    s += ["### S1.4 The v3 item generators", "",
          f"Atoms come from the frozen ClinicalTrials.gov snapshot `ctgov-2026-08-29` "
          f"(`data/ctgov_cache/MANIFEST.json`): {len(pool.atoms)} atoms with {len({a.entity.text for a in pool.atoms})} "
          f"distinct entity texts. Filter v{FILTER_VERSION} (`criterialogic/data/atom_filters.py`) removes "
          f"{len(reasons.get('fragment', ()))} texts that are sentence fragments and "
          f"{len(reasons.get('too_generic', ()))} that are too generic to judge, each listed with its reason, "
          f"leaving {len(kept)} atoms with {len({a.entity.text for a in kept})} distinct entity texts "
          f"(SHA-256 of the kept set `{meta['atom_set_sha256'][:16]}…`). An item uses at most one atom per entity, so "
          "two conditions can never ask for contradictory facts about the same finding.", "",
          f"The generator (`criterialogic/tasks/balanced.py`, `{meta['generator']}` version {meta['generator_version']}, "
          f"seed {meta['generator_seed']}) chooses each item's label before its facts. It draws the tree, fixes the "
          "label, and assigns every operand a target value: where the target forces every operand (an AND that holds, "
          "an OR that fails), every operand gets it; otherwise operands are drawn independently and redrawn until at "
          "least one settles the group. NOT flips the target. At a condition, a fact is built that makes it true or "
          "false:", "",
          "- a plain condition that should hold is listed as present; one that should not is left unlisted or listed "
          "as absent, at random;",
          f"- a measurement is always listed, with a value within {balanced.NUMERIC_SPREAD:g} units of the bound on the "
          "required side;",
          "- currency is recorded only for a condition that asks about current status;",
          "- a listed finding with a time window always has a recency, near the window's edge.", "",
          "The evaluator then computes every label, and each item is checked against the label it was built for. "
          "Every (root operator, label) cell holds the same number of items, so a rule that answers \"not met\" to "
          "every AND and \"met\" to every OR scores exactly 0.5 in every cell; the report checks this on every run. "
          "Generation is deterministic in the design, the seed, the parameters and the filtered pool, and each cell "
          "has its own random stream.", ""]
    s.append(table("Table S1.4. The three designs.", ["Design", "Structure", "What varies", "Items"], [
        ["Grid", "AND/OR tree, 6 groups and 4 NOT nodes per 14 conditions; no NOT at the root",
         f"depth {balanced.GRID_DEPTHS[0]}–{balanced.GRID_DEPTHS[-1]} × "
         f"{', '.join(str(x) for x in balanced.GRID_LEAVES)} conditions; 40 items per cell", counts["grid"]],
        ["Flat", "one AND or one OR over all conditions; no NOT",
         f"{', '.join(str(x) for x in balanced.FLAT_LEAVES)} conditions; on the settled side (AND not met, OR met) "
         f"exactly k = {', '.join(str(x) for x in balanced.FLAT_K)} conditions settle it, at the "
         f"{', '.join(balanced.FLAT_POSITIONS)} of the list; the other half needs every condition checked", counts["flat"]],
        ["NOT pairs", f"a NOT around a depth-{balanced.NOT_PAIR_DEPTH} criterion; other NOTs only on conditions",
         f"{' and '.join(str(x) for x in balanced.NOT_PAIR_LEAVES)} conditions; each item in three equivalent "
         "versions: the NOT kept around the whole criterion, pushed one level in (De Morgan once) or pushed to the "
         "conditions", counts["not_pairs"]],
    ], "`criterialogic/tasks/balanced.py`; item sets `data/processed/v3/grid.json`, `flat.json`, `not_pairs.json`."))
    s += ["### S1.5 Analysis fixed before the runs", "",
          "The primary analysis and the equivalence margin were written into `docs/V3_DESIGN.md` in the commit that "
          "added the v3 code (57eab29, 5 December 2026, 20:35 UTC; merged as 6ce2957); the first v3 result file was "
          "written at 20:44 UTC that day. The plan fixed:", "",
          "- the primary analysis: for each setup, correctness on the grid regressed on depth, log₂ of the number of "
          "conditions, their interaction and (root operator, label) cell indicators, with standard errors clustered "
          "by item;",
          "- the depth margin: no depth effect is claimed unless the 90% interval of the odds ratio per depth level "
          "lies within 0.85 to 1/0.85 (two one-sided tests);",
          "- abstentions (unreadable or refused answers) count as errors;",
          "- two runs of every setup.", "",
          "The plan also listed one frontier model, one reasoning model and two open-weight models besides "
          "gpt-4o-mini. The runs used gpt-6-luna (with and without reasoning) and gpt-6.2-sol; the open-weight models "
          "were not run.", ""]
    return "\n".join(s)


def _atoms(e):
    from criterialogic.schema.logical_form import Atom, BooleanGroup, Not
    if isinstance(e, Atom):
        yield e
    elif isinstance(e, Not):
        yield from _atoms(e.operand)
    elif isinstance(e, BooleanGroup):
        for op in e.operands:
            yield from _atoms(op)


# --------------------------------------------------------------------------- S2
def _structure_rows(per: list[dict], key: str) -> list[list]:
    rows = []
    for r in per:
        lo, hi = r["wilson_95"]
        rng = f"{r['leaves_mean']:.1f} ({r['leaves_min']}–{r['leaves_max']})"
        rows.append([r[key] if key in r else r["depth"], r["n"], rng, f"{r['gold_met_rate']:.2f}",
                     f"{r['model_met_rate']:.2f}", f"{r['accuracy']:.3f} ({lo:.3f}–{hi:.3f})"])
    return rows


def s2() -> str:
    ds = load("results/depth_structure.json")
    sm = load("results/size_matched/structure__openai.json")
    sw = load("results/size_sweep/structure__openai.json")
    rc = load("results/released_set_checks.json")
    sc = load("results/size_checks.json")
    head = ["Depth", "Items", "Conditions, mean (range)", "Gold met", "Model says met", "Accuracy (95% CI)"]
    s = ["## S2. Earlier item sets: the confound, the size-matched and fixed-depth designs, and the operator-rule check", "",
         "Release 0.3 of this resource tested gpt-4o-mini (snapshot 2024-07-18) under prompt v2 and renderer v2 "
         "on four item sets built by an earlier generator. This section reports those sets and the problems that "
         "led to the v3 designs of the paper. None of these runs enters the paper's analysis.", "",
         "### S2.1 Depth and size grow together in naturally built trees", "",
         "The original generator builds full trees: every branch runs to the requested depth with two or three "
         "operands per group, so the number of conditions grows about 2.3-fold per level. Accuracy fell with "
         "depth (Table S2.1), but depth and log₂(conditions) are almost perfectly correlated across items, so the "
         "decline cannot be attributed to either. The model also answered \"met\" more often as items grew: under "
         "prompt v2 its errors leaned toward \"met\", the opposite of prompt 3 in the paper.", ""]
    for i, st in enumerate(ds["sets"]):
        t = st["item_level_trend_over_depth"]
        s.append(table(f"Table S2.{1 + i}. {st['name']}: gpt-4o-mini, prompt v2.", head, _structure_rows(st["per_depth"], "depth"),
                       f"`results/depth_structure.json` (items `{st['items']}`, predictions `{st['predictions']}`)."))
        s += [f"Odds ratio per depth level {t['odds_ratio_per_unit']:.3f} ({ci(t['or_ci95'])}), likelihood-ratio "
              f"p {p_fmt(t['p_lr_two_sided'])}; correlation of depth with log₂(conditions) across items "
              f"r = {st['pearson_depth_vs_log2_leaves']:.3f}.", ""]
    s += ["### S2.2 Designs that hold one of the two fixed", "",
          "The size-matched set holds the number of conditions (14), groups (6), NOT nodes (4) and the share of met "
          "items fixed while depth varies from 2 to 6; the fixed-depth size sweep holds depth at 3 while the number "
          "of conditions doubles from 7 to 112. Accuracy did not change with depth at fixed size and fell with size "
          "at fixed depth (Tables S2.3 and S2.4).", ""]
    t = sm["item_level_trend_over_depth"]
    s.append(table("Table S2.3. Size-matched set (14 conditions at every depth): gpt-4o-mini, prompt v2.", head,
                   _structure_rows(sm["per_depth"], "depth"), "`results/size_matched/structure__openai.json`."))
    s += [f"Odds ratio per depth level {t['odds_ratio_per_unit']:.3f} ({ci(t['or_ci95'])}), likelihood-ratio p "
          f"{p_fmt(t['p_lr_two_sided'])}.", ""]
    t = sw["item_level_trend_over_log2_leaves"]
    s.append(table("Table S2.4. Fixed-depth size sweep (depth 3): gpt-4o-mini, prompt v2.",
                   ["Conditions"] + head[1:], _structure_rows(sw["per_size"], "leaves"),
                   "`results/size_sweep/structure__openai.json`."))
    s += [f"Odds ratio per doubling of conditions {t['odds_ratio_per_unit']:.3f} ({ci(t['or_ci95'])}), "
          f"likelihood-ratio p {p_fmt(t['p_lr_two_sided'])}.", ""]
    so = sc["size_only_model"]
    s += [f"A model of correctness on log₂(conditions) alone, fitted to the {so['n_items']} items of the original "
          f"depth sweep and mixed set, has an odds ratio of {so['odds_ratio_per_doubling']:.3f} per doubling and "
          "predicts the size sweep's accuracy closely (Table S2.5). Simulated at the original depth effect "
          f"(odds ratio {sc['power']['original_or_per_level']:.3f} per level), the size-matched design detected it in "
          f"{sc['power']['detected']:,} of {sc['power']['replicates']:,} replicates.", ""]
    s.append(table("Table S2.5. Accuracy predicted from size alone, against the size sweep.",
                   ["Conditions", "Predicted", "Observed", "Items"],
                   [[r["leaves"], f"{r['predicted']:.3f}", f"{r['observed']:.3f}", r["n"]] for r in so["sizes"]],
                   "`results/size_checks.json`."))
    s += ["### S2.3 The operator rule beats the model on the earlier balanced sets", "",
          "The earlier generator balanced the label overall but not within the root operator: a large AND is almost "
          "never met by chance and a large OR almost always is. A rule that never reads the patient (AND means \"not "
          "met\", OR means \"met\", flipped under a root NOT) therefore scored above gpt-4o-mini at every level of both "
          "sets (Table S2.6). The v3 generators balance the label within every (root operator, label) cell, so the "
          "same rule scores exactly 0.5.", ""]
    rows = []
    for name, label in (("size-matched", "Size-matched, depth"), ("size sweep", "Size sweep, conditions")):
        part = rc[name]
        for lvl, v in part["operator_rule_vs_model"].items():
            rows.append([f"{label} {lvl}", f"{v['operator_rule']:.3f}", f"{v['gpt_4o_mini']:.3f}", v["n"]])
    s.append(table("Table S2.6. Operator rule against gpt-4o-mini (prompt v2) on the earlier balanced sets.",
                   ["Level", "Operator rule", "gpt-4o-mini", "Items"], rows, "`results/released_set_checks.json`."))
    sm_c, sw_c = rc["size-matched"], rc["size sweep"]
    on, sn = sm_c["outer_not_inner_true"], sw_c["outer_not_inner_true"]
    s += ["### S2.4 Three further problems in the earlier sets", "",
          f"- **A NOT around the whole criterion was read as an exclusion criterion.** Prompt v2 told the model how to "
          f"answer an exclusion criterion, although every compositional item is an inclusion criterion. Of the "
          f"{on['n'] + sn['n']} items whose whole criterion sits under a NOT with the inner condition true, "
          f"gpt-4o-mini answered {on['wrong'] + sn['wrong']} wrongly, and "
          f"{on['rationale_mentions_exclusion'] + sn['rationale_mentions_exclusion']} of its rationales on them mention "
          "\"exclusion\". Prompt 3 mentions polarity only for an exclusion criterion, and the NOT-pairs design tests "
          "the outer NOT directly.",
          f"- **Currency was rendered where it does not apply.** Renderer v2 wrote \"not currently active\" for "
          f"{sm_c['currency']['rendered_not_currently_active']:,} of the size-matched set's {sm_c['currency']['present_findings']:,} "
          f"present findings and {sw_c['currency']['rendered_not_currently_active']:,} of the size sweep's "
          f"{sw_c['currency']['present_findings']:,}; {sm_c['currency']['of_which_on_untimed_atoms']:,} and "
          f"{sw_c['currency']['of_which_on_untimed_atoms']:,} of those sat on conditions with no time limit, which "
          "the evaluator counts as met. v3 records currency only where a condition asks about it.",
          f"- **Some atoms were sentence fragments.** {sm_c['items_with_excluded_atoms']} of the size-matched set's "
          f"{sm_c['n_items']} items and {sw_c['items_with_excluded_atoms']} of the size sweep's {sw_c['n_items']} "
          "contain at least one of the 36 texts the v3 filter removes (S1.4).", "",
          "`results/DISCREPANCIES.md` entries 28–31 record each problem and its fix.", ""]
    return "\n".join(s)


# --------------------------------------------------------------------------- S3
def _runs() -> dict:
    runs: dict = {}
    for path in sorted((ROOT / "results" / "v3").glob("*/*__r*.json")):
        d = json.loads(path.read_text(encoding="utf-8"))
        key = model_key(d.get("model", {}))
        if key in SETUPS:
            runs.setdefault(key, {})[(path.parent.name, int(d["v3"]["replicate"]))] = d
    return runs


def s3() -> str:
    rep = load("results/v3/report.json")
    num = load("results/cmpb/numbers.json")
    num_ = num
    runs = _runs()
    g, f, n = (rep["designs"][d]["analysis"]["models"] for d in ("grid", "flat", "not_pairs"))
    s = ["## S3. Full results and run records", "",
         "All numbers in this section come from the per-item result files in `results/v3/<design>/`, through "
         "`results/v3/report.json` (`scripts/v3_report.py`) and `results/cmpb/numbers.json` "
         "(`scripts/cmpb_numbers.py`). Unreadable or refused answers count as errors throughout. Proportions computed "
         "from counts are rounded half up.", "",
         "### S3.1 Runs", ""]
    rows = []
    for key, name in SETUPS.items():
        r = runs[key]
        models = sorted({m for d in r.values() for m in d["model"].get("served_models", [])})
        dates = sorted(d["repro"]["timestamp_utc"][:10] for d in r.values())
        eff = sorted({str(d["model"].get("effective_temperature")) for d in r.values()
                      if d["model"].get("n_cache_hits", 0) != d["model"].get("n_calls_logged")})
        abst = sum(p["abstain"] for d in r.values() for p in d["per_item_predictions"])
        cache = sum(d["model"].get("n_cache_hits", 0) or 0 for d in r.values())
        c = num["costs"][key]
        rows.append([name, ", ".join(models), f"{dates[0]} to {dates[-1]}" if dates[0] != dates[-1] else dates[0],
                     " / ".join("API default" if e == "api_default" else e for e in eff), abst, f"{cache:,}", f"{c['calls']:,}",
                     f"{c['prompt_M']:.3f}", f"{c['output_M']:.3f}", f"{c['reasoning_per_call']:.1f}", f"{c['usd']:.2f}"])
    s.append(table("Table S3.1. The six setups: two runs each of the 1,400 items (grid 800, flat 360, NOT pairs 240).",
                   ["Setup", "Model identifier returned by the API", "Run dates (UTC)", "Temp. applied",
                    "Unreadable or refused answers", "Answers from the response cache", "Calls with token counts",
                    "Input tokens (M)", "Output tokens (M)", "Reasoning tokens per call", "Cost (USD, list price)"],
                   rows, "result files in `results/v3/<design>/` (`model` and `repro` blocks, per-call `usage`); "
                         "`results/cmpb/numbers.json` (`costs`)."))
    s += ["Every setup requested temperature 0 and JSON output. gpt-6-luna with reasoning and gpt-6.2-sol refused "
          "a temperature setting, and the adapter retried without it, so those calls ran at the API default; the "
          "result files record the dropped parameter. One gpt-6.2-sol file records temperature 0 because all of its "
          "answers came from the response cache filled by an earlier pass (`results/DISCREPANCIES.md` entry 33), so "
          "the table leaves it out of that column. "
          "Prices per million input and output tokens on 12 December 2026: gpt-4o-mini USD 0.15 and 0.60, gpt-6-luna "
          "0.10 and 0.50, gpt-6.2-sol 2.00 and 10.00; output tokens include reasoning tokens. Output tokens per call: "
          + "; ".join(f"{SETUPS[k]} {num_['costs'][k]['output_per_call']:.1f}" for k in SETUPS) + ".", "",
          "Unreadable or refused answers: gpt-4o-mini step by step gave 41 answers that were not valid JSON (grid 26, "
          "flat 15); the provider's safety filter refused one flat item (`flat:and:L112:032`) for gpt-6-luna without "
          "reasoning in both runs (entry 34). In the first pass of gpt-6.2-sol's second grid run, 115 calls failed "
          "because the account ran out of credit; they were asked again with the same settings, and the released "
          "file is the completed run (entry 35). The answers from the response cache in that file are the 685 that "
          "had succeeded in the first pass.", ""]
    s += ["### S3.2 Grid: accuracy in every cell", ""]
    for key, name in SETUPS.items():
        cells = num["grid_by_depth_size"][key]
        rows = [[d] + [cells[str(sz)][str(d)] for sz in SIZES] for d in range(2, 7)]
        rows.append(["All depths"] + [num["grid_by_size"][key][str(sz)] for sz in SIZES])
        s.append(table(f"Table S3.2.{list(SETUPS).index(key) + 1}. {name}: grid accuracy by depth and number of "
                       "conditions (80 answers per cell, 400 per column total).",
                       ["Depth"] + [f"{sz} conditions" for sz in SIZES], [[str(x) if not isinstance(x, float) else f"{x:.3f}"
                                                                          for x in r] for r in rows],
                       "`results/cmpb/numbers.json` (`grid_by_depth_size`, `grid_by_size`)."))
    s += ["### S3.3 Grid: regression for each setup", ""]
    rows = []
    for key, name in SETUPS.items():
        t = g[key]["regression"]["terms"]
        sn = num["setups"][key]
        lo, hi = sn["depth_or_ci95_unrounded"]
        rows.append([name, f"{t['log2 leaves']['odds_ratio']:.2f} ({ci(t['log2 leaves']['or_ci95'], 2)})",
                     p_fmt(t["log2 leaves"]["p"]),
                     f"{t['depth']['odds_ratio']:.2f} ({lo:.2f}–{hi:.2f})", p_fmt(t["depth"]["p"]),
                     f"{t['depth x log2 leaves']['odds_ratio']:.2f} ({ci(t['depth x log2 leaves']['or_ci95'], 2)})",
                     p_fmt(t["depth x log2 leaves"]["p"]),
                     f"{sn['tost'][0]:.3f}–{sn['tost'][1]:.3f}", p_fmt(sn["tost"][2]), "yes" if sn["tost"][3] else "no"])
    pt = num["pooled"]
    rows.append(["All six, pooled", f"{pt['size_or'][0]:.2f} ({pt['size_or'][1]:.2f}–{pt['size_or'][2]:.2f})", "< 0.001",
                 f"{pt['depth_or'][0]:.2f} ({pt['depth_or'][1]:.2f}–{pt['depth_or'][2]:.2f})", p_fmt(pt["depth_or"][3]),
                 f"{pt['interaction'][0]:.2f} ({pt['interaction'][1]:.2f}–{pt['interaction'][2]:.2f})", p_fmt(pt["interaction"][3]),
                 f"{pt['tost_ci90'][0]:.3f}–{pt['tost_ci90'][1]:.3f}", p_fmt(pt["tost_p"]), "yes" if pt["equivalent"] else "no"])
    s.append(table("Table S3.3. Logistic regression of correctness on the grid: odds ratios (95% CI, standard errors "
                   "clustered by item) per doubling of conditions, per depth level and for their interaction; the "
                   "90% interval for depth against the margin 0.85–1.176 (1/0.85), with the two one-sided tests' p.",
                   ["Setup", "Per doubling", "p", "Per depth level", "p", "Interaction", "p", "Depth, 90% CI",
                    "Equivalence p", "Within margin"], rows,
                   "`results/v3/report.json` (`designs.grid.analysis`); the depth 95% interval is rebuilt from the "
                   "unrounded 90% interval (`results/cmpb/numbers.json`)."))
    s += ["Each model also has indicators for the (root operator, label) cell; the pooled model adds indicators for "
          "setup. Depth is centred and conditions enter as log₂.", "",
          "### S3.4 Flat design", ""]
    rows = []
    for key, name in SETUPS.items():
        cells = f[key]["by_size_operator_side"]
        for op, side, label in (("and", "settled", "AND not met (settled)"), ("and", "all required", "AND met (all required)"),
                                ("or", "settled", "OR met (settled)"), ("or", "all required", "OR not met (all required)")):
            rows.append([name, label] + [f3(cells[f"{op} L{sz:03d} {side}"]["accuracy"]) for sz in FLAT_SIZES])
    s.append(table("Table S3.4. Flat design: accuracy by number of conditions, root operator and side (36 answers per "
                   "cell: 18 items, two runs).", ["Setup", "Case"] + [str(x) for x in FLAT_SIZES], rows,
                   "`results/v3/report.json` (`designs.flat.analysis.models.*.by_size_operator_side`)."))
    rows = []
    for key, name in SETUPS.items():
        k = f[key]["settled_by_k"]
        p = f[key]["settled_by_position"]
        rows.append([name] + [f3(k[x]["accuracy"]) for x in ("k=1", "k=2", "k=4")]
                    + [f3(p[x]["accuracy"]) for x in ("start", "middle", "end")])
    s.append(table("Table S3.5. Flat design, settled side: accuracy by the number of deciding conditions k and by their "
                   "position in the list (120 answers per cell).",
                   ["Setup", "k = 1", "k = 2", "k = 4", "Start", "Middle", "End"], rows,
                   "`results/v3/report.json` (`settled_by_k`, `settled_by_position`)."))
    s += ["### S3.5 NOT pairs", ""]
    rows = []
    for key, name in SETUPS.items():
        v = n[key]["by_version"]
        rows.append([name] + [f3(v[x]["accuracy"]) for x in ("whole", "one_level", "to_atoms")])
    s.append(table("Table S3.6. NOT pairs: accuracy by version (160 answers each).",
                   ["Setup", "NOT around the whole criterion", "Pushed one level in", "Pushed to the conditions"], rows,
                   "`results/v3/report.json` (`designs.not_pairs.analysis.models.*.by_version`)."))
    rows = []
    for key, name in SETUPS.items():
        for t in n[key]["mcnemar_whole_vs_pushed"]:
            rows.append([name, t["replicate"] + 1, "one level in" if t["versus"] == "one_level" else "to the conditions",
                         t["whole_right_other_wrong"], t["whole_wrong_other_right"], p_fmt(t["mcnemar_exact_p"])])
    s.append(table("Table S3.7. Exact McNemar tests of the whole-criterion NOT against each pushed-in version, per run: "
                   "items right in one version and wrong in the other.",
                   ["Setup", "Run", "Compared with", "Whole right, other wrong", "Whole wrong, other right", "p"], rows,
                   "`results/v3/report.json` (`mcnemar_whole_vs_pushed`)."))
    s += ["### S3.6 Answer rates and agreement between runs", ""]
    rows = [[name, f"{num['met_share_grid'][key]:.3f}"] + [f"{num['met_share_by_size'][key][str(sz)]:.3f}" for sz in SIZES]
            + [f"{num['replicate_agreement'][key]:.3f}"] for key, name in SETUPS.items()]
    s.append(table("Table S3.8. Share of grid answers that were \"met\" (half of the items are met), overall and by number "
                   "of conditions, and the share of items, over all three designs, that both runs answered alike.",
                   ["Setup", "\"Met\", grid", "14", "28", "56", "112", "Same answer in both runs"], rows,
                   "`results/cmpb/numbers.json` (`met_share_grid`, `met_share_by_size`, `replicate_agreement`)."))
    pc = num["per_condition"]
    s += ["### S3.7 Per-condition judgments", "",
          f"In the per-condition setup the model answered true, false or null for each condition, and code combined "
          f"the answers. Every one of its {pc['n_judgments']:,} judgments (both runs, all three designs) was scored "
          "against the evaluator's value for that condition. \"Missing\" means that the answer left a condition out "
          f"({pc['answers'].get('missing', 0)} judgments).", ""]
    rows = []
    for size, v in pc["by_size_three_ways"].items():
        nulls = v["nulls"]
        rows.append([size, f"{v['n']:,}", pct(nulls, v["n"]), pct(v["wrong_null_wrong_n"], v["n"]),
                     pct(v["wrong_null_false_n"], v["n"]), pct(v["wrong_excl_null_n"], v["n"] - nulls)])
    s.append(table("Table S3.9. Share of judgments that were wrong, by the number of conditions in the item, under three "
                   "readings of a null answer.",
                   ["Conditions", "Judgments", "Null answers", "Null and missing counted wrong",
                    "Null read as false (missing wrong)", "Nulls left out"], rows,
                   "`results/cmpb/numbers.json` (`per_condition.by_size_three_ways`)."))
    kinds = pc["errors_by_kind"]
    rows = [[k, f"{v['n']:,}", f"{v['wrong']:,}", pct(v["wrong"], v["n"])] for k, v in kinds.items()]
    s.append(table("Table S3.10. Judgments by kind of condition (null and missing counted wrong).",
                   ["Kind", "Judgments", "Wrong", "Share wrong"], rows, "`results/cmpb/numbers.json` (`per_condition.errors_by_kind`)."))
    rows = [[c, f"{pc['numeric_true_n'][c]:,}", f"{round(pc['numeric_true_answered_false'][c] * pc['numeric_true_n'][c]):,}",
             pct(round(pc["numeric_true_answered_false"][c] * pc["numeric_true_n"][c]), pc["numeric_true_n"][c])]
            for c in pc["numeric_true_n"]]
    s.append(table("Table S3.11. Numeric conditions that held (values near the bound): how often they were judged false, "
                   "by comparator.", ["Comparator", "Held", "Judged false", "Share"], rows,
                   "`results/cmpb/numbers.json` (`per_condition.numeric_true_n`, `numeric_true_answered_false`)."))
    w, u = pc["within_true"], pc["unlisted_plain"]
    nf = pc["null_as_false_accuracy"]
    s += [f"Time windows that the patient met were judged not met in {w['answered_false']:,} of {w['n']:,} cases "
          f"({pct(w['answered_false'], w['n'])}). For plain conditions whose finding was not listed, which the prompt "
          f"says to read as absent, the model answered null in {u['answered_null']:,} of {u['n']:,} cases "
          f"({pct(u['answered_null'], u['n'])}). Recombining the answers with null read as false, a reading decided "
          f"after the results were seen, gives item accuracy {nf['grid']:.3f} on the grid, {nf['flat']:.3f} on the flat "
          f"design and {nf['not_pairs']:.3f} on the NOT pairs, against {g[PC]['overall']['accuracy']:.3f}, "
          f"{f[PC]['overall']['accuracy']:.3f} and {n[PC]['overall']['accuracy']:.3f} as run.", "",
          "### S3.8 Data notes", "",
          "`results/DISCREPANCIES.md` records four points about the v3 result files: a result file's own "
          "`metrics.overall_accuracy` counts a failed call as a \"not met\" answer, whereas the report and this paper "
          "count it as wrong (entry 32); the cached gpt-6.2-sol file's temperature fields (entry 33); the item refused "
          "by the safety filter (entry 34); and the 115 re-asked gpt-6.2-sol calls (entry 35).", ""]
    return "\n".join(s)


PC = "openai_per_condition:gpt-4o-mini:p3-pc"


# --------------------------------------------------------------------------- S4
def s4() -> str:
    item = load_items(ROOT / "data/processed/v3/grid.json")[EXAMPLE_ITEM]
    _, user = OpenAILLMModel._build_prompt(SimpleNamespace(prompt_version="3"), item)
    _, user_pc = PerConditionMixin._build_prompt(SimpleNamespace(), item)
    s = ["## S4. Prompts", "",
         "The prompts are defined in `criterialogic/models/llm_api.py`; the patient renderer is renderer v3. Each "
         "call sends one system message and one user message. Prompt 3 and the step-by-step prompt share the user "
         "message and differ only in the system message; the per-condition prompt lists the conditions without the "
         "logical structure. The adapter requests JSON output (`response_format` of type `json_object`) and "
         "temperature 0, and sets the reasoning effort where the model has one; it sets no limit on output length.", "",
         "### S4.1 System message, prompt 3", "", code(system_prompt("3")),
         "### S4.2 System message, step by step", "", code(system_prompt("3-cot")),
         "### S4.3 System message, per condition", "", code(system_prompt("3-pc")),
         f"### S4.4 User message for one grid item (`{EXAMPLE_ITEM}`: depth 2, 14 conditions), prompt 3 and step by step",
         "", code(user),
         "### S4.5 User message for the same item, per condition", "", code(user_pc),
         f"The gold label of this item is \"{'met' if item.gold else 'not met'}\".", ""]
    return "\n".join(s)


# --------------------------------------------------------------------------- S5
def s5() -> str:
    rv = load("results/real_criteria_verified.json")
    s = ["## S5. Real-criteria arm: mapped registry criteria, their verification, and gpt-4o-mini's accuracy", "",
         "Release 0.3 also has a real-criteria arm: criteria segmented verbatim from the same snapshot's eligibility "
         "text and mapped onto the logical form, keeping the polarity of the list they came from. The mapper prefers "
         "precision to recall: a sentence it cannot map faithfully is skipped and counted. Each criterion is paired "
         "with two synthetic patient records, and the evaluator labels each pair from the mapped form. gpt-4o-mini "
         "answered these items under prompt v2 on 7 September 2026; the arm is not part of the paper's analysis.", "",
         "The gold label is the evaluator's verdict on the mapped form, while the model sees the verbatim criterion "
         "and the form. Where the form does not say what the sentence says, the label can be wrong for the sentence. "
         f"Each of the {rv['n_criteria_total']} mapped criteria was therefore checked against its sentence "
         f"(`annotation/arm1_verification.csv`, rule in `annotation/ARM1_VERIFICATION.md`; first pass AI-assisted, "
         f"every verdict confirmed by the author): {rv['n_criteria_total'] - rv['n_criteria_dropped']} kept, "
         f"{rv['n_criteria_dropped']} dropped. A criterion is kept when the form expresses every condition the "
         "sentence imposes with the same meaning; examples, wording that adds nothing testable, the setting or method "
         "of confirmation, and a dropped alternative of an OR (which cannot change the label) are allowed. It is "
         "dropped for a missing condition or qualifier, an inverted reading, a wrong entity, threshold or time window, "
         "or a sentence fragment parsed as an entity. The headline subset further leaves out items in which a "
         "condition without a time limit has a finding recorded as present but not current, because prompt v2 renders "
         "it as \"present, not currently active\" while the evaluator counts it as met.", ""]
    rows = []
    for k, label in (("all_items", "All items"), ("verified_criteria", "Verified criteria"),
                     ("verified_no_currency_convention", "Verified, without currency-convention items (headline)")):
        v = rv[k]
        rows.append([label, v["n_items"], v["n_criteria"], v["n_trials"], v["n_errors"],
                     acc_ci(v["accuracy"], v["wilson_95"]), f"{v['balanced_accuracy']:.3f}",
                     f"{v['gold_met_rate']:.3f}", f"{v['model_met_rate']:.3f}"])
    s.append(table("Table S5.1. gpt-4o-mini (prompt v2) on the real-criteria arm.",
                   ["Subset", "Items", "Criteria", "Trials", "Errors", "Accuracy (95% CI)", "Balanced accuracy",
                    "Gold met", "Model says met"], rows,
                   "`results/real_criteria_verified.json` (`scripts/rescore_real_criteria.py`), from "
                   "`results/real_criteria__openai.json`."))
    return "\n".join(s)


# --------------------------------------------------------------------------- S6
def s6() -> str:
    ag = load("results/agreement.json")
    o = ag["overall"]
    s = ["## S6. Error-cause annotation: codebook and agreement between two annotators", "",
         f"All {ag['n_shared_items']} errors that gpt-4o-mini made under prompt v2 in release 0.3, the "
         f"{ag['by_arm']['real_criteria']['n']} on the real-criteria arm (S5) and the "
         f"{ag['by_arm']['compositional']['n']} on the original depth sweep (S2.1), were each assigned one cause by two "
         "annotators, independently and blind to "
         "each other, using the codebook in S6.1. A heuristic labeller's output was held back from both. The "
         "annotation concerns those earlier runs, not the v3 runs of the paper; the labels are released in "
         "`annotation/annotator1_labels.csv` and `annotation/annotator2_labels.csv`.", "",
         "### S6.2 Agreement", ""]
    rows = [["All errors", o["n"], f"{o['kappa']:.3f} ({ci(o['ci_95'])})", f"{o['percent_agreement'] * 100:.1f}%"]]
    for arm, label in (("real_criteria", "Real criteria"), ("compositional", "Generated nested logic")):
        v = ag["by_arm"][arm]
        rows.append([label, v["n"], f"{v['kappa']:.3f} ({ci(v['ci_95'])})", f"{v['percent_agreement'] * 100:.1f}%"])
    s.append(table("Table S6.1. Cohen's kappa between the two annotators (95% bootstrap interval, "
                   f"{o['n_bootstrap']:,} resamples).", ["Errors", "n", "Kappa (95% CI)", "Raw agreement"], rows,
                   "`results/agreement.json` (`scripts/annotation_report.py`)."))
    rows = [[c, v["n_annotator_1"], v["n_annotator_2"], v["n_both"],
             "–" if v["kappa_one_vs_rest"] is None else num(v["kappa_one_vs_rest"])]
            for c, v in o["per_category"].items()]
    s.append(table("Table S6.2. Labels per category and one-against-rest kappa.",
                   ["Category", "Annotator 1", "Annotator 2", "Both", "Kappa"], rows,
                   "`results/agreement.json` (`overall.per_category`)."))
    cj = ag["clinical_judgement"]
    s += [f"Either annotator flagged {cj['n_flagged']} errors ({cj['fraction_flagged'] * 100:.1f}%) as needing clinical "
          f"judgement (annotator 1: {cj['flagged_by_annotator1']}, annotator 2: {cj['flagged_by_annotator2']}); the "
          f"two agreed on the flag for {cj['flag_agreement'] * 100:.1f}% of errors. Only `temporal` was applied "
          f"reliably (kappa {o['per_category']['temporal']['kappa_one_vs_rest']:.3f}).", "",
          "### S6.1 Codebook", "",
          "The codebook (`docs/CODEBOOK.md`, version 1.0) as the annotators used it, without its revision log:", "",
          demote(_strip_title(_codebook()), 2), ""]
    # the codebook belongs before the agreement tables
    text = "\n".join(s)
    head, rest = text.split("### S6.2 Agreement", 1)
    agreement, codebook = rest.split("### S6.1 Codebook", 1)
    return head + "### S6.1 Codebook" + codebook + "\n### S6.2 Agreement" + agreement


def _codebook() -> str:
    text = (ROOT / "docs" / "CODEBOOK.md").read_text(encoding="utf-8")
    return text.split("\n## 6. Revision history")[0].rstrip().rstrip("-").rstrip()


def _strip_title(md: str) -> str:
    lines = md.splitlines()
    return "\n".join(lines[1:]) if lines and lines[0].startswith("# ") else md


# --------------------------------------------------------------------------- S7
def s7() -> str:
    c = load("results/chia_sizes.json")
    t = c["trials"]
    q = c["quantiles"]
    s = ["## S7. Chia: how large real criteria and whole trials are", "",
         "Chia (CC BY 4.0, doi:10.6084/m9.figshare.11855817) annotates the inclusion and exclusion criteria of 1,000 "
         "Phase IV trials in brat format. `scripts/chia_sizes.py` (with `criterialogic/data/chia.py`) reads "
         "`chia_with_scope.zip`, splits each list into criterion lines, and counts on each line the annotated domain "
         "entities of types Condition, Device, Drug, Measurement, Observation, Person, Procedure and Visit, the "
         "analogue of a condition in this resource. Lines without such an entity are left out. A trial's size is the "
         "sum over both of its lists, the size of one question that asks whether a patient is eligible for the "
         "trial. Run it with `make chia-sizes CHIA=data/external/chia_with_scope.zip`; Chia is not redistributed.", "",
         f"The corpus yields {c['n_criteria_with_entities']:,} criterion lines with at least one domain entity and "
         f"{c['n_lines_without_entities']:,} without ({c['n_criteria_with_entities'] + c['n_lines_without_entities']:,} "
         f"in all, the count reported for Chia), from {t['n_trials']:,} trials with at least one annotated criterion. "
         f"{c['with_or_group'] * 100:.1f}% of criteria contain an OR group and {c['with_negation'] * 100:.1f}% a negation.", ""]
    s.append(table("Table S7.1. Conditions (annotated domain entities) per criterion line and per trial.",
                   ["Statistic", "Per criterion", "Per trial, both lists", "Inclusion list", "Exclusion list"], [
                       ["Mean", f"{c['mean']:.2f}", f"{t['conditions_per_trial']['mean']:.2f}",
                        f"{t['inclusion_conditions_per_trial']['mean']:.2f}", f"{t['exclusion_conditions_per_trial']['mean']:.2f}"],
                       ["Median", f"{q['p50']:g}", f"{t['conditions_per_trial']['p50']:g}",
                        f"{t['inclusion_conditions_per_trial']['p50']:g}", f"{t['exclusion_conditions_per_trial']['p50']:g}"],
                       ["75th percentile", f"{q['p75']:g}", f"{t['conditions_per_trial']['p75']:g}",
                        f"{t['inclusion_conditions_per_trial']['p75']:g}", f"{t['exclusion_conditions_per_trial']['p75']:g}"],
                       ["90th percentile", f"{q['p90']:g}", f"{t['conditions_per_trial']['p90']:g}",
                        f"{t['inclusion_conditions_per_trial']['p90']:g}", f"{t['exclusion_conditions_per_trial']['p90']:g}"],
                       ["95th percentile", f"{q['p95']:g}", f"{t['conditions_per_trial']['p95']:g}",
                        f"{t['inclusion_conditions_per_trial']['p95']:g}", f"{t['exclusion_conditions_per_trial']['p95']:g}"],
                       ["Maximum", f"{c['max']}", f"{t['conditions_per_trial']['max']}",
                        f"{t['inclusion_conditions_per_trial']['max']}", f"{t['exclusion_conditions_per_trial']['max']}"],
                   ], "`results/chia_sizes.json`."))
    rows = [[sz, f"{c['share_at_least'][sz] * 100:.2f}%", f"{t['share_at_least'][sz] * 100:.2f}%",
             f"{t['inclusion_share_at_least'][sz] * 100:.2f}%", f"{t['exclusion_share_at_least'][sz] * 100:.2f}%"]
            for sz in c["share_at_least"]]
    s.append(table("Table S7.2. Share of criteria and trials with at least a given number of conditions.",
                   ["At least", "Criteria", "Trials, both lists", "Inclusion list", "Exclusion list"], rows,
                   "`results/chia_sizes.json`."))
    s += [f"Criteria per trial: median {t['criteria_per_trial']['p50']:g} (interquartile range "
          f"{t['criteria_per_trial']['p25']:g}–{t['criteria_per_trial']['p75']:g}), 90th percentile "
          f"{t['criteria_per_trial']['p90']:g}, maximum {t['criteria_per_trial']['max']}. Accuracy at the benchmark's "
          "sizes is in S3 and in Figure 1b of the paper.", ""]
    return "\n".join(s)


# --------------------------------------------------------------------------- S8
def s8() -> str:
    ds = _strip_title((ROOT / "DATASHEET.md").read_text(encoding="utf-8"))
    return "\n".join(["## S8. Datasheet for the dataset", "",
                      "`DATASHEET.md` as released:", "", demote(ds, 2), ""])


# --------------------------------------------------------------------------- document
def build() -> str:
    from criterialogic import __version__
    intro = [
        "# Supplementary material",
        "",
        "**CriteriaLogic: Expression size, not nesting depth, limits large language models on clinical-trial "
        "eligibility logic**",
        "",
        f"Generated by `scripts/cmpb_supplement.py` from release {__version__} of the CriteriaLogic repository "
        "(https://github.com/DanielMartin-Arogyasami/criterialogic; all versions archived on Zenodo, "
        "doi:10.5281/zenodo.24236661). Every table names the released file it comes from; the per-item predictions "
        "behind them are in `results/`.",
        "",
        "- S1. Logical-form schema, item generators and the evaluator's rules",
        "- S2. Earlier item sets: the confound, the size-matched and fixed-depth designs, and the operator-rule check",
        "- S3. Full results and run records",
        "- S4. Prompts",
        "- S5. Real-criteria arm: mapped registry criteria, their verification, and gpt-4o-mini's accuracy",
        "- S6. Error-cause annotation: codebook and agreement between two annotators",
        "- S7. Chia: how large real criteria and whole trials are",
        "- S8. Datasheet for the dataset",
        "",
    ]
    return "\n".join(intro) + "\n" + "\n".join(f() for f in (s1, s2, s3, s4, s5, s6, s7, s8))


def main() -> None:
    ap = argparse.ArgumentParser(description="Assemble the CMPB paper's supplement S1-S8.")
    ap.add_argument("--out", type=Path, default=ROOT / "supplement" / "cmpb" / "supplement.md")
    a = ap.parse_args()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(build(), encoding="utf-8", newline="\n")
    print(f"[wrote] {a.out}")


if __name__ == "__main__":
    main()
