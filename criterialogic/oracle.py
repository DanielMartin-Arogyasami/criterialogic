"""oracle.py — deterministic ground-truth evaluator for a LogicalForm.
Given a structured ``PatientFacts`` record, ``evaluate`` decides whether a
criterion's logical expression is satisfied. It serves two roles:
1. The **ground-truth oracle** for the synthetic Task C/D items (the label a
   perfect system should produce).
2. The engine behind the **rule-based baseline** (the deterministic floor of
   the baseline ladder), which evaluates an already-structured form.
How a leaf is decided when the record says nothing about it:

* An **unlisted condition** (no fact for the entity, and the atom has no numeric
  threshold) is *false*: the record is read closed-world, as "not present".
* A fact recorded as **absent / negative** is *false*.
* An **unlisted measurement** (no fact for an entity whose atom has a numeric threshold)
  is *unknown* (``None``), and so is a windowed temporal atom whose fact has no recency.

Unknown propagates through AND/OR/NOT with Kleene's strong three-valued semantics, so an
unknown leaf only matters where it can change the outcome. :func:`is_met` then resolves
an expression that is still unknown at the top to *not met* (``unknown_is_met=False``).
In words: a criterion counts as met only if the record shows that it is met.

Earlier versions of this docstring said that any leaf with no fact is unknown and that
unknown is never treated as not met. The first holds only for measurements, and the
second describes :func:`evaluate`, not :func:`is_met`; the manuscript describes a missing
fact as unknown. The behaviour has not changed, only the description. Prompt v3 states this rule to the model
(see :mod:`criterialogic.models.llm_api`), and the v3 generators never leave a
measurement unlisted, so no v3 gold label depends on it.
"""
from __future__ import annotations

from pydantic import BaseModel, Field

from criterialogic.schema.logical_form import (
    Atom,
    BooleanGroup,
    BoolOp,
    Comparator,
    Expression,
    LogicalForm,
    Not,
    NumericConstraint,
    TemporalConstraint,
    TemporalOp,
    TimeUnit,
)

_TO_DAYS = {TimeUnit.DAYS: 1.0, TimeUnit.WEEKS: 7.0, TimeUnit.MONTHS: 30.4375, TimeUnit.YEARS: 365.25}
class Fact(BaseModel):
    """A single structured fact about a patient, keyed by entity surface text."""
    present: bool = True
    value: float | None = None  # measured value for measurement/observation/person entities
    days_ago: float | None = None  # recency of the most recent occurrence, relative to anchor
    #: Is the state ongoing/active at the anchor. ``None`` means currency was not recorded;
    #: a CURRENT-scoped atom then evaluates to unknown. The released sets always store a
    #: bool (default False). The v3 generators record currency only for entities whose
    #: atom asks about current status, so the prompt never says "not currently active"
    #: about a finding the criterion places no time limit on.
    current: bool | None = False
class PatientFacts(BaseModel):
    """A synthetic (or harmonized) structured patient record: entity text -> Fact."""
    record_id: str
    facts: dict[str, Fact] = Field(default_factory=dict)
    def get(self, entity_text: str) -> Fact | None:
        return self.facts.get(entity_text)
# --------------------------------------------------------------------------- #
# Kleene three-valued connectives
# --------------------------------------------------------------------------- #
def _and(values: list[bool | None]) -> bool | None:
    if any(v is False for v in values):
        return False
    if any(v is None for v in values):
        return None
    return True
def _or(values: list[bool | None]) -> bool | None:
    if any(v is True for v in values):
        return True
    if any(v is None for v in values):
        return None
    return False
def _check_numeric(c: NumericConstraint, x: float) -> bool:
    if c.operator is Comparator.LT:
        return x < c.value
    if c.operator is Comparator.LE:
        return x <= c.value
    if c.operator is Comparator.GT:
        return x > c.value
    if c.operator is Comparator.GE:
        return x >= c.value
    if c.operator is Comparator.EQ:
        return x == c.value
    if c.operator is Comparator.NE:
        return x != c.value
    if c.operator is Comparator.BETWEEN:
        lo = x >= c.value if c.lower_inclusive else x > c.value
        hi = x <= c.upper if c.upper_inclusive else x < c.upper
        return lo and hi
    raise ValueError(f"Unhandled comparator {c.operator}")
def _check_temporal(t: TemporalConstraint, fact: Fact) -> bool | None:
    if t.operator is TemporalOp.CURRENT:
        return fact.current
    if t.operator is TemporalOp.ANY_HISTORY:
        return fact.present
    # windowed operators need a recency
    if fact.days_ago is None:
        return None
    window_days = (t.value or 0) * _TO_DAYS[t.unit]
    if t.operator in (TemporalOp.WITHIN, TemporalOp.BEFORE, TemporalOp.FOR_AT_MOST):
        return fact.days_ago <= window_days
    if t.operator in (TemporalOp.AFTER, TemporalOp.FOR_AT_LEAST):
        return fact.days_ago >= window_days
    raise ValueError(f"Unhandled temporal operator {t.operator}")
def _eval_atom(atom: Atom, facts: PatientFacts) -> bool | None:
    fact = facts.get(atom.entity.text)
    if fact is None or not fact.present:
        # numeric/temporal questions about an absent entity are unknown vs. false:
        # an absent condition is "not met" (False); an absent measurement is "unknown" (None).
        if fact is None and atom.numeric is not None:
            return None
        return False
    result: bool | None = True
    if atom.numeric is not None:
        if fact.value is None:
            return None
        result = _and([result, _check_numeric(atom.numeric, fact.value)])
    if atom.temporal is not None:
        result = _and([result, _check_temporal(atom.temporal, fact)])
    return result
def evaluate(expr: Expression, facts: PatientFacts) -> bool | None:
    """Three-valued evaluation of an expression against patient facts."""
    if isinstance(expr, Atom):
        return _eval_atom(expr, facts)
    if isinstance(expr, Not):
        inner = evaluate(expr.operand, facts)
        return None if inner is None else (not inner)
    if isinstance(expr, BooleanGroup):
        vals = [evaluate(op, facts) for op in expr.operands]
        return _and(vals) if expr.operator is BoolOp.AND else _or(vals)
    raise TypeError(f"Unknown expression node: {type(expr)!r}")
def evaluate_leaves(expr: Expression, leaf_value) -> bool | None:
    """Kleene evaluation with each atom's value supplied by ``leaf_value(atom)``.

    The per-condition adapter uses this: a model judges each atom on its own, and the
    AND/OR/NOT structure is applied here, with the same connectives as :func:`evaluate`.
    """
    if isinstance(expr, Atom):
        return leaf_value(expr)
    if isinstance(expr, Not):
        inner = evaluate_leaves(expr.operand, leaf_value)
        return None if inner is None else (not inner)
    if isinstance(expr, BooleanGroup):
        vals = [evaluate_leaves(op, leaf_value) for op in expr.operands]
        return _and(vals) if expr.operator is BoolOp.AND else _or(vals)
    raise TypeError(f"Unknown expression node: {type(expr)!r}")


def is_met(form: LogicalForm, facts: PatientFacts, unknown_is_met: bool = False) -> bool:
    """Collapse three-valued evaluation to a met/not-met decision.
    Polarity is preserved upstream; this returns truth of the *expression*.
    Unknown resolves to ``unknown_is_met`` (default: not met).
    """
    v = evaluate(form.expression, facts)
    return unknown_is_met if v is None else v
