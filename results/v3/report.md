# CriteriaLogic v3 designs: results

Depth equivalence margin (to be fixed in docs/V3_DESIGN.md before any model is run): odds ratio per depth level within [0.85, 1.176]. Abstentions count as errors.

## grid

800 items; 15 result files.
Atoms: filter v1, set fbc512c2500a…; generator balanced_v3 v1.
Operator-shortcut check: passed (largest deviation from 0.5 over 40 cells: 0.0).
Served model for openai:gpt-4o-mini:p3-cot: gpt-4o-mini-2024-07-18.
Served model for openai:gpt-4o-mini:p3: gpt-4o-mini-2024-07-18.
Served model for openai:gpt-6-luna:p3:effort-high: gpt-6-luna.
Served model for openai:gpt-6-luna:p3:effort-none: gpt-6-luna.
Served model for openai:gpt-6.2-sol:p3:effort-low: gpt-6.2-sol.
Served model for openai_per_condition:gpt-4o-mini:p3-pc: gpt-4o-mini-2024-07-18.

### negation_blind

Replicates: [0]. Overall: 0.530 [0.49, 0.56].

| depth \ leaves | 14 | 28 | 56 | 112 |
|---|---|---|---|---|
| 2 | 0.525 [0.38, 0.67] | 0.625 [0.47, 0.76] | 0.450 [0.31, 0.60] | 0.450 [0.31, 0.60] |
| 3 | 0.600 [0.45, 0.74] | 0.500 [0.35, 0.65] | 0.525 [0.38, 0.67] | 0.500 [0.35, 0.65] |
| 4 | 0.625 [0.47, 0.76] | 0.525 [0.38, 0.67] | 0.525 [0.38, 0.67] | 0.475 [0.33, 0.62] |
| 5 | 0.575 [0.42, 0.71] | 0.500 [0.35, 0.65] | 0.525 [0.38, 0.67] | 0.525 [0.38, 0.67] |
| 6 | 0.600 [0.45, 0.74] | 0.575 [0.42, 0.71] | 0.500 [0.35, 0.65] | 0.475 [0.33, 0.62] |

By root operator and label: and met 0.055 [0.03, 0.10]; and not met 0.985 [0.96, 0.99]; or met 0.230 [0.18, 0.29]; or not met 0.850 [0.79, 0.89]

Regression (centred depth and log2 leaves; SEs clustered by item):
- depth: OR 1.057 [0.898, 1.244], p = 0.5038
- log2 leaves: OR 0.685 [0.550, 0.853], p = 0.0007
- depth x log2 leaves: OR 1.008 [0.870, 1.167], p = 0.9198
- cell AND met: OR 0.001 [0.000, 0.003], p = 0.0000
- cell OR met: OR 0.004 [0.001, 0.014], p = 0.0000
- cell OR not met: OR 0.084 [0.025, 0.289], p = 0.0001
- depth equivalence (TOST): 90% CI for OR per level [0.922, 1.212]; p = 0.099; not shown equivalent.

### openai:gpt-4o-mini:p3-cot

Replicates: [0, 1]. Overall: 0.636 [0.61, 0.66].

| depth \ leaves | 14 | 28 | 56 | 112 |
|---|---|---|---|---|
| 2 | 0.738 [0.63, 0.82] | 0.775 [0.67, 0.85] | 0.575 [0.47, 0.68] | 0.537 [0.43, 0.64] |
| 3 | 0.775 [0.67, 0.85] | 0.613 [0.50, 0.71] | 0.625 [0.52, 0.72] | 0.613 [0.50, 0.71] |
| 4 | 0.775 [0.67, 0.85] | 0.625 [0.52, 0.72] | 0.588 [0.48, 0.69] | 0.588 [0.48, 0.69] |
| 5 | 0.787 [0.69, 0.86] | 0.625 [0.52, 0.72] | 0.450 [0.35, 0.56] | 0.600 [0.49, 0.70] |
| 6 | 0.750 [0.65, 0.83] | 0.500 [0.39, 0.61] | 0.588 [0.48, 0.69] | 0.600 [0.49, 0.70] |

By root operator and label: and met 0.350 [0.30, 0.40]; and not met 0.863 [0.82, 0.89]; or met 0.705 [0.66, 0.75]; or not met 0.627 [0.58, 0.67]

Regression (centred depth and log2 leaves; SEs clustered by item):
- depth: OR 0.930 [0.844, 1.024], p = 0.1404
- log2 leaves: OR 0.734 [0.651, 0.827], p = 0.0000
- depth x log2 leaves: OR 1.038 [0.954, 1.129], p = 0.3917
- cell AND met: OR 0.080 [0.054, 0.120], p = 0.0000
- cell OR met: OR 0.374 [0.246, 0.568], p = 0.0000
- cell OR not met: OR 0.261 [0.172, 0.396], p = 0.0000
- depth equivalence (TOST): 90% CI for OR per level [0.857, 1.008]; p = 0.0353; equivalent within the margin.

### openai:gpt-4o-mini:p3

Replicates: [0, 1]. Overall: 0.572 [0.55, 0.60].

| depth \ leaves | 14 | 28 | 56 | 112 |
|---|---|---|---|---|
| 2 | 0.625 [0.52, 0.72] | 0.650 [0.54, 0.74] | 0.550 [0.44, 0.65] | 0.600 [0.49, 0.70] |
| 3 | 0.525 [0.42, 0.63] | 0.575 [0.47, 0.68] | 0.500 [0.39, 0.61] | 0.500 [0.39, 0.61] |
| 4 | 0.700 [0.59, 0.79] | 0.600 [0.49, 0.70] | 0.525 [0.42, 0.63] | 0.512 [0.41, 0.62] |
| 5 | 0.700 [0.59, 0.79] | 0.575 [0.47, 0.68] | 0.500 [0.39, 0.61] | 0.525 [0.42, 0.63] |
| 6 | 0.625 [0.52, 0.72] | 0.550 [0.44, 0.65] | 0.575 [0.47, 0.68] | 0.525 [0.42, 0.63] |

