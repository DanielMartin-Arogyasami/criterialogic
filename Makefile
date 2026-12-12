# CriteriaLogic — the whole remaining project, as commands.
#
# Everything except `run-llm` and the annotation pass is deterministic: no API key, no
# network, no model calls, no assistant tokens. Run `make finish` and read the output.

PY ?= python
RESULTS ?= results
MODEL ?= openai
NPD ?= 60
ifeq ($(OS),Windows_NT)
VENV_PY = .venv/Scripts/python.exe
else
VENV_PY = .venv/bin/python
endif

.PHONY: help setup check data run-offline run-llm paper supplement verify verify-paper annotate-export annotate-report finish release clean revision run-size-matched run-size-sweep v3-items v3-offline run-v3 v3-report chia-sizes released-checks cmpb-numbers cmpb-figures cmpb-supplement

help:
	@echo "CriteriaLogic — make targets (in the order you need them)"
	@echo ""
	@echo "  setup            venv + editable install (corporate: set PIP_INDEX_URL first)"
	@echo "  check            preflight + pytest + ruff   <- run this first, it is the moment of truth"
	@echo "  data             Arm 1 counts + Arm 2 item set   <- fills the Section 3 brackets"
	@echo "  run-offline      both arms, diagnostic models, no key"
	@echo "  run-llm          depth sweep + Arm 1 under prompt v2 (MODEL=, NPD=)  <- needs a key"
	@echo "  paper            regenerate results/paper_data.md"
	@echo "  supplement       assemble S1, S3–S5 into supplement/ from repo files"
	@echo "  verify           diff the numbers extract against the artifacts (exits non-zero on drift)"
	@echo "  verify-paper     same check against paper/CriteriaLogic.md (local; the manuscript is gitignored)"
	@echo "  annotate-export  draw the sample, write the two blind annotator files"
	@echo "  annotate-report  kappa + adjudication sheet"
	@echo "  finish           setup -> check -> data -> run-offline -> paper -> verify"
	@echo "  revision         per-depth structure, Arm 1 re-score, size-matched offline check (no key)"
	@echo "  run-size-matched size-matched set on gpt-4o-mini, prompt v2   <- needs a key"
	@echo "  run-size-sweep   fixed-depth size sweep on gpt-4o-mini, prompt v2   <- needs a key"
	@echo "  release          pre-release gate: clean tree, tests, verify, no placeholders"
	@echo ""
	@echo "  v3 designs (docs/V3_DESIGN.md): labels balanced within each root operator"
	@echo "  v3-items         build the grid, flat and NOT-pair item sets (deterministic, no key)"
	@echo "  v3-offline       oracle, negation-blind and operator-rule runs on every v3 design (no key)"
	@echo "  run-v3           MODEL= V3_LLM= V3_PROMPT= V3_REPS= V3_ARGS=   <- needs a key"
	@echo "  v3-report        analyse every v3 result file -> results/v3/report.md"
	@echo "  chia-sizes       CHIA=path/to/chia_with_scope.zip -> results/chia_sizes.md"
	@echo "  released-checks  operator rule, outer NOT, currency and fragments on the released sets"
	@echo "  cmpb-numbers     every number in the CMPB paper -> results/cmpb/numbers.json (no key)"
	@echo "  cmpb-figures     CHIA=path/to/chia_with_scope.zip -> results/cmpb/figure*.png (needs .[plot])"
	@echo "  cmpb-supplement  supplementary material S1-S8 -> supplement/cmpb/supplement.md (no key)"

setup:
	$(PY) -m venv .venv
	$(VENV_PY) -m pip install --upgrade pip
	$(VENV_PY) -m pip install -e ".[dev]"
	@echo "Now use:  make check PY=$(VENV_PY)"

check:
	$(PY) scripts/preflight.py
	$(PY) -m pytest -q
	$(PY) -m ruff check .

data:
	$(PY) scripts/build_real_criteria.py --stats
	$(PY) scripts/build_logic_set.py --depths 2,3,4,5,6 --n-per-depth 60 --seed 29 \
		--out data/processed/logic_set_depth_sweep.json

run-offline:
	$(PY) scripts/run_eval.py --outdir $(RESULTS)

# Requires OPENAI_API_KEY. Prompt v2 is the default and fixes both the currency-rendering
# defect and the exclusion-polarity ambiguity, so these numbers supersede the v0.2 ones.
run-llm:
	@test -n "$$OPENAI_API_KEY" || (echo "OPENAI_API_KEY is not set." && exit 1)
	$(PY) scripts/run_eval.py --task compositional --depths 2,3,4,5,6 --n-per-depth $(NPD) --model $(MODEL) --outdir $(RESULTS)
	$(PY) scripts/run_eval.py --task real_criteria --model $(MODEL) --outdir $(RESULTS)

