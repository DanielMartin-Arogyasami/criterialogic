# Numbers in the CMPB paper

Recomputed by `scripts/cmpb_numbers.py` from the released files. Accuracy with 95% Wilson
interval; odds ratios with 95% intervals (standard errors clustered by item).

| Setup | Grid | Flat | NOT pairs | OR per doubling | OR per depth level | Depth, 90% CI |
|---|---|---|---|---|---|---|
| gpt-4o-mini, prompt 3 | 0.572 (0.547-0.596) | 0.711 (0.677-0.743) | 0.535 (0.491-0.580) | 0.62 (0.49-0.78) | 0.96 (0.79-1.16) | 0.815-1.126 |
| gpt-4o-mini, step by step | 0.636 (0.612-0.659) | 0.767 (0.734-0.796) | 0.646 (0.602-0.687) | 0.73 (0.65-0.83) | 0.93 (0.84-1.02) | 0.857-1.008, equivalent |
| gpt-4o-mini, per condition | 0.751 (0.729-0.771) | 0.703 (0.668-0.735) | 0.787 (0.749-0.822) | 0.60 (0.50-0.71) | 1.20 (1.05-1.37) | 1.068-1.339 |
| gpt-6-luna, reasoning off | 0.656 (0.632-0.679) | 0.896 (0.871-0.916) | 0.658 (0.615-0.699) | 0.64 (0.55-0.75) | 1.07 (0.95-1.20) | 0.973-1.182 |
| gpt-6-luna, reasoning high | 0.951 (0.939-0.960) | 0.961 (0.944-0.973) | 0.981 (0.965-0.990) | 0.57 (0.43-0.76) | 0.86 (0.67-1.12) | 0.694-1.076 |
| gpt-6.2-sol, reasoning low | 0.977 (0.968-0.983) | 0.967 (0.951-0.977) | 0.992 (0.979-0.997) | 0.61 (0.39-0.95) | 0.89 (0.59-1.34) | 0.632-1.258 |

Pooled: OR per depth level 1.02 (0.95-1.08), 90% CI 0.964-1.071 (equivalent: True); OR per doubling 0.70 (0.65-0.76).

Per-condition judgments, share misjudged by number of conditions (null read as false):

- 7: 1.9% of 1,008 (null share 11.5%)
- 14: 4.3% of 10,976 (null share 11.5%)
- 28: 5.8% of 15,232 (null share 8.8%)
- 56: 9.1% of 43,904 (null share 6.2%)
- 112: 11.8% of 60,928 (null share 4.4%)

The full set is in `numbers.json`.
