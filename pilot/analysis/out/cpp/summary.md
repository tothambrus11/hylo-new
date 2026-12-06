## cpp

- L1: parts part1 (136 labels, 110 answers), part2 (155 labels, 109 answers); tasks missing: A 0 of 148, B 0 of 71; sample-A site matches {'exact': 111, 'relocated': 1}; anchor-differs notes: 1 labels, 0 answers; same site in both parts: 0 (0 identical on all compared fields); data fixes: {"label commit missing or 'unknown' (filled from units-status)": 13}.
- L2: parts part1 (135 labels, 110 answers), part2 (165 labels, 109 answers); tasks missing: A 0 of 148, B 0 of 71; sample-A site matches {'exact': 112, 'relocated': 2, 'line': 1}; anchor-differs notes: 3 labels, 0 answers; same site in both parts: 3 (3 identical on all compared fields); data fixes: {"label commit missing or 'unknown' (filled from units-status)": 23}.

### Labeller agreement, sample A

Site versus no site over 148 tasks answered by both: raw 0.980 [0.953, 1.000], kappa 0.943 [0.859, 1.000], AC1 0.968 [0.932, 1.000]; confusion (rows L1, columns L2) {"site": {"site": 112.0}, "nosite": {"site": 3.0, "nosite": 33.0}}.

| field | n | repos | raw agreement [95% CI] | kappa | AC1 | corpus L1 vs L2 (agreement-v1.md) |
|---|---|---|---|---|---|---|
| `anchor` | 112 | 36 | 0.982 [0.953, 1.000] | n/a | n/a | – |
| `kind_family` | 112 | 36 | 0.991 [0.970, 1.000] | 0.98 [0.94, 1.00] | 0.99 [0.96, 1.00] | 1.000 |
| `kind` | 112 | 36 | 0.991 [0.970, 1.000] | 0.98 [0.95, 1.00] | 0.99 [0.97, 1.00] | 1.000 |
| `stages.ops` | 112 | 36 | 0.991 [0.970, 1.000] | 0.99 [0.96, 1.00] | 0.99 [0.97, 1.00] | 1.000 |
| `sources.count` | 112 | 36 | 0.982 [0.955, 1.000] | 0.89 [0.66, 1.00] | 0.98 [0.95, 1.00] | 1.000 |
| `sources.role` | 123 | 36 | 0.992 [0.974, 1.000] | 0.98 [0.95, 1.00] | 0.99 [0.96, 1.00] | 0.992 |
| `sources.structure.class` | 123 | 36 | 0.902 [0.817, 0.969] | 0.87 [0.76, 0.96] | 0.89 [0.80, 0.97] | 1.000 |
| `sources.required.passes` | 123 | 36 | 0.984 [0.958, 1.000] | 0.96 [0.89, 1.00] | 0.98 [0.95, 1.00] | 1.000 |
| `sources.required.direction` | 123 | 36 | 0.984 [0.959, 1.000] | 0.93 [0.82, 1.00] | 0.98 [0.96, 1.00] | 1.000 |
| `sources.required.access` | 123 | 36 | 0.992 [0.975, 1.000] | 0.98 [0.93, 1.00] | 0.99 [0.97, 1.00] | 1.000 |
| `sources.required.size` | 123 | 36 | 0.927 [0.868, 0.974] | 0.87 [0.76, 0.95] | 0.90 [0.82, 0.96] | 0.961 |
| `sources.required.position` | 123 | 36 | 0.984 [0.958, 1.000] | 0.87 [0.64, 1.00] | 0.98 [0.95, 1.00] | 1.000 |
| `sources.required.stability` | 123 | 36 | 1.000 [1.000, 1.000] | n/a | n/a | 1.000 |
| `sources.required.mutation` | 123 | 36 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.000 |
| `sources.required.element` | 123 | 36 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.000 |
| `sources.required.order` | 123 | 36 | 0.984 [0.959, 1.000] | 0.96 [0.90, 1.00] | 0.97 [0.93, 1.00] | 1.000 |
| `required.all_axes` | 112 | 36 | 0.902 [0.858, 0.946] | n/a | n/a | 0.965 |
| `needed_class` | 112 | 36 | 0.955 [0.917, 0.983] | 0.93 [0.87, 0.98] | 0.94 [0.89, 0.98] | – |
| `consumption.mode` | 112 | 36 | 0.920 [0.875, 0.964] | 0.89 [0.83, 0.95] | 0.91 [0.85, 0.96] | 0.991 |
| `early_exit` | 112 | 36 | 0.955 [0.921, 0.990] | 0.85 [0.72, 0.96] | 0.95 [0.91, 0.99] | 0.982 |
| `mutation` | 112 | 36 | 0.991 [0.972, 1.000] | 0.98 [0.94, 1.00] | 0.99 [0.97, 1.00] | 1.000 |
| `escapes` | 112 | 36 | 0.991 [0.971, 1.000] | 0.95 [0.79, 1.00] | 0.99 [0.96, 1.00] | 1.000 |
| `context.code_role` | 112 | 36 | 0.982 [0.953, 1.000] | 0.94 [0.82, 1.00] | 0.98 [0.94, 1.00] | – |

