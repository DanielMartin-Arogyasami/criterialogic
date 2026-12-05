"""v3 designs: the label is chosen first and balanced within each root operator."""
import json
import random
from collections import defaultdict

import pytest

from criterialogic.data.atom_filters import excluded_reason
from criterialogic.data.atom_pool import load_pool
from criterialogic.data.synthetic import _sample_fact_for_atom
from criterialogic.metrics.structure import expression_stats, leaf_atoms
from criterialogic.models.naive import OperatorShortcutModel
from criterialogic.oracle import Fact, PatientFacts, evaluate
from criterialogic.schema.logical_form import (
    Atom,
    BooleanGroup,
    BoolOp,
    Comparator,
    Entity,
    EntityType,
    Not,
    NumericConstraint,
    TemporalConstraint,
    TemporalOp,
    TimeUnit,
    canonicalize,
)
from criterialogic.tasks.balanced import (
    _schedule,
    decisive_indices,
    fact_for_atom,
    generate_flat_items,
    generate_grid_items,
    generate_not_pair_items,
    push_negations,
    push_root_not_one_level,
    strip_root_not,
)
from criterialogic.tasks.base import expression_depth


@pytest.fixture(scope="module")
def grid():
    return generate_grid_items(depths=(2, 4, 6), leaves=(14, 56), n_per_cell=8, seed=5)


@pytest.fixture(scope="module")
def flat():
    return generate_flat_items(leaves=(7, 28), n_per_combo=1, seed=5)


@pytest.fixture(scope="module")
def pairs():
    return generate_not_pair_items(leaves=(14,), n_per_cell=8, seed=5)


def _all(grid, flat, pairs):
    return [*grid, *flat, *pairs]


def test_label_is_balanced_within_each_root_operator(grid, flat, pairs):
    for items in (grid, flat, pairs):
        by = defaultdict(list)
        for it in items:
            m = it.criterion.metadata
            by[(m["cell"], m["root_operator"], m["root_not"], m.get("twin", ""))].append(it.gold)
        for key, golds in by.items():
            assert sum(golds) * 2 == len(golds), key


def test_operator_shortcut_scores_exactly_half_in_every_cell(grid, flat, pairs):
    model = OperatorShortcutModel()
    for items in (grid, flat, pairs):
        by = defaultdict(list)
        for it in items:
            by[it.criterion.metadata["cell"]].append(model.predict(it).label == it.gold)
        for cell, hits in by.items():
            assert sum(hits) * 2 == len(hits), cell


def test_every_label_is_decided_by_the_oracle(grid, flat, pairs):
    for it in _all(grid, flat, pairs):
        assert evaluate(it.criterion.expression, it.facts) is it.gold  # never unknown


def test_grid_structure(grid):
    for it in grid:
        m = it.criterion.metadata
        s = expression_stats(it.criterion.expression)
        assert s["leaves"] == int(m["n_leaves"]) and s["groups"] == int(m["n_groups"])
        assert s["nots"] == int(m["n_nots"])
        assert s["depth"] == s["canonical_depth"] == it.depth == int(m["cell"][1])
        assert not isinstance(it.criterion.expression, Not), "grid never negates the root"


def test_one_entity_per_item_and_no_excluded_atoms(grid, flat, pairs):
    for it in _all(grid, flat, pairs):
        texts = [a.entity.text for a in leaf_atoms(it.criterion.expression)]
        assert len(texts) == len(set(texts))
        assert all(excluded_reason(t) is None for t in texts)


def test_measurements_always_listed_and_currency_only_where_asked(grid, flat, pairs):
    for it in _all(grid, flat, pairs):
        for a in leaf_atoms(it.criterion.expression):
            f = it.facts.get(a.entity.text)
            if a.numeric is not None:
                assert f is not None and f.present and f.value is not None
            asks_current = a.temporal is not None and a.temporal.operator is TemporalOp.CURRENT
            if f is not None and not asks_current:
                assert f.current is None, "currency must not be recorded where no atom asks for it"


def test_flat_design_puts_k_settling_atoms_where_asked(flat):
    for it in flat:
        m = it.criterion.metadata
        k = int(m["k"])
        if m["position"] == "all_required":
            assert k == 0 and m["root_settling"] == "0"
            continue
        n = int(m["n_leaves"])
        assert int(m["root_settling"]) == k
        assert m["root_settling_positions"] == ",".join(str(i) for i in decisive_indices(n, k, m["position"]))


def test_not_pair_versions_are_equivalent(pairs):
    by = defaultdict(dict)
    for it in pairs:
        by[it.criterion.metadata["pair_id"]][it.criterion.metadata["twin"]] = it
    assert by and all(set(v) == {"whole", "one_level", "to_atoms"} for v in by.values())
    for v in by.values():
        w, o, t = v["whole"], v["one_level"], v["to_atoms"]
        assert w.gold == o.gold == t.gold
        assert w.facts == o.facts == t.facts
        assert isinstance(w.criterion.expression, Not)
        assert not isinstance(o.criterion.expression, Not) and not isinstance(t.criterion.expression, Not)
        for e in (w, o, t):
            assert expression_depth(canonicalize(e.criterion.expression)) == e.depth == 3

        def nots_only_on_atoms(e):
            if isinstance(e, Not):
                return isinstance(e.operand, Atom)
            if isinstance(e, BooleanGroup):
                return all(nots_only_on_atoms(x) for x in e.operands)
            return True
        assert nots_only_on_atoms(t.criterion.expression)


