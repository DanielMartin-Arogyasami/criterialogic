"""Arm 2, v3 designs: the label is chosen first, and it is balanced within each root operator.

Why the released balanced designs needed replacing
--------------------------------------------------
The size-matched and size-sweep sets (:mod:`criterialogic.tasks.size_matched`) sample
every fact independently and keep drawing items until half are met. That balances the
label overall but not within the root operator. A large AND is almost never met by
chance and a large OR almost always is, so the accepted items sort themselves: in the
released size sweep at 112 leaves, 38 AND-rooted items are not met and 1 is met. A rule
that never reads the patient (AND means "not met", OR means "met", flipped under a root
NOT) scores 0.77, 0.70, 0.84, 0.95 and 0.97 at 7, 14, 28, 56 and 112 leaves.

The v3 generators reverse the order: draw the tree, choose the label, then choose facts
that produce it. Every (root operator, label) cell gets the same number of items, so the
operator rule (:class:`criterialogic.models.naive.OperatorShortcutModel`) scores exactly
0.5 in every cell of every design. The oracle still computes every gold label, and each
item is checked against the label it was built for.

How facts are chosen
--------------------
For a group whose target value forces every operand (AND that holds, OR that fails),
every operand gets that value. Otherwise the operands' values are drawn independently
with probability ``p_true`` and redrawn until at least one operand settles the group
(a false operand of an AND, a true operand of an OR). That is the independent sampler
of the released sets, conditioned on the label. NOT flips the target. At a leaf, a fact
is built that makes the atom true or false:

* A plain condition that should hold is listed as present. One that should not hold is
  either left unlisted or listed as absent / negative, at random.
* A measurement is always listed with a value, placed within 2.5 units of the bound on
  the required side. No v3 label therefore depends on how an unknown is resolved.
* Currency ("currently active" or not) is recorded only for an atom that asks about
  current status. Elsewhere it is left unrecorded and is not rendered, so the prompt
  never calls a finding "not currently active" when the criterion places no time limit
  on it. In the released sets 97% of present findings were rendered that way, and about
  70% of those sat on atoms with no time limit, which the oracle counts as met.
* A windowed temporal atom that is listed always has a recency.

Atoms come from the ClinicalTrials.gov pool minus the excluded fragments
(:mod:`criterialogic.data.atom_filters`), and no entity appears twice in one item, so
two atoms can never ask for contradictory facts about the same entity.

The three designs
-----------------
``grid``
    Depth 2-6 crossed with 14, 28, 56 and 112 leaves, with groups and NOT nodes in the
    size-matched ratio (6 groups and 4 NOTs per 14 leaves). AND and OR alternate along
    every path, so canonical depth equals nominal depth. The root is never negated here;
    a NOT around the whole criterion is the third design's subject.
``flat``
    One AND or one OR over 7 to 112 atoms, no NOTs. On the side the root settles (AND
    not met, OR met), exactly ``k`` atoms (1, 2 or 4) settle it, placed at the start, in
    the middle or at the end of the rendered criterion. The other half of the items
    needs every atom checked (AND met, OR not met). This tests how many conditions fail
    and where they sit.
``not_pairs``
    Depth 3 with 14 and 56 leaves under a NOT around the whole criterion, NOTs elsewhere
    only on atoms. Each item comes in three logically equivalent versions with the same
    patient, gold label, depth and canonical depth: ``whole`` (the NOT around the whole
    criterion), ``one_level`` (De Morgan applied once, at the root, so the NOT moves onto
    each top-level operand) and ``to_atoms`` (every NOT pushed down to the atoms).
    Comparing a model across the versions isolates the outer NOT.

Generation is deterministic in (design, seed, parameters, filtered pool). Each cell has
its own random stream, so changing one cell's size does not change the others.
"""
from __future__ import annotations

import random
from collections.abc import Sequence
from pathlib import Path

