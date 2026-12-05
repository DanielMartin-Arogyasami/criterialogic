"""Baseline adapters behind one pluggable Model interface.

One interface is the main lever for outside adoption: a submission implements
``predict(item) -> Prediction`` and nothing else. The encoder and local-LLM stubs that
shipped in v0.1 are gone — they raised NotImplementedError, which is a promise, not a
baseline. See docs/V2_SCOPE.md.
"""
from criterialogic.models.base import Model  # noqa: F401
from criterialogic.models.llm_api import (
    OpenAILLMModel,
    OpenAIPerConditionModel,
    OpenRouterLLMModel,
    OpenRouterPerConditionModel,
    TogetherLLMModel,
    TogetherPerConditionModel,
)
from criterialogic.models.naive import NegationBlindModel, OperatorShortcutModel
from criterialogic.models.rule_based import RuleBasedModel

REGISTRY = {
    "rule_based": RuleBasedModel,
    "negation_blind": NegationBlindModel,
    "operator_shortcut": OperatorShortcutModel,
    "openai": OpenAILLMModel,
    "openrouter": OpenRouterLLMModel,
    "together": TogetherLLMModel,
    "openai_per_condition": OpenAIPerConditionModel,
    "openrouter_per_condition": OpenRouterPerConditionModel,
    "together_per_condition": TogetherPerConditionModel,
}

#: Chat adapters that take ``prompt_version`` and must reuse the v2 prompt.
LLM_MODELS = ("openai", "openrouter", "together")

#: Adapters that ask about each condition separately and combine the answers in code.
#: They take prompt version "3-pc" only, so they are kept out of ``LLM_MODELS``, whose
#: callers pass prompt version 2. ``scripts/run_v3.py`` runs them.
PER_CONDITION_MODELS = ("openai_per_condition", "openrouter_per_condition", "together_per_condition")

#: Models that need no API key or network. Both are diagnostics rather than systems:
#: rule_based evaluates the already-structured form and is therefore the oracle itself,
#: and negation_blind is deliberately broken. Neither belongs on a leaderboard.
OFFLINE_MODELS = ["rule_based", "negation_blind"]

#: Offline models run on every v3 design: the two diagnostics plus the operator rule,
#: which must score 0.5 in every cell of a v3 design.
V3_OFFLINE_MODELS = ["rule_based", "negation_blind", "operator_shortcut"]