Raw agreement by confidence and by flagged judgement case (pairs where both labelled):

| dimension | value | n_pairs | clusters | kind_family | stages.ops | needed_class | required.all_axes | all_listed |
|---|---|---|---|---|---|---|---|---|
| confidence (lower of the two) | high | 27 | 21 | 1.000 | 1.000 | 1.000 | 1.000 | 0.963 |
| confidence (lower of the two) | low | 16 | 13 | 0.938 | 0.938 | 0.750 | 0.500 | 0.438 |
| confidence (lower of the two) | medium | 69 | 34 | 1.000 | 1.000 | 0.986 | 0.957 | 0.696 |
| judgement case | J1 | 2 | 2 | 1.000 | 1.000 | 0.500 | 0.000 | 0.000 |
| judgement case | J13 | 2 | 2 | 1.000 | 1.000 | 1.000 | 0.500 | 0.500 |
| judgement case | J14 | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| judgement case | J16 | 4 | 3 | 1.000 | 1.000 | 1.000 | 0.750 | 0.750 |
| judgement case | J21 | 2 | 2 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| judgement case | J27 | 4 | 4 | 1.000 | 1.000 | 1.000 | 0.750 | 0.750 |
| judgement case | J3 | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| judgement case | J4 | 1 | 1 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| judgement case | J6 | 1 | 1 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| judgement case | J8 | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| judgement case | J9 | 6 | 6 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 |
| judgement case flagged | any J | 22 | 17 | 1.000 | 1.000 | 0.909 | 0.773 | 0.500 |
| judgement case flagged | none | 90 | 36 | 0.989 | 0.989 | 0.967 | 0.933 | 0.778 |
| kind family (L1) | access | 71 | 33 | 0.986 | 0.986 | 0.986 | 0.986 | 0.789 |
| kind family (L1) | all except access | 41 | 25 | 1.000 | 1.000 | 0.902 | 0.756 | 0.610 |
| kind family (L1) | library | 12 | 8 | 1.000 | 1.000 | 0.917 | 0.833 | 0.583 |
| kind family (L1) | loop | 29 | 20 | 1.000 | 1.000 | 0.897 | 0.724 | 0.621 |
| known systematic split | loop bound that is not a size query (raw buffers), R-LOOP-4 (C++) | 6 | 6 | 1.000 | 1.000 | 0.500 | 0.000 | 0.000 |
| known systematic split | none | 106 | 36 | 0.991 | 0.991 | 0.981 | 0.953 | 0.764 |

### Labeller agreement, sample B

71 regions answered by both (29 with a site from either; 63 with identical site sets). Sites: L1 181, L2 184; exact matches 161, near matches 3, only L1 17, only L2 20; Dice 0.882 [0.755, 0.960].

Known systematic splits (codebook defects, not labeller error): loop bound that is not a size query (raw buffers), R-LOOP-4 (C++): 6 sample-A pairs; of the disagreeing sample-A pairs, explained by these splits: required.all_axes 6/11; all_listed 6/31; sample-B exact pairs: early exit of a standalone slice with a variable bound, R-EXIT vs R-OP slice (Julia): 1; loop bound that is not a size query (raw buffers), R-LOOP-4 (C++): 2. Agreement without them: rows `known systematic split = none` above.

Adjudication items: 49 (`adjudication/cpp/items.md`).

### Analyzer accuracy against the labels (headline)

