# Datasheet for CriteriaLogic

Following *Datasheets for Datasets* (Gebru et al., 2021). Covers release 0.4.1.

## Motivation

CriteriaLogic was created to measure whether a system resolves the **logical structure**
of clinical-trial eligibility criteria — nested AND/OR, negation and criterion-level
polarity, temporal windows, numeric thresholds — as opposed to recognising the right
entities or judging topical relevance. Its distinguishing property is that logical
structure is set by design, with programmatically derived ground truth, and that nesting
depth and expression size are varied separately (the size-matched set and the fixed-depth
size sweep): in a naturally built tree the two move together, so neither can be credited
with a change in accuracy unless the other is held fixed.

Created by the author as independent research. No funding. No institutional data access.

## Composition

Two arms, both derived from one dated ClinicalTrials.gov API v2 snapshot. There is no
licence-restricted component.

- **Arm 1 — real criteria.** Criteria segmented verbatim from the snapshot's
  `eligibilityCriteria` text and mapped onto the logical form, carrying the polarity of
  the section they came from. Precision over recall: a sentence that cannot be mapped
  faithfully is skipped and counted, never coerced. Exact counts, mapping rate, polarity
  split and depth histogram: `python scripts/build_real_criteria.py --stats`.
  **Not every mapped form says what its sentence says.** A criterion-by-criterion check
  (`annotation/arm1_verification.csv`, rule in `annotation/ARM1_VERIFICATION.md`) marks
  126 of 463 forms as dropping a required condition or changing the meaning, some by
  inverting it. Report Arm 1 on the kept criteria only (`scripts/rescore_real_criteria.py`).
- **Arm 2 — compositional stress test.** Nested AND/OR/NOT expressions at controlled
  depths, composed from atoms extracted from the same snapshot, paired with seeded
  synthetic patient records. The atoms are real trial predicates carrying their source
  NCT IDs; **the nesting and the patients are synthetic by construction**, and every item
  records `metadata["composition"] = "synthetic"`. In the released depth sets, expression
  size grows with depth (about 5 leaves at depth 2, about 150 at depth 6), so depth and size
  are confounded there. Two further sets separate them: the **size-matched set**
  (`scripts/run_size_matched.py`) holds leaves, groups, NOT nodes and the gold base rate fixed
  while depth varies, and the **fixed-depth size sweep** (`scripts/run_size_sweep.py`) holds
  depth at 3 while the number of leaves doubles from 7 to 112, with the gold label half met
  at every size.
- **v3 designs (release 0.4.0).** Three further sets choose each item's label first and
  balance it within every (root operator, label) cell, so a rule that reads only the
  operator scores 0.5: a **grid** crossing depth 2–6 with 14, 28, 56 and 112 conditions
  (40 items per cell, 800 items), a **flat** design (one AND or OR over 7–112 conditions,
  360 items) and **NOT pairs** (a whole-criterion NOT in three logically equivalent forms,
  240 items); see `docs/V3_DESIGN.md` and `data/processed/v3/`. They drop 36 fragment or
  too-generic atoms and use at most one atom per entity in an item. Released with two runs
  each of six setups of three OpenAI models (gpt-4o-mini with three prompts, gpt-6-luna
  with reasoning off and high, gpt-6.2-sol), every per-item answer with the model identifier
  that the API returned and the token use of each call (`results/v3/`), and the numbers
  and figures of the paper (`results/cmpb/`).

The committed snapshot: 300 studies, frame recorded field by field in
`data/ctgov_cache/MANIFEST.json`, fetched 2026-08-29, atoms from trials first posted
between 2026-06-30 and 2026-08-28. Extraction matched 675 of 4,869 candidate sentences
(13.9%), yielding 522 distinct atoms from 222 trials.

**Patients are synthetic in both arms.** That is the honest limit of the release: it
measures reasoning over a stated record, not evidence-finding in a real clinical note.

## Collection

ClinicalTrials.gov records are publicly available and are redistributed here under the
ClinicalTrials.gov terms and conditions, which ask that the source be attributed, the
date the data were processed be shown and any changes be described; the data carry
copyright outside the United States, and some may be subject to third-party copyright.
They were retrieved from the public v2 REST API on 2026-08-29 at no more than two
requests per second, and are stored as returned, re-serialised with sorted keys. No human subjects are recruited and no
new patient data is collected. Synthetic patient facts are generated deterministically
from a seed, sampled near constraint boundaries so that both sides of each threshold
occur.

## Preprocessing / harmonisation

Everything maps onto one logical form (`criterialogic/schema/logical_form.py`): atoms
with optional temporal and numeric constraints, n-ary AND/OR groups, unary NOT, and a
criterion-level polarity label kept **separate** from logical negation. Corpus-level
checks (unique ids, schema-version consistency, trial-keyed split leakage) run over
collections. Extraction and segmentation yields are recorded in the artifacts, not just
the items that succeeded.

## Uses

A research benchmark for eligibility-logic reasoning and for error analysis.
**Not a medical device.** It makes no patient-care claims and is intended for offline
evaluation. Do not deploy a system on the basis of an aggregate score from it: the whole
design premise is that aggregates hide construction-specific failures.

Known unsuitable uses: estimating real-world screening performance (synthetic patients);
claiming coverage of complex criteria (extraction is conservative by design); treating
depth-5 or depth-6 accuracy, or a 112-condition item, as a frequency-weighted estimate of
anything (generated nesting is not a sample of real criteria, and the criteria this
mapper recovers are shallow — see the depth histogram).

## Distribution

Code under the MIT licence, on GitHub, with the snapshot and atom pool committed; the
registry text they contain remains under the ClinicalTrials.gov terms and conditions.
Archived on Zenodo (all versions: doi:10.5281/zenodo.24236661). The snapshot is also
deposited on its own (doi:10.5281/zenodo.24236790), so the data can be cited
independently of the code.

## Maintenance

Versioned via `SCHEMA_VERSION`, the package version, the atom pool SHA-256, the
prompt-renderer version and the failure-labeller version — all recorded into every result
file. Issues and PRs on GitHub. Known gaps and their status are tracked in
`results/DISCREPANCIES.md`; deferred components in `docs/V2_SCOPE.md`.
