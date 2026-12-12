# Criterion size in Chia

10735 criteria with at least one annotated domain entity, from 1997 inclusion/exclusion lists (1674 lines with none). Chia's paper reports 12,409 criteria.

Domain entities per criterion: mean 2.492, median 2.0, 75th percentile 3.0, 90th 5.0, 95th 6.3, 99th 12.0, maximum 46.
Criteria with an OR group: 36.8%; with a negation: 7.1%.

## Whole trials

A patient's eligibility combines all of a trial's criteria: each inclusion criterion holds and no exclusion criterion applies. Added up over both lists of each of the 993 trials with at least one annotated criterion:

- criteria per trial: median 9.0 (interquartile range 6.0-14.0), 90th percentile 19.0, maximum 60;
- domain entities per trial: mean 26.94, median 19.0 (interquartile range 12.0-33.0), 90th percentile 57.0, 95th 77.0, maximum 192;
- inclusion list alone: median 6.0; exclusion list alone: median 12.0.

| leaves (benchmark size) | share of Chia criteria at least this size | share of Chia trials at least this size | negation_blind (flat) | negation_blind (grid) | openai:gpt-4o-mini:p3 (flat) | openai:gpt-4o-mini:p3 (grid) | openai:gpt-4o-mini:p3-cot (flat) | openai:gpt-4o-mini:p3-cot (grid) | openai:gpt-6-luna:p3:effort-high (flat) | openai:gpt-6-luna:p3:effort-high (grid) | openai:gpt-6-luna:p3:effort-none (flat) | openai:gpt-6-luna:p3:effort-none (grid) | openai:gpt-6.2-sol:p3:effort-low (flat) | openai:gpt-6.2-sol:p3:effort-low (grid) | openai_per_condition:gpt-4o-mini:p3-pc (flat) | openai_per_condition:gpt-4o-mini:p3-pc (grid) | operator_shortcut (flat) | operator_shortcut (grid) | rule_based (flat) | rule_based (grid) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2 | 58.9% | 99.8% | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – |
| 4 | 19.0% | 98.7% | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – | – |
| 7 | 5.0% | 94.9% | 0.833 | – | 0.909 | – | 0.986 | – | 1.000 | – | 1.000 | – | 1.000 | – | 0.972 | – | 0.500 | – | 1.000 | – |
| 14 | 0.6% | 69.4% | 0.833 | 0.585 | 0.812 | 0.635 | 0.882 | 0.765 | 0.986 | 0.978 | 0.958 | 0.783 | 1.000 | 0.990 | 0.771 | 0.855 | 0.500 | 0.500 | 1.000 | 1.000 |
| 28 | 0.0% | 31.5% | 0.833 | 0.545 | 0.702 | 0.590 | 0.702 | 0.628 | 0.951 | 0.968 | 0.909 | 0.682 | 0.972 | 0.983 | 0.632 | 0.795 | 0.500 | 0.500 | 1.000 | 1.000 |
| 56 | 0.0% | 11.2% | 0.833 | 0.505 | 0.625 | 0.530 | 0.681 | 0.565 | 0.923 | 0.950 | 0.889 | 0.568 | 0.945 | 0.980 | 0.604 | 0.700 | 0.500 | 0.500 | 1.000 | 1.000 |
| 112 | 0.0% | 1.3% | 0.833 | 0.485 | 0.507 | 0.532 | 0.583 | 0.588 | 0.944 | 0.908 | 0.722 | 0.590 | 0.917 | 0.955 | 0.535 | 0.652 | 0.500 | 0.500 | 1.000 | 1.000 |