from criterialogic.data.atom_filters import FILTER_VERSION, atom_set_digest, filtered_atoms
from criterialogic.data.atom_pool import CTGOV, DEFAULT_POOL_PATH, AtomPool, load_pool
from criterialogic.oracle import _TO_DAYS, Fact, PatientFacts, _check_numeric, evaluate, is_met
from criterialogic.schema.logical_form import (
    Atom,
    BooleanGroup,
    BoolOp,
    Comparator,
    Expression,
    LogicalForm,
    Not,
    NumericConstraint,
    Polarity,
    TemporalConstraint,
    TemporalOp,
    canonicalize,
)
from criterialogic.tasks.base import Item, expression_depth
from criterialogic.tasks.size_matched import _check_params, _skeleton

TASK_NAME = "compositional"  # scored and reported like every other compositional set
GENERATOR = "balanced_v3"
GENERATOR_VERSION = "1"
DESIGNS = ("grid", "flat", "not_pairs")

GRID_DEPTHS = (2, 3, 4, 5, 6)
GRID_LEAVES = (14, 28, 56, 112)
FLAT_LEAVES = (7, 14, 28, 56, 112)
FLAT_K = (1, 2, 4)
FLAT_POSITIONS = ("start", "middle", "end")
NOT_PAIR_LEAVES = (14, 56)
NOT_PAIR_DEPTH = 3
NOT_PAIR_VERSIONS = ("whole", "one_level", "to_atoms")

#: Values are placed within this distance of a numeric bound, as in the released sampler.
NUMERIC_SPREAD = 2.5
_MAX_TRIES = 200


# --------------------------------------------------------------------------- #
# Shape helpers
# --------------------------------------------------------------------------- #
def grid_shape(n_leaves: int) -> tuple[int, int]:
    """Groups and NOT nodes for a leaf count, in the size-matched ratio (6 and 4 per 14)."""
    return round(n_leaves * 6 / 14), round(n_leaves * 4 / 14)


def decisive_indices(n: int, k: int, position: str) -> list[int]:
    """Which of ``n`` operands settle the group: ``k`` of them at the start, middle or end."""
    if not 1 <= k <= n:
        raise ValueError(f"k must lie in 1..{n}; got {k}")
    if position == "start":
        return list(range(k))
    if position == "end":
        return list(range(n - k, n))
    if position == "middle":
        s = (n - k) // 2
        return list(range(s, s + k))
    raise ValueError(f"position must be one of {FLAT_POSITIONS}; got {position!r}")


def push_negations(expr: Expression, negate: bool = False) -> Expression:
    """Negation normal form: every NOT pushed down to the atoms by De Morgan's laws.

    Operand order is kept, so the rendered criterion lists the same conditions in the
    same order. De Morgan's laws hold in Kleene's three-valued logic, so the result has
    the same value as the input under every record.
    """
    if isinstance(expr, Atom):
        return Not(operand=expr) if negate else expr
    if isinstance(expr, Not):
        return push_negations(expr.operand, not negate)
    if isinstance(expr, BooleanGroup):
        op = expr.operator
        if negate:
            op = BoolOp.OR if op is BoolOp.AND else BoolOp.AND
        return BooleanGroup(operator=op, operands=[push_negations(o, negate) for o in expr.operands])
    raise TypeError(f"Unknown expression node: {type(expr)!r}")


def push_root_not_one_level(expr: Expression) -> Expression:
    """De Morgan applied once, at the root: NOT(AND(a, b)) becomes OR(NOT a, NOT b).

    A NOT that already sat on a top-level operand cancels. Below the top level nothing
    changes, so NOT nodes then sit on top-level groups rather than around the whole.
    """
    inner, negated = strip_root_not(expr)
    if not negated or not isinstance(inner, BooleanGroup):
        return expr
    op = BoolOp.OR if inner.operator is BoolOp.AND else BoolOp.AND
    operands = [o.operand if isinstance(o, Not) else Not(operand=o) for o in inner.operands]
    return BooleanGroup(operator=op, operands=operands)


def strip_root_not(expr: Expression) -> tuple[Expression, bool]:
    """The expression under any NOTs at the root, and whether an odd number was removed."""
    negated = False
    while isinstance(expr, Not):
        negated = not negated
        expr = expr.operand
    return expr, negated