By root operator and label: and met 0.048 [0.03, 0.07]; and not met 0.995 [0.98, 1.00]; or met 0.307 [0.26, 0.35]; or not met 0.938 [0.91, 0.96]

Regression (centred depth and log2 leaves; SEs clustered by item):
- depth: OR 0.958 [0.790, 1.161], p = 0.6615
- log2 leaves: OR 0.618 [0.491, 0.777], p = 0.0000
- depth x log2 leaves: OR 0.916 [0.773, 1.084], p = 0.3058
- cell AND met: OR 0.000 [0.000, 0.002], p = 0.0000
- cell OR met: OR 0.002 [0.000, 0.014], p = 0.0000
- cell OR not met: OR 0.074 [0.009, 0.586], p = 0.0136
- depth equivalence (TOST): 90% CI for OR per level [0.815, 1.126]; p = 0.1122; not shown equivalent.

### openai:gpt-6-luna:p3:effort-high

Replicates: [0, 1]. Overall: 0.951 [0.94, 0.96].

| depth \ leaves | 14 | 28 | 56 | 112 |
|---|---|---|---|---|
| 2 | 0.975 [0.91, 0.99] | 0.988 [0.93, 1.00] | 0.950 [0.88, 0.98] | 0.800 [0.70, 0.87] |
| 3 | 0.975 [0.91, 0.99] | 0.963 [0.90, 0.99] | 0.975 [0.91, 0.99] | 0.988 [0.93, 1.00] |
| 4 | 0.975 [0.91, 0.99] | 1.000 [0.95, 1.00] | 0.950 [0.88, 0.98] | 0.938 [0.86, 0.97] |
| 5 | 1.000 [0.95, 1.00] | 0.988 [0.93, 1.00] | 0.938 [0.86, 0.97] | 0.963 [0.90, 0.99] |
| 6 | 0.963 [0.90, 0.99] | 0.900 [0.81, 0.95] | 0.938 [0.86, 0.97] | 0.850 [0.76, 0.91] |

By root operator and label: and met 0.943 [0.92, 0.96]; and not met 0.955 [0.93, 0.97]; or met 0.998 [0.99, 1.00]; or not met 0.907 [0.88, 0.93]

Regression (centred depth and log2 leaves; SEs clustered by item):
- depth: OR 0.864 [0.666, 1.122], p = 0.2727
- log2 leaves: OR 0.572 [0.429, 0.763], p = 0.0001
- depth x log2 leaves: OR 1.133 [0.895, 1.435], p = 0.2990
- cell AND met: OR 0.769 [0.341, 1.733], p = 0.5263
- cell OR met: OR 19.082 [2.388, 152.510], p = 0.0054
- cell OR not met: OR 0.455 [0.210, 0.981], p = 0.0447
- depth equivalence (TOST): 90% CI for OR per level [0.694, 1.076]; p = 0.4502; not shown equivalent.

### openai:gpt-6-luna:p3:effort-none

Replicates: [0, 1]. Overall: 0.656 [0.63, 0.68].

| depth \ leaves | 14 | 28 | 56 | 112 |
|---|---|---|---|---|
| 2 | 0.750 [0.65, 0.83] | 0.650 [0.54, 0.74] | 0.512 [0.41, 0.62] | 0.525 [0.42, 0.63] |
| 3 | 0.738 [0.63, 0.82] | 0.750 [0.65, 0.83] | 0.588 [0.48, 0.69] | 0.550 [0.44, 0.65] |
| 4 | 0.762 [0.66, 0.84] | 0.750 [0.65, 0.83] | 0.613 [0.50, 0.71] | 0.662 [0.55, 0.76] |
| 5 | 0.825 [0.73, 0.89] | 0.637 [0.53, 0.73] | 0.550 [0.44, 0.65] | 0.575 [0.47, 0.68] |
| 6 | 0.838 [0.74, 0.90] | 0.625 [0.52, 0.72] | 0.575 [0.47, 0.68] | 0.637 [0.53, 0.73] |

By root operator and label: and met 0.372 [0.33, 0.42]; and not met 0.927 [0.90, 0.95]; or met 0.880 [0.84, 0.91]; or not met 0.443 [0.40, 0.49]

Regression (centred depth and log2 leaves; SEs clustered by item):
- depth: OR 1.072 [0.955, 1.205], p = 0.2396
- log2 leaves: OR 0.644 [0.552, 0.751], p = 0.0000
- depth x log2 leaves: OR 1.012 [0.913, 1.121], p = 0.8269
- cell AND met: OR 0.040 [0.022, 0.076], p = 0.0000
- cell OR met: OR 0.567 [0.286, 1.121], p = 0.1026
- cell OR not met: OR 0.055 [0.029, 0.104], p = 0.0000
- depth equivalence (TOST): 90% CI for OR per level [0.973, 1.182]; p = 0.0591; not shown equivalent.

### openai:gpt-6.2-sol:p3:effort-low

Replicates: [0, 1]. Overall: 0.906 [0.89, 0.92].

| depth \ leaves | 14 | 28 | 56 | 112 |
|---|---|---|---|---|
| 2 | 0.975 [0.91, 0.99] | 0.988 [0.93, 1.00] | 0.537 [0.43, 0.64] | 0.988 [0.93, 1.00] |
| 3 | 1.000 [0.95, 1.00] | 0.963 [0.90, 0.99] | 0.475 [0.37, 0.58] | 0.988 [0.93, 1.00] |
| 4 | 1.000 [0.95, 1.00] | 1.000 [0.95, 1.00] | 0.550 [0.44, 0.65] | 0.912 [0.83, 0.96] |
| 5 | 0.988 [0.93, 1.00] | 0.975 [0.91, 0.99] | 1.000 [0.95, 1.00] | 0.938 [0.86, 0.97] |
| 6 | 0.975 [0.91, 0.99] | 0.925 [0.85, 0.96] | 1.000 [0.95, 1.00] | 0.950 [0.88, 0.98] |

