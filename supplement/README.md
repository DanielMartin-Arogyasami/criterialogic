# Supplementary files (S1, S3–S5)

These are the supplementary files of the JBI submission (release 0.3). The CMPB paper's supplementary material S1–S8 is `cmpb/supplement.md`, assembled by `python scripts/cmpb_supplement.py`.

Assembled by `python scripts/assemble_supplement.py` from files already in the repository. S2 is `docs/CODEBOOK.md` and is not copied here. S6 is the AI-assistance paragraph in the manuscript. S7 is `annotation/ARM1_VERIFICATION.md` with `annotation/arm1_verification.csv` and is not copied here.

| File | Source |
|---|---|
| `S1_schema.md` | `criterialogic/schema/logical_form.py`, `criterialogic/schema/validators.py` |
| `S3_results.md` | `results/paper_data.md` tables and integrity gates; `results/depth_structure.md`, `results/size_matched/structure__openai.md`, `results/size_sweep/structure__openai.md`, `results/real_criteria_verified.md`, `results/size_checks.md`; item-set and run JSON paths; label-file row counts |
| `annotator1_labels.csv` | `annotation/annotator1_labels.csv` |
| `annotator2_labels.csv` | `annotation/annotator2_labels.csv` |
| `S4_prompts.md` | `criterialogic/models/llm_api.py` (`_SYSTEM_V1`, `_SYSTEM_V2`, `render_patient`) |
| `S5_datasheet.md` | `DATASHEET.md` |
