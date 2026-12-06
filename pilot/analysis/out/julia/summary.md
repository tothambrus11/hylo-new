## julia

- L1: parts part1 (258 labels, 97 answers), part2 (191 labels, 96 answers); tasks missing: A 0 of 129, B 0 of 64; sample-A site matches {'exact': 91, 'line': 3, 'relocated': 6}; anchor-differs notes: 9 labels, 0 answers; same site in both parts: 3 (2 identical on all compared fields); data fixes: {"label commit missing or 'unknown' (filled from units-status)": 449}.
- L2: parts part1 (244 labels, 97 answers), part2 (194 labels, 96 answers); tasks missing: A 0 of 129, B 0 of 64; sample-A site matches {'exact': 90, 'line': 2, 'relocated': 5}; anchor-differs notes: 7 labels, 4 answers; same site in both parts: 2 (2 identical on all compared fields); data fixes: {"label commit missing or 'unknown' (filled from units-status)": 438}.

### Labeller agreement, sample A

Site versus no site over 129 tasks answered by both: raw 0.977 [0.947, 1.000], kappa 0.936 [0.852, 1.000], AC1 0.964 [0.920, 1.000]; confusion (rows L1, columns L2) {"site": {"site": 97.0, "nosite": 3.0}, "nosite": {"nosite": 29.0}}.

| field | n | repos | raw agreement [95% CI] | kappa | AC1 | corpus L1 vs L2 (agreement-v1.md) |
|---|---|---|---|---|---|---|
| `anchor` | 97 | 33 | 1.000 [1.000, 1.000] | n/a | n/a | – |
| `kind_family` | 97 | 33 | 0.969 [0.935, 1.000] | 0.95 [0.90, 1.00] | 0.95 [0.90, 1.00] | 1.000 |
| `kind` | 97 | 33 | 0.959 [0.920, 0.990] | 0.95 [0.89, 0.99] | 0.95 [0.91, 0.99] | 1.000 |
| `stages.ops` | 97 | 33 | 0.979 [0.949, 1.000] | 0.98 [0.94, 1.00] | 0.98 [0.95, 1.00] | 1.000 |
| `sources.count` | 97 | 33 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.000 |
| `sources.role` | 138 | 33 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.992 |
| `sources.structure.class` | 138 | 33 | 0.877 [0.765, 0.978] | 0.84 [0.70, 0.97] | 0.86 [0.74, 0.98] | 1.000 |
| `sources.required.passes` | 138 | 33 | 0.891 [0.822, 0.953] | 0.79 [0.59, 0.91] | 0.85 [0.77, 0.93] | 0.992 |
| `sources.required.direction` | 138 | 33 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.000 |
| `sources.required.access` | 138 | 33 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.000 |
| `sources.required.size` | 138 | 33 | 0.971 [0.940, 0.993] | 0.95 [0.90, 0.99] | 0.96 [0.92, 0.99] | 0.975 |
| `sources.required.position` | 138 | 33 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.992 |
| `sources.required.stability` | 138 | 33 | 1.000 [1.000, 1.000] | n/a | n/a | 1.000 |
| `sources.required.mutation` | 138 | 33 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.000 |
| `sources.required.element` | 138 | 33 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.000 |
| `sources.required.order` | 138 | 33 | 0.986 [0.954, 1.000] | 0.97 [0.90, 1.00] | 0.98 [0.94, 1.00] | 1.000 |
| `required.all_axes` | 97 | 33 | 0.835 [0.750, 0.911] | n/a | n/a | 0.971 |
| `needed_class` | 97 | 33 | 0.928 [0.873, 0.980] | 0.90 [0.82, 0.97] | 0.90 [0.83, 0.97] | – |
| `consumption.mode` | 97 | 33 | 0.990 [0.968, 1.000] | 0.99 [0.95, 1.00] | 0.99 [0.96, 1.00] | 0.990 |
| `early_exit` | 97 | 33 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.000 |
| `mutation` | 97 | 33 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.000 |
| `escapes` | 97 | 33 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.000 |
| `context.code_role` | 97 | 33 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | – |

Raw agreement by confidence and by flagged judgement case (pairs where both labelled):