By root operator and label: and met 0.907 [0.88, 0.93]; and not met 0.910 [0.88, 0.93]; or met 0.915 [0.88, 0.94]; or not met 0.892 [0.86, 0.92]

Regression (centred depth and log2 leaves; SEs clustered by item):
- depth: OR 1.443 [1.244, 1.673], p = 0.0000
- log2 leaves: OR 0.650 [0.545, 0.776], p = 0.0000
- depth x log2 leaves: OR 1.031 [0.902, 1.178], p = 0.6555
- cell AND met: OR 0.969 [0.580, 1.619], p = 0.9041
- cell OR met: OR 1.068 [0.631, 1.807], p = 0.8075
- cell OR not met: OR 0.813 [0.488, 1.354], p = 0.4263
- depth equivalence (TOST): 90% CI for OR per level [1.274, 1.634]; p = 0.9965; not shown equivalent.

### openai_per_condition:gpt-4o-mini:p3-pc

Replicates: [0, 1]. Overall: 0.751 [0.73, 0.77].

| depth \ leaves | 14 | 28 | 56 | 112 |
|---|---|---|---|---|
| 2 | 0.775 [0.67, 0.85] | 0.637 [0.53, 0.73] | 0.562 [0.45, 0.67] | 0.537 [0.43, 0.64] |
| 3 | 0.900 [0.81, 0.95] | 0.863 [0.77, 0.92] | 0.725 [0.62, 0.81] | 0.650 [0.54, 0.74] |
| 4 | 0.850 [0.76, 0.91] | 0.900 [0.81, 0.95] | 0.775 [0.67, 0.85] | 0.688 [0.58, 0.78] |
| 5 | 0.925 [0.85, 0.96] | 0.762 [0.66, 0.84] | 0.713 [0.60, 0.80] | 0.762 [0.66, 0.84] |
| 6 | 0.825 [0.73, 0.89] | 0.812 [0.71, 0.88] | 0.725 [0.62, 0.81] | 0.625 [0.52, 0.72] |

By root operator and label: and met 0.475 [0.43, 0.52]; and not met 0.993 [0.98, 1.00]; or met 0.900 [0.87, 0.93]; or not met 0.635 [0.59, 0.68]

Regression (centred depth and log2 leaves; SEs clustered by item):
- depth: OR 1.196 [1.045, 1.368], p = 0.0093
- log2 leaves: OR 0.598 [0.502, 0.712], p = 0.0000
- depth x log2 leaves: OR 1.022 [0.908, 1.151], p = 0.7187
- cell AND met: OR 0.006 [0.001, 0.026], p = 0.0000
- cell OR met: OR 0.065 [0.014, 0.311], p = 0.0006
- cell OR not met: OR 0.011 [0.002, 0.052], p = 0.0000
- depth equivalence (TOST): 90% CI for OR per level [1.068, 1.339]; p = 0.5935; not shown equivalent.

### operator_shortcut

Replicates: [0]. Overall: 0.500 [0.47, 0.54].

| depth \ leaves | 14 | 28 | 56 | 112 |
|---|---|---|---|---|
| 2 | 0.500 [0.35, 0.65] | 0.500 [0.35, 0.65] | 0.500 [0.35, 0.65] | 0.500 [0.35, 0.65] |
| 3 | 0.500 [0.35, 0.65] | 0.500 [0.35, 0.65] | 0.500 [0.35, 0.65] | 0.500 [0.35, 0.65] |
| 4 | 0.500 [0.35, 0.65] | 0.500 [0.35, 0.65] | 0.500 [0.35, 0.65] | 0.500 [0.35, 0.65] |
| 5 | 0.500 [0.35, 0.65] | 0.500 [0.35, 0.65] | 0.500 [0.35, 0.65] | 0.500 [0.35, 0.65] |
| 6 | 0.500 [0.35, 0.65] | 0.500 [0.35, 0.65] | 0.500 [0.35, 0.65] | 0.500 [0.35, 0.65] |

By root operator and label: and met 0.000 [0.00, 0.02]; and not met 1.000 [0.98, 1.00]; or met 1.000 [0.98, 1.00]; or not met 0.000 [0.00, 0.02]

Regression (centred depth and log2 leaves; SEs clustered by item):
- not estimable: singular matrix: a predictor is constant or a linear combination of others

### rule_based

Replicates: [0]. Overall: 1.000 [0.99, 1.00].

| depth \ leaves | 14 | 28 | 56 | 112 |
|---|---|---|---|---|
| 2 | 1.000 [0.91, 1.00] | 1.000 [0.91, 1.00] | 1.000 [0.91, 1.00] | 1.000 [0.91, 1.00] |
| 3 | 1.000 [0.91, 1.00] | 1.000 [0.91, 1.00] | 1.000 [0.91, 1.00] | 1.000 [0.91, 1.00] |
| 4 | 1.000 [0.91, 1.00] | 1.000 [0.91, 1.00] | 1.000 [0.91, 1.00] | 1.000 [0.91, 1.00] |
| 5 | 1.000 [0.91, 1.00] | 1.000 [0.91, 1.00] | 1.000 [0.91, 1.00] | 1.000 [0.91, 1.00] |
| 6 | 1.000 [0.91, 1.00] | 1.000 [0.91, 1.00] | 1.000 [0.91, 1.00] | 1.000 [0.91, 1.00] |

By root operator and label: and met 1.000 [0.98, 1.00]; and not met 1.000 [0.98, 1.00]; or met 1.000 [0.98, 1.00]; or not met 1.000 [0.98, 1.00]

Regression (centred depth and log2 leaves; SEs clustered by item):
- not estimable: outcome is constant

### All LLM runs pooled

Reference model: openai:gpt-4o-mini:p3-cot.

