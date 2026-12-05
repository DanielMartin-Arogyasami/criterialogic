"""The v3 analysis, end to end on small sets with offline and simulated model runs."""
import json
import random

import pytest

from criterialogic.eval.runner import run_task
from criterialogic.eval.v3_report import analyse_all, model_key, to_markdown
from criterialogic.models import REGISTRY, V3_OFFLINE_MODELS
from criterialogic.tasks.balanced import generate_flat_items, generate_grid_items, generate_not_pair_items
from criterialogic.tasks.base import Prediction


class _Noisy:
    """A simulated LLM: right with a probability that falls with size, never reads depth."""

    def __init__(self, name, model, seed, base=0.9):
        self.name, self.model, self.rng, self.base = name, model, random.Random(seed), base

    def predict(self, it):
        n = int(it.criterion.metadata["n_leaves"])
        right = self.rng.random() < self.base - 0.05 * (n.bit_length() - 3)
        return Prediction(item_id=it.item_id, label=it.gold if right else not it.gold, confidence=0.7)

    def predict_batch(self, items):
        return [self.predict(i) for i in items]

    def info(self):
        return {"name": self.name, "provider": "openai", "model": self.model, "prompt_version": "3",
                "served_models": [f"{self.model}-2026-01-01"]}


@pytest.fixture(scope="module")
def tree(tmp_path_factory):
    root = tmp_path_factory.mktemp("v3")
    items_dir, results_dir = root / "items", root / "results"
    items_dir.mkdir()
    sets = {
        "grid": generate_grid_items(depths=(2, 4, 6), leaves=(14, 56), n_per_cell=8, seed=2),
        "flat": generate_flat_items(leaves=(7, 28), n_per_combo=1, seed=2),
        "not_pairs": generate_not_pair_items(leaves=(14,), n_per_cell=8, seed=2),
    }
    for design, items in sets.items():
        (items_dir / f"{design}.json").write_text(
            json.dumps([i.model_dump(mode="json") for i in items]), encoding="utf-8")
        out = results_dir / design
        out.mkdir(parents=True)
        models = [REGISTRY[n]() for n in V3_OFFLINE_MODELS]
        models += [_Noisy("openai", "sim-a", 1), _Noisy("openai", "sim-a", 2), _Noisy("openrouter", "sim-b", 3, 0.8)]
        for k, m in enumerate(models):
            res = run_task(m, items, seed=1)
            res["v3"] = {"design": design, "replicate": 1 if k == 4 else 0}
            (out / f"run{k}.json").write_text(json.dumps(res, default=str), encoding="utf-8")
    return items_dir, results_dir


def test_report_covers_every_design_and_model(tree):
    report = analyse_all(*tree, depth_margin_or=0.85)
    assert set(report["designs"]) == {"grid", "flat", "not_pairs"}
    for entry in report["designs"].values():
        assert entry["shortcut_check"]["ok"] is True
        models = entry["analysis"]["models"]
        assert models["rule_based"]["overall"]["accuracy"] == 1.0
        assert models["operator_shortcut"]["overall"]["accuracy"] == 0.5
        assert models["openai:sim-a:p3"]["replicates"] == [0, 1]


def test_grid_regression_and_equivalence_test(tree):
    grid = analyse_all(*tree)["designs"]["grid"]["analysis"]
    sim = grid["models"]["openai:sim-a:p3"]
    assert sim["regression"]["estimable"] is True
    assert sim["regression"]["terms"]["log2 leaves"]["odds_ratio"] < 1  # the simulated size effect
    assert "equivalent" in sim["depth_equivalence"]
    assert grid["models"]["rule_based"]["regression"]["estimable"] is False
    pooled = grid["pooled_llm"]
    assert pooled["regression"]["estimable"] is True
    assert any(k.startswith("model ") for k in pooled["regression"]["terms"])


def test_not_pairs_get_paired_tests(tree):
    np_ = analyse_all(*tree)["designs"]["not_pairs"]["analysis"]
    tests = np_["models"]["openai:sim-a:p3"]["mcnemar_whole_vs_pushed"]
    assert {t["versus"] for t in tests} == {"one_level", "to_atoms"}
    assert all(0 <= t["mcnemar_exact_p"] <= 1 for t in tests)


def test_markdown_renders(tree):
    md = to_markdown(analyse_all(*tree))
    assert "## grid" in md and "## flat" in md and "## not_pairs" in md
    assert "Operator-shortcut check: passed" in md
    assert "Served model for openai:sim-a:p3: sim-a-2026-01-01." in md


def test_a_result_for_a_different_item_set_is_refused(tree, tmp_path):
    items_dir, results_dir = tree
    bad = json.loads(next((results_dir / "grid").glob("*.json")).read_text(encoding="utf-8"))
    bad["per_item_predictions"] = bad["per_item_predictions"][:-1]
    (tmp_path / "grid").mkdir()
    (tmp_path / "grid" / "bad.json").write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(SystemExit):
        analyse_all(items_dir, tmp_path)


def test_model_key_names_the_configuration():
    assert model_key({"name": "rule_based"}) == "rule_based"
    assert model_key({"name": "openai", "model": "o4-mini", "prompt_version": "3",
                      "reasoning_effort": "high"}) == "openai:o4-mini:p3:effort-high"