| dimension | value | n_pairs | clusters | kind_family | stages.ops | needed_class | required.all_axes | all_listed |
|---|---|---|---|---|---|---|---|---|
| confidence (lower of the two) | high | 23 | 16 | 1.000 | 1.000 | 1.000 | 0.957 | 0.957 |
| confidence (lower of the two) | low | 15 | 10 | 0.933 | 0.867 | 0.933 | 0.800 | 0.467 |
| confidence (lower of the two) | medium | 59 | 29 | 0.966 | 1.000 | 0.898 | 0.797 | 0.661 |
| judgement case | J1 | 3 | 3 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| judgement case | J10 | 2 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 |
| judgement case | J13 | 1 | 1 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| judgement case | J16 | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 |
| judgement case | J2 | 3 | 3 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| judgement case | J21 | 1 | 1 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| judgement case | J22 | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 |
| judgement case | J23 | 5 | 4 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| judgement case | J24 | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| judgement case | J27 | 6 | 5 | 1.000 | 1.000 | 0.833 | 0.667 | 0.667 |
| judgement case | J4 | 2 | 2 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| judgement case | J6 | 1 | 1 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| judgement case | J8 | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| judgement case | J9 | 1 | 1 | 0.000 | 1.000 | 1.000 | 1.000 | 0.000 |
| judgement case flagged | any J | 25 | 17 | 0.960 | 1.000 | 0.920 | 0.800 | 0.640 |
| judgement case flagged | none | 72 | 32 | 0.972 | 0.972 | 0.931 | 0.847 | 0.722 |
| kind family (L1) | access | 39 | 26 | 0.923 | 0.974 | 0.974 | 0.897 | 0.718 |
| kind family (L1) | all except access | 58 | 31 | 1.000 | 0.983 | 0.897 | 0.793 | 0.690 |
| kind family (L1) | library | 37 | 27 | 1.000 | 0.973 | 0.892 | 0.838 | 0.730 |
| kind family (L1) | loop | 21 | 16 | 1.000 | 1.000 | 0.905 | 0.714 | 0.619 |
| known systematic split | loop bound that is not a size query (raw buffers), R-LOOP-4 (C++) | 1 | 1 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| known systematic split | none | 96 | 33 | 0.969 | 0.979 | 0.927 | 0.844 | 0.708 |

### Labeller agreement, sample B

64 regions answered by both (46 with a site from either; 49 with identical site sets). Sites: L1 349, L2 341; exact matches 324, near matches 11, only L1 14, only L2 6; Dice 0.939 [0.899, 0.969].

Known systematic splits (codebook defects, not labeller error): loop bound that is not a size query (raw buffers), R-LOOP-4 (C++): 1 sample-A pairs; of the disagreeing sample-A pairs, explained by these splits: required.all_axes 1/16; all_listed 1/29; sample-B exact pairs: early exit of a standalone slice with a variable bound, R-EXIT vs R-OP slice (Julia): 3; loop bound that is not a size query (raw buffers), R-LOOP-4 (C++): 2. Agreement without them: rows `known systematic split = none` above.

Adjudication items: 61 (`adjudication/julia/items.md`).

### Analyzer accuracy against the labels (headline)