- depth: OR 1.054 [0.995, 1.117], p = 0.0757
- log2 leaves: OR 0.703 [0.656, 0.754], p = 0.0000
- depth x log2 leaves: OR 1.023 [0.973, 1.075], p = 0.3751
- cell AND met: OR 0.044 [0.033, 0.059], p = 0.0000
- cell OR met: OR 0.202 [0.150, 0.271], p = 0.0000
- cell OR not met: OR 0.152 [0.113, 0.204], p = 0.0000
- model openai:gpt-4o-mini:p3: OR 0.709 [0.589, 0.853], p = 0.0003
- model openai:gpt-6-luna:p3:effort-high: OR 15.804 [11.311, 22.081], p = 0.0000
- model openai:gpt-6-luna:p3:effort-none: OR 1.113 [0.919, 1.348], p = 0.2737
- model openai:gpt-6.2-sol:p3:effort-low: OR 7.534 [5.830, 9.737], p = 0.0000
- model openai_per_condition:gpt-4o-mini:p3-pc: OR 1.961 [1.606, 2.396], p = 0.0000
- depth equivalence (TOST): p = 0.0001; equivalent within the margin.

## flat

360 items; 15 result files.
Atoms: filter v1, set fbc512c2500a…; generator balanced_v3 v1.
Operator-shortcut check: passed (largest deviation from 0.5 over 10 cells: 0.0).
Served model for openai:gpt-4o-mini:p3-cot: gpt-4o-mini-2024-07-18.
Served model for openai:gpt-4o-mini:p3: gpt-4o-mini-2024-07-18.
Served model for openai:gpt-6-luna:p3:effort-high: gpt-6-luna.
Served model for openai:gpt-6-luna:p3:effort-none: gpt-6-luna.
Served model for openai:gpt-6.2-sol:p3:effort-low: gpt-6.2-sol.
Served model for openai_per_condition:gpt-4o-mini:p3-pc: gpt-4o-mini-2024-07-18.

### negation_blind

Replicates: [0]. Overall: 0.833 [0.79, 0.87].

| operator, leaves, side | accuracy |
|---|---|
| and L007 settled | 1.000 [0.82, 1.00] |
| and L007 all required | 1.000 [0.82, 1.00] |
| and L014 settled | 1.000 [0.82, 1.00] |
| and L014 all required | 1.000 [0.82, 1.00] |
| and L028 settled | 1.000 [0.82, 1.00] |
| and L028 all required | 1.000 [0.82, 1.00] |
| and L056 settled | 1.000 [0.82, 1.00] |
| and L056 all required | 1.000 [0.82, 1.00] |
| and L112 settled | 1.000 [0.82, 1.00] |
| and L112 all required | 1.000 [0.82, 1.00] |
| or L007 settled | 0.333 [0.16, 0.56] |
| or L007 all required | 1.000 [0.82, 1.00] |
| or L014 settled | 0.333 [0.16, 0.56] |
| or L014 all required | 1.000 [0.82, 1.00] |
| or L028 settled | 0.333 [0.16, 0.56] |
| or L028 all required | 1.000 [0.82, 1.00] |
| or L056 settled | 0.333 [0.16, 0.56] |
| or L056 all required | 1.000 [0.82, 1.00] |
| or L112 settled | 0.333 [0.16, 0.56] |
| or L112 all required | 1.000 [0.82, 1.00] |

Settled side by k: k=1 0.667 [0.54, 0.77]; k=2 0.667 [0.54, 0.77]; k=4 0.667 [0.54, 0.77]
Settled side by position: start 1.000 [0.94, 1.00]; middle 0.500 [0.38, 0.62]; end 0.500 [0.38, 0.62]

Settled-side regression (SEs clustered by item):
- not estimable: singular matrix: a predictor is constant or a linear combination of others

### openai:gpt-4o-mini:p3-cot

Replicates: [0, 1]. Overall: 0.767 [0.73, 0.80].

| operator, leaves, side | accuracy |
|---|---|
| and L007 settled | 1.000 [0.90, 1.00] |
| and L007 all required | 0.972 [0.86, 0.99] |
| and L014 settled | 1.000 [0.90, 1.00] |
| and L014 all required | 0.750 [0.59, 0.86] |
| and L028 settled | 1.000 [0.90, 1.00] |
| and L028 all required | 0.278 [0.16, 0.44] |
| and L056 settled | 0.972 [0.86, 0.99] |
| and L056 all required | 0.417 [0.27, 0.58] |
| and L112 settled | 0.944 [0.82, 0.98] |
| and L112 all required | 0.222 [0.12, 0.38] |
| or L007 settled | 1.000 [0.90, 1.00] |
| or L007 all required | 0.972 [0.86, 0.99] |
| or L014 settled | 0.917 [0.78, 0.97] |
| or L014 all required | 0.861 [0.71, 0.94] |
| or L028 settled | 0.806 [0.65, 0.90] |
| or L028 all required | 0.722 [0.56, 0.84] |
| or L056 settled | 0.667 [0.50, 0.80] |
| or L056 all required | 0.667 [0.50, 0.80] |
| or L112 settled | 0.500 [0.34, 0.66] |
| or L112 all required | 0.667 [0.50, 0.80] |

Settled side by k: k=1 0.800 [0.72, 0.86]; k=2 0.900 [0.83, 0.94]; k=4 0.942 [0.88, 0.97]
Settled side by position: start 0.933 [0.87, 0.97]; middle 0.817 [0.74, 0.88]; end 0.892 [0.82, 0.94]

Settled-side regression (SEs clustered by item):
- log2 leaves: OR 0.332 [0.224, 0.492], p = 0.0000
- log2 k: OR 3.022 [1.487, 6.144], p = 0.0022
- position middle: OR 0.165 [0.038, 0.715], p = 0.0160
- position end: OR 0.459 [0.111, 1.896], p = 0.2817
- operator OR: OR 0.028 [0.006, 0.136], p = 0.0000

### openai:gpt-4o-mini:p3

