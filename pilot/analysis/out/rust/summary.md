## rust

- L1: parts part1 (88 labels, 96 answers), part2 (113 labels, 96 answers); tasks missing: A 0 of 128, B 0 of 64; sample-A site matches {'exact': 81, 'line': 2, 'relocated': 4}; anchor-differs notes: 5 labels, 2 answers; same site in both parts: 4 (3 identical on all compared fields); data fixes: {"label commit missing or 'unknown' (filled from units-status)": 14}.
- L2: parts part1 (93 labels, 96 answers), part2 (111 labels, 96 answers); tasks missing: A 0 of 128, B 0 of 64; sample-A site matches {'exact': 81, 'line': 3, 'relocated': 4}; anchor-differs notes: 6 labels, 6 answers; same site in both parts: 5 (5 identical on all compared fields); data fixes: {"label commit missing or 'unknown' (filled from units-status)": 12}.

### Labeller agreement, sample A

Site versus no site over 128 tasks answered by both: raw 0.961 [0.930, 0.992], kappa 0.910 [0.833, 0.981], AC1 0.931 [0.867, 0.985]; confusion (rows L1, columns L2) {"site": {"site": 85.0, "nosite": 2.0}, "nosite": {"site": 3.0, "nosite": 38.0}}.

| field | n | repos | raw agreement [95% CI] | kappa | AC1 | corpus L1 vs L2 (agreement-v1.md) |
|---|---|---|---|---|---|---|
| `anchor` | 85 | 32 | 0.988 [0.956, 1.000] | n/a | n/a | – |
| `kind_family` | 85 | 32 | 0.953 [0.889, 1.000] | 0.92 [0.82, 1.00] | 0.93 [0.84, 1.00] | – |
| `kind` | 85 | 32 | 0.929 [0.860, 0.987] | 0.90 [0.79, 0.98] | 0.91 [0.83, 0.98] | – |
| `stages.ops` | 85 | 32 | 0.941 [0.880, 0.989] | 0.94 [0.87, 0.99] | 0.94 [0.88, 0.99] | – |
| `sources.count` | 85 | 32 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | – |
| `sources.role` | 102 | 32 | 0.990 [0.969, 1.000] | 0.97 [0.90, 1.00] | 0.99 [0.96, 1.00] | – |
| `sources.structure.class` | 102 | 32 | 0.941 [0.883, 0.989] | 0.92 [0.84, 0.98] | 0.94 [0.87, 0.99] | – |
| `sources.required.passes` | 102 | 32 | 0.941 [0.894, 0.981] | 0.88 [0.79, 0.96] | 0.92 [0.86, 0.98] | – |
| `sources.required.direction` | 102 | 32 | 0.990 [0.969, 1.000] | 0.88 [0.50, 1.00] | 0.99 [0.97, 1.00] | – |
| `sources.required.access` | 102 | 32 | 0.971 [0.935, 1.000] | 0.84 [0.65, 1.00] | 0.97 [0.93, 1.00] | – |
| `sources.required.size` | 102 | 32 | 0.990 [0.969, 1.000] | 0.98 [0.94, 1.00] | 0.99 [0.96, 1.00] | – |
| `sources.required.position` | 102 | 32 | 0.990 [0.969, 1.000] | 0.66 [0.00, 1.00] | 0.99 [0.97, 1.00] | – |
| `sources.required.stability` | 102 | 32 | 1.000 [1.000, 1.000] | n/a | n/a | – |
| `sources.required.mutation` | 102 | 32 | 0.990 [0.969, 1.000] | 0.97 [0.90, 1.00] | 0.99 [0.97, 1.00] | – |
| `sources.required.element` | 102 | 32 | 0.971 [0.933, 1.000] | 0.71 [0.37, 1.00] | 0.97 [0.92, 1.00] | – |
| `sources.required.order` | 102 | 32 | 0.971 [0.935, 1.000] | 0.94 [0.87, 1.00] | 0.96 [0.91, 1.00] | – |
| `required.all_axes` | 85 | 32 | 0.906 [0.835, 0.966] | n/a | n/a | – |
| `needed_class` | 85 | 32 | 0.929 [0.873, 0.977] | 0.88 [0.78, 0.96] | 0.91 [0.84, 0.97] | – |
| `consumption.mode` | 85 | 32 | 0.976 [0.940, 1.000] | 0.97 [0.92, 1.00] | 0.97 [0.93, 1.00] | – |
| `early_exit` | 85 | 32 | 0.976 [0.939, 1.000] | 0.94 [0.86, 1.00] | 0.97 [0.92, 1.00] | – |
| `mutation` | 85 | 32 | 0.988 [0.963, 1.000] | 0.97 [0.90, 1.00] | 0.99 [0.96, 1.00] | – |
| `escapes` | 85 | 32 | 0.988 [0.956, 1.000] | 0.90 [0.66, 1.00] | 0.99 [0.95, 1.00] | – |
| `context.code_role` | 85 | 32 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | – |

