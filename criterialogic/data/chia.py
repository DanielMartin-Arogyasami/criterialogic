"""How large real eligibility criteria are, measured on the Chia corpus.

Chia (Kury et al., Scientific Data 2020; doi:10.1038/s41597-020-00620-0) annotates the
eligibility criteria of 1,000 Phase IV trials in brat standoff format. The data are on
figshare under CC BY 4.0 (doi:10.6084/m9.figshare.11855817) as ``chia_with_scope.zip``
and ``chia_without_scope.zip``. They are not redistributed here; download one and pass
its path.

Each trial has ``<NCT>_inc.txt``/``.ann`` and ``<NCT>_exc.txt``/``.ann``. A ``.txt`` file
holds one criterion per line, and the ``.ann`` file annotates spans of the whole file:

* ``T`` lines are entities: ``T3<TAB>Condition 10 25<TAB>type 2 diabetes``. Offsets can
  be discontinuous (``10 15;20 25``) and are sometimes off by a few characters, so a
  mention that is not found at its offsets is looked for nearby, as BigBio's loader does.
* ``R`` lines are binary relations: ``R1<TAB>Has_value Arg1:T3 Arg2:T4``.
* ``*`` lines are n-ary OR groups: ``*<TAB>OR T5 T6 T7``.

The size of a criterion is its number of *domain* entities (Condition, Device, Drug,
Measurement, Observation, Person, Procedure, Visit): the things a patient record is
checked against, which is what a CriteriaLogic leaf is. Field and construct entities
(Value, Temporal, Negation, Qualifier, Scope and so on) modify leaves and are counted
separately. OR groups and Negation entities are reported as a rough guide to logical
structure; Chia does not encode full nesting depth, so none is estimated.
"""
from __future__ import annotations

import io
import re
import zipfile
from collections.abc import Iterable
from pathlib import Path

DOMAIN_TYPES = ("Condition", "Device", "Drug", "Measurement", "Observation", "Person", "Procedure", "Visit")
_MAX_OFFSET_CORRECTION = 100
_ARG = re.compile(r"^Arg\d+:")


def parse_ann(text: str) -> tuple[dict[str, dict], list[dict]]:
    """Entities by id, and relations (binary ``R`` lines and n-ary ``*`` lines)."""
    entities: dict[str, dict] = {}
    relations: list[dict] = []
    for line in text.splitlines():
        if not line.strip() or "\t" not in line:
            continue
        parts = line.split("\t")
        ident, body = parts[0], parts[1] if len(parts) > 1 else ""
        if ident.startswith("T"):
            head, _, coords = body.partition(" ")
            nums = [int(n) for n in re.findall(r"\d+", coords)]
            if not nums:
                continue
            entities[ident] = {"type": head.strip(), "start": min(nums), "end": max(nums),
                               "mention": parts[2] if len(parts) > 2 else ""}
        elif ident.startswith("R"):
            fields = body.split()
            if fields:
                args = [_ARG.sub("", f) for f in fields[1:]]
                relations.append({"type": fields[0], "args": args})
        elif ident == "*":
            fields = body.split()
            if fields:
                relations.append({"type": fields[0], "args": [_ARG.sub("", f) for f in fields[1:]]})
    return entities, relations


def _fix_offset(doc: str, ent: dict) -> int:
    """Start offset of the entity, moved to where its mention actually is if needed."""
    mention = ent["mention"].strip()
    start = ent["start"]
    if not mention or doc[start:start + len(mention)] == mention:
        return start
    for delta in range(1, _MAX_OFFSET_CORRECTION + 1):
        for s in (start - delta, start + delta):
            if 0 <= s and doc[s:s + len(mention)] == mention:
                return s
    return start