def pick_atoms(atoms: list[Atom], n: int, rng: random.Random) -> list[Atom]:
    """``n`` atoms in random order, no two about the same entity."""
    out: list[Atom] = []
    seen: set[str] = set()
    for i in rng.sample(range(len(atoms)), len(atoms)):
        a = atoms[i]
        if a.entity.text in seen:
            continue
        seen.add(a.entity.text)
        out.append(a)
        if len(out) == n:
            return out
    raise ValueError(f"the pool has {len(seen)} distinct entities; {n} were requested")


def build_tree(
    depth: int,
    n_leaves: int,
    n_groups: int,
    n_nots: int,
    root_op: BoolOp,
    atoms: list[Atom],
    rng: random.Random,
    *,
    root_not: bool = False,
    nots_on_atoms_only: bool = False,
) -> Expression:
    """A tree of exactly this depth, leaf count, group count and non-root NOT count.

    The skeleton is the size-matched generator's: a chain of ``depth`` groups fixes the
    height and the remaining groups attach above the bottom level. AND and OR alternate
    along every path starting from ``root_op``. ``n_nots`` NOT nodes go on non-root
    nodes (on atoms only if ``nots_on_atoms_only``); ``root_not`` adds one more around
    the whole criterion.
    """
    _check_params(n_leaves, n_groups, n_nots, [depth])
    eligible = (list(range(n_groups, n_groups + n_leaves)) if nots_on_atoms_only
                else list(range(1, n_groups + n_leaves)))
    if n_nots > len(eligible):
        raise ValueError(f"{n_nots} NOT nodes requested but only {len(eligible)} nodes can carry one")
    parent, _ = _skeleton(n_groups, depth, rng)
    children: list[list[int]] = [[] for _ in range(n_groups)]
    for g, p in enumerate(parent):
        if p is not None:
            children[p].append(g)
    n_atoms = [max(0, 2 - len(children[g])) for g in range(n_groups)]
    for _ in range(n_leaves - sum(n_atoms)):
        n_atoms[rng.randrange(n_groups)] += 1

    ops: list[BoolOp] = [root_op]
    for g in range(1, n_groups):
        ops.append(BoolOp.OR if ops[parent[g]] is BoolOp.AND else BoolOp.AND)

    chosen = iter(pick_atoms(atoms, n_leaves, rng))
    negated = set(rng.sample(eligible, n_nots))  # node ids: groups first, then atoms
    next_atom_id = [n_groups]

    def wrap(node: Expression, node_id: int) -> Expression:
        return Not(operand=node) if node_id in negated else node

    def build(g: int) -> Expression:
        operands: list[Expression] = [build(c) for c in children[g]]
        for _ in range(n_atoms[g]):
            operands.append(wrap(next(chosen), next_atom_id[0]))
            next_atom_id[0] += 1
        rng.shuffle(operands)
        return wrap(BooleanGroup(operator=ops[g], operands=operands), g)

    tree = build(0)
    return Not(operand=tree) if root_not else tree


# --------------------------------------------------------------------------- #
# Facts that make an atom true or false
# --------------------------------------------------------------------------- #
def _numeric_value(c: NumericConstraint, want: bool, rng: random.Random) -> float:
    for _ in range(_MAX_TRIES):
        if c.operator is Comparator.BETWEEN:
            lo, hi = c.value, c.upper
            if want:
                d = rng.uniform(0.0, min(NUMERIC_SPREAD, (hi - lo) / 2))
                v = lo + d if rng.random() < 0.5 else hi - d
            else:
                d = rng.uniform(0.01, NUMERIC_SPREAD)
                v = lo - d if rng.random() < 0.5 else hi + d
        elif c.operator in (Comparator.EQ, Comparator.NE):
            equal = (c.operator is Comparator.EQ) == want
            v = c.value if equal else c.value + rng.choice((-1, 1)) * rng.uniform(0.5, NUMERIC_SPREAD)
        else:
            satisfied_above = c.operator in (Comparator.GT, Comparator.GE)
            d = rng.uniform(0.0, NUMERIC_SPREAD)
            v = c.value + d if satisfied_above == want else c.value - d
        v = round(v, 2)
        if _check_numeric(c, v) == want:
            return v
    raise RuntimeError(f"could not place a value {'inside' if want else 'outside'} {c!r}")


