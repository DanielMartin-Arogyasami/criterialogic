# v3 designs: what changed, why, and how to run them

The v0.3 release separated depth from size with two balanced designs (the size-matched
set and the size sweep). Re-scoring its released predictions turned up four problems in
the items and prompt themselves. v3 fixes each in code; the released v0.2 and v0.3 item
sets, prompts and results are left exactly as they were, so every published number still
regenerates.

## The four problems

1. **The label could be guessed from the root operator.** The released generator samples
   each fact independently and keeps drawing until half the items are met. That balances
   the label overall, not within the root operator: a large AND is almost never met by
   chance and a large OR almost always is. In the size sweep at 112 leaves, 38 AND-rooted
   items are not met and 1 is met. A rule that never reads the patient (AND means "not
   met", OR means "met", flipped under a root NOT) scores 0.77, 0.70, 0.84, 0.95 and 0.97
   at 7, 14, 28, 56 and 112 leaves; gpt-4o-mini scored 0.58 and 0.53 at the last two. On
   the size-matched set the rule scores 0.91, 0.72, 0.71, 0.70 and 0.75 at depths 2-6, above
   gpt-4o-mini at every depth. `make released-checks` reproduces these numbers
   (`results/released_set_checks.md`; `results/DISCREPANCIES.md` entries 28-31).
2. **Some atoms are sentence fragments.** The extractor kept noun phrases such as "well",
   "following agents" and "by a board-certified dermatologist". 36 of the pool's 369
   distinct entity texts are fragments or too generic to judge; they are listed, with the
   reason for each, in `criterialogic/data/atom_filters.py`.
3. **The missing-fact rule was described wrongly.** The oracle reads an unlisted condition
   as absent (false), an unlisted measurement as unknown, and an outcome that is still
   unknown at the top as not met. Its docstring said that any unlisted fact is unknown and
   that unknown is never treated as not met, and the manuscript describes a missing fact
   as unknown. Prompt v2 told the model something different again. The behaviour is unchanged; the docstring now describes it,
   prompt v3 states it, and the v3 generators never leave a measurement unlisted, so no v3
   label depends on it.
4. **Currency was rendered where it does not apply.** Renderer v2 writes "not currently
   active" for every present finding whose currency flag is false. In the released sets
   that is 97% of present findings, about 70% of them on atoms with no time limit, which
   the oracle counts as met. A model that reads "present, not currently active" as not
   meeting "diabetes" is reading the prompt reasonably. v3 records currency only for atoms
   that ask about current status, and renderer v3 prints it only when it is recorded.

## What v3 adds

| Area | Code |
|---|---|
| Label-first generator, balanced within each (root operator, label) cell | `criterialogic/tasks/balanced.py` |
| Fragment filter and platform-independent atom-set digest | `criterialogic/data/atom_filters.py` |
| Prompt v3, a step-by-step variant (3-cot), renderer v3 | `criterialogic/models/llm_api.py` |
| Per-condition adapters: one answer per condition, logic applied in code | `criterialogic/models/llm_api.py` |
| Operator-rule baseline, reported beside every model | `criterialogic/models/naive.py` |
| Replicate runs, dated model and token usage per call, reasoning-model settings | `criterialogic/models/llm_api.py` |
| Multi-predictor logistic regression, equivalence test, exact McNemar | `criterialogic/metrics/regression.py` |
| Analysis of all v3 runs | `criterialogic/eval/v3_report.py`, `scripts/v3_report.py` |
| Real criterion sizes from Chia | `criterialogic/data/chia.py`, `scripts/chia_sizes.py` |

## The three designs

All three draw atoms from the filtered pool, use at most one atom per entity in an item,
balance the label within every (root operator, label) cell, and have the oracle compute
every label. The operator rule scores exactly 0.5 in every cell; `scripts/v3_report.py`
checks this on every run.

| Design | What varies | Default size |
|---|---|---|
| `grid` | depth 2–6 crossed with 14, 28, 56 and 112 leaves; groups and NOT nodes in the size-matched ratio (6 and 4 per 14 leaves); no NOT at the root | 20 cells × 40 = 800 items |
| `flat` | one AND or one OR over 7 to 112 atoms. Where some atoms settle it (AND not met, OR met), exactly k = 1, 2 or 4 do, at the start, middle or end; the other half needs every atom checked | 5 sizes × 2 operators × 36 = 360 items |
| `not_pairs` | a NOT around the whole criterion (depth 3; 14 and 56 leaves; other NOTs only on atoms), each item in three equivalent versions: `whole`, `one_level` (De Morgan once, at the root) and `to_atoms` (every NOT pushed to the atoms) | 2 sizes × 40 × 3 = 240 items |

`grid` answers the main question: does accuracy follow depth, size, both, or their
interaction, once the operator shortcut is gone? `flat` tests the mechanism behind the
size effect (missing the one failing condition among many). `not_pairs` tests whether a
NOT around the whole criterion causes errors: in the released runs gpt-4o-mini got 88 of
the 92 items wrong whose whole criterion sits under a NOT with the inner condition true,
and 82 of its rationales on them mention "exclusion".

## Fix these before running any model

Write the values here and commit them before the first API call, so the analysis cannot
be tuned to the results.

- **Depth equivalence margin:** odds ratio per depth level within [0.85, 1/0.85]
  (`--depth-margin-or 0.85`). "No depth effect" is claimed only if the 90% interval lies
  inside it. Change the number here, not after seeing results.
- **Primary analysis:** the per-model grid regression, correct ~ depth + log2(leaves) +
  depth × log2(leaves) + (root operator, label) cell, SEs clustered by item.
- **Models:** gpt-4o-mini (prompts 3 and 3-cot), one frontier model, one reasoning model,
  two open-weight models, and gpt-4o-mini per-condition; two replicates each.
- **Abstentions** count as errors.

## How to run

```bash
pip install -e ".[llm]"
make v3-items            # writes data/processed/v3/{grid,flat,not_pairs}.json
make v3-offline          # oracle, negation-blind and operator rule; no key
export OPENAI_API_KEY=...          # OPENROUTER_API_KEY / TOGETHER_API_KEY for those hosts
make run-v3 MODEL=openai V3_LLM=gpt-4o-mini
make run-v3 MODEL=openai V3_LLM=gpt-4o-mini V3_PROMPT=3-cot
make run-v3 MODEL=openai_per_condition V3_LLM=gpt-4o-mini
make run-v3 MODEL=openai V3_LLM=<reasoning model> V3_ARGS="--reasoning-effort medium"
make run-v3 MODEL=openrouter V3_LLM=<open-weight model ID>
make v3-report           # results/v3/report.md and report.json
make chia-sizes CHIA=data/external/chia_with_scope.zip
```

At the defaults the three designs together are 1,400 calls per model per replicate (800 +
360 + 240). The largest prompts, at 112 leaves, are about 9,000 characters. Responses are
cached, so an interrupted run resumes for free. Check current model IDs and prices on the
providers' pages before choosing.

Result files are named `<adapter>__<model ID>__p<prompt>[__effort-<e>]__r<replicate>.json`
under `results/v3/<design>/`, so runs never overwrite each other. Every LLM result file
records, per item, the dated model the API says answered, its system fingerprint, token
usage and whether the answer came from the cache; `model.served_models` lists the dated
models for the whole run.

## Chia

Download `chia_with_scope.zip` from figshare (CC BY 4.0,
https://doi.org/10.6084/m9.figshare.11855817) into `data/external/`, which is
git-ignored. `scripts/chia_sizes.py` counts domain entities per criterion (Condition,
Device, Drug, Measurement, Observation, Person, Procedure, Visit), the analogue of a
CriteriaLogic leaf, and reports the share of real criteria at or above each benchmark
size beside each model's v3 accuracy at that size. Chia's paper reports 12,409
criteria; the script prints its own count so the parse can be checked against that.