def criteria_from_document(doc: str, ann: str, source: str = "") -> list[dict]:
    """One row per non-empty line of a ``.txt`` file: its entity and relation counts."""
    entities, relations = parse_ann(ann)
    starts, pos = [], 0
    lines = doc.split("\n")
    for ln in lines:
        starts.append(pos)
        pos += len(ln) + 1

    def line_of(offset: int) -> int:
        lo, hi = 0, len(starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if starts[mid] <= offset:
                lo = mid
            else:
                hi = mid - 1
        return lo

    ent_line = {tid: line_of(_fix_offset(doc, e)) for tid, e in entities.items()}
    rows = [{"source": source, "line": i, "domain_entities": 0, "other_entities": 0,
             "or_groups": 0, "negations": 0, "by_type": {}} for i in range(len(lines))]
    for tid, e in entities.items():
        r = rows[ent_line[tid]]
        r["by_type"][e["type"]] = r["by_type"].get(e["type"], 0) + 1
        if e["type"] in DOMAIN_TYPES:
            r["domain_entities"] += 1
        else:
            r["other_entities"] += 1
        if e["type"] == "Negation":
            r["negations"] += 1
    for rel in relations:
        if rel["type"].upper() == "OR":
            members = [a for a in rel["args"] if a in ent_line]
            if members:
                rows[ent_line[members[0]]]["or_groups"] += 1
    return [r for r, text in zip(rows, lines) if text.strip()]


def _pairs_from_dir(root: Path) -> Iterable[tuple[str, str, str]]:
    for txt in sorted(root.rglob("*.txt")):
        ann = txt.with_suffix(".ann")
        if ann.is_file():
            yield (txt.stem, txt.read_text(encoding="utf-8", errors="replace"),
                   ann.read_text(encoding="utf-8", errors="replace"))


def _pairs_from_zip(path: Path) -> Iterable[tuple[str, str, str]]:
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        for name in sorted(n for n in names if n.endswith(".txt")):
            ann = name[:-4] + ".ann"
            if ann not in names:
                continue
            read = lambda n: io.TextIOWrapper(z.open(n), encoding="utf-8", errors="replace").read()  # noqa: E731
            yield Path(name).stem, read(name), read(ann)


def load_chia(path: str | Path) -> list[dict]:
    """Every criterion in a Chia directory or zip, with its counts."""
    p = Path(path)
    pairs = _pairs_from_zip(p) if p.suffix == ".zip" else _pairs_from_dir(p)
    rows: list[dict] = []
    for stem, doc, ann in pairs:
        if not (stem.endswith("_inc") or stem.endswith("_exc")):
            continue
        for r in criteria_from_document(doc, ann, stem):
            r["list"] = "inclusion" if stem.endswith("_inc") else "exclusion"
            rows.append(r)
    if not rows:
        raise SystemExit(f"No Chia criteria found under {p}. Expected <NCT>_inc.txt/.ann pairs.")
    return rows


def _quantile(sorted_vals: list[int], q: float) -> float:
    if not sorted_vals:
        return float("nan")
    i = q * (len(sorted_vals) - 1)
    lo, hi = int(i), min(int(i) + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (i - lo)


def size_summary(rows: list[dict], thresholds: Iterable[int] = (2, 4, 7, 14, 28, 56, 112)) -> dict:
    """Distribution of domain entities per criterion, and the share at or above each size."""
    annotated = [r for r in rows if r["domain_entities"] > 0]
    sizes = sorted(r["domain_entities"] for r in annotated)
    n = len(sizes)
    out = {
        "n_criteria_with_entities": n,
        "n_lines_without_entities": len(rows) - n,
        "n_documents": len({r["source"] for r in rows}),
        "mean": round(sum(sizes) / n, 3) if n else None,
        "quantiles": {f"p{int(q * 100)}": round(_quantile(sizes, q), 2)
                      for q in (0.5, 0.75, 0.9, 0.95, 0.99)},
        "max": sizes[-1] if sizes else None,
        "share_at_least": {str(t): round(sum(1 for s in sizes if s >= t) / n, 4) if n else None
                           for t in thresholds},
        "with_or_group": round(sum(1 for r in annotated if r["or_groups"]) / n, 4) if n else None,
        "with_negation": round(sum(1 for r in annotated if r["negations"]) / n, 4) if n else None,
        "histogram": {},
    }
    for s in sizes:
        out["histogram"][str(s)] = out["histogram"].get(str(s), 0) + 1
    for lst in ("inclusion", "exclusion"):
        sub = sorted(r["domain_entities"] for r in annotated if r.get("list") == lst)
        if sub:
            out[f"{lst}_median"] = round(_quantile(sub, 0.5), 2)
            out[f"{lst}_p95"] = round(_quantile(sub, 0.95), 2)
    return out


def trial_of(source: str) -> str:
    """The trial a list belongs to: ``NCT00050349_inc`` -> ``NCT00050349``."""
    return re.sub(r"_(inc|exc)$", "", source)


def trial_summary(rows: list[dict], thresholds: Iterable[int] = (2, 4, 7, 14, 28, 56, 112)) -> dict:
    """Per trial: its criteria and domain entities added up over both of its lists.

    Deciding whether a patient can join a trial combines every one of its criteria (each
    inclusion criterion holds and no exclusion criterion applies), so the size of that one
    question is the trial's total, not one criterion's. Trials with no annotated criterion
    are left out, as lines with no entity are in ``size_summary``.
    """
    per: dict[str, dict[str, int]] = {}
    for r in rows:
        if r["domain_entities"] <= 0:
            continue
        t = per.setdefault(trial_of(r["source"]),
                           {"criteria": 0, "conditions": 0, "inclusion": 0, "exclusion": 0})
        t["criteria"] += 1
        t["conditions"] += r["domain_entities"]
        if r.get("list") in ("inclusion", "exclusion"):
            t[r["list"]] += r["domain_entities"]
    n = len(per)

    def dist(key: str) -> dict:
        vals = sorted(v[key] for v in per.values())
        return {"mean": round(sum(vals) / n, 2) if n else None,
                **{f"p{int(q * 100)}": round(_quantile(vals, q), 2) for q in (0.1, 0.25, 0.5, 0.75, 0.9, 0.95)},
                "max": vals[-1] if vals else None}

    def share(key: str) -> dict:
        return {str(t): round(sum(1 for v in per.values() if v[key] >= t) / n, 4) if n else None
                for t in thresholds}

    return {
        "n_trials": n,
        "criteria_per_trial": dist("criteria"),
        "conditions_per_trial": dist("conditions"),
        "inclusion_conditions_per_trial": dist("inclusion"),
        "exclusion_conditions_per_trial": dist("exclusion"),
        "share_at_least": share("conditions"),
        "inclusion_share_at_least": share("inclusion"),
        "exclusion_share_at_least": share("exclusion"),
    }