def _days_ago(t: TemporalConstraint, want: bool, rng: random.Random) -> float:
    w = float(t.value) * _TO_DAYS[t.unit]
    at_most = t.operator in (TemporalOp.WITHIN, TemporalOp.BEFORE, TemporalOp.FOR_AT_MOST)
    for _ in range(_MAX_TRIES):
        short = want == at_most  # the record must show days_ago <= w
        d = round(rng.uniform(0.2 * w, w) if short else rng.uniform(w, 2.2 * w), 1)
        holds = d <= w if at_most else d >= w
        if holds == want:
            return d
    raise RuntimeError(f"could not place a recency {'inside' if want else 'outside'} {t!r}")


def _absent(rng: random.Random, p_unlisted: float) -> Fact | None:
    """A finding that does not hold: left unlisted, or listed as absent / negative."""
    return None if rng.random() < p_unlisted else Fact(present=False, current=None)


def fact_for_atom(atom: Atom, want: bool, rng: random.Random, p_unlisted: float = 0.5) -> Fact | None:
    """A fact (``None`` = leave the entity unlisted) under which ``atom`` is exactly ``want``."""
    num, tmp = atom.numeric, atom.temporal
    for _ in range(_MAX_TRIES):
        fact: Fact | None
        if num is not None:
            # A measurement is always listed with a value, so it is never unknown.
            fact = Fact(present=True, current=None)
            if tmp is None or tmp.operator is TemporalOp.ANY_HISTORY:
                fact.value = _numeric_value(num, want, rng)
            elif want:
                fact.value = _numeric_value(num, True, rng)
                _set_temporal(fact, tmp, True, rng)
            else:  # exactly one of the two parts fails
                fail_value = rng.random() < 0.5
                fact.value = _numeric_value(num, not fail_value, rng)
                _set_temporal(fact, tmp, fail_value, rng)
        elif tmp is None or tmp.operator is TemporalOp.ANY_HISTORY:
            fact = Fact(present=True, current=None) if want else _absent(rng, p_unlisted)
        elif tmp.operator is TemporalOp.CURRENT:
            if want:
                fact = Fact(present=True, current=True)
            elif rng.random() < 0.5:
                fact = Fact(present=True, current=False)  # "present, not currently active"
            else:
                fact = _absent(rng, p_unlisted)
        else:  # windowed
            if want or rng.random() < 0.6:
                fact = Fact(present=True, current=None, days_ago=_days_ago(tmp, want, rng))
            else:
                fact = _absent(rng, p_unlisted)
        facts = {} if fact is None else {atom.entity.text: fact}
        if evaluate(atom, PatientFacts(record_id="check", facts=facts)) is want:
            return fact
    raise RuntimeError(f"could not build a fact making {atom.entity.text!r} {want}")


def _set_temporal(fact: Fact, t: TemporalConstraint, holds: bool, rng: random.Random) -> None:
    if t.operator is TemporalOp.CURRENT:
        fact.current = holds
    elif t.operator is not TemporalOp.ANY_HISTORY:
        fact.days_ago = _days_ago(t, holds, rng)


# --------------------------------------------------------------------------- #
# Label-first assignment through the tree
# --------------------------------------------------------------------------- #
def _settling_value(op: BoolOp) -> bool:
    """The operand value that settles a group on its own: false for AND, true for OR."""
    return op is BoolOp.OR


def _operand_targets(op: BoolOp, want: bool, n: int, rng: random.Random, p_true: float,
                     decisive: Sequence[int] | None = None) -> list[bool]:
    settle = _settling_value(op)
    if want != settle:  # AND that holds, OR that fails: every operand is forced
        if decisive:
            raise ValueError("decisive positions only apply when the group is settled by some operands")
        return [want] * n
    if decisive is not None:
        chosen = set(decisive)
        return [settle if i in chosen else (not settle) for i in range(n)]
    while True:  # independent draws, conditioned on at least one settling operand
        vals = [rng.random() < p_true for _ in range(n)]
        if settle in vals:
            return vals