Replicates: [0, 1]. Overall: 0.711 [0.68, 0.74].

| operator, leaves, side | accuracy |
|---|---|
| and L007 settled | 0.889 [0.75, 0.96] |
| and L007 all required | 0.944 [0.82, 0.98] |
| and L014 settled | 0.889 [0.75, 0.96] |
| and L014 all required | 0.694 [0.53, 0.82] |
| and L028 settled | 0.917 [0.78, 0.97] |
| and L028 all required | 0.389 [0.25, 0.55] |
| and L056 settled | 1.000 [0.90, 1.00] |
| and L056 all required | 0.056 [0.01, 0.18] |
| and L112 settled | 1.000 [0.90, 1.00] |
| and L112 all required | 0.000 [0.00, 0.10] |
| or L007 settled | 0.944 [0.82, 0.98] |
| or L007 all required | 0.861 [0.71, 0.94] |
| or L014 settled | 0.944 [0.82, 0.98] |
| or L014 all required | 0.722 [0.56, 0.84] |
| or L028 settled | 0.639 [0.48, 0.78] |
| or L028 all required | 0.861 [0.71, 0.94] |
| or L056 settled | 0.667 [0.50, 0.80] |
| or L056 all required | 0.778 [0.62, 0.88] |
| or L112 settled | 0.444 [0.29, 0.60] |
| or L112 all required | 0.583 [0.42, 0.73] |

Settled side by k: k=1 0.792 [0.71, 0.85]; k=2 0.850 [0.78, 0.90]; k=4 0.858 [0.79, 0.91]
Settled side by position: start 0.900 [0.83, 0.94]; middle 0.758 [0.67, 0.83]; end 0.842 [0.77, 0.90]

Settled-side regression (SEs clustered by item):
- log2 leaves: OR 0.666 [0.475, 0.934], p = 0.0183
- log2 k: OR 1.332 [0.800, 2.219], p = 0.2703
- position middle: OR 0.296 [0.089, 0.984], p = 0.0469
- position end: OR 0.553 [0.171, 1.787], p = 0.3219
- operator OR: OR 0.152 [0.050, 0.463], p = 0.0009

### openai:gpt-6-luna:p3:effort-high

Replicates: [0, 1]. Overall: 0.961 [0.94, 0.97].

| operator, leaves, side | accuracy |
|---|---|
| and L007 settled | 1.000 [0.90, 1.00] |
| and L007 all required | 1.000 [0.90, 1.00] |
| and L014 settled | 1.000 [0.90, 1.00] |
| and L014 all required | 0.944 [0.82, 0.98] |
| and L028 settled | 0.917 [0.78, 0.97] |
| and L028 all required | 0.944 [0.82, 0.98] |
| and L056 settled | 0.944 [0.82, 0.98] |
| and L056 all required | 0.917 [0.78, 0.97] |
| and L112 settled | 0.944 [0.82, 0.98] |
| and L112 all required | 0.944 [0.82, 0.98] |
| or L007 settled | 1.000 [0.90, 1.00] |
| or L007 all required | 1.000 [0.90, 1.00] |
| or L014 settled | 1.000 [0.90, 1.00] |
| or L014 all required | 1.000 [0.90, 1.00] |
| or L028 settled | 1.000 [0.90, 1.00] |
| or L028 all required | 0.944 [0.82, 0.98] |
| or L056 settled | 1.000 [0.90, 1.00] |
| or L056 all required | 0.833 [0.68, 0.92] |
| or L112 settled | 1.000 [0.90, 1.00] |
| or L112 all required | 0.889 [0.75, 0.96] |

Settled side by k: k=1 0.942 [0.88, 0.97]; k=2 1.000 [0.97, 1.00]; k=4 1.000 [0.97, 1.00]
Settled side by position: start 0.992 [0.95, 1.00]; middle 0.950 [0.90, 0.98]; end 1.000 [0.97, 1.00]

Settled-side regression (SEs clustered by item):
- not estimable: singular matrix: a predictor is constant or a linear combination of others

### openai:gpt-6-luna:p3:effort-none

Replicates: [0, 1]. Overall: 0.896 [0.87, 0.92].

| operator, leaves, side | accuracy |
|---|---|
| and L007 settled | 1.000 [0.90, 1.00] |
| and L007 all required | 1.000 [0.90, 1.00] |
| and L014 settled | 1.000 [0.90, 1.00] |
| and L014 all required | 0.833 [0.68, 0.92] |
| and L028 settled | 0.944 [0.82, 0.98] |
| and L028 all required | 0.833 [0.68, 0.92] |
| and L056 settled | 0.944 [0.82, 0.98] |
| and L056 all required | 0.778 [0.62, 0.88] |
| and L112 settled | 0.944 [0.82, 0.98] |
| and L112 all required | 0.472 [0.32, 0.63] |
| or L007 settled | 1.000 [0.90, 1.00] |
| or L007 all required | 1.000 [0.90, 1.00] |
| or L014 settled | 1.000 [0.90, 1.00] |
| or L014 all required | 1.000 [0.90, 1.00] |
| or L028 settled | 1.000 [0.90, 1.00] |
| or L028 all required | 0.861 [0.71, 0.94] |
| or L056 settled | 0.972 [0.86, 0.99] |
| or L056 all required | 0.861 [0.71, 0.94] |
| or L112 settled | 0.889 [0.75, 0.96] |
| or L112 all required | 0.583 [0.42, 0.73] |

Settled side by k: k=1 0.917 [0.85, 0.95]; k=2 0.992 [0.95, 1.00]; k=4 1.000 [0.97, 1.00]
Settled side by position: start 0.992 [0.95, 1.00]; middle 0.933 [0.87, 0.97]; end 0.983 [0.94, 0.99]

Settled-side regression (SEs clustered by item):
- log2 leaves: OR 0.341 [0.162, 0.719], p = 0.0047
- log2 k: OR 16.466 [1.839, 147.470], p = 0.0123
- position middle: OR 0.082 [0.006, 1.151], p = 0.0635
- position end: OR 0.472 [0.034, 6.513], p = 0.5751
- operator OR: OR 1.280 [0.219, 7.471], p = 0.7835

