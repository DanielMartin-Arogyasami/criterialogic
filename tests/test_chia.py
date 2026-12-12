"""Chia criterion sizes, on a small hand-made corpus in the released brat format."""
import zipfile

from criterialogic.data.chia import (
    criteria_from_document,
    load_chia,
    parse_ann,
    size_summary,
    trial_of,
    trial_summary,
)

DOC = "Type 2 diabetes and HbA1c > 7%\n\nNo insulin or sulfonylurea within 3 months\n"
#      0         1         2         3          4         5         6         7
#      0123456789012345678901234567890 1 23456789012345678901234567890123456789012345
ANN = "\n".join([
    "T1\tCondition 0 15\tType 2 diabetes",
    "T2\tMeasurement 20 25\tHbA1c",
    "T3\tValue 26 30\t> 7%",
    "T4\tNegation 32 34\tNo",
    "T5\tDrug 37 44\tinsulin",          # true offsets 35 42: off by two, found nearby
    "T6\tDrug 46 58\tsulfonylurea",
    "T7\tTemporal 59 74\twithin 3 months",
    "R1\tHas_value Arg1:T2 Arg2:T3",
    "*\tOR T5 T6",
])


def test_parse_ann_reads_entities_and_both_relation_forms():
    ents, rels = parse_ann(ANN)
    assert ents["T1"]["type"] == "Condition" and ents["T5"]["start"] == 37
    assert {r["type"] for r in rels} == {"Has_value", "OR"}
    assert next(r for r in rels if r["type"] == "OR")["args"] == ["T5", "T6"]


def test_criteria_are_lines_and_offsets_are_repaired():
    rows = criteria_from_document(DOC, ANN, "NCT1_inc")
    assert [r["line"] for r in rows] == [0, 2]  # the blank line is not a criterion
    first, second = rows
    assert first["domain_entities"] == 2 and first["other_entities"] == 1
    assert second["domain_entities"] == 2 and second["or_groups"] == 1 and second["negations"] == 1


def test_load_from_zip_and_summarise(tmp_path):
    z = tmp_path / "chia.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("chia_with_scope/NCT1_inc.txt", DOC)
        f.writestr("chia_with_scope/NCT1_inc.ann", ANN)
        f.writestr("chia_with_scope/NCT2_exc.txt", "Pregnancy\n")
        f.writestr("chia_with_scope/NCT2_exc.ann", "T1\tCondition 0 9\tPregnancy")
    rows = load_chia(z)
    assert len(rows) == 3 and {r["list"] for r in rows} == {"inclusion", "exclusion"}
    s = size_summary(rows)
    assert s["n_criteria_with_entities"] == 3 and s["n_documents"] == 2
    assert s["quantiles"]["p50"] == 2 and s["max"] == 2
    assert s["share_at_least"]["2"] == round(2 / 3, 4) and s["share_at_least"]["7"] == 0.0
    assert s["with_or_group"] == round(1 / 3, 4)


def test_trial_sizes_add_up_both_lists(tmp_path):
    z = tmp_path / "chia.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("chia_with_scope/NCT1_inc.txt", DOC)          # two criteria, 2 + 2 entities
        f.writestr("chia_with_scope/NCT1_inc.ann", ANN)
        f.writestr("chia_with_scope/NCT1_exc.txt", "Pregnancy\n\nnone listed\n")
        f.writestr("chia_with_scope/NCT1_exc.ann", "T1\tCondition 0 9\tPregnancy")
        f.writestr("chia_with_scope/NCT2_exc.txt", "Pregnancy\n")
        f.writestr("chia_with_scope/NCT2_exc.ann", "T1\tCondition 0 9\tPregnancy")
        f.writestr("chia_with_scope/NCT3_inc.txt", "no annotation here\n")
        f.writestr("chia_with_scope/NCT3_inc.ann", "")
    assert trial_of("NCT00050349_inc") == "NCT00050349" and trial_of("NCT00050349_exc") == "NCT00050349"
    t = trial_summary(load_chia(z))
    assert t["n_trials"] == 2  # NCT3 has no annotated criterion
    assert t["criteria_per_trial"]["max"] == 3 and t["conditions_per_trial"]["max"] == 5
    assert t["inclusion_conditions_per_trial"]["max"] == 4 and t["exclusion_conditions_per_trial"]["max"] == 1
    assert t["conditions_per_trial"]["p50"] == 3.0 and t["conditions_per_trial"]["mean"] == 3.0
    assert t["share_at_least"]["4"] == 0.5 and t["share_at_least"]["7"] == 0.0
    assert t["exclusion_share_at_least"]["2"] == 0.0