def _realise(expr: Expression, want: bool, rng: random.Random, facts: dict[str, Fact],
             p_true: float, p_unlisted: float) -> None:
    if isinstance(expr, Atom):
        f = fact_for_atom(expr, want, rng, p_unlisted)
        if f is not None:
            facts[expr.entity.text] = f
        return
    if isinstance(expr, Not):
        _realise(expr.operand, not want, rng, facts, p_true, p_unlisted)
        return
    if isinstance(expr, BooleanGroup):
        targets = _operand_targets(expr.operator, want, len(expr.operands), rng, p_true)
        for child, t in zip(expr.operands, targets):
            _realise(child, t, rng, facts, p_true, p_unlisted)
        return
    raise TypeError(f"Unknown expression node: {type(expr)!r}")


def realise_facts(expr: Expression, want: bool, rng: random.Random, *, p_true: float = 0.5,
                  p_unlisted: float = 0.5, root_decisive: Sequence[int] | None = None) -> dict[str, Fact]:
    """Facts under which ``expr`` evaluates to exactly ``want``.

    ``root_decisive`` fixes which operands of the root group settle it (the flat design);
    otherwise the root is treated like every other group.
    """
    facts: dict[str, Fact] = {}
    inner, negated = strip_root_not(expr)
    target = (not want) if negated else want
    if isinstance(inner, BooleanGroup):
        targets = _operand_targets(inner.operator, target, len(inner.operands), rng, p_true, root_decisive)
        for child, t in zip(inner.operands, targets):
            _realise(child, t, rng, facts, p_true, p_unlisted)
    else:
        if root_decisive:
            raise ValueError("root_decisive needs a group at the root")
        _realise(inner, target, rng, facts, p_true, p_unlisted)
    value = evaluate(expr, PatientFacts(record_id="check", facts=facts))
    if value is not want:
        raise AssertionError(f"facts evaluate to {value!r}, expected {want!r}")  # cannot happen
    return facts


def _leaves(expr: Expression) -> list[Atom]:
    if isinstance(expr, Atom):
        return [expr]
    if isinstance(expr, Not):
        return _leaves(expr.operand)
    return [a for op in expr.operands for a in _leaves(op)]


def _structure_metadata(expr: Expression, patient: PatientFacts) -> dict[str, str]:
    inner, negated = strip_root_not(expr)
    meta = {"root_not": "true" if negated else "false"}
    if isinstance(inner, BooleanGroup):
        vals = [evaluate(op, patient) for op in inner.operands]
        settle = _settling_value(inner.operator)
        settling = [i for i, v in enumerate(vals) if v is settle]
        meta.update({
            "root_operator": inner.operator.value,
            "root_operands": str(len(inner.operands)),
            "root_settling": str(len(settling)),
            "root_settling_positions": ",".join(str(i) for i in settling),
        })
    else:
        meta["root_operator"] = "atom"
    leaf_vals = [evaluate(a, patient) for a in _leaves(expr)]
    meta["leaves_true"] = str(sum(1 for v in leaf_vals if v is True))
    meta["leaves_false"] = str(sum(1 for v in leaf_vals if v is False))
    return meta


# --------------------------------------------------------------------------- #
# Item assembly
# --------------------------------------------------------------------------- #
class _Source:
    """The filtered pool, with what every v3 item records about it."""

    def __init__(self, pool: AtomPool | None, pool_path: Path | str):
        self.pool = pool if pool is not None else load_pool(CTGOV, pool_path)
        self.atoms, self.removed = filtered_atoms(self.pool)
        self.digest = atom_set_digest(self.atoms)

    def metadata(self, design: str, seed: int) -> dict[str, str]:
        return {
            "composition": "synthetic",
            "atom_source": self.pool.source,
            "atom_filter": f"v{FILTER_VERSION}",
            "atom_set_sha256": self.digest,
            "generator": GENERATOR,
            "generator_version": GENERATOR_VERSION,
            "generator_seed": str(seed),
            "design": design,
        }