Raw agreement by confidence and by flagged judgement case (pairs where both labelled):

| dimension | value | n_pairs | clusters | kind_family | stages.ops | needed_class | required.all_axes | all_listed |
|---|---|---|---|---|---|---|---|---|
| confidence (lower of the two) | high | 20 | 17 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| confidence (lower of the two) | low | 16 | 13 | 0.875 | 0.812 | 0.750 | 0.625 | 0.438 |
| confidence (lower of the two) | medium | 49 | 28 | 0.959 | 0.959 | 0.959 | 0.959 | 0.837 |
| judgement case | J1 | 2 | 2 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| judgement case | J13 | 3 | 3 | 1.000 | 1.000 | 0.667 | 0.667 | 0.667 |
| judgement case | J14 | 2 | 1 | 0.500 | 1.000 | 1.000 | 1.000 | 0.000 |
| judgement case | J16 | 4 | 4 | 1.000 | 1.000 | 0.750 | 0.750 | 0.750 |
| judgement case | J2 | 1 | 1 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| judgement case | J21 | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| judgement case | J22 | 1 | 1 | 0.000 | 1.000 | 1.000 | 1.000 | 0.000 |
| judgement case | J23 | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| judgement case | J27 | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| judgement case | J6 | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| judgement case | J7 | 1 | 1 | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| judgement case | J8 | 8 | 8 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| judgement case | J9 | 4 | 2 | 1.000 | 0.500 | 1.000 | 1.000 | 0.500 |
| judgement case flagged | any J | 28 | 21 | 0.929 | 0.893 | 0.893 | 0.893 | 0.714 |
| judgement case flagged | none | 57 | 30 | 0.965 | 0.965 | 0.947 | 0.912 | 0.842 |
| kind family (L1) | access | 33 | 24 | 0.939 | 0.970 | 0.970 | 0.970 | 0.879 |
| kind family (L1) | all except access | 52 | 29 | 0.962 | 0.923 | 0.904 | 0.865 | 0.750 |
| kind family (L1) | library | 39 | 25 | 0.949 | 0.897 | 0.897 | 0.846 | 0.692 |
| kind family (L1) | loop | 13 | 13 | 1.000 | 1.000 | 0.923 | 0.923 | 0.923 |
| known systematic split | early exit of a standalone slice with a variable bound, R-EXIT vs R-OP slice (Julia) | 1 | 1 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| known systematic split | none | 84 | 32 | 0.964 | 0.952 | 0.940 | 0.917 | 0.810 |

### Labeller agreement, sample B

64 regions answered by both (27 with a site from either; 60 with identical site sets). Sites: L1 115, L2 117; exact matches 113, near matches 0, only L1 2, only L2 4; Dice 0.974 [0.946, 1.000].

Known systematic splits (codebook defects, not labeller error): early exit of a standalone slice with a variable bound, R-EXIT vs R-OP slice (Julia): 1 sample-A pairs; of the disagreeing sample-A pairs, explained by these splits: required.all_axes 1/8; all_listed 1/17; sample-B exact pairs: loop bound that is not a size query (raw buffers), R-LOOP-4 (C++): 1. Agreement without them: rows `known systematic split = none` above.

Adjudication items: 29 (`adjudication/rust/items.md`).

### Analyzer accuracy against the labels (headline)