### openai:gpt-6.2-sol:p3:effort-low

Replicates: [0, 1]. Overall: 0.967 [0.95, 0.98].

| operator, leaves, side | accuracy |
|---|---|
| and L007 settled | 1.000 [0.90, 1.00] |
| and L007 all required | 1.000 [0.90, 1.00] |
| and L014 settled | 1.000 [0.90, 1.00] |
| and L014 all required | 1.000 [0.90, 1.00] |
| and L028 settled | 1.000 [0.90, 1.00] |
| and L028 all required | 0.944 [0.82, 0.98] |
| and L056 settled | 1.000 [0.90, 1.00] |
| and L056 all required | 0.889 [0.75, 0.96] |
| and L112 settled | 1.000 [0.90, 1.00] |
| and L112 all required | 0.750 [0.59, 0.86] |
| or L007 settled | 1.000 [0.90, 1.00] |
| or L007 all required | 1.000 [0.90, 1.00] |
| or L014 settled | 1.000 [0.90, 1.00] |
| or L014 all required | 1.000 [0.90, 1.00] |
| or L028 settled | 1.000 [0.90, 1.00] |
| or L028 all required | 0.944 [0.82, 0.98] |
| or L056 settled | 1.000 [0.90, 1.00] |
| or L056 all required | 0.889 [0.75, 0.96] |
| or L112 settled | 1.000 [0.90, 1.00] |
| or L112 all required | 0.917 [0.78, 0.97] |

Settled side by k: k=1 1.000 [0.97, 1.00]; k=2 1.000 [0.97, 1.00]; k=4 1.000 [0.97, 1.00]
Settled side by position: start 1.000 [0.97, 1.00]; middle 1.000 [0.97, 1.00]; end 1.000 [0.97, 1.00]

Settled-side regression (SEs clustered by item):
- not estimable: outcome is constant

### openai_per_condition:gpt-4o-mini:p3-pc

Replicates: [0, 1]. Overall: 0.703 [0.67, 0.73].

| operator, leaves, side | accuracy |
|---|---|
| and L007 settled | 1.000 [0.90, 1.00] |
| and L007 all required | 0.917 [0.78, 0.97] |
| and L014 settled | 0.917 [0.78, 0.97] |
| and L014 all required | 0.528 [0.37, 0.68] |
| and L028 settled | 0.972 [0.86, 0.99] |
| and L028 all required | 0.056 [0.01, 0.18] |
| and L056 settled | 1.000 [0.90, 1.00] |
| and L056 all required | 0.194 [0.10, 0.35] |
| and L112 settled | 0.944 [0.82, 0.98] |
| and L112 all required | 0.111 [0.04, 0.25] |
| or L007 settled | 1.000 [0.90, 1.00] |
| or L007 all required | 0.972 [0.86, 0.99] |
| or L014 settled | 1.000 [0.90, 1.00] |
| or L014 all required | 0.639 [0.48, 0.78] |
| or L028 settled | 0.944 [0.82, 0.98] |
| or L028 all required | 0.556 [0.40, 0.70] |
| or L056 settled | 0.889 [0.75, 0.96] |
| or L056 all required | 0.333 [0.20, 0.50] |
| or L112 settled | 0.917 [0.78, 0.97] |
| or L112 all required | 0.167 [0.08, 0.32] |

Settled side by k: k=1 0.900 [0.83, 0.94]; k=2 0.975 [0.93, 0.99]; k=4 1.000 [0.97, 1.00]
Settled side by position: start 0.975 [0.93, 0.99]; middle 0.992 [0.95, 1.00]; end 0.908 [0.84, 0.95]

Settled-side regression (SEs clustered by item):
- log2 leaves: OR 0.626 [0.363, 1.081], p = 0.0927
- log2 k: OR 6.824 [1.894, 24.586], p = 0.0033
- position middle: OR 3.172 [0.236, 42.675], p = 0.3840
- position end: OR 0.217 [0.031, 1.519], p = 0.1239
- operator OR: OR 0.607 [0.123, 2.993], p = 0.5395

### operator_shortcut

Replicates: [0]. Overall: 0.500 [0.45, 0.55].

| operator, leaves, side | accuracy |
|---|---|
| and L007 settled | 1.000 [0.82, 1.00] |
| and L007 all required | 0.000 [0.00, 0.18] |
| and L014 settled | 1.000 [0.82, 1.00] |
| and L014 all required | 0.000 [0.00, 0.18] |
| and L028 settled | 1.000 [0.82, 1.00] |
| and L028 all required | 0.000 [0.00, 0.18] |
| and L056 settled | 1.000 [0.82, 1.00] |
| and L056 all required | 0.000 [0.00, 0.18] |
| and L112 settled | 1.000 [0.82, 1.00] |
| and L112 all required | 0.000 [0.00, 0.18] |
| or L007 settled | 1.000 [0.82, 1.00] |
| or L007 all required | 0.000 [0.00, 0.18] |
| or L014 settled | 1.000 [0.82, 1.00] |
| or L014 all required | 0.000 [0.00, 0.18] |
| or L028 settled | 1.000 [0.82, 1.00] |
| or L028 all required | 0.000 [0.00, 0.18] |
| or L056 settled | 1.000 [0.82, 1.00] |
| or L056 all required | 0.000 [0.00, 0.18] |
| or L112 settled | 1.000 [0.82, 1.00] |
| or L112 all required | 0.000 [0.00, 0.18] |

Settled side by k: k=1 1.000 [0.94, 1.00]; k=2 1.000 [0.94, 1.00]; k=4 1.000 [0.94, 1.00]
Settled side by position: start 1.000 [0.94, 1.00]; middle 1.000 [0.94, 1.00]; end 1.000 [0.94, 1.00]

