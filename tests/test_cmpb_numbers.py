"""The CMPB paper's numbers: rounding, and the committed file against a fresh computation."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _module():
    spec = importlib.util.spec_from_file_location("cmpb_numbers", ROOT / "scripts" / "cmpb_numbers.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_frac_rounds_half_up_from_the_exact_ratio():
    frac = _module().frac
    assert frac(612, 1600) == 0.383      # 0.3825: a binary float would round down
    assert frac(363, 400) == 0.908       # 0.9075
    assert frac(131, 144) == 0.91
    assert frac(891, 15232, 4) == 0.0585


def test_committed_numbers_match_a_fresh_computation():
    mod = _module()
    committed = json.loads((ROOT / "results" / "cmpb" / "numbers.json").read_text(encoding="utf-8"))
    fresh = json.loads(json.dumps(mod.compute(ROOT)))
    assert fresh == committed
    assert fresh["per_condition"]["n_judgments"] == 132048
    assert fresh["shortcut"]["grid"]["max_abs_deviation_from_half"] == 0.0


def test_supplement_has_every_section():
    spec = importlib.util.spec_from_file_location("cmpb_supplement", ROOT / "scripts" / "cmpb_supplement.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    text = mod.build()
    for n in range(1, 9):
        assert f"\n## S{n}. " in text
    assert "Table S3.1." in text and "Source: " in text