paper:
	$(PY) scripts/collect_paper_data.py --results $(RESULTS)

supplement:
	$(PY) scripts/assemble_supplement.py

verify:
	$(PY) scripts/collect_paper_data.py --verify --results $(RESULTS)

verify-paper:
	$(PY) scripts/collect_paper_data.py --verify --results $(RESULTS) \
	  --paper paper/CriteriaLogic.md

annotate-export:
	$(PY) scripts/annotation_export.py --results $(RESULTS) --prompt-version 2 \
	  --depths 2,3,4,5,6 --n-per-depth $(NPD) --n 200 --out annotation/

annotate-report:
	$(PY) scripts/annotation_report.py --a annotation/errors_annotator1.csv \
	  --b annotation/errors_annotator2.csv \
	  --adjudication-out annotation/adjudication.csv

finish: check data run-offline paper verify
	@echo ""
	@echo "Deterministic work complete. Read results/paper_data.md."
	@echo "Remaining, in order:  make run-llm   ->   make paper verify   ->   annotation"

# Pre-release gate. Fails loudly rather than letting a placeholder reach a preprint.
# Also fails on the stale handle `darogyasami`, which the placeholder was once filled with.
# paper/ is gitignored and may be absent; $(wildcard) keeps grep from erroring on it, since
# an error exit would make the negated check pass without looking at anything.
release: check verify
	@! grep -rnI --exclude-dir=__pycache__ 'GITHUB-HANDLE\|\[email\]\|darogyasami' \
	  $(wildcard paper/) README.md CITATION.cff pyproject.toml criterialogic/ \
	  || (echo 'Unfilled or stale placeholder above.' && exit 1)
	@echo "Release gate passed."

clean:
	rm -rf .venv **/__pycache__ .criterialogic_cache

# --- Revision R1: reviewer-requested analyses ------------------------------------------
revision:
	$(PY) scripts/depth_structure.py
	$(PY) scripts/rescore_real_criteria.py
	$(PY) scripts/run_size_matched.py
	$(PY) scripts/run_size_sweep.py
	$(PY) scripts/size_checks.py

run-size-matched:
	$(PY) scripts/run_size_matched.py --model $(MODEL)

run-size-sweep:
	$(PY) scripts/run_size_sweep.py --model $(MODEL)

# --- v3 designs: labels balanced within each root operator (docs/V3_DESIGN.md) ---------
V3_LLM ?= gpt-4o-mini
V3_PROMPT ?= 3
V3_REPS ?= 2
V3_ARGS ?=

v3-items:
	$(PY) scripts/run_v3.py --build-only

v3-offline:
	$(PY) scripts/run_v3.py

# Requires the key for the chosen adapter. Examples:
#   make run-v3 MODEL=openai V3_LLM=gpt-4o-mini
#   make run-v3 MODEL=openai V3_LLM=gpt-4o-mini V3_PROMPT=3-cot
#   make run-v3 MODEL=openai V3_LLM=o4-mini V3_ARGS="--reasoning-effort medium"
#   make run-v3 MODEL=openrouter V3_LLM=meta-llama/llama-3.3-70b-instruct
#   make run-v3 MODEL=openai_per_condition V3_LLM=gpt-4o-mini
run-v3:
	$(PY) scripts/run_v3.py --model $(MODEL) --llm-model $(V3_LLM) --prompt-version $(V3_PROMPT) \
	  --replicates $(V3_REPS) $(V3_ARGS)

v3-report:
	$(PY) scripts/v3_report.py

chia-sizes:
	@test -n "$(CHIA)" || (echo "Set CHIA=path/to/chia_with_scope.zip (https://doi.org/10.6084/m9.figshare.11855817)" && exit 1)
	$(PY) scripts/chia_sizes.py --chia $(CHIA) $(if $(wildcard results/v3/report.json),--v3-report results/v3/report.json,)

released-checks:
	$(PY) scripts/released_set_checks.py

# --- The CMPB paper: every number and figure from the released files -------------------
cmpb-numbers:
	$(PY) scripts/cmpb_numbers.py

cmpb-figures:
	@test -n "$(CHIA)" || (echo "Set CHIA=path/to/chia_with_scope.zip (https://doi.org/10.6084/m9.figshare.11855817)" && exit 1)
	$(PY) scripts/cmpb_figures.py --chia $(CHIA)

cmpb-supplement:
	$(PY) scripts/cmpb_supplement.py