Each cell: `site` = site-weighted estimate (weights 1/pi_j; the population of sites, dominated by large repositories) [95% repository-bootstrap interval] · `repo` = per-repository estimand (mean over repositories weighted 1/pi_i) [interval] · `unw` = unweighted share of the sample · n = sites/repositories (top = largest repository's share of the site weights).

| reference | level | precision A (on L∩P1) | recall B | precision B | precision A, no access sites | recall B, no access sites |
|---|---|---|---|---|---|---|
| L1 | P0 | site 0.909 [0.786, 0.968] · repo 0.922 [0.715, 0.988] · unw 0.777 · n=130/36r (top 0.32) | site 0.833 [0.595, 0.955] · repo 0.607 [0.174, 0.985] · unw 0.608 · n=181/21r (top 0.21) | site 0.809 [0.608, 0.957] · repo 0.497 [0.132, 0.887] · unw 0.738 · n=149/21r (top 0.24) | site 0.866 [0.501, 0.990] · repo 0.914 [0.667, 0.990] · unw 0.712 · n=52/28r (top 0.42) | site 0.685 [0.129, 0.987] · repo 0.527 [0.026, 0.994] · unw 0.595 · n=37/16r (top 0.33) |
| L1 | P1 | site 0.905 [0.775, 0.965] · repo 0.920 [0.697, 0.985] · unw 0.750 · n=148/37r (top 0.32) | site 0.831 [0.632, 0.950] · repo 0.577 [0.174, 0.927] · unw 0.635 · n=181/21r (top 0.21) | site 0.899 [0.748, 0.993] · repo 0.764 [0.320, 0.995] · unw 0.821 · n=140/17r (top 0.23) | site 0.864 [0.478, 0.987] · repo 0.912 [0.680, 0.989] · unw 0.690 · n=58/30r (top 0.41) | site 0.701 [0.170, 0.987] · repo 0.528 [0.027, 0.995] · unw 0.595 · n=37/16r (top 0.33) |
| L1 | P2 | site 0.912 [0.787, 0.973] · repo 0.921 [0.700, 0.987] · unw 0.771 · n=144/37r (top 0.32) | site 0.831 [0.632, 0.950] · repo 0.577 [0.174, 0.927] · unw 0.635 · n=181/21r (top 0.21) | site 0.899 [0.748, 0.993] · repo 0.764 [0.320, 0.995] · unw 0.821 · n=140/17r (top 0.23) | site 0.865 [0.522, 0.987] · repo 0.913 [0.681, 0.991] · unw 0.714 · n=56/29r (top 0.42) | site 0.701 [0.170, 0.987] · repo 0.528 [0.027, 0.995] · unw 0.595 · n=37/16r (top 0.33) |
| L1 | P3 | site 0.989 [0.887, 0.997] · repo 0.994 [0.833, 0.999] · unw 0.769 · n=65/18r (top 0.48) | site 0.849 [0.441, 0.965] · repo 0.907 [0.577, 0.993] · unw 0.625 · n=72/9r (top 0.41) | site 1.000 [1.000, 1.000] · repo 1.000 [1.000, 1.000] · unw 1.000 · n=45/7r (top 0.48) | site 0.963 [0.667, 0.994] · repo 0.983 [0.496, 0.998] · unw 0.692 · n=26/15r (top 0.78) | site 0.848 [0.165, 1.000] · repo 0.989 [0.453, 1.000] · unw 0.680 · n=25/8r (top 0.70) |
| L1 | F | site 0.888 [0.868, 1.000] · repo 0.887 [0.868, 1.000] · unw 0.875 · n=8/2r (top 0.85) | site 0.000 [0.000, 0.000] · repo 0.000 [0.000, 0.000] · unw 0.000 · n=8/2r (top 0.90) | n/a | site 0.867 [0.865, 1.000] · repo 0.884 [0.865, 1.000] · unw 0.800 · n=5/2r (top 0.99) | site 0.000 [0.000, 0.000] · repo 0.000 [0.000, 0.000] · unw 0.000 · n=4/2r (top 0.79) |
| L2 | P0 | site 0.909 [0.785, 0.970] · repo 0.924 [0.720, 0.989] · unw 0.785 · n=130/36r (top 0.32) | site 0.734 [0.511, 0.912] · repo 0.561 [0.096, 0.939] · unw 0.652 · n=184/22r (top 0.21) | site 0.702 [0.528, 0.892] · repo 0.459 [0.094, 0.776] · unw 0.805 · n=149/21r (top 0.24) | site 0.867 [0.499, 0.992] · repo 0.915 [0.669, 0.991] · unw 0.717 · n=53/28r (top 0.42) | site 0.672 [0.137, 0.998] · repo 0.524 [0.027, 0.992] · unw 0.732 · n=41/16r (top 0.31) |
| L2 | P1 | site 0.905 [0.775, 0.965] · repo 0.921 [0.701, 0.987] · unw 0.757 · n=148/37r (top 0.32) | site 0.729 [0.545, 0.890] · repo 0.531 [0.096, 0.860] · unw 0.674 · n=184/22r (top 0.21) | site 0.777 [0.607, 0.964] · repo 0.710 [0.288, 0.974] · unw 0.886 · n=140/17r (top 0.23) | site 0.865 [0.483, 0.987] · repo 0.913 [0.681, 0.990] · unw 0.695 · n=59/30r (top 0.41) | site 0.678 [0.158, 0.990] · repo 0.527 [0.031, 0.994] · unw 0.707 · n=41/16r (top 0.31) |
| L2 | P2 | site 0.912 [0.790, 0.973] · repo 0.923 [0.705, 0.988] · unw 0.778 · n=144/37r (top 0.32) | site 0.729 [0.545, 0.890] · repo 0.531 [0.096, 0.860] · unw 0.674 · n=184/22r (top 0.21) | site 0.777 [0.607, 0.964] · repo 0.710 [0.288, 0.974] · unw 0.886 · n=140/17r (top 0.23) | site 0.866 [0.524, 0.988] · repo 0.914 [0.683, 0.991] · unw 0.719 · n=57/29r (top 0.42) | site 0.678 [0.158, 0.990] · repo 0.527 [0.031, 0.994] · unw 0.707 · n=41/16r (top 0.31) |
| L2 | P3 | site 0.990 [0.890, 0.998] · repo 0.995 [0.843, 0.999] · unw 0.769 · n=65/18r (top 0.48) | site 0.646 [0.396, 0.858] · repo 0.792 [0.486, 0.889] · unw 0.556 · n=72/9r (top 0.42) | site 0.740 [0.524, 1.000] · repo 0.883 [0.510, 1.000] · unw 0.889 · n=45/7r (top 0.48) | site 0.966 [0.635, 0.994] · repo 0.982 [0.471, 0.997] · unw 0.692 · n=26/15r (top 0.78) | site 0.792 [0.108, 1.000] · repo 0.990 [0.411, 1.000] · unw 0.810 · n=21/7r (top 0.65) |
| L2 | F | site 1.000 [1.000, 1.000] · repo 1.000 [1.000, 1.000] · unw 1.000 · n=8/2r (top 0.85) | site 0.000 [0.000, 0.000] · repo 0.000 [0.000, 0.000] · unw 0.000 · n=8/2r (top 0.90) | n/a | site 1.000 [1.000, 1.000] · repo 1.000 [1.000, 1.000] · unw 1.000 · n=5/2r (top 0.99) | site 0.000 [0.000, 0.000] · repo 0.000 [0.000, 0.000] · unw 0.000 · n=4/2r (top 0.79) |
| ADJ | P0 | site 0.909 [0.785, 0.968] · repo 0.922 [0.714, 0.987] · unw 0.769 · n=130/36r (top 0.32) | site 0.840 [0.615, 0.954] · repo 0.607 [0.174, 0.985] · unw 0.585 · n=176/21r (top 0.21) | site 0.809 [0.608, 0.957] · repo 0.497 [0.131, 0.887] · unw 0.691 · n=149/21r (top 0.24) | site 0.865 [0.498, 0.989] · repo 0.913 [0.665, 0.990] · unw 0.692 · n=52/28r (top 0.42) | site 0.667 [0.135, 0.987] · repo 0.527 [0.026, 0.994] · unw 0.590 · n=39/16r (top 0.31) |
| ADJ | P1 | site 0.905 [0.774, 0.965] · repo 0.920 [0.697, 0.985] · unw 0.743 · n=148/37r (top 0.32) | site 0.836 [0.644, 0.944] · repo 0.577 [0.174, 0.927] · unw 0.608 · n=176/21r (top 0.21) | site 0.896 [0.741, 0.990] · repo 0.763 [0.319, 0.995] · unw 0.764 · n=140/17r (top 0.23) | site 0.863 [0.478, 0.986] · repo 0.912 [0.680, 0.989] · unw 0.672 · n=58/30r (top 0.41) | site 0.673 [0.156, 0.982] · repo 0.528 [0.027, 0.995] · unw 0.564 · n=39/16r (top 0.31) |
| ADJ | P2 | site 0.912 [0.787, 0.973] · repo 0.921 [0.699, 0.987] · unw 0.764 · n=144/37r (top 0.32) | site 0.836 [0.644, 0.944] · repo 0.577 [0.174, 0.927] · unw 0.608 · n=176/21r (top 0.21) | site 0.896 [0.741, 0.990] · repo 0.763 [0.319, 0.995] · unw 0.764 · n=140/17r (top 0.23) | site 0.864 [0.519, 0.986] · repo 0.912 [0.679, 0.990] · unw 0.696 · n=56/29r (top 0.42) | site 0.673 [0.156, 0.982] · repo 0.528 [0.027, 0.995] · unw 0.564 · n=39/16r (top 0.31) |
| ADJ | P3 | site 0.989 [0.882, 0.997] · repo 0.994 [0.826, 0.999] · unw 0.754 · n=65/18r (top 0.48) | site 0.858 [0.473, 0.963] · repo 0.907 [0.574, 0.993] · unw 0.595 · n=74/9r (top 0.41) | site 0.993 [0.940, 1.000] · repo 1.000 [0.985, 1.000] · unw 0.978 · n=45/7r (top 0.48) | site 0.955 [0.627, 0.991] · repo 0.981 [0.453, 0.997] · unw 0.654 · n=26/15r (top 0.78) | site 0.780 [0.117, 0.993] · repo 0.989 [0.441, 1.000] · unw 0.630 · n=27/8r (top 0.64) |
| ADJ | F | site 0.888 [0.868, 1.000] · repo 0.887 [0.868, 1.000] · unw 0.875 · n=8/2r (top 0.85) | site 0.000 [0.000, 0.000] · repo 0.000 [0.000, 0.000] · unw 0.000 · n=8/2r (top 0.90) | n/a | site 0.867 [0.865, 1.000] · repo 0.884 [0.865, 1.000] · unw 0.800 · n=5/2r (top 0.99) | site 0.000 [0.000, 0.000] · repo 0.000 [0.000, 0.000] · unw 0.000 · n=4/2r (top 0.79) |

| reference | level | needed class | required core axes | op sequence |
|---|---|---|---|---|
| L1 | P0 | site 0.404 [0.034, 0.864] · repo 0.522 [0.147, 0.789] · unw 0.436 · n=101/35r (top 0.35) | site 0.239 [0.025, 0.648] · repo 0.284 [0.106, 0.501] · unw 0.337 · n=101/35r (top 0.35) | site 0.815 [0.363, 0.972] · repo 0.653 [0.391, 0.938] · unw 0.772 · n=101/35r (top 0.35) |
| L1 | P1 | site 0.882 [0.777, 0.978] · repo 0.827 [0.660, 0.985] · unw 0.748 · n=111/36r (top 0.34) | site 0.697 [0.457, 0.883] · repo 0.559 [0.370, 0.870] · unw 0.604 · n=111/36r (top 0.34) | site 0.869 [0.554, 0.996] · repo 0.789 [0.516, 0.996] · unw 0.892 · n=111/36r (top 0.34) |
| L1 | P2 | site 0.743 [0.485, 0.966] · repo 0.681 [0.463, 0.967] · unw 0.739 · n=111/36r (top 0.34) | site 0.697 [0.457, 0.883] · repo 0.559 [0.370, 0.870] · unw 0.604 · n=111/36r (top 0.34) | site 0.869 [0.554, 0.996] · repo 0.789 [0.516, 0.996] · unw 0.892 · n=111/36r (top 0.34) |
| L1 | P3 | site 0.961 [0.747, 0.985] · repo 0.964 [0.716, 0.991] · unw 0.720 · n=50/17r (top 0.49) | site 0.860 [0.727, 0.923] · repo 0.827 [0.680, 0.923] · unw 0.560 · n=50/17r (top 0.49) | site 0.660 [0.251, 0.989] · repo 0.407 [0.210, 0.994] · unw 0.880 · n=50/17r (top 0.49) |
| L1 | F | site 0.182 [0.027, 0.933] · repo 0.155 [0.027, 0.933] · unw 0.429 · n=7/2r (top 0.83) | site 0.182 [0.027, 0.933] · repo 0.155 [0.027, 0.933] · unw 0.429 · n=7/2r (top 0.83) | site 0.193 [0.027, 1.000] · repo 0.165 [0.027, 1.000] · unw 0.714 · n=7/2r (top 0.83) |
| L2 | P0 | site 0.405 [0.035, 0.865] · repo 0.522 [0.148, 0.791] · unw 0.451 · n=102/35r (top 0.35) | site 0.239 [0.025, 0.648] · repo 0.284 [0.104, 0.498] · unw 0.343 · n=102/35r (top 0.35) | site 0.815 [0.362, 0.972] · repo 0.653 [0.389, 0.938] · unw 0.765 · n=102/35r (top 0.35) |
| L2 | P1 | site 0.882 [0.777, 0.978] · repo 0.827 [0.660, 0.985] · unw 0.732 · n=112/36r (top 0.34) | site 0.713 [0.462, 0.908] · repo 0.581 [0.370, 0.923] · unw 0.625 · n=112/36r (top 0.34) | site 0.869 [0.555, 0.996] · repo 0.789 [0.516, 0.996] · unw 0.884 · n=112/36r (top 0.34) |
| L2 | P2 | site 0.742 [0.484, 0.966] · repo 0.681 [0.463, 0.969] · unw 0.723 · n=112/36r (top 0.34) | site 0.713 [0.462, 0.908] · repo 0.581 [0.370, 0.923] · unw 0.625 · n=112/36r (top 0.34) | site 0.869 [0.555, 0.996] · repo 0.789 [0.516, 0.996] · unw 0.884 · n=112/36r (top 0.34) |
| L2 | P3 | site 0.960 [0.735, 0.985] · repo 0.964 [0.715, 0.991] · unw 0.700 · n=50/17r (top 0.49) | site 0.903 [0.716, 0.926] · repo 0.909 [0.683, 0.925] · unw 0.600 · n=50/17r (top 0.49) | site 0.660 [0.252, 0.989] · repo 0.408 [0.211, 0.994] · unw 0.880 · n=50/17r (top 0.49) |
| L2 | F | site 0.161 [0.024, 0.933] · repo 0.152 [0.024, 0.933] · unw 0.375 · n=8/2r (top 0.85) | site 0.161 [0.024, 0.933] · repo 0.152 [0.024, 0.933] · unw 0.375 · n=8/2r (top 0.85) | site 0.283 [0.155, 1.000] · repo 0.275 [0.155, 1.000] · unw 0.750 · n=8/2r (top 0.85) |
| ADJ | P0 | site 0.404 [0.034, 0.865] · repo 0.522 [0.147, 0.790] · unw 0.440 · n=100/35r (top 0.35) | site 0.239 [0.025, 0.648] · repo 0.284 [0.106, 0.502] · unw 0.340 · n=100/35r (top 0.35) | site 0.814 [0.361, 0.972] · repo 0.653 [0.391, 0.938] · unw 0.770 · n=100/35r (top 0.35) |
| ADJ | P1 | site 0.882 [0.777, 0.978] · repo 0.827 [0.660, 0.985] · unw 0.745 · n=110/36r (top 0.34) | site 0.697 [0.457, 0.885] · repo 0.559 [0.371, 0.871] · unw 0.609 · n=110/36r (top 0.34) | site 0.869 [0.554, 0.996] · repo 0.789 [0.516, 0.996] · unw 0.891 · n=110/36r (top 0.34) |
| ADJ | P2 | site 0.743 [0.485, 0.966] · repo 0.681 [0.463, 0.967] · unw 0.736 · n=110/36r (top 0.34) | site 0.697 [0.457, 0.885] · repo 0.559 [0.371, 0.871] · unw 0.609 · n=110/36r (top 0.34) | site 0.869 [0.554, 0.996] · repo 0.789 [0.516, 0.996] · unw 0.891 · n=110/36r (top 0.34) |
| ADJ | P3 | site 0.961 [0.745, 0.985] · repo 0.964 [0.716, 0.991] · unw 0.714 · n=49/17r (top 0.49) | site 0.861 [0.727, 0.924] · repo 0.827 [0.683, 0.925] · unw 0.571 · n=49/17r (top 0.49) | site 0.660 [0.251, 0.989] · repo 0.407 [0.210, 0.994] · unw 0.878 · n=49/17r (top 0.49) |
| ADJ | F | site 0.182 [0.027, 0.933] · repo 0.155 [0.027, 0.933] · unw 0.429 · n=7/2r (top 0.83) | site 0.182 [0.027, 0.933] · repo 0.155 [0.027, 0.933] · unw 0.429 · n=7/2r (top 0.83) | site 0.193 [0.027, 1.000] · repo 0.165 [0.027, 1.000] · unw 0.714 · n=7/2r (top 0.83) |

Share of each level's primary-scope detections that P1 also detects (weighted by 1/pi_i; the population that precision A speaks for): F 1.000 (3571/3571); P0 0.580 (105693/296855); P1 1.000 (130433/130433); P2 1.000 (128644/128645); P3 1.000 (39587/39587).

Differential error by build status (permutation over repositories):

| ref | level | outcome | groups | n | statistic | p_value | by_group |
|---|---|---|---|---|---|---|---|
| L1 | P0 | precision_A (hit vs miss) | failed/not attempted/ok | 130 | 0.76 | 0.837 | failed: miss rate 0.071 (n=57); not attempted: miss rate 0.113 (n=62); ok: miss rate 0.192 (n=11) |
| L1 | P0 | needed_class (proxy vs reference) | failed/not attempted/ok | 101 | 90.34 | 0.008 | failed: error 0.973 (n=46); not attempted: error 0.125 (n=46); ok: error 0.941 (n=9) |
| L1 | P1 | precision_A (hit vs miss) | failed/not attempted/ok | 148 | 0.89 | 0.819 | failed: miss rate 0.074 (n=64); not attempted: miss rate 0.118 (n=72); ok: miss rate 0.181 (n=12) |
| L1 | P1 | needed_class (proxy vs reference) | failed/not attempted/ok | 111 | 16.74 | 0.412 | failed: error 0.196 (n=49); not attempted: error 0.018 (n=52); ok: error 0.564 (n=10) |
| L1 | P2 | precision_A (hit vs miss) | failed/not attempted/ok | 144 | 0.50 | 0.850 | failed: miss rate 0.073 (n=61); not attempted: miss rate 0.104 (n=71); ok: miss rate 0.181 (n=12) |
| L1 | P2 | needed_class (proxy vs reference) | failed/not attempted/ok | 111 | 35.81 | 0.489 | failed: error 0.196 (n=49); not attempted: error 0.329 (n=52); ok: error 0.564 (n=10) |
| L1 | P3 | precision_A (hit vs miss) | failed/not attempted/ok | 65 | 0.63 | 0.753 | failed: miss rate 0.011 (n=21); not attempted: miss rate 0.009 (n=36); ok: miss rate 0.112 (n=8) |
| L1 | P3 | needed_class (proxy vs reference) | failed/not attempted/ok | 50 | 2.97 | 0.714 | failed: error 0.057 (n=16); not attempted: error 0.014 (n=27); ok: error 0.818 (n=7) |
| L2 | P0 | precision_A (hit vs miss) | failed/not attempted/ok | 130 | 0.71 | 0.841 | failed: miss rate 0.071 (n=57); not attempted: miss rate 0.113 (n=62); ok: miss rate 0.125 (n=11) |
| L2 | P0 | needed_class (proxy vs reference) | failed/not attempted/ok | 102 | 88.51 | 0.009 | failed: error 0.973 (n=48); not attempted: error 0.125 (n=45); ok: error 0.869 (n=9) |
| L2 | P1 | precision_A (hit vs miss) | failed/not attempted/ok | 148 | 0.86 | 0.819 | failed: miss rate 0.074 (n=64); not attempted: miss rate 0.119 (n=72); ok: miss rate 0.117 (n=12) |
| L2 | P1 | needed_class (proxy vs reference) | failed/not attempted/ok | 112 | 18.14 | 0.350 | failed: error 0.196 (n=51); not attempted: error 0.018 (n=51); ok: error 0.601 (n=10) |
| L2 | P2 | precision_A (hit vs miss) | failed/not attempted/ok | 144 | 0.44 | 0.864 | failed: miss rate 0.073 (n=61); not attempted: miss rate 0.104 (n=71); ok: miss rate 0.117 (n=12) |
| L2 | P2 | needed_class (proxy vs reference) | failed/not attempted/ok | 112 | 35.84 | 0.492 | failed: error 0.196 (n=51); not attempted: error 0.329 (n=51); ok: error 0.601 (n=10) |
| L2 | P3 | precision_A (hit vs miss) | failed/not attempted/ok | 65 | 0.01 | 0.983 | failed: miss rate 0.011 (n=21); not attempted: miss rate 0.010 (n=36); ok: miss rate 0.000 (n=8) |
| L2 | P3 | needed_class (proxy vs reference) | failed/not attempted/ok | 50 | 4.24 | 0.594 | failed: error 0.057 (n=16); not attempted: error 0.014 (n=26); ok: error 0.839 (n=8) |
| ADJ | P0 | precision_A (hit vs miss) | failed/not attempted/ok | 130 | 0.77 | 0.834 | failed: miss rate 0.071 (n=57); not attempted: miss rate 0.113 (n=62); ok: miss rate 0.192 (n=11) |
| ADJ | P0 | needed_class (proxy vs reference) | failed/not attempted/ok | 100 | 89.75 | 0.008 | failed: error 0.973 (n=46); not attempted: error 0.125 (n=45); ok: error 0.941 (n=9) |
| ADJ | P1 | precision_A (hit vs miss) | failed/not attempted/ok | 148 | 0.91 | 0.811 | failed: miss rate 0.074 (n=64); not attempted: miss rate 0.119 (n=72); ok: miss rate 0.181 (n=12) |
| ADJ | P1 | needed_class (proxy vs reference) | failed/not attempted/ok | 110 | 16.41 | 0.437 | failed: error 0.196 (n=49); not attempted: error 0.018 (n=51); ok: error 0.564 (n=10) |
| ADJ | P2 | precision_A (hit vs miss) | failed/not attempted/ok | 144 | 0.51 | 0.845 | failed: miss rate 0.073 (n=61); not attempted: miss rate 0.104 (n=71); ok: miss rate 0.181 (n=12) |
| ADJ | P2 | needed_class (proxy vs reference) | failed/not attempted/ok | 110 | 35.31 | 0.495 | failed: error 0.196 (n=49); not attempted: error 0.329 (n=51); ok: error 0.564 (n=10) |
| ADJ | P3 | precision_A (hit vs miss) | failed/not attempted/ok | 65 | 0.58 | 0.781 | failed: miss rate 0.011 (n=21); not attempted: miss rate 0.010 (n=36); ok: miss rate 0.112 (n=8) |
| ADJ | P3 | needed_class (proxy vs reference) | failed/not attempted/ok | 49 | 2.88 | 0.721 | failed: error 0.057 (n=16); not attempted: error 0.014 (n=26); ok: error 0.818 (n=7) |

Subgroups (build status, frame domain), all core fields and confusion matrices: `out/cpp/accuracy_detection.csv`, `accuracy_fields.csv`, `confusion.csv`.

### Access sites and literal indices (unit-definition question)

| source | sites | access sites | access share | literal index | end-relative | other subscript | method (no subscript) | literal share of access | weighted (1/pi_i) |
|---|---|---|---|---|---|---|---|---|---|
| labels L1 (all labelled sites) | 291 | 213 | 0.732 | 64 |  | 27 | 122 | 0.300 | n/a |
| labels L2 (all labelled sites) | 297 | 212 | 0.714 | 64 |  | 22 | 126 | 0.302 | n/a |
| P1 records (primary scope, all eligible units) | 130433 | 95513 | 0.732 | 37130 | 14 | 19427 | 38942 | 0.389 | 0.324 |

### Proxy versus full (3 units where F built)

| level | scope | units | F_sites | level_sites | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|---|
| P0 | all | 3 | 3571 | 37563 | 3393 | 19 | 0.090 [0.072, 0.730] | 0.950 [0.912, 0.967] |
| P0 | primary | 3 | 3055 | 17486 | 2904 | 13 | 0.166 [0.148, 0.663] | 0.951 [0.925, 0.954] |
| P1 | all | 3 | 3571 | 24516 | 3571 | 0 | 0.146 [0.116, 0.959] | 1.000 [1.000, 1.000] |
| P1 | primary | 3 | 3055 | 11299 | 3055 | 0 | 0.270 [0.243, 0.923] | 1.000 [1.000, 1.000] |
| P2 | all | 3 | 3571 | 24416 | 3571 | 0 | 0.146 [0.116, 0.974] | 1.000 [1.000, 1.000] |
| P2 | primary | 3 | 3055 | 11270 | 3055 | 0 | 0.271 [0.243, 0.950] | 1.000 [1.000, 1.000] |
| P3 | all | 2 | 839 | 872 | 839 | 0 | 0.962 [0.941, 0.982] | 1.000 [1.000, 1.000] |
| P3 | primary | 2 | 429 | 459 | 429 | 0 | 0.935 [0.902, 0.966] | 1.000 [1.000, 1.000] |

| level | field | n | raw | kappa | test_unknown_share |
|---|---|---|---|---|---|
| P0 | kind_family | 3393 | 0.983 | 0.96 | 0.000 |
| P0 | stages.ops | 3393 | 0.804 | 0.77 | 0.000 |
| P0 | sources.structure.class | 3393 | 0.742 | 0.00 | 0.872 |
| P0 | needed_class | 3393 | 0.606 | 0.38 | 0.159 |
| P1 | kind_family | 3571 | 0.998 | 1.00 | 0.000 |
| P1 | stages.ops | 3571 | 1.000 | 1.00 | 0.000 |
| P1 | sources.structure.class | 4068 | 0.754 | 0.06 | 0.988 |
| P1 | needed_class | 3571 | 0.998 | 1.00 | 0.012 |
| P2 | kind_family | 3571 | 1.000 | 1.00 | 0.000 |
| P2 | stages.ops | 3571 | 1.000 | 1.00 | 0.000 |
| P2 | sources.structure.class | 4075 | 0.976 | 0.94 | 0.768 |
| P2 | needed_class | 3571 | 0.998 | 1.00 | 0.012 |
| P3 | kind_family | 839 | 1.000 | 1.00 | 0.000 |
| P3 | stages.ops | 839 | 1.000 | 1.00 | 0.000 |
| P3 | sources.structure.class | 936 | 0.989 | 0.98 | 0.201 |
| P3 | needed_class | 839 | 1.000 | 1.00 | 0.010 |