Settled-side regression (SEs clustered by item):
- not estimable: outcome is constant

### rule_based

Replicates: [0]. Overall: 1.000 [0.99, 1.00].

| operator, leaves, side | accuracy |
|---|---|
| and L007 settled | 1.000 [0.82, 1.00] |
| and L007 all required | 1.000 [0.82, 1.00] |
| and L014 settled | 1.000 [0.82, 1.00] |
| and L014 all required | 1.000 [0.82, 1.00] |
| and L028 settled | 1.000 [0.82, 1.00] |
| and L028 all required | 1.000 [0.82, 1.00] |
| and L056 settled | 1.000 [0.82, 1.00] |
| and L056 all required | 1.000 [0.82, 1.00] |
| and L112 settled | 1.000 [0.82, 1.00] |
| and L112 all required | 1.000 [0.82, 1.00] |
| or L007 settled | 1.000 [0.82, 1.00] |
| or L007 all required | 1.000 [0.82, 1.00] |
| or L014 settled | 1.000 [0.82, 1.00] |
| or L014 all required | 1.000 [0.82, 1.00] |
| or L028 settled | 1.000 [0.82, 1.00] |
| or L028 all required | 1.000 [0.82, 1.00] |
| or L056 settled | 1.000 [0.82, 1.00] |
| or L056 all required | 1.000 [0.82, 1.00] |
| or L112 settled | 1.000 [0.82, 1.00] |
| or L112 all required | 1.000 [0.82, 1.00] |

Settled side by k: k=1 1.000 [0.94, 1.00]; k=2 1.000 [0.94, 1.00]; k=4 1.000 [0.94, 1.00]
Settled side by position: start 1.000 [0.94, 1.00]; middle 1.000 [0.94, 1.00]; end 1.000 [0.94, 1.00]

Settled-side regression (SEs clustered by item):
- not estimable: outcome is constant

## not_pairs

240 items; 15 result files.
Atoms: filter v1, set fbc512c2500a…; generator balanced_v3 v1.
Operator-shortcut check: passed (largest deviation from 0.5 over 8 cells: 0.0).
Served model for openai:gpt-4o-mini:p3-cot: gpt-4o-mini-2024-07-18.
Served model for openai:gpt-4o-mini:p3: gpt-4o-mini-2024-07-18.
Served model for openai:gpt-6-luna:p3:effort-high: gpt-6-luna.
Served model for openai:gpt-6-luna:p3:effort-none: gpt-6-luna.
Served model for openai:gpt-6.2-sol:p3:effort-low: gpt-6.2-sol.
Served model for openai_per_condition:gpt-4o-mini:p3-pc: gpt-4o-mini-2024-07-18.

### negation_blind

Replicates: [0]. Overall: 0.433 [0.37, 0.50].

By version: whole 0.438 [0.33, 0.55]; one_level 0.425 [0.32, 0.53]; to_atoms 0.438 [0.33, 0.55]
By version and label: whole met 0.025 [0.00, 0.13]; whole not met 0.850 [0.71, 0.93]; one_level met 0.150 [0.07, 0.29]; one_level not met 0.700 [0.55, 0.82]; to_atoms met 0.075 [0.03, 0.20]; to_atoms not met 0.800 [0.65, 0.90]
- replicate 0, whole vs one_level: whole right / other wrong 10, whole wrong / other right 9, exact McNemar p = 1.0
- replicate 0, whole vs to_atoms: whole right / other wrong 8, whole wrong / other right 8, exact McNemar p = 1.0

### openai:gpt-4o-mini:p3-cot

Replicates: [0, 1]. Overall: 0.646 [0.60, 0.69].

By version: whole 0.650 [0.57, 0.72]; one_level 0.556 [0.48, 0.63]; to_atoms 0.731 [0.66, 0.79]
By version and label: whole met 0.562 [0.45, 0.67]; whole not met 0.738 [0.63, 0.82]; one_level met 0.375 [0.28, 0.48]; one_level not met 0.738 [0.63, 0.82]; to_atoms met 0.625 [0.52, 0.72]; to_atoms not met 0.838 [0.74, 0.90]
- replicate 0, whole vs one_level: whole right / other wrong 23, whole wrong / other right 8, exact McNemar p = 0.0107
- replicate 0, whole vs to_atoms: whole right / other wrong 14, whole wrong / other right 14, exact McNemar p = 1.0
- replicate 1, whole vs one_level: whole right / other wrong 14, whole wrong / other right 14, exact McNemar p = 1.0
- replicate 1, whole vs to_atoms: whole right / other wrong 7, whole wrong / other right 20, exact McNemar p = 0.0192

### openai:gpt-4o-mini:p3

Replicates: [0, 1]. Overall: 0.535 [0.49, 0.58].

By version: whole 0.531 [0.45, 0.61]; one_level 0.500 [0.42, 0.58]; to_atoms 0.575 [0.50, 0.65]
By version and label: whole met 0.062 [0.03, 0.14]; whole not met 1.000 [0.95, 1.00]; one_level met 0.000 [0.00, 0.05]; one_level not met 1.000 [0.95, 1.00]; to_atoms met 0.150 [0.09, 0.24]; to_atoms not met 1.000 [0.95, 1.00]
- replicate 0, whole vs one_level: whole right / other wrong 2, whole wrong / other right 0, exact McNemar p = 0.5
- replicate 0, whole vs to_atoms: whole right / other wrong 0, whole wrong / other right 4, exact McNemar p = 0.125
- replicate 1, whole vs one_level: whole right / other wrong 3, whole wrong / other right 0, exact McNemar p = 0.25
- replicate 1, whole vs to_atoms: whole right / other wrong 1, whole wrong / other right 4, exact McNemar p = 0.375

### openai:gpt-6-luna:p3:effort-high

Replicates: [0, 1]. Overall: 0.981 [0.96, 0.99].