def _cell_rng(design: str, seed: int, cell: str) -> random.Random:
    # A str seed is hashed with SHA-512, so this is stable across runs and platforms.
    return random.Random(f"criterialogic-v3:{design}:{seed}:{cell}")


def _make_item(item_id: str, expr: Expression, facts: dict[str, Fact], want: bool, src: _Source,
               meta: dict[str, str], record_id: str | None = None) -> Item:
    patient = PatientFacts(record_id=record_id or f"synthV3-{item_id}", facts=facts)
    meta = {**meta, **_structure_metadata(expr, patient)}
    nct_ids = src.pool.nct_ids_for(_leaves(expr))
    if nct_ids:
        meta["source_nct_ids"] = ",".join(nct_ids)
    form = LogicalForm(
        criterion_id=f"{src.pool.source}:{item_id}",
        source=src.pool.logical_form_source,
        polarity=Polarity.INCLUSION,
        text="(synthetic composition over real extracted atoms)",
        expression=expr,
        metadata=meta,
    )
    gold = is_met(form, patient)
    if gold is not want:
        raise AssertionError(f"{item_id}: oracle gives {gold}, built for {want}")  # cannot happen
    return Item(item_id=item_id, task=TASK_NAME, criterion=form, facts=patient, gold=gold,
                depth=expression_depth(expr))


def _schedule(n: int) -> list[tuple[BoolOp, bool]]:
    """(root operator, label) for ``n`` items: the four cells in turn, equal counts."""
    if n % 4:
        raise ValueError(f"items per cell must be a multiple of 4 so every (operator, label) cell is equal; got {n}")
    cells = [(BoolOp.AND, True), (BoolOp.AND, False), (BoolOp.OR, True), (BoolOp.OR, False)]
    return [cells[i % 4] for i in range(n)]


def generate_grid_items(
    depths: Sequence[int] = GRID_DEPTHS,
    leaves: Sequence[int] = GRID_LEAVES,
    n_per_cell: int = 40,
    seed: int = 29,
    pool: AtomPool | None = None,
    pool_path: Path | str = DEFAULT_POOL_PATH,
    p_true: float = 0.5,
    p_unlisted: float = 0.5,
) -> list[Item]:
    """Depth crossed with size. Root never negated; label balanced within each root operator."""
    src = _Source(pool, pool_path)
    items: list[Item] = []
    for n_leaves in leaves:
        n_groups, n_nots = grid_shape(n_leaves)
        for depth in depths:
            cell = f"d{depth}:L{n_leaves:03d}"
            _check_params(n_leaves, n_groups, n_nots, [depth])
            rng = _cell_rng("grid", seed, cell)
            meta = {**src.metadata("grid", seed), "cell": cell, "n_leaves": str(n_leaves),
                    "n_groups": str(n_groups), "n_nots": str(n_nots)}
            for i, (op, want) in enumerate(_schedule(n_per_cell)):
                expr = build_tree(depth, n_leaves, n_groups, n_nots, op, src.atoms, rng)
                if expression_depth(canonicalize(expr)) != depth:
                    raise AssertionError("a level was flattened away")  # cannot happen by construction
                facts = realise_facts(expr, want, rng, p_true=p_true, p_unlisted=p_unlisted)
                items.append(_make_item(f"grid:d{depth}:L{n_leaves:03d}:{i:03d}", expr, facts, want, src, meta))
    return items