Each cell: `site` = site-weighted estimate (weights 1/pi_j; the population of sites, dominated by large repositories) [95% repository-bootstrap interval] · `repo` = per-repository estimand (mean over repositories weighted 1/pi_i) [interval] · `unw` = unweighted share of the sample · n = sites/repositories (top = largest repository's share of the site weights).

| reference | level | precision A (on L∩P1) | recall B | precision B | precision A, no access sites | recall B, no access sites |
|---|---|---|---|---|---|---|
| L1 | P0 | site 0.191 [0.115, 0.624] · repo 0.545 [0.324, 0.803] · unw 0.681 · n=116/32r (top 0.63) | site 0.782 [0.687, 0.990] · repo 0.857 [0.709, 0.970] · unw 0.852 · n=115/22r (top 0.65) | site 0.499 [0.265, 0.667] · repo 0.405 [0.201, 0.583] · unw 0.521 · n=188/29r (top 0.50) | site 0.675 [0.263, 0.994] · repo 0.801 [0.573, 0.967] · unw 0.671 · n=70/32r (top 0.34) | site 0.898 [0.652, 1.000] · repo 0.898 [0.755, 0.999] · unw 0.821 · n=67/20r (top 0.65) |
| L1 | P1 | site 0.196 [0.127, 0.597] · repo 0.527 [0.306, 0.772] · unw 0.633 · n=128/32r (top 0.62) | site 0.714 [0.607, 0.997] · repo 0.831 [0.643, 0.979] · unw 0.870 · n=115/22r (top 0.65) | site 0.483 [0.352, 0.669] · repo 0.504 [0.388, 0.640] · unw 0.662 · n=151/23r (top 0.44) | site 0.683 [0.259, 0.986] · repo 0.768 [0.549, 0.925] · unw 0.628 · n=78/32r (top 0.33) | site 0.745 [0.595, 0.996] · repo 0.778 [0.585, 0.951] · unw 0.836 · n=67/20r (top 0.65) |
| L1 | P2 | site 0.196 [0.127, 0.598] · repo 0.542 [0.313, 0.810] · unw 0.661 · n=121/32r (top 0.62) | site 0.714 [0.607, 0.997] · repo 0.831 [0.643, 0.979] · unw 0.870 · n=115/22r (top 0.65) | site 0.530 [0.352, 0.746] · repo 0.531 [0.391, 0.682] · unw 0.667 · n=150/23r (top 0.49) | site 0.689 [0.220, 0.991] · repo 0.817 [0.589, 0.970] · unw 0.681 · n=72/31r (top 0.34) | site 0.745 [0.595, 0.996] · repo 0.778 [0.585, 0.951] · unw 0.836 · n=67/20r (top 0.65) |
| L1 | P3 | site 0.161 [0.112, 0.714] · repo 0.281 [0.121, 0.748] · unw 0.556 · n=27/7r (top 0.75) | site 0.700 [0.600, 1.000] · repo 0.778 [0.600, 1.000] · unw 0.846 · n=26/5r (top 0.75) | site 0.529 [0.346, 0.750] · repo 0.571 [0.346, 0.947] · unw 0.449 · n=49/5r (top 0.55) | site 0.999 [0.484, 1.000] · repo 0.999 [0.868, 1.000] · unw 0.600 · n=15/6r (top 0.71) | site 0.757 [0.667, 1.000] · repo 0.815 [0.667, 1.000] · unw 0.882 · n=17/5r (top 0.73) |
| L1 | F | site 0.130 [0.115, 0.932] · repo 0.606 [0.232, 0.947] · unw 0.727 · n=33/9r (top 0.98) | site 0.602 [0.437, 1.000] · repo 0.593 [0.257, 1.000] · unw 0.688 · n=16/6r (top 0.99) | site 0.747 [0.289, 0.750] · repo 0.613 [0.120, 0.745] · unw 0.579 · n=19/7r (top 0.98) | site 0.988 [0.784, 1.000] · repo 0.981 [0.870, 1.000] · unw 0.889 · n=18/8r (top 0.87) | site 0.669 [0.665, 1.000] · repo 0.634 [0.257, 1.000] · unw 0.800 · n=10/6r (top 0.99) |
| L2 | P0 | site 0.191 [0.115, 0.621] · repo 0.533 [0.311, 0.776] · unw 0.681 · n=116/32r (top 0.63) | site 0.771 [0.680, 0.888] · repo 0.821 [0.683, 0.942] · unw 0.829 · n=117/22r (top 0.64) | site 0.500 [0.266, 0.667] · repo 0.405 [0.201, 0.583] · unw 0.516 · n=188/29r (top 0.50) | site 0.673 [0.222, 0.991] · repo 0.789 [0.553, 0.948] · unw 0.667 · n=69/31r (top 0.34) | site 0.898 [0.652, 1.000] · repo 0.897 [0.755, 0.999] · unw 0.818 · n=66/20r (top 0.65) |
| L2 | P1 | site 0.195 [0.126, 0.584] · repo 0.515 [0.303, 0.748] · unw 0.633 · n=128/32r (top 0.62) | site 0.717 [0.607, 0.989] · repo 0.837 [0.651, 0.984] · unw 0.855 · n=117/22r (top 0.64) | site 0.493 [0.354, 0.799] · repo 0.545 [0.389, 0.744] · unw 0.662 · n=151/23r (top 0.44) | site 0.681 [0.259, 0.984] · repo 0.755 [0.533, 0.913] · unw 0.615 · n=78/32r (top 0.33) | site 0.745 [0.595, 0.996] · repo 0.778 [0.585, 0.951] · unw 0.833 · n=66/20r (top 0.65) |
| L2 | P2 | site 0.196 [0.126, 0.585] · repo 0.530 [0.308, 0.780] · unw 0.669 · n=121/32r (top 0.62) | site 0.717 [0.607, 0.989] · repo 0.837 [0.651, 0.984] · unw 0.855 · n=117/22r (top 0.64) | site 0.541 [0.354, 0.805] · repo 0.572 [0.393, 0.793] · unw 0.667 · n=150/23r (top 0.49) | site 0.687 [0.219, 0.988] · repo 0.803 [0.570, 0.955] · unw 0.667 · n=72/31r (top 0.34) | site 0.745 [0.595, 0.996] · repo 0.778 [0.585, 0.951] · unw 0.833 · n=66/20r (top 0.65) |
| L2 | P3 | site 0.161 [0.113, 0.720] · repo 0.281 [0.121, 0.749] · unw 0.630 · n=27/7r (top 0.75) | site 0.700 [0.600, 1.000] · repo 0.778 [0.600, 1.000] · unw 0.846 · n=26/5r (top 0.75) | site 0.529 [0.346, 0.750] · repo 0.571 [0.346, 0.947] · unw 0.449 · n=49/5r (top 0.55) | site 0.999 [0.493, 1.000] · repo 0.999 [0.934, 1.000] · unw 0.643 · n=14/6r (top 0.71) | site 0.757 [0.667, 1.000] · repo 0.815 [0.667, 1.000] · unw 0.882 · n=17/5r (top 0.73) |
| L2 | F | site 0.130 [0.115, 0.932] · repo 0.606 [0.232, 0.947] · unw 0.727 · n=33/9r (top 0.98) | site 0.602 [0.437, 1.000] · repo 0.593 [0.257, 1.000] · unw 0.688 · n=16/6r (top 0.99) | site 0.747 [0.289, 0.750] · repo 0.613 [0.120, 0.745] · unw 0.579 · n=19/7r (top 0.98) | site 0.987 [0.784, 1.000] · repo 0.973 [0.826, 1.000] · unw 0.833 · n=18/8r (top 0.87) | site 0.669 [0.665, 1.000] · repo 0.634 [0.257, 1.000] · unw 0.800 · n=10/6r (top 0.99) |
| ADJ | P0 | site 0.191 [0.115, 0.620] · repo 0.533 [0.311, 0.776] · unw 0.664 · n=116/32r (top 0.63) | site 0.771 [0.680, 0.898] · repo 0.821 [0.683, 0.942] · unw 0.838 · n=117/22r (top 0.64) | site 0.499 [0.265, 0.667] · repo 0.405 [0.201, 0.583] · unw 0.521 · n=188/29r (top 0.50) | site 0.673 [0.263, 0.991] · repo 0.790 [0.561, 0.954] · unw 0.662 · n=71/32r (top 0.34) | site 0.898 [0.652, 1.000] · repo 0.898 [0.755, 0.999] · unw 0.821 · n=67/20r (top 0.65) |
| ADJ | P1 | site 0.195 [0.126, 0.584] · repo 0.515 [0.303, 0.748] · unw 0.617 · n=128/32r (top 0.62) | site 0.718 [0.608, 0.997] · repo 0.837 [0.651, 0.984] · unw 0.872 · n=117/22r (top 0.64) | site 0.493 [0.354, 0.799] · repo 0.545 [0.389, 0.744] · unw 0.675 · n=151/23r (top 0.44) | site 0.681 [0.259, 0.984] · repo 0.758 [0.539, 0.915] · unw 0.620 · n=79/32r (top 0.33) | site 0.745 [0.595, 0.996] · repo 0.778 [0.585, 0.951] · unw 0.836 · n=67/20r (top 0.65) |
| ADJ | P2 | site 0.196 [0.126, 0.585] · repo 0.530 [0.308, 0.780] · unw 0.653 · n=121/32r (top 0.62) | site 0.718 [0.608, 0.997] · repo 0.837 [0.651, 0.984] · unw 0.872 · n=117/22r (top 0.64) | site 0.541 [0.354, 0.805] · repo 0.572 [0.393, 0.793] · unw 0.680 · n=150/23r (top 0.49) | site 0.688 [0.219, 0.988] · repo 0.805 [0.574, 0.957] · unw 0.671 · n=73/31r (top 0.34) | site 0.745 [0.595, 0.996] · repo 0.778 [0.585, 0.951] · unw 0.836 · n=67/20r (top 0.65) |
| ADJ | P3 | site 0.161 [0.112, 0.714] · repo 0.281 [0.121, 0.748] · unw 0.556 · n=27/7r (top 0.75) | site 0.700 [0.600, 1.000] · repo 0.778 [0.600, 1.000] · unw 0.846 · n=26/5r (top 0.75) | site 0.529 [0.346, 0.750] · repo 0.571 [0.346, 0.947] · unw 0.449 · n=49/5r (top 0.55) | site 0.999 [0.484, 1.000] · repo 0.999 [0.868, 1.000] · unw 0.600 · n=15/6r (top 0.71) | site 0.757 [0.667, 1.000] · repo 0.815 [0.667, 1.000] · unw 0.882 · n=17/5r (top 0.73) |
| ADJ | F | site 0.130 [0.115, 0.932] · repo 0.606 [0.232, 0.947] · unw 0.727 · n=33/9r (top 0.98) | site 0.602 [0.437, 1.000] · repo 0.593 [0.257, 1.000] · unw 0.688 · n=16/6r (top 0.99) | site 0.747 [0.289, 0.750] · repo 0.613 [0.120, 0.745] · unw 0.579 · n=19/7r (top 0.98) | site 0.988 [0.784, 1.000] · repo 0.981 [0.870, 1.000] · unw 0.889 · n=18/8r (top 0.87) | site 0.669 [0.665, 1.000] · repo 0.634 [0.257, 1.000] · unw 0.800 · n=10/6r (top 0.99) |

| reference | level | needed class | required core axes | op sequence |
|---|---|---|---|---|
| L1 | P0 | site 0.448 [0.058, 0.866] · repo 0.433 [0.185, 0.679] · unw 0.443 · n=79/32r (top 0.33) | site 0.409 [0.045, 0.819] · repo 0.336 [0.121, 0.561] · unw 0.342 · n=79/32r (top 0.33) | site 0.299 [0.106, 0.633] · repo 0.487 [0.235, 0.731] · unw 0.595 · n=79/32r (top 0.33) |
| L1 | P1 | site 0.361 [0.146, 0.877] · repo 0.686 [0.467, 0.902] · unw 0.654 · n=81/32r (top 0.35) | site 0.312 [0.108, 0.663] · repo 0.456 [0.255, 0.674] · unw 0.469 · n=81/32r (top 0.35) | site 0.641 [0.425, 0.856] · repo 0.662 [0.434, 0.858] · unw 0.704 · n=81/32r (top 0.35) |
| L1 | P2 | site 0.362 [0.147, 0.883] · repo 0.687 [0.467, 0.902] · unw 0.675 · n=80/32r (top 0.35) | site 0.313 [0.109, 0.664] · repo 0.457 [0.255, 0.676] · unw 0.500 · n=80/32r (top 0.35) | site 0.694 [0.425, 0.961] · repo 0.681 [0.440, 0.882] · unw 0.738 · n=80/32r (top 0.35) |
| L1 | P3 | site 0.225 [0.001, 0.476] · repo 0.246 [0.008, 0.496] · unw 0.533 · n=15/7r (top 0.52) | site 0.213 [0.001, 0.468] · repo 0.236 [0.008, 0.472] · unw 0.467 · n=15/7r (top 0.52) | site 0.749 [0.423, 1.000] · repo 0.715 [0.423, 1.000] · unw 0.733 · n=15/7r (top 0.52) |
| L1 | F | site 0.126 [0.020, 0.923] · repo 0.509 [0.133, 0.872] · unw 0.625 · n=24/9r (top 0.84) | site 0.092 [0.013, 0.725] · repo 0.405 [0.098, 0.691] · unw 0.375 · n=24/9r (top 0.84) | site 0.965 [0.625, 1.000] · repo 0.826 [0.633, 0.997] · unw 0.792 · n=24/9r (top 0.84) |
| L2 | P0 | site 0.474 [0.078, 0.869] · repo 0.447 [0.199, 0.675] · unw 0.430 · n=79/32r (top 0.33) | site 0.436 [0.054, 0.830] · repo 0.345 [0.124, 0.560] · unw 0.316 · n=79/32r (top 0.33) | site 0.297 [0.101, 0.627] · repo 0.480 [0.233, 0.724] · unw 0.544 · n=79/32r (top 0.33) |
| L2 | P1 | site 0.333 [0.121, 0.884] · repo 0.677 [0.437, 0.914] · unw 0.630 · n=81/32r (top 0.36) | site 0.284 [0.079, 0.647] · repo 0.442 [0.230, 0.667] · unw 0.444 · n=81/32r (top 0.36) | site 0.639 [0.421, 0.855] · repo 0.659 [0.429, 0.856] · unw 0.654 · n=81/32r (top 0.36) |
| L2 | P2 | site 0.334 [0.121, 0.888] · repo 0.677 [0.437, 0.916] · unw 0.654 · n=81/32r (top 0.36) | site 0.285 [0.079, 0.649] · repo 0.443 [0.230, 0.669] · unw 0.469 · n=81/32r (top 0.36) | site 0.693 [0.421, 0.960] · repo 0.678 [0.436, 0.879] · unw 0.691 · n=81/32r (top 0.36) |
| L2 | P3 | site 0.225 [0.001, 0.477] · repo 0.246 [0.008, 0.497] · unw 0.529 · n=17/7r (top 0.52) | site 0.213 [0.001, 0.470] · repo 0.236 [0.008, 0.471] · unw 0.412 · n=17/7r (top 0.52) | site 0.750 [0.427, 1.000] · repo 0.715 [0.423, 1.000] · unw 0.765 · n=17/7r (top 0.52) |
| L2 | F | site 0.128 [0.021, 0.961] · repo 0.541 [0.151, 0.932] · unw 0.667 · n=24/9r (top 0.84) | site 0.095 [0.014, 0.750] · repo 0.437 [0.107, 0.769] · unw 0.417 · n=24/9r (top 0.84) | site 0.965 [0.625, 1.000] · repo 0.826 [0.633, 0.997] · unw 0.792 · n=24/9r (top 0.84) |
| ADJ | P0 | site 0.446 [0.054, 0.865] · repo 0.425 [0.180, 0.667] · unw 0.416 · n=77/32r (top 0.33) | site 0.407 [0.040, 0.818] · repo 0.323 [0.100, 0.547] · unw 0.312 · n=77/32r (top 0.33) | site 0.297 [0.101, 0.627] · repo 0.480 [0.233, 0.724] · unw 0.545 · n=77/32r (top 0.33) |
| ADJ | P1 | site 0.359 [0.145, 0.877] · repo 0.686 [0.467, 0.902] · unw 0.620 · n=79/32r (top 0.36) | site 0.309 [0.105, 0.655] · repo 0.452 [0.249, 0.674] · unw 0.443 · n=79/32r (top 0.36) | site 0.639 [0.421, 0.855] · repo 0.660 [0.429, 0.858] · unw 0.658 · n=79/32r (top 0.36) |
| ADJ | P2 | site 0.360 [0.145, 0.883] · repo 0.687 [0.467, 0.902] · unw 0.646 · n=79/32r (top 0.36) | site 0.311 [0.105, 0.658] · repo 0.453 [0.250, 0.675] · unw 0.468 · n=79/32r (top 0.36) | site 0.693 [0.421, 0.961] · repo 0.679 [0.436, 0.880] · unw 0.696 · n=79/32r (top 0.36) |
| ADJ | P3 | site 0.225 [0.001, 0.476] · repo 0.246 [0.008, 0.496] · unw 0.467 · n=15/7r (top 0.52) | site 0.212 [0.001, 0.464] · repo 0.236 [0.008, 0.472] · unw 0.400 · n=15/7r (top 0.52) | site 0.749 [0.423, 1.000] · repo 0.715 [0.423, 1.000] · unw 0.733 · n=15/7r (top 0.52) |
| ADJ | F | site 0.126 [0.020, 0.923] · repo 0.509 [0.133, 0.872] · unw 0.625 · n=24/9r (top 0.84) | site 0.092 [0.013, 0.725] · repo 0.405 [0.098, 0.691] · unw 0.375 · n=24/9r (top 0.84) | site 0.965 [0.625, 1.000] · repo 0.826 [0.633, 0.997] · unw 0.792 · n=24/9r (top 0.84) |

Share of each level's primary-scope detections that P1 also detects (weighted by 1/pi_i; the population that precision A speaks for): F 0.996 (6630/6661); P0 0.643 (27878/43985); P1 1.000 (33775/33775); P2 0.999 (32629/32648); P3 0.997 (16024/16045).

Differential error by build status (permutation over repositories):

| ref | level | outcome | groups | n | statistic | p_value | by_group |
|---|---|---|---|---|---|---|---|
| L1 | P0 | precision_A (hit vs miss) | failed/not attempted/ok | 116 | 13.44 | 0.303 | failed: miss rate 0.081 (n=27); not attempted: miss rate 0.710 (n=57); ok: miss rate 0.884 (n=32) |
| L1 | P0 | needed_class (proxy vs reference) | failed/not attempted/ok | 79 | 51.38 | 0.103 | failed: error 0.195 (n=17); not attempted: error 0.973 (n=39); ok: error 0.088 (n=23) |
| L1 | P1 | precision_A (hit vs miss) | failed/not attempted/ok | 128 | 12.63 | 0.316 | failed: miss rate 0.080 (n=28); not attempted: miss rate 0.726 (n=64); ok: miss rate 0.870 (n=36) |
| L1 | P1 | needed_class (proxy vs reference) | failed/not attempted/ok | 81 | 85.21 | 0.138 | failed: error 0.055 (n=18); not attempted: error 0.550 (n=39); ok: error 0.875 (n=24) |
| L1 | P2 | precision_A (hit vs miss) | failed/not attempted/ok | 121 | 11.97 | 0.318 | failed: miss rate 0.080 (n=28); not attempted: miss rate 0.725 (n=59); ok: miss rate 0.870 (n=34) |
| L1 | P2 | needed_class (proxy vs reference) | failed/not attempted/ok | 80 | 70.62 | 0.175 | failed: error 0.043 (n=18); not attempted: error 0.550 (n=38); ok: error 0.874 (n=24) |
| L1 | P3 | precision_A (hit vs miss) | failed/not attempted/ok | 27 | 1.29 | 0.593 | failed: miss rate 0.930 (n=4); not attempted: miss rate 0.697 (n=16); ok: miss rate 0.884 (n=7) |
| L1 | P3 | needed_class (proxy vs reference) | failed/not attempted/ok | 15 | 14.27 | 0.668 | failed: error 0.000 (n=1); not attempted: error 0.525 (n=10); ok: error 0.986 (n=4) |
| L2 | P0 | precision_A (hit vs miss) | failed/not attempted/ok | 116 | 12.84 | 0.329 | failed: miss rate 0.109 (n=27); not attempted: miss rate 0.710 (n=57); ok: miss rate 0.884 (n=32) |
| L2 | P0 | needed_class (proxy vs reference) | failed/not attempted/ok | 79 | 48.70 | 0.167 | failed: error 0.203 (n=17); not attempted: error 0.918 (n=39); ok: error 0.088 (n=23) |
| L2 | P1 | precision_A (hit vs miss) | failed/not attempted/ok | 128 | 12.00 | 0.329 | failed: miss rate 0.108 (n=28); not attempted: miss rate 0.726 (n=64); ok: miss rate 0.870 (n=36) |
| L2 | P1 | needed_class (proxy vs reference) | failed/not attempted/ok | 81 | 76.40 | 0.279 | failed: error 0.057 (n=18); not attempted: error 0.606 (n=39); ok: error 0.872 (n=24) |
| L2 | P2 | precision_A (hit vs miss) | failed/not attempted/ok | 121 | 11.38 | 0.338 | failed: miss rate 0.108 (n=28); not attempted: miss rate 0.725 (n=59); ok: miss rate 0.870 (n=34) |
| L2 | P2 | needed_class (proxy vs reference) | failed/not attempted/ok | 81 | 63.70 | 0.369 | failed: error 0.045 (n=18); not attempted: error 0.606 (n=39); ok: error 0.872 (n=24) |
| L2 | P3 | precision_A (hit vs miss) | failed/not attempted/ok | 27 | 1.29 | 0.560 | failed: miss rate 0.222 (n=4); not attempted: miss rate 0.697 (n=16); ok: miss rate 0.884 (n=7) |
| L2 | P3 | needed_class (proxy vs reference) | failed/not attempted/ok | 17 | 16.44 | 0.584 | failed: error 0.000 (n=2); not attempted: error 0.525 (n=11); ok: error 0.986 (n=4) |
| ADJ | P0 | precision_A (hit vs miss) | failed/not attempted/ok | 116 | 12.81 | 0.330 | failed: miss rate 0.111 (n=27); not attempted: miss rate 0.710 (n=57); ok: miss rate 0.884 (n=32) |
| ADJ | P0 | needed_class (proxy vs reference) | failed/not attempted/ok | 77 | 50.19 | 0.108 | failed: error 0.202 (n=16); not attempted: error 0.973 (n=38); ok: error 0.088 (n=23) |
| ADJ | P1 | precision_A (hit vs miss) | failed/not attempted/ok | 128 | 11.97 | 0.330 | failed: miss rate 0.109 (n=28); not attempted: miss rate 0.726 (n=64); ok: miss rate 0.870 (n=36) |
| ADJ | P1 | needed_class (proxy vs reference) | failed/not attempted/ok | 79 | 82.47 | 0.150 | failed: error 0.057 (n=17); not attempted: error 0.550 (n=38); ok: error 0.875 (n=24) |
| ADJ | P2 | precision_A (hit vs miss) | failed/not attempted/ok | 121 | 11.35 | 0.338 | failed: miss rate 0.109 (n=28); not attempted: miss rate 0.725 (n=59); ok: miss rate 0.870 (n=34) |
| ADJ | P2 | needed_class (proxy vs reference) | failed/not attempted/ok | 79 | 69.07 | 0.202 | failed: error 0.045 (n=17); not attempted: error 0.550 (n=38); ok: error 0.874 (n=24) |
| ADJ | P3 | precision_A (hit vs miss) | failed/not attempted/ok | 27 | 1.29 | 0.593 | failed: miss rate 0.930 (n=4); not attempted: miss rate 0.697 (n=16); ok: miss rate 0.884 (n=7) |
| ADJ | P3 | needed_class (proxy vs reference) | failed/not attempted/ok | 15 | 14.26 | 0.686 | failed: error 0.000 (n=1); not attempted: error 0.525 (n=10); ok: error 0.986 (n=4) |

Subgroups (build status, frame domain), all core fields and confusion matrices: `out/rust/accuracy_detection.csv`, `accuracy_fields.csv`, `confusion.csv`.

### Access sites and literal indices (unit-definition question)

| source | sites | access sites | access share | literal index | end-relative | other subscript | method (no subscript) | literal share of access | weighted (1/pi_i) |
|---|---|---|---|---|---|---|---|---|---|
| labels L1 (all labelled sites) | 197 | 81 | 0.411 | 21 |  | 16 | 44 | 0.259 | n/a |
| labels L2 (all labelled sites) | 199 | 85 | 0.427 | 21 |  | 21 | 43 | 0.247 | n/a |
| P1 records (primary scope, all eligible units) | 33775 | 18581 | 0.550 | 1878 |  | 2201 | 14502 | 0.101 | 0.093 |

### Proxy versus full (9 units where F built)

| level | scope | units | F_sites | level_sites | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|---|
| P0 | all | 9 | 6661 | 9986 | 5608 | 230 | 0.562 [0.533, 0.613] | 0.842 [0.817, 0.862] |
| P0 | primary | 9 | 3682 | 5168 | 3081 | 88 | 0.596 [0.553, 0.617] | 0.837 [0.807, 0.864] |
| P1 | all | 9 | 6661 | 7522 | 6630 | 0 | 0.881 [0.857, 0.920] | 0.995 [0.989, 1.000] |
| P1 | primary | 9 | 3682 | 4242 | 3661 | 0 | 0.863 [0.847, 0.896] | 0.994 [0.987, 1.000] |
| P2 | all | 9 | 6661 | 7208 | 6635 | 0 | 0.921 [0.879, 0.945] | 0.996 [0.990, 1.000] |
| P2 | primary | 9 | 3682 | 4048 | 3664 | 0 | 0.905 [0.868, 0.939] | 0.995 [0.988, 1.000] |
| P3 | all | 2 | 4205 | 4409 | 4192 | 0 | 0.951 [0.950, 1.000] | 0.997 [0.997, 1.000] |
| P3 | primary | 2 | 1608 | 1699 | 1601 | 0 | 0.942 [0.941, 1.000] | 0.996 [0.996, 1.000] |

| level | field | n | raw | kappa | test_unknown_share |
|---|---|---|---|---|---|
| P0 | kind_family | 5608 | 0.943 | 0.90 | 0.000 |
| P0 | stages.ops | 5608 | 0.897 | 0.88 | 0.003 |
| P0 | sources.structure.class | 5608 | 0.279 | 0.00 | 0.867 |
| P0 | needed_class | 5608 | 0.692 | 0.50 | 0.166 |
| P1 | kind_family | 6630 | 0.957 | 0.92 | 0.000 |
| P1 | stages.ops | 6630 | 0.961 | 0.96 | 0.006 |
| P1 | sources.structure.class | 7062 | 0.303 | 0.00 | 0.924 |
| P1 | needed_class | 6630 | 0.957 | 0.93 | 0.008 |
| P2 | kind_family | 6635 | 0.968 | 0.94 | 0.000 |
| P2 | stages.ops | 6635 | 0.973 | 0.97 | 0.005 |
| P2 | sources.structure.class | 7213 | 0.596 | 0.43 | 0.661 |
| P2 | needed_class | 6635 | 0.969 | 0.95 | 0.006 |
| P3 | kind_family | 4192 | 0.980 | 0.96 | 0.000 |
| P3 | stages.ops | 4192 | 0.981 | 0.98 | 0.003 |
| P3 | sources.structure.class | 4585 | 0.700 | 0.56 | 0.632 |
| P3 | needed_class | 4192 | 0.983 | 0.97 | 0.005 |