By version: whole 0.975 [0.94, 0.99]; one_level 0.981 [0.95, 0.99]; to_atoms 0.988 [0.96, 1.00]
By version and label: whole met 1.000 [0.95, 1.00]; whole not met 0.950 [0.88, 0.98]; one_level met 1.000 [0.95, 1.00]; one_level not met 0.963 [0.90, 0.99]; to_atoms met 1.000 [0.95, 1.00]; to_atoms not met 0.975 [0.91, 0.99]
- replicate 0, whole vs one_level: whole right / other wrong 1, whole wrong / other right 1, exact McNemar p = 1.0
- replicate 0, whole vs to_atoms: whole right / other wrong 0, whole wrong / other right 1, exact McNemar p = 1.0
- replicate 1, whole vs one_level: whole right / other wrong 0, whole wrong / other right 1, exact McNemar p = 1.0
- replicate 1, whole vs to_atoms: whole right / other wrong 0, whole wrong / other right 1, exact McNemar p = 1.0

### openai:gpt-6-luna:p3:effort-none

Replicates: [0, 1]. Overall: 0.658 [0.61, 0.70].

By version: whole 0.656 [0.58, 0.72]; one_level 0.588 [0.51, 0.66]; to_atoms 0.731 [0.66, 0.79]
By version and label: whole met 0.425 [0.32, 0.53]; whole not met 0.887 [0.80, 0.94]; one_level met 0.525 [0.42, 0.63]; one_level not met 0.650 [0.54, 0.74]; to_atoms met 0.725 [0.62, 0.81]; to_atoms not met 0.738 [0.63, 0.82]
- replicate 0, whole vs one_level: whole right / other wrong 13, whole wrong / other right 8, exact McNemar p = 0.3833
- replicate 0, whole vs to_atoms: whole right / other wrong 12, whole wrong / other right 16, exact McNemar p = 0.5716
- replicate 1, whole vs one_level: whole right / other wrong 15, whole wrong / other right 9, exact McNemar p = 0.3075
- replicate 1, whole vs to_atoms: whole right / other wrong 11, whole wrong / other right 19, exact McNemar p = 0.2005

### openai:gpt-6.2-sol:p3:effort-low

Replicates: [0, 1]. Overall: 0.992 [0.98, 1.00].

By version: whole 1.000 [0.98, 1.00]; one_level 0.981 [0.95, 0.99]; to_atoms 0.994 [0.96, 1.00]
By version and label: whole met 1.000 [0.95, 1.00]; whole not met 1.000 [0.95, 1.00]; one_level met 0.975 [0.91, 0.99]; one_level not met 0.988 [0.93, 1.00]; to_atoms met 1.000 [0.95, 1.00]; to_atoms not met 0.988 [0.93, 1.00]
- replicate 0, whole vs one_level: whole right / other wrong 1, whole wrong / other right 0, exact McNemar p = 1.0
- replicate 0, whole vs to_atoms: whole right / other wrong 0, whole wrong / other right 0, exact McNemar p = 1.0
- replicate 1, whole vs one_level: whole right / other wrong 2, whole wrong / other right 0, exact McNemar p = 0.5
- replicate 1, whole vs to_atoms: whole right / other wrong 1, whole wrong / other right 0, exact McNemar p = 1.0

### openai_per_condition:gpt-4o-mini:p3-pc

Replicates: [0, 1]. Overall: 0.787 [0.75, 0.82].

By version: whole 0.800 [0.73, 0.85]; one_level 0.781 [0.71, 0.84]; to_atoms 0.781 [0.71, 0.84]
By version and label: whole met 0.762 [0.66, 0.84]; whole not met 0.838 [0.74, 0.90]; one_level met 0.713 [0.60, 0.80]; one_level not met 0.850 [0.76, 0.91]; to_atoms met 0.750 [0.65, 0.83]; to_atoms not met 0.812 [0.71, 0.88]
- replicate 0, whole vs one_level: whole right / other wrong 3, whole wrong / other right 2, exact McNemar p = 1.0
- replicate 0, whole vs to_atoms: whole right / other wrong 2, whole wrong / other right 1, exact McNemar p = 1.0
- replicate 1, whole vs one_level: whole right / other wrong 3, whole wrong / other right 1, exact McNemar p = 0.625
- replicate 1, whole vs to_atoms: whole right / other wrong 4, whole wrong / other right 2, exact McNemar p = 0.6875

### operator_shortcut

Replicates: [0]. Overall: 0.500 [0.44, 0.56].

By version: whole 0.500 [0.39, 0.61]; one_level 0.500 [0.39, 0.61]; to_atoms 0.500 [0.39, 0.61]
By version and label: whole met 0.500 [0.35, 0.65]; whole not met 0.500 [0.35, 0.65]; one_level met 0.500 [0.35, 0.65]; one_level not met 0.500 [0.35, 0.65]; to_atoms met 0.500 [0.35, 0.65]; to_atoms not met 0.500 [0.35, 0.65]
- replicate 0, whole vs one_level: whole right / other wrong 0, whole wrong / other right 0, exact McNemar p = 1.0
- replicate 0, whole vs to_atoms: whole right / other wrong 0, whole wrong / other right 0, exact McNemar p = 1.0

### rule_based

Replicates: [0]. Overall: 1.000 [0.98, 1.00].

By version: whole 1.000 [0.95, 1.00]; one_level 1.000 [0.95, 1.00]; to_atoms 1.000 [0.95, 1.00]
By version and label: whole met 1.000 [0.91, 1.00]; whole not met 1.000 [0.91, 1.00]; one_level met 1.000 [0.91, 1.00]; one_level not met 1.000 [0.91, 1.00]; to_atoms met 1.000 [0.91, 1.00]; to_atoms not met 1.000 [0.91, 1.00]
- replicate 0, whole vs one_level: whole right / other wrong 0, whole wrong / other right 0, exact McNemar p = 1.0
- replicate 0, whole vs to_atoms: whole right / other wrong 0, whole wrong / other right 0, exact McNemar p = 1.0

