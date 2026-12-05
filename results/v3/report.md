# CriteriaLogic v3 designs: results

Depth equivalence margin (to be fixed in docs/V3_DESIGN.md before any model is run): odds ratio per depth level within [0.85, 1.176]. Abstentions count as errors.

## grid

800 items; 3 result files.
Atoms: filter v1, set fbc512c2500a…; generator balanced_v3 v1.
Operator-shortcut check: passed (largest deviation from 0.5 over 40 cells: 0.0).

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

## flat

360 items; 3 result files.
Atoms: filter v1, set fbc512c2500a…; generator balanced_v3 v1.
Operator-shortcut check: passed (largest deviation from 0.5 over 10 cells: 0.0).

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

240 items; 3 result files.
Atoms: filter v1, set fbc512c2500a…; generator balanced_v3 v1.
Operator-shortcut check: passed (largest deviation from 0.5 over 8 cells: 0.0).

### negation_blind

Replicates: [0]. Overall: 0.433 [0.37, 0.50].

By version: whole 0.438 [0.33, 0.55]; one_level 0.425 [0.32, 0.53]; to_atoms 0.438 [0.33, 0.55]
By version and label: whole met 0.025 [0.00, 0.13]; whole not met 0.850 [0.71, 0.93]; one_level met 0.150 [0.07, 0.29]; one_level not met 0.700 [0.55, 0.82]; to_atoms met 0.075 [0.03, 0.20]; to_atoms not met 0.800 [0.65, 0.90]
- replicate 0, whole vs one_level: whole right / other wrong 10, whole wrong / other right 9, exact McNemar p = 1.0
- replicate 0, whole vs to_atoms: whole right / other wrong 8, whole wrong / other right 8, exact McNemar p = 1.0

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

