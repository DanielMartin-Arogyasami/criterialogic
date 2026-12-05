#!/usr/bin/env python3
"""Build the v3 item sets and run a model on them.

    python scripts/run_v3.py --build-only            # write the three item sets, nothing else
    python scripts/run_v3.py                         # offline check: oracle, negation-blind, operator rule
    python scripts/run_v3.py --model openai --llm-model gpt-4o-mini --replicates 2
    python scripts/run_v3.py --model openai --llm-model gpt-4o-mini --prompt-version 3-cot --replicates 2
    python scripts/run_v3.py --model openai --llm-model o4-mini --reasoning-effort medium --replicates 2
    python scripts/run_v3.py --model openrouter --llm-model meta-llama/llama-3.3-70b-instruct --replicates 2
    python scripts/run_v3.py --model openai_per_condition --llm-model gpt-4o-mini --replicates 2

The designs are described in docs/V3_DESIGN.md and criterialogic/tasks/balanced.py:
``grid`` (depth 2-6 x 14-112 leaves), ``flat`` (one AND or OR, k settling atoms at a set
position) and ``not_pairs`` (a NOT around the whole criterion in three equivalent forms).
Every label is balanced within each root operator, so the operator rule scores 0.5.

The item sets are deterministic. If a set already exists in --items-dir it is
regenerated in memory and must match byte for byte; a mismatch stops the run, because
results computed on a set the code no longer produces cannot be reproduced.

Writes:
    data/processed/v3/<design>.json                      the item set
    results/v3/<design>/<adapter>__<model>__p<prompt>[__effort-<e>]__r<replicate>.json
    results/v3/<design>/<offline model>.json             for the offline diagnostics

Each LLM result file records, per item, the dated model the API says answered, its
system fingerprint and token usage, so a reader can see exactly what was run.
Then run ``python scripts/v3_report.py`` for the analysis.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from criterialogic.eval.runner import run_task
from criterialogic.models import LLM_MODELS, PER_CONDITION_MODELS, REGISTRY, V3_OFFLINE_MODELS
from criterialogic.tasks.balanced import DESIGNS, generate_v3_items


def _dump(items) -> str:
    return json.dumps([it.model_dump(mode="json") for it in items], indent=2) + "\n"


def build_items(design: str, args, items_dir: Path):
    kwargs: dict = {"seed": args.seed}
    if design in ("grid", "not_pairs"):
        kwargs["n_per_cell"] = args.n_per_cell
    else:
        kwargs["n_per_combo"] = args.n_per_combo
    items = generate_v3_items(design, **kwargs)
    path = items_dir / f"{design}.json"
    text = _dump(items)
    if path.is_file() and not args.rebuild:
        if path.read_text(encoding="utf-8").replace("\r\n", "\n") != text:
            sys.exit(f"{path} differs from what the code generates now. Results on it would not be "
                     f"reproducible. Use --rebuild to overwrite it (and rerun every model), or a "
                     f"different --items-dir for non-default parameters.")
        print(f"[items] {path}: {len(items)} items, matches the generator")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        print(f"[wrote] {path}: {len(items)} items")
    return items, path


def result_stem(name: str, model, replicate: int) -> str:
    if name in V3_OFFLINE_MODELS:
        return name
    info = model.info()
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", info["model"]).strip("_")
    stem = f"{name}__{slug}__p{info['prompt_version']}"
    if info.get("reasoning_effort"):
        stem += f"__effort-{info['reasoning_effort']}"
    return f"{stem}__r{replicate}"


def make_model(name: str, args, replicate: int):
    if name in V3_OFFLINE_MODELS:
        return REGISTRY[name]()
    kwargs: dict = {"model": args.llm_model, "replicate": replicate,
                    "temperature": None if args.temperature == "none" else float(args.temperature),
                    "reasoning_effort": args.reasoning_effort, "max_tokens": args.max_tokens}
    if args.concurrency:
        kwargs["concurrency"] = args.concurrency
    if name in LLM_MODELS:
        kwargs["prompt_version"] = args.prompt_version
    return REGISTRY[name](**kwargs)


def main() -> None:
    ap = argparse.ArgumentParser(description="Build the v3 item sets and run a model on them.")
    ap.add_argument("--designs", default=",".join(DESIGNS),
                    help=f"Comma-separated subset of {', '.join(DESIGNS)}.")
    ap.add_argument("--model", choices=sorted(REGISTRY), default=None,
                    help="Default: the offline diagnostics (no key, no network).")
    ap.add_argument("--llm-model", default="gpt-4o-mini", help="Model ID sent to the API.")
    ap.add_argument("--prompt-version", choices=("3", "3-cot"), default="3",
                    help="For chat adapters. Per-condition adapters always use 3-pc.")
    ap.add_argument("--replicates", type=int, default=1, help="Runs per item (replicate 0..N-1).")
    ap.add_argument("--replicate-start", type=int, default=0)
    ap.add_argument("--temperature", default="0.0", help="A number, or 'none' to send no temperature.")
    ap.add_argument("--reasoning-effort", default=None, help="e.g. low, medium, high (reasoning models).")
    ap.add_argument("--max-tokens", type=int, default=None)
    ap.add_argument("--concurrency", type=int, default=None)
    ap.add_argument("--seed", type=int, default=29)
    ap.add_argument("--n-per-cell", type=int, default=40, help="grid and not_pairs; a multiple of 4.")
    ap.add_argument("--n-per-combo", type=int, default=2, help="flat: items per (k, position).")
    ap.add_argument("--items-dir", default="data/processed/v3")
    ap.add_argument("--outdir", default="results/v3")
    ap.add_argument("--build-only", action="store_true")
    ap.add_argument("--rebuild", action="store_true", help="Overwrite item sets that differ.")
    args = ap.parse_args()

    designs = [d.strip() for d in args.designs.split(",") if d.strip()]
    unknown = sorted(set(designs) - set(DESIGNS))
    if unknown:
        sys.exit(f"Unknown design(s) {unknown}; choose from {DESIGNS}.")
    if args.model and args.model not in (*LLM_MODELS, *PER_CONDITION_MODELS, *V3_OFFLINE_MODELS):
        sys.exit(f"{args.model} is not an LLM adapter or a v3 offline model.")
    items_dir, outdir = Path(args.items_dir), Path(args.outdir)

    sets = {d: build_items(d, args, items_dir) for d in designs}
    if args.build_only:
        return

    names = [args.model] if args.model else V3_OFFLINE_MODELS
    replicates = range(args.replicate_start, args.replicate_start + max(1, args.replicates))
    for name in names:
        reps = [0] if name in V3_OFFLINE_MODELS else list(replicates)
        if name not in V3_OFFLINE_MODELS:
            n_calls = sum(len(items) for items, _ in sets.values()) * len(reps)
            print(f"[plan] {name} {args.llm_model}: {n_calls} API calls "
                  f"({len(reps)} replicate(s) over {', '.join(designs)}); responses are cached.")
        for rep in reps:
            for design, (items, items_path) in sets.items():
                model = make_model(name, args, rep)  # fresh per design, so its call log is this design's
                res = run_task(model, items, seed=args.seed)
                res["v3"] = {"design": design, "replicate": rep, "items_file": items_path.as_posix(),
                             "generator": items[0].criterion.metadata.get("generator"),
                             "generator_version": items[0].criterion.metadata.get("generator_version"),
                             "atom_set_sha256": items[0].criterion.metadata.get("atom_set_sha256")}
                log = getattr(model, "call_log", {})
                for row in res["per_item_predictions"]:
                    if log.get(row["item_id"]):
                        row["call"] = log[row["item_id"]]
                res["model"] = model.info()  # after the calls, so served models are included
                path = outdir / design / f"{result_stem(name, model, rep)}.json"
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps(res, indent=2, default=str) + "\n", encoding="utf-8", newline="\n")
                acc = res["metrics"].get("overall_accuracy")
                print(f"[wrote] {path}  accuracy {acc:.3f}" if acc is not None else f"[wrote] {path}")
                dropped = res["model"].get("dropped_parameters") or []
                if dropped:
                    print(f"[warn] the API refused {', '.join(dropped)}, so it was not sent for this run. "
                          f"The result file records this; check it is what you intended.")
                n_abstain = sum(1 for r in res["per_item_predictions"] if r.get("abstain"))
                if n_abstain:
                    print(f"[warn] {n_abstain} item(s) abstained (API or parse errors); they count as errors.")
    print("\nNext: python scripts/v3_report.py")


if __name__ == "__main__":
    main()