def generate_flat_items(
    leaves: Sequence[int] = FLAT_LEAVES,
    ks: Sequence[int] = FLAT_K,
    positions: Sequence[str] = FLAT_POSITIONS,
    n_per_combo: int = 2,
    seed: int = 29,
    pool: AtomPool | None = None,
    pool_path: Path | str = DEFAULT_POOL_PATH,
    p_unlisted: float = 0.5,
) -> list[Item]:
    """One AND or OR over n atoms; on the settled side, exactly k atoms settle it.

    Per (size, operator): ``len(ks) * len(positions) * n_per_combo`` items on the settled
    side (AND not met, OR met) and as many on the other side (AND met, OR not met).
    """
    src = _Source(pool, pool_path)
    items: list[Item] = []
    for n_leaves in leaves:
        for op in (BoolOp.AND, BoolOp.OR):
            cell = f"{op.value}:L{n_leaves:03d}"
            rng = _cell_rng("flat", seed, cell)
            base = {**src.metadata("flat", seed), "cell": cell, "n_leaves": str(n_leaves),
                    "n_groups": "1", "n_nots": "0"}
            settled = _settling_value(op)  # the label when some atoms settle the group
            plan: list[tuple[bool, int | None, str | None]] = []
            for k in ks:
                for pos in positions:
                    plan.extend([(settled, k, pos)] * n_per_combo)
            plan.extend([(not settled, None, None)] * (len(ks) * len(positions) * n_per_combo))
            for i, (want, k, pos) in enumerate(plan):
                expr = BooleanGroup(operator=op, operands=pick_atoms(src.atoms, n_leaves, rng))
                decisive = decisive_indices(n_leaves, k, pos) if k is not None else None
                facts = realise_facts(expr, want, rng, p_unlisted=p_unlisted, root_decisive=decisive)
                meta = {**base, "k": str(k or 0), "position": pos or "all_required"}
                items.append(_make_item(f"flat:{op.value}:L{n_leaves:03d}:{i:03d}", expr, facts, want, src, meta))
    return items


def generate_not_pair_items(
    leaves: Sequence[int] = NOT_PAIR_LEAVES,
    depth: int = NOT_PAIR_DEPTH,
    n_per_cell: int = 40,
    seed: int = 29,
    pool: AtomPool | None = None,
    pool_path: Path | str = DEFAULT_POOL_PATH,
    p_true: float = 0.5,
    p_unlisted: float = 0.5,
) -> list[Item]:
    """A NOT around the whole criterion, each item in three equivalent versions."""
    src = _Source(pool, pool_path)
    items: list[Item] = []
    for n_leaves in leaves:
        n_groups, n_nots = grid_shape(n_leaves)
        cell = f"d{depth}:L{n_leaves:03d}"
        rng = _cell_rng("not_pairs", seed, cell)
        base = {**src.metadata("not_pairs", seed), "cell": cell, "n_leaves": str(n_leaves),
                "n_groups": str(n_groups)}
        for i, (op, want) in enumerate(_schedule(n_per_cell)):
            whole = build_tree(depth, n_leaves, n_groups, n_nots, op, src.atoms, rng,
                               root_not=True, nots_on_atoms_only=True)
            versions = (("whole", whole), ("one_level", push_root_not_one_level(whole)),
                        ("to_atoms", push_negations(whole)))
            for _, e in versions:
                if expression_depth(e) != depth or expression_depth(canonicalize(e)) != depth:
                    raise AssertionError("every version must keep depth and canonical depth")  # cannot happen
            facts = realise_facts(whole, want, rng, p_true=p_true, p_unlisted=p_unlisted)
            pair = f"notpair:L{n_leaves:03d}:{i:03d}"
            for twin, e in versions:
                meta = {**base, "pair_id": pair, "twin": twin, "n_nots": str(_count_nots(e))}
                items.append(_make_item(f"{pair}:{twin}", e, dict(facts), want, src, meta,
                                        record_id=f"synthV3-{pair}"))  # one patient, three versions
    return items


def _count_nots(expr: Expression) -> int:
    if isinstance(expr, Atom):
        return 0
    if isinstance(expr, Not):
        return 1 + _count_nots(expr.operand)
    return sum(_count_nots(o) for o in expr.operands)


def generate_v3_items(design: str, **kwargs) -> list[Item]:
    """Dispatch by design name: 'grid', 'flat' or 'not_pairs'."""
    if design == "grid":
        return generate_grid_items(**kwargs)
    if design == "flat":
        return generate_flat_items(**kwargs)
    if design == "not_pairs":
        return generate_not_pair_items(**kwargs)
    raise ValueError(f"Unknown design {design!r}; expected one of {DESIGNS}")