Each cell: `site` = site-weighted estimate (weights 1/pi_j; the population of sites, dominated by large repositories) [95% repository-bootstrap interval] · `repo` = per-repository estimand (mean over repositories weighted 1/pi_i) [interval] · `unw` = unweighted share of the sample · n = sites/repositories (top = largest repository's share of the site weights).

| reference | level | precision A (on L∩P1) | recall B | precision B | precision A, no access sites | recall B, no access sites |
|---|---|---|---|---|---|---|
| L1 | P0 | site 0.478 [0.324, 0.770] · repo 0.706 [0.523, 0.861] · unw 0.743 · n=105/33r (top 0.21) | site 0.662 [0.568, 0.792] · repo 0.775 [0.702, 0.849] · unw 0.679 · n=349/30r (top 0.31) | site 0.448 [0.275, 0.686] · repo 0.526 [0.371, 0.693] · unw 0.536 · n=442/31r (top 0.28) | site 0.462 [0.203, 0.907] · repo 0.776 [0.555, 0.945] · unw 0.800 · n=60/30r (top 0.26) | site 0.608 [0.430, 0.775] · repo 0.815 [0.696, 0.917] · unw 0.628 · n=188/28r (top 0.44) |
| L1 | P1 | site 0.495 [0.377, 0.668] · repo 0.664 [0.503, 0.816] · unw 0.705 · n=129/33r (top 0.19) | site 0.807 [0.688, 0.903] · repo 0.839 [0.783, 0.905] · unw 0.837 · n=349/30r (top 0.31) | site 0.531 [0.353, 0.743] · repo 0.605 [0.457, 0.769] · unw 0.645 · n=453/30r (top 0.27) | site 0.504 [0.283, 0.918] · repo 0.802 [0.618, 0.955] · unw 0.785 · n=65/31r (top 0.25) | site 0.780 [0.543, 0.921] · repo 0.880 [0.804, 0.957] · unw 0.814 · n=188/28r (top 0.44) |
| L1 | P2 | site 0.506 [0.382, 0.709] · repo 0.665 [0.504, 0.816] · unw 0.717 · n=127/33r (top 0.19) | site 0.807 [0.688, 0.903] · repo 0.839 [0.783, 0.905] · unw 0.837 · n=349/30r (top 0.31) | site 0.536 [0.353, 0.750] · repo 0.607 [0.460, 0.772] · unw 0.646 · n=452/30r (top 0.27) | site 0.508 [0.283, 0.945] · repo 0.804 [0.620, 0.956] · unw 0.797 · n=64/31r (top 0.25) | site 0.780 [0.543, 0.921] · repo 0.880 [0.804, 0.957] · unw 0.814 · n=188/28r (top 0.44) |
| L1 | P3 | site 0.506 [0.382, 0.709] · repo 0.665 [0.504, 0.816] · unw 0.717 · n=127/33r (top 0.19) | site 0.807 [0.688, 0.903] · repo 0.839 [0.783, 0.905] · unw 0.837 · n=349/30r (top 0.31) | site 0.536 [0.353, 0.750] · repo 0.607 [0.460, 0.772] · unw 0.646 · n=452/30r (top 0.27) | site 0.508 [0.283, 0.945] · repo 0.804 [0.620, 0.956] · unw 0.797 · n=64/31r (top 0.25) | site 0.780 [0.543, 0.921] · repo 0.880 [0.804, 0.957] · unw 0.814 · n=188/28r (top 0.44) |
| L1 | F | site 0.538 [0.404, 0.966] · repo 0.629 [0.346, 0.905] · unw 0.674 · n=43/11r (top 0.69) | site 0.702 [0.545, 0.990] · repo 0.811 [0.703, 0.986] · unw 0.769 · n=117/10r (top 0.57) | site 0.484 [0.304, 0.709] · repo 0.483 [0.283, 0.797] · unw 0.643 · n=140/10r (top 0.52) | site 0.888 [0.248, 0.999] · repo 0.919 [0.650, 0.997] · unw 0.737 · n=19/10r (top 0.71) | site 0.463 [0.372, 0.982] · repo 0.895 [0.704, 0.995] · unw 0.629 · n=62/10r (top 0.78) |
| L2 | P0 | site 0.478 [0.324, 0.770] · repo 0.706 [0.523, 0.861] · unw 0.733 · n=105/33r (top 0.21) | site 0.666 [0.555, 0.823] · repo 0.776 [0.665, 0.880] · unw 0.666 · n=341/30r (top 0.33) | site 0.438 [0.267, 0.668] · repo 0.519 [0.358, 0.683] · unw 0.514 · n=442/31r (top 0.28) | site 0.478 [0.212, 0.934] · repo 0.798 [0.591, 0.954] · unw 0.820 · n=61/31r (top 0.26) | site 0.623 [0.435, 0.857] · repo 0.799 [0.650, 0.923] · unw 0.623 · n=191/28r (top 0.47) |
| L2 | P1 | site 0.495 [0.377, 0.668] · repo 0.664 [0.503, 0.816] · unw 0.698 · n=129/33r (top 0.19) | site 0.837 [0.693, 0.942] · repo 0.847 [0.749, 0.935] · unw 0.845 · n=341/30r (top 0.33) | site 0.535 [0.346, 0.755] · repo 0.597 [0.455, 0.759] · unw 0.636 · n=453/30r (top 0.27) | site 0.523 [0.300, 0.934] · repo 0.825 [0.654, 0.962] · unw 0.818 · n=66/32r (top 0.24) | site 0.821 [0.569, 0.953] · repo 0.876 [0.771, 0.956] · unw 0.817 · n=191/28r (top 0.47) |
| L2 | P2 | site 0.506 [0.382, 0.709] · repo 0.665 [0.504, 0.816] · unw 0.709 · n=127/33r (top 0.19) | site 0.837 [0.693, 0.942] · repo 0.847 [0.749, 0.935] · unw 0.845 · n=341/30r (top 0.33) | site 0.540 [0.346, 0.760] · repo 0.599 [0.456, 0.762] · unw 0.637 · n=452/30r (top 0.27) | site 0.523 [0.300, 0.934] · repo 0.825 [0.654, 0.962] · unw 0.818 · n=66/32r (top 0.24) | site 0.821 [0.569, 0.953] · repo 0.876 [0.771, 0.956] · unw 0.817 · n=191/28r (top 0.47) |
| L2 | P3 | site 0.506 [0.382, 0.709] · repo 0.665 [0.504, 0.816] · unw 0.709 · n=127/33r (top 0.19) | site 0.837 [0.693, 0.942] · repo 0.847 [0.749, 0.935] · unw 0.845 · n=341/30r (top 0.33) | site 0.540 [0.346, 0.760] · repo 0.599 [0.456, 0.762] · unw 0.637 · n=452/30r (top 0.27) | site 0.523 [0.300, 0.934] · repo 0.825 [0.654, 0.962] · unw 0.818 · n=66/32r (top 0.24) | site 0.821 [0.569, 0.953] · repo 0.876 [0.771, 0.956] · unw 0.817 · n=191/28r (top 0.47) |
| L2 | F | site 0.538 [0.404, 0.966] · repo 0.629 [0.346, 0.905] · unw 0.674 · n=43/11r (top 0.69) | site 0.692 [0.527, 0.993] · repo 0.787 [0.575, 0.986] · unw 0.773 · n=119/10r (top 0.55) | site 0.478 [0.312, 0.711] · repo 0.516 [0.283, 0.876] · unw 0.657 · n=140/10r (top 0.52) | site 0.914 [0.374, 1.000] · repo 0.935 [0.691, 1.000] · unw 0.800 · n=20/10r (top 0.55) | site 0.460 [0.368, 0.948] · repo 0.770 [0.549, 0.973] · unw 0.629 · n=62/10r (top 0.76) |
| ADJ | P0 | site 0.478 [0.324, 0.770] · repo 0.706 [0.523, 0.861] · unw 0.733 · n=105/33r (top 0.21) | site 0.673 [0.570, 0.829] · repo 0.789 [0.690, 0.882] · unw 0.680 · n=353/30r (top 0.33) | site 0.449 [0.277, 0.686] · repo 0.534 [0.376, 0.701] · unw 0.543 · n=442/31r (top 0.28) | site 0.466 [0.204, 0.923] · repo 0.778 [0.558, 0.947] · unw 0.814 · n=59/30r (top 0.27) | site 0.628 [0.437, 0.902] · repo 0.861 [0.728, 0.955] · unw 0.630 · n=189/28r (top 0.47) |
| ADJ | P1 | site 0.495 [0.377, 0.668] · repo 0.664 [0.503, 0.816] · unw 0.698 · n=129/33r (top 0.19) | site 0.842 [0.702, 0.946] · repo 0.860 [0.771, 0.938] · unw 0.853 · n=353/30r (top 0.33) | site 0.546 [0.355, 0.771] · repo 0.620 [0.466, 0.793] · unw 0.664 · n=453/30r (top 0.27) | site 0.512 [0.291, 0.946] · repo 0.804 [0.620, 0.956] · unw 0.800 · n=65/31r (top 0.25) | site 0.824 [0.567, 0.962] · repo 0.929 [0.875, 0.971] · unw 0.820 · n=189/28r (top 0.47) |
| ADJ | P2 | site 0.506 [0.382, 0.709] · repo 0.665 [0.504, 0.816] · unw 0.709 · n=127/33r (top 0.19) | site 0.842 [0.702, 0.946] · repo 0.860 [0.771, 0.938] · unw 0.853 · n=353/30r (top 0.33) | site 0.550 [0.355, 0.777] · repo 0.622 [0.467, 0.796] · unw 0.666 · n=452/30r (top 0.27) | site 0.512 [0.291, 0.946] · repo 0.804 [0.620, 0.956] · unw 0.800 · n=65/31r (top 0.25) | site 0.824 [0.567, 0.962] · repo 0.929 [0.875, 0.971] · unw 0.820 · n=189/28r (top 0.47) |
| ADJ | P3 | site 0.506 [0.382, 0.709] · repo 0.665 [0.504, 0.816] · unw 0.709 · n=127/33r (top 0.19) | site 0.842 [0.702, 0.946] · repo 0.860 [0.771, 0.938] · unw 0.853 · n=353/30r (top 0.33) | site 0.550 [0.355, 0.777] · repo 0.622 [0.467, 0.796] · unw 0.666 · n=452/30r (top 0.27) | site 0.512 [0.291, 0.946] · repo 0.804 [0.620, 0.956] · unw 0.800 · n=65/31r (top 0.25) | site 0.824 [0.567, 0.962] · repo 0.929 [0.875, 0.971] · unw 0.820 · n=189/28r (top 0.47) |
| ADJ | F | site 0.538 [0.404, 0.966] · repo 0.629 [0.346, 0.905] · unw 0.674 · n=43/11r (top 0.69) | site 0.696 [0.537, 0.993] · repo 0.787 [0.575, 0.986] · unw 0.777 · n=121/10r (top 0.56) | site 0.488 [0.312, 0.735] · repo 0.517 [0.283, 0.876] · unw 0.671 · n=140/10r (top 0.52) | site 0.897 [0.351, 0.999] · repo 0.919 [0.650, 0.997] · unw 0.750 · n=20/10r (top 0.65) | site 0.476 [0.374, 0.982] · repo 0.933 [0.803, 0.995] · unw 0.645 · n=62/10r (top 0.78) |

| reference | level | needed class | required core axes | op sequence |
|---|---|---|---|---|
| L1 | P0 | site 0.324 [0.145, 0.623] · repo 0.493 [0.274, 0.731] · unw 0.359 · n=78/32r (top 0.15) | site 0.210 [0.092, 0.421] · repo 0.394 [0.176, 0.633] · unw 0.295 · n=78/32r (top 0.15) | site 0.590 [0.348, 0.925] · repo 0.758 [0.553, 0.950] · unw 0.654 · n=78/32r (top 0.15) |
| L1 | P1 | site 0.604 [0.421, 0.788] · repo 0.664 [0.451, 0.855] · unw 0.780 · n=91/33r (top 0.18) | site 0.489 [0.282, 0.681] · repo 0.492 [0.264, 0.711] · unw 0.626 · n=91/33r (top 0.18) | site 0.655 [0.394, 0.953] · repo 0.774 [0.577, 0.954] · unw 0.857 · n=91/33r (top 0.18) |
| L1 | P2 | site 0.604 [0.421, 0.788] · repo 0.664 [0.451, 0.855] · unw 0.780 · n=91/33r (top 0.18) | site 0.489 [0.282, 0.681] · repo 0.492 [0.264, 0.711] · unw 0.626 · n=91/33r (top 0.18) | site 0.655 [0.394, 0.953] · repo 0.774 [0.577, 0.954] · unw 0.857 · n=91/33r (top 0.18) |
| L1 | P3 | site 0.604 [0.421, 0.788] · repo 0.664 [0.451, 0.855] · unw 0.780 · n=91/33r (top 0.18) | site 0.489 [0.282, 0.681] · repo 0.492 [0.264, 0.711] · unw 0.626 · n=91/33r (top 0.18) | site 0.655 [0.394, 0.953] · repo 0.774 [0.577, 0.954] · unw 0.857 · n=91/33r (top 0.18) |
| L1 | F | site 0.824 [0.709, 1.000] · repo 0.889 [0.678, 0.999] · unw 0.862 · n=29/11r (top 0.52) | site 0.791 [0.705, 0.957] · repo 0.770 [0.404, 0.938] · unw 0.655 · n=29/11r (top 0.52) | site 0.999 [0.986, 1.000] · repo 0.999 [0.992, 1.000] · unw 0.966 · n=29/11r (top 0.52) |
| L2 | P0 | site 0.389 [0.203, 0.645] · repo 0.519 [0.320, 0.744] · unw 0.364 · n=77/32r (top 0.15) | site 0.219 [0.100, 0.431] · repo 0.403 [0.188, 0.637] · unw 0.312 · n=77/32r (top 0.15) | site 0.590 [0.348, 0.925] · repo 0.758 [0.553, 0.950] · unw 0.662 · n=77/32r (top 0.15) |
| L2 | P1 | site 0.658 [0.508, 0.809] · repo 0.703 [0.495, 0.881] · unw 0.778 · n=90/33r (top 0.18) | site 0.498 [0.302, 0.684] · repo 0.506 [0.270, 0.721] · unw 0.633 · n=90/33r (top 0.18) | site 0.647 [0.388, 0.942] · repo 0.761 [0.563, 0.930] · unw 0.844 · n=90/33r (top 0.18) |
| L2 | P2 | site 0.658 [0.508, 0.809] · repo 0.703 [0.495, 0.881] · unw 0.778 · n=90/33r (top 0.18) | site 0.498 [0.302, 0.684] · repo 0.506 [0.270, 0.721] · unw 0.633 · n=90/33r (top 0.18) | site 0.647 [0.388, 0.942] · repo 0.761 [0.563, 0.930] · unw 0.844 · n=90/33r (top 0.18) |
| L2 | P3 | site 0.658 [0.508, 0.809] · repo 0.703 [0.495, 0.881] · unw 0.778 · n=90/33r (top 0.18) | site 0.498 [0.302, 0.684] · repo 0.506 [0.270, 0.721] · unw 0.633 · n=90/33r (top 0.18) | site 0.647 [0.388, 0.942] · repo 0.761 [0.563, 0.930] · unw 0.844 · n=90/33r (top 0.18) |
| L2 | F | site 0.823 [0.706, 0.995] · repo 0.888 [0.674, 0.997] · unw 0.793 · n=29/11r (top 0.52) | site 0.791 [0.705, 0.956] · repo 0.767 [0.383, 0.936] · unw 0.621 · n=29/11r (top 0.52) | site 0.972 [0.814, 1.000] · repo 0.948 [0.837, 1.000] · unw 0.931 · n=29/11r (top 0.52) |
| ADJ | P0 | site 0.322 [0.144, 0.615] · repo 0.487 [0.272, 0.720] · unw 0.338 · n=77/32r (top 0.15) | site 0.219 [0.099, 0.431] · repo 0.403 [0.188, 0.637] · unw 0.299 · n=77/32r (top 0.15) | site 0.590 [0.348, 0.925] · repo 0.758 [0.553, 0.950] · unw 0.662 · n=77/32r (top 0.15) |
| ADJ | P1 | site 0.609 [0.424, 0.797] · repo 0.672 [0.453, 0.866] · unw 0.789 · n=90/33r (top 0.18) | site 0.498 [0.302, 0.684] · repo 0.507 [0.270, 0.723] · unw 0.656 · n=90/33r (top 0.18) | site 0.647 [0.388, 0.942] · repo 0.761 [0.563, 0.930] · unw 0.844 · n=90/33r (top 0.18) |
| ADJ | P2 | site 0.609 [0.424, 0.797] · repo 0.672 [0.453, 0.866] · unw 0.789 · n=90/33r (top 0.18) | site 0.498 [0.302, 0.684] · repo 0.507 [0.270, 0.723] · unw 0.656 · n=90/33r (top 0.18) | site 0.647 [0.388, 0.942] · repo 0.761 [0.563, 0.930] · unw 0.844 · n=90/33r (top 0.18) |
| ADJ | P3 | site 0.609 [0.424, 0.797] · repo 0.672 [0.453, 0.866] · unw 0.789 · n=90/33r (top 0.18) | site 0.498 [0.302, 0.684] · repo 0.507 [0.270, 0.723] · unw 0.656 · n=90/33r (top 0.18) | site 0.647 [0.388, 0.942] · repo 0.761 [0.563, 0.930] · unw 0.844 · n=90/33r (top 0.18) |
| ADJ | F | site 0.823 [0.706, 0.995] · repo 0.888 [0.674, 0.997] · unw 0.828 · n=29/11r (top 0.52) | site 0.791 [0.705, 0.957] · repo 0.770 [0.404, 0.938] · unw 0.655 · n=29/11r (top 0.52) | site 0.972 [0.814, 1.000] · repo 0.948 [0.837, 1.000] · unw 0.931 · n=29/11r (top 0.52) |

Share of each level's primary-scope detections that P1 also detects (weighted by 1/pi_i; the population that precision A speaks for): F 1.000 (17774/17774); P0 0.055 (51922/140858); P1 1.000 (59819/59819); P2 1.000 (59180/59181); P3 1.000 (59165/59165).

Differential error by build status (permutation over repositories):

| ref | level | outcome | groups | n | statistic | p_value | by_group |
|---|---|---|---|---|---|---|---|
| L1 | P0 | precision_A (hit vs miss) | failed/not attempted/ok | 105 | 7.79 | 0.550 | failed: miss rate 0.625 (n=22); not attempted: miss rate 0.544 (n=52); ok: miss rate 0.242 (n=31) |
| L1 | P0 | needed_class (proxy vs reference) | failed/not attempted/ok | 78 | 63.74 | 0.024 | failed: error 0.903 (n=18); not attempted: error 0.390 (n=38); ok: error 0.830 (n=22) |
| L1 | P1 | precision_A (hit vs miss) | failed/not attempted/ok | 129 | 0.29 | 0.958 | failed: miss rate 0.484 (n=28); not attempted: miss rate 0.539 (n=57); ok: miss rate 0.495 (n=44) |
| L1 | P1 | needed_class (proxy vs reference) | failed/not attempted/ok | 91 | 18.39 | 0.820 | failed: error 0.613 (n=21); not attempted: error 0.315 (n=41); ok: error 0.176 (n=29) |
| L1 | P2 | precision_A (hit vs miss) | failed/not attempted/ok | 127 | 0.42 | 0.948 | failed: miss rate 0.484 (n=28); not attempted: miss rate 0.533 (n=56); ok: miss rate 0.462 (n=43) |
| L1 | P2 | needed_class (proxy vs reference) | failed/not attempted/ok | 91 | 18.39 | 0.820 | failed: error 0.613 (n=21); not attempted: error 0.315 (n=41); ok: error 0.176 (n=29) |
| L1 | P3 | precision_A (hit vs miss) | failed/not attempted/ok | 127 | 0.42 | 0.948 | failed: miss rate 0.484 (n=28); not attempted: miss rate 0.533 (n=56); ok: miss rate 0.462 (n=43) |
| L1 | P3 | needed_class (proxy vs reference) | failed/not attempted/ok | 91 | 18.39 | 0.820 | failed: error 0.613 (n=21); not attempted: error 0.315 (n=41); ok: error 0.176 (n=29) |
| L2 | P0 | precision_A (hit vs miss) | failed/not attempted/ok | 105 | 7.79 | 0.550 | failed: miss rate 0.625 (n=22); not attempted: miss rate 0.544 (n=52); ok: miss rate 0.242 (n=31) |
| L2 | P0 | needed_class (proxy vs reference) | failed/not attempted/ok | 77 | 56.67 | 0.021 | failed: error 0.693 (n=17); not attempted: error 0.390 (n=38); ok: error 0.832 (n=22) |
| L2 | P1 | precision_A (hit vs miss) | failed/not attempted/ok | 129 | 0.29 | 0.958 | failed: miss rate 0.484 (n=28); not attempted: miss rate 0.539 (n=57); ok: miss rate 0.495 (n=44) |
| L2 | P1 | needed_class (proxy vs reference) | failed/not attempted/ok | 90 | 16.74 | 0.676 | failed: error 0.491 (n=20); not attempted: error 0.301 (n=41); ok: error 0.177 (n=29) |
| L2 | P2 | precision_A (hit vs miss) | failed/not attempted/ok | 127 | 0.42 | 0.948 | failed: miss rate 0.484 (n=28); not attempted: miss rate 0.533 (n=56); ok: miss rate 0.462 (n=43) |
| L2 | P2 | needed_class (proxy vs reference) | failed/not attempted/ok | 90 | 16.74 | 0.676 | failed: error 0.491 (n=20); not attempted: error 0.301 (n=41); ok: error 0.177 (n=29) |
| L2 | P3 | precision_A (hit vs miss) | failed/not attempted/ok | 127 | 0.42 | 0.948 | failed: miss rate 0.484 (n=28); not attempted: miss rate 0.533 (n=56); ok: miss rate 0.462 (n=43) |
| L2 | P3 | needed_class (proxy vs reference) | failed/not attempted/ok | 90 | 16.74 | 0.676 | failed: error 0.491 (n=20); not attempted: error 0.301 (n=41); ok: error 0.177 (n=29) |
| ADJ | P0 | precision_A (hit vs miss) | failed/not attempted/ok | 105 | 7.79 | 0.550 | failed: miss rate 0.625 (n=22); not attempted: miss rate 0.544 (n=52); ok: miss rate 0.242 (n=31) |
| ADJ | P0 | needed_class (proxy vs reference) | failed/not attempted/ok | 77 | 62.62 | 0.018 | failed: error 0.909 (n=17); not attempted: error 0.390 (n=38); ok: error 0.832 (n=22) |
| ADJ | P1 | precision_A (hit vs miss) | failed/not attempted/ok | 129 | 0.29 | 0.958 | failed: miss rate 0.484 (n=28); not attempted: miss rate 0.539 (n=57); ok: miss rate 0.495 (n=44) |
| ADJ | P1 | needed_class (proxy vs reference) | failed/not attempted/ok | 90 | 17.99 | 0.849 | failed: error 0.610 (n=20); not attempted: error 0.301 (n=41); ok: error 0.177 (n=29) |
| ADJ | P2 | precision_A (hit vs miss) | failed/not attempted/ok | 127 | 0.42 | 0.948 | failed: miss rate 0.484 (n=28); not attempted: miss rate 0.533 (n=56); ok: miss rate 0.462 (n=43) |
| ADJ | P2 | needed_class (proxy vs reference) | failed/not attempted/ok | 90 | 17.99 | 0.849 | failed: error 0.610 (n=20); not attempted: error 0.301 (n=41); ok: error 0.177 (n=29) |
| ADJ | P3 | precision_A (hit vs miss) | failed/not attempted/ok | 127 | 0.42 | 0.948 | failed: miss rate 0.484 (n=28); not attempted: miss rate 0.533 (n=56); ok: miss rate 0.462 (n=43) |
| ADJ | P3 | needed_class (proxy vs reference) | failed/not attempted/ok | 90 | 17.99 | 0.849 | failed: error 0.610 (n=20); not attempted: error 0.301 (n=41); ok: error 0.177 (n=29) |

Subgroups (build status, frame domain), all core fields and confusion matrices: `out/julia/accuracy_detection.csv`, `accuracy_fields.csv`, `confusion.csv`.

### Access sites and literal indices (unit-definition question)

| source | sites | access sites | access share | literal index | end-relative | other subscript | method (no subscript) | literal share of access | weighted (1/pi_i) |
|---|---|---|---|---|---|---|---|---|---|
| labels L1 (all labelled sites) | 446 | 200 | 0.448 | 73 | 18 | 30 | 79 | 0.365 | n/a |
| labels L2 (all labelled sites) | 436 | 185 | 0.424 | 63 | 18 | 22 | 82 | 0.341 | n/a |
| P1 records (primary scope, all eligible units) | 59819 | 38049 | 0.636 | 10078 | 757 | 19596 | 7618 | 0.265 | 0.231 |

### Proxy versus full (11 units where F built)

| level | scope | units | F_sites | level_sites | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|---|
| P0 | all | 11 | 17774 | 17779 | 15615 | 118 | 0.878 [0.822, 0.917] | 0.879 [0.804, 0.888] |
| P0 | primary | 11 | 7576 | 7761 | 6254 | 78 | 0.806 [0.770, 0.926] | 0.826 [0.807, 0.901] |
| P1 | all | 11 | 17774 | 18049 | 17774 | 0 | 0.985 [0.983, 0.997] | 1.000 [1.000, 1.000] |
| P1 | primary | 11 | 7576 | 7797 | 7576 | 0 | 0.972 [0.963, 0.996] | 1.000 [1.000, 1.000] |
| P2 | all | 11 | 17774 | 17793 | 17774 | 0 | 0.999 [0.999, 1.000] | 1.000 [1.000, 1.000] |
| P2 | primary | 11 | 7576 | 7595 | 7576 | 0 | 0.997 [0.997, 1.000] | 1.000 [1.000, 1.000] |
| P3 | all | 11 | 17774 | 17789 | 17773 | 0 | 0.999 [0.999, 1.000] | 1.000 [1.000, 1.000] |
| P3 | primary | 11 | 7576 | 7592 | 7576 | 0 | 0.998 [0.997, 1.000] | 1.000 [1.000, 1.000] |

| level | field | n | raw | kappa | test_unknown_share |
|---|---|---|---|---|---|
| P0 | kind_family | 15615 | 0.971 | 0.94 | 0.000 |
| P0 | stages.ops | 15615 | 0.681 | 0.62 | 0.000 |
| P0 | sources.structure.class | 15615 | 0.832 | 0.00 | 0.932 |
| P0 | needed_class | 15615 | 0.641 | 0.42 | 0.095 |
| P1 | kind_family | 17774 | 0.999 | 1.00 | 0.000 |
| P1 | stages.ops | 17774 | 0.999 | 1.00 | 0.000 |
| P1 | sources.structure.class | 18992 | 0.816 | 0.00 | 0.998 |
| P1 | needed_class | 17774 | 0.992 | 0.99 | 0.001 |
| P2 | kind_family | 17774 | 0.999 | 1.00 | 0.000 |
| P2 | stages.ops | 17774 | 0.999 | 1.00 | 0.000 |
| P2 | sources.structure.class | 19014 | 0.966 | 0.89 | 0.848 |
| P2 | needed_class | 17774 | 0.997 | 0.99 | 0.001 |
| P3 | kind_family | 17773 | 1.000 | 1.00 | 0.000 |
| P3 | stages.ops | 17773 | 1.000 | 1.00 | 0.000 |
| P3 | sources.structure.class | 19015 | 0.970 | 0.90 | 0.841 |
| P3 | needed_class | 17773 | 0.997 | 1.00 | 0.001 |