def test_de_morgan_holds_in_three_valued_logic_including_unknowns():
    """The pushed versions must agree with the original under every record, unknowns too."""
    pool = load_pool().atoms
    rng = random.Random(11)

    def rand_expr(d):
        if d == 0:
            a = rng.choice(pool)
            return Not(operand=a) if rng.random() < 0.3 else a
        g = BooleanGroup(operator=rng.choice([BoolOp.AND, BoolOp.OR]),
                         operands=[rand_expr(d - 1) for _ in range(rng.choice([2, 3]))])
        return Not(operand=g) if rng.random() < 0.3 else g

    seen_unknown = False
    for _ in range(300):
        e = Not(operand=rand_expr(rng.choice([1, 2, 3])))
        facts = {}
        for a in leaf_atoms(e):
            f = _sample_fact_for_atom(a, rng)  # the released sampler, which leaves unknowns
            if f is not None:
                facts[a.entity.text] = f
        pf = PatientFacts(record_id="r", facts=facts)
        v = evaluate(e, pf)
        seen_unknown |= v is None
        assert evaluate(push_negations(e), pf) == v
        assert evaluate(push_root_not_one_level(e), pf) == v
    assert seen_unknown, "the check should exercise unknown values"


def _atom(text, etype=EntityType.CONDITION, numeric=None, temporal=None):
    return Atom(entity=Entity(text=text, type=etype), numeric=numeric, temporal=temporal)


@pytest.mark.parametrize("atom", [
    _atom("asthma"),
    _atom("aspirin", EntityType.DRUG, temporal=TemporalConstraint(operator=TemporalOp.CURRENT)),
    _atom("stroke", temporal=TemporalConstraint(operator=TemporalOp.ANY_HISTORY)),
    _atom("mi", temporal=TemporalConstraint(operator=TemporalOp.WITHIN, value=6, unit=TimeUnit.MONTHS)),
    _atom("metformin", EntityType.DRUG,
          temporal=TemporalConstraint(operator=TemporalOp.FOR_AT_LEAST, value=3, unit=TimeUnit.MONTHS)),
    *[_atom("hba1c", EntityType.MEASUREMENT, numeric=NumericConstraint(operator=op, value=7.0))
      for op in (Comparator.LT, Comparator.LE, Comparator.GT, Comparator.GE, Comparator.EQ, Comparator.NE)],
    _atom("age", EntityType.PERSON, numeric=NumericConstraint(operator=Comparator.BETWEEN, value=18, upper=65,
                                                              lower_inclusive=False, upper_inclusive=False)),
    _atom("hba1c", EntityType.MEASUREMENT, numeric=NumericConstraint(operator=Comparator.GT, value=7.0),
          temporal=TemporalConstraint(operator=TemporalOp.WITHIN, value=3, unit=TimeUnit.MONTHS)),
])
def test_fact_for_atom_makes_every_kind_of_atom_true_or_false(atom):
    rng = random.Random(3)
    for want in (True, False):
        for _ in range(30):
            f = fact_for_atom(atom, want, rng)
            facts = {} if f is None else {atom.entity.text: f}
            assert evaluate(atom, PatientFacts(record_id="r", facts=facts)) is want


def test_generation_is_deterministic_and_cells_are_independent():
    dump = lambda xs: json.dumps([x.model_dump(mode="json") for x in xs])  # noqa: E731
    a = generate_grid_items(depths=(3,), leaves=(14,), n_per_cell=4, seed=1)
    b = generate_grid_items(depths=(3,), leaves=(14,), n_per_cell=4, seed=1)
    c = generate_grid_items(depths=(3,), leaves=(14,), n_per_cell=4, seed=2)
    assert dump(a) == dump(b) and dump(a) != dump(c)
    # adding another size leaves this cell's items unchanged
    d = generate_grid_items(depths=(3,), leaves=(14, 28), n_per_cell=4, seed=1)
    assert dump([x for x in d if x.criterion.metadata["cell"] == "d3:L014"]) == dump(a)


def test_items_per_cell_must_fill_the_four_cells_equally():
    with pytest.raises(ValueError):
        _schedule(6)


def test_root_not_is_recorded_for_the_operator_rule(pairs):
    for it in pairs:
        inner, neg = strip_root_not(it.criterion.expression)
        assert it.criterion.metadata["root_not"] == ("true" if neg else "false")
        assert it.criterion.metadata["root_operator"] == inner.operator.value


def test_explicit_negative_and_unlisted_conditions_both_occur(grid):
    kinds = set()
    for it in grid:
        for a in leaf_atoms(it.criterion.expression):
            if a.numeric is None and a.temporal is None:
                f = it.facts.get(a.entity.text)
                kinds.add("unlisted" if f is None else ("negative" if not f.present else "present"))
    assert kinds == {"unlisted", "negative", "present"}


def test_fact_type_accepts_unrecorded_currency():
    assert Fact(present=True, current=None).current is None
    assert Fact().current is False  # the released sets' default is unchanged
