"""Two deliberately weak offline baselines (illustrative, not for the leaderboard).

``NegationBlindModel`` strips NOT nodes and collapses OR to its first operand, so it
systematically makes *negation/polarity* and *logical-composition* errors. Its purpose
is to make the demo's metrics and reasoning-failure taxonomy non-trivial — i.e. to show
the framework detecting and categorising real error patterns.

``OperatorShortcutModel`` answers from the root operator alone. It is the floor that
shows whether an item set's labels can be guessed without reading the patient.
"""
from __future__ import annotations

from criterialogic.models.base import Model
from criterialogic.oracle import evaluate
from criterialogic.schema.logical_form import Atom, BooleanGroup, BoolOp, Expression, Not
from criterialogic.tasks.base import Item, Prediction


def _strip(expr: Expression) -> Expression:
    if isinstance(expr, Atom):
        return expr
    if isinstance(expr, Not):
        return _strip(expr.operand)  # bug: ignores negation
    if isinstance(expr, BooleanGroup):
        kept = [_strip(op) for op in expr.operands]
        if expr.operator is BoolOp.OR:
            return kept[0]  # bug: treats OR as "first operand only"
        return BooleanGroup(operator=BoolOp.AND, operands=kept)
    raise TypeError(type(expr))
class NegationBlindModel(Model):
    name = "negation_blind"
    def predict(self, item: Item) -> Prediction:
        value = evaluate(_strip(item.criterion.expression), item.facts)
        label = bool(value) if value is not None else False
        return Prediction(item_id=item.item_id, label=label, confidence=0.7)


class OperatorShortcutModel(Model):
    """Answers from the root operator alone and never reads the patient.

    AND means "not met" and OR means "met", flipped under a NOT around the whole
    criterion; a bare atom is "met", or "not met" under a NOT. On the released
    size-matched and size-sweep sets this rule scores well above chance and reaches 0.97
    at 112 leaves, because their labels are balanced overall but not within each root
    operator. The v3 designs balance the label within every (root operator, NOT) cell,
    so this rule scores exactly 0.5 there. Report it beside every model as the floor a
    real system has to clear.
    """
    name = "operator_shortcut"

    def predict(self, item: Item) -> Prediction:
        expr, negated = item.criterion.expression, False
        while isinstance(expr, Not):
            negated, expr = not negated, expr.operand
        met = expr.operator is BoolOp.OR if isinstance(expr, BooleanGroup) else True
        return Prediction(item_id=item.item_id, label=met != negated, confidence=0.5,
                          rationale="root operator only; the patient record is not read")
