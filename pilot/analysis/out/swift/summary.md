## swift

- L1: parts part1 (98 labels, 105 answers), part2 (85 labels, 105 answers); tasks missing: A 0 of 138, B 0 of 72; sample-A site matches {'exact': 100, 'line': 3, 'relocated': 1}; anchor-differs notes: 2 labels, 1 answers; same site in both parts: 6 (5 identical on all compared fields); data fixes: {"label commit missing or 'unknown' (filled from units-status)": 8}.
- L2: parts part1 (95 labels, 105 answers), part2 (83 labels, 105 answers); tasks missing: A 0 of 138, B 0 of 72; sample-A site matches {'exact': 99, 'line': 2, 'relocated': 1}; anchor-differs notes: 3 labels, 1 answers; same site in both parts: 6 (5 identical on all compared fields); data fixes: {"label commit missing or 'unknown' (filled from units-status)": 8}.

### Labeller agreement, sample A

Site versus no site over 138 tasks answered by both: raw 0.986 [0.964, 1.000], kappa 0.962 [0.906, 1.000], AC1 0.977 [0.939, 1.000]; confusion (rows L1, columns L2) {"site": {"site": 102.0, "nosite": 2.0}, "nosite": {"nosite": 34.0}}.

| field | n | repos | raw agreement [95% CI] | kappa | AC1 | corpus L1 vs L2 (agreement-v1.md) |
|---|---|---|---|---|---|---|
| `anchor` | 102 | 35 | 0.971 [0.933, 1.000] | n/a | n/a | – |
| `kind_family` | 102 | 35 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | – |
| `kind` | 102 | 35 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | – |
| `stages.ops` | 102 | 35 | 0.980 [0.951, 1.000] | 0.98 [0.95, 1.00] | 0.98 [0.95, 1.00] | – |
| `sources.count` | 102 | 35 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | – |
| `sources.role` | 115 | 35 | 0.983 [0.954, 1.000] | 0.93 [0.76, 1.00] | 0.98 [0.95, 1.00] | – |
| `sources.structure.class` | 115 | 35 | 0.983 [0.957, 1.000] | 0.96 [0.90, 1.00] | 0.98 [0.95, 1.00] | – |
| `sources.required.passes` | 115 | 35 | 0.957 [0.912, 0.992] | 0.88 [0.75, 0.98] | 0.95 [0.89, 0.99] | – |
| `sources.required.direction` | 115 | 35 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | – |
| `sources.required.access` | 115 | 35 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | – |
| `sources.required.size` | 115 | 35 | 0.991 [0.971, 1.000] | 0.98 [0.94, 1.00] | 0.99 [0.96, 1.00] | – |
| `sources.required.position` | 115 | 35 | 0.991 [0.972, 1.000] | 0.80 [0.65, 1.00] | 0.99 [0.97, 1.00] | – |
| `sources.required.stability` | 115 | 35 | 1.000 [1.000, 1.000] | n/a | n/a | – |
| `sources.required.mutation` | 115 | 35 | 0.991 [0.972, 1.000] | 0.96 [0.85, 1.00] | 0.99 [0.97, 1.00] | – |
| `sources.required.element` | 115 | 35 | 1.000 [1.000, 1.000] | n/a | n/a | – |
| `sources.required.order` | 115 | 35 | 0.965 [0.926, 0.992] | 0.93 [0.85, 0.98] | 0.93 [0.85, 0.98] | – |
| `required.all_axes` | 102 | 35 | 0.912 [0.851, 0.961] | n/a | n/a | – |
| `needed_class` | 102 | 35 | 0.961 [0.923, 0.991] | 0.94 [0.87, 0.98] | 0.95 [0.90, 0.99] | – |
| `consumption.mode` | 102 | 35 | 0.990 [0.968, 1.000] | 0.98 [0.94, 1.00] | 0.99 [0.96, 1.00] | – |
| `early_exit` | 102 | 35 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | – |
| `mutation` | 102 | 35 | 0.990 [0.968, 1.000] | 0.96 [0.85, 1.00] | 0.99 [0.96, 1.00] | – |
| `escapes` | 102 | 35 | 1.000 [1.000, 1.000] | n/a | n/a | – |
| `context.code_role` | 102 | 35 | 0.961 [0.913, 1.000] | 0.91 [0.80, 1.00] | 0.95 [0.88, 1.00] | – |

Raw agreement by confidence and by flagged judgement case (pairs where both labelled):

| dimension | value | n_pairs | clusters | kind_family | stages.ops | needed_class | required.all_axes | all_listed |
|---|---|---|---|---|---|---|---|---|
| confidence (lower of the two) | high | 40 | 24 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| confidence (lower of the two) | low | 5 | 5 | 1.000 | 1.000 | 0.800 | 0.000 | 0.000 |
| confidence (lower of the two) | medium | 57 | 29 | 1.000 | 0.965 | 0.947 | 0.930 | 0.789 |
| judgement case | J1 | 3 | 3 | 1.000 | 1.000 | 1.000 | 1.000 | 0.667 |
| judgement case | J13 | 6 | 6 | 1.000 | 1.000 | 0.833 | 0.833 | 0.667 |
| judgement case | J15 | 2 | 2 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| judgement case | J16 | 6 | 5 | 1.000 | 0.667 | 1.000 | 1.000 | 0.667 |
| judgement case | J17 | 1 | 1 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| judgement case | J21 | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| judgement case | J22 | 4 | 4 | 1.000 | 1.000 | 0.750 | 0.000 | 0.000 |
| judgement case | J24 | 1 | 1 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| judgement case | J27 | 1 | 1 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| judgement case | J6 | 1 | 1 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| judgement case | J8 | 3 | 3 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| judgement case | J9 | 1 | 1 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| judgement case flagged | any J | 27 | 21 | 1.000 | 0.926 | 0.852 | 0.704 | 0.556 |
| judgement case flagged | none | 75 | 32 | 1.000 | 1.000 | 1.000 | 0.987 | 0.933 |
| kind family (L1) | access | 49 | 24 | 1.000 | 1.000 | 1.000 | 1.000 | 0.939 |
| kind family (L1) | all except access | 53 | 31 | 1.000 | 0.962 | 0.925 | 0.830 | 0.736 |
| kind family (L1) | library | 44 | 26 | 1.000 | 0.955 | 0.932 | 0.841 | 0.750 |
| kind family (L1) | loop | 8 | 8 | 1.000 | 1.000 | 0.875 | 0.875 | 0.750 |
| kind family (L1) | recursion | 1 | 1 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| known systematic split | code role: capitalised Examples/Example/Demo directory (Swift) | 4 | 3 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 |
| known systematic split | none | 98 | 35 | 1.000 | 0.980 | 0.959 | 0.908 | 0.867 |

### Labeller agreement, sample B

72 regions answered by both (28 with a site from either; 70 with identical site sets). Sites: L1 83, L2 80; exact matches 80, near matches 0, only L1 3, only L2 0; Dice 0.982 [0.953, 1.000].

Known systematic splits (codebook defects, not labeller error): code role: capitalised Examples/Example/Demo directory (Swift): 4 sample-A pairs; of the disagreeing sample-A pairs, explained by these splits: required.all_axes 0/9; all_listed 4/17. Agreement without them: rows `known systematic split = none` above.

Adjudication items: 28 (`adjudication/swift/items.md`).

### Analyzer accuracy against the labels (headline)

Each cell: `site` = site-weighted estimate (weights 1/pi_j; the population of sites, dominated by large repositories) [95% repository-bootstrap interval] · `repo` = per-repository estimand (mean over repositories weighted 1/pi_i) [interval] · `unw` = unweighted share of the sample · n = sites/repositories (top = largest repository's share of the site weights).

| reference | level | precision A (on L∩P1) | recall B | precision B | precision A, no access sites | recall B, no access sites |
|---|---|---|---|---|---|---|
| L1 | P0 | site 0.913 [0.369, 0.991] · repo 0.533 [0.301, 0.900] · unw 0.776 · n=116/36r (top 0.73) | site 0.840 [0.273, 0.996] · repo 0.614 [0.285, 0.993] · unw 0.807 · n=83/23r (top 0.67) | site 0.730 [0.654, 0.877] · repo 0.648 [0.356, 0.930] · unw 0.677 · n=99/25r (top 0.81) | site 0.760 [0.179, 0.994] · repo 0.721 [0.297, 0.984] · unw 0.882 · n=51/31r (top 0.29) | site 0.313 [0.056, 0.996] · repo 0.635 [0.186, 0.999] · unw 0.732 · n=41/17r (top 0.54) |
| L1 | P1 | site 0.876 [0.331, 0.975] · repo 0.515 [0.276, 0.884] · unw 0.725 · n=138/36r (top 0.70) | site 0.834 [0.275, 0.990] · repo 0.732 [0.326, 0.997] · unw 0.831 · n=83/23r (top 0.67) | site 0.987 [0.867, 0.999] · repo 0.789 [0.534, 0.984] · unw 0.852 · n=81/24r (top 0.79) | site 0.707 [0.253, 0.955] · repo 0.503 [0.198, 0.903] · unw 0.773 · n=66/33r (top 0.26) | site 0.301 [0.079, 0.918] · repo 0.624 [0.173, 0.994] · unw 0.732 · n=41/17r (top 0.54) |
| L1 | P2 | site 0.901 [0.396, 0.978] · repo 0.561 [0.322, 0.902] · unw 0.781 · n=128/36r (top 0.72) | site 0.834 [0.275, 0.990] · repo 0.732 [0.326, 0.997] · unw 0.831 · n=83/23r (top 0.67) | site 0.987 [0.867, 0.999] · repo 0.789 [0.534, 0.984] · unw 0.852 · n=81/24r (top 0.79) | site 0.709 [0.255, 0.955] · repo 0.503 [0.198, 0.903] · unw 0.785 · n=65/33r (top 0.26) | site 0.301 [0.079, 0.918] · repo 0.624 [0.173, 0.994] · unw 0.732 · n=41/17r (top 0.54) |
| L1 | P3 | site 0.938 [0.457, 0.996] · repo 0.715 [0.461, 0.962] · unw 0.820 · n=122/36r (top 0.75) | site 0.834 [0.275, 0.990] · repo 0.732 [0.326, 0.997] · unw 0.831 · n=83/23r (top 0.67) | site 0.987 [0.867, 0.999] · repo 0.789 [0.535, 0.984] · unw 0.885 · n=78/24r (top 0.79) | site 0.762 [0.311, 0.994] · repo 0.696 [0.280, 0.965] · unw 0.810 · n=63/33r (top 0.28) | site 0.301 [0.079, 0.918] · repo 0.624 [0.173, 0.994] · unw 0.732 · n=41/17r (top 0.54) |
| L1 | F | site 0.765 [0.506, 0.963] · repo 0.906 [0.702, 0.987] · unw 0.825 · n=40/11r (top 0.27) | site 1.000 [1.000, 1.000] · repo 1.000 [1.000, 1.000] · unw 1.000 · n=14/4r (top 0.80) | site 0.927 [0.370, 0.999] · repo 0.590 [0.078, 0.992] · unw 0.824 · n=17/7r (top 0.74) | site 0.842 [0.471, 1.000] · repo 0.861 [0.535, 1.000] · unw 0.850 · n=20/10r (top 0.34) | site 1.000 [1.000, 1.000] · repo 1.000 [1.000, 1.000] · unw 1.000 · n=11/4r (top 0.88) |
| L2 | P0 | site 0.913 [0.372, 0.992] · repo 0.539 [0.308, 0.912] · unw 0.767 · n=116/36r (top 0.73) | site 0.844 [0.269, 0.996] · repo 0.614 [0.286, 0.994] · unw 0.812 · n=80/23r (top 0.68) | site 0.716 [0.606, 0.841] · repo 0.641 [0.350, 0.922] · unw 0.657 · n=99/25r (top 0.81) | site 0.763 [0.184, 0.998] · repo 0.737 [0.332, 0.996] · unw 0.880 · n=50/30r (top 0.29) | site 0.362 [0.087, 0.996] · repo 0.639 [0.189, 0.999] · unw 0.744 · n=43/17r (top 0.50) |
| L2 | P1 | site 0.877 [0.331, 0.975] · repo 0.521 [0.286, 0.898] · unw 0.717 · n=138/36r (top 0.70) | site 0.846 [0.261, 0.992] · repo 0.733 [0.329, 0.998] · unw 0.850 · n=80/23r (top 0.68) | site 0.978 [0.775, 0.999] · repo 0.783 [0.520, 0.979] · unw 0.840 · n=81/24r (top 0.79) | site 0.709 [0.258, 0.962] · repo 0.519 [0.211, 0.926] · unw 0.769 · n=65/33r (top 0.26) | site 0.350 [0.086, 0.918] · repo 0.626 [0.176, 0.995] · unw 0.744 · n=43/17r (top 0.50) |
| L2 | P2 | site 0.902 [0.398, 0.978] · repo 0.570 [0.329, 0.915] · unw 0.773 · n=128/36r (top 0.72) | site 0.846 [0.261, 0.992] · repo 0.733 [0.329, 0.998] · unw 0.850 · n=80/23r (top 0.68) | site 0.978 [0.775, 0.999] · repo 0.783 [0.520, 0.979] · unw 0.840 · n=81/24r (top 0.79) | site 0.711 [0.258, 0.962] · repo 0.519 [0.211, 0.926] · unw 0.781 · n=64/33r (top 0.26) | site 0.350 [0.086, 0.918] · repo 0.626 [0.176, 0.995] · unw 0.744 · n=43/17r (top 0.50) |
| L2 | P3 | site 0.939 [0.465, 0.996] · repo 0.723 [0.472, 0.969] · unw 0.811 · n=122/36r (top 0.75) | site 0.846 [0.261, 0.992] · repo 0.733 [0.329, 0.998] · unw 0.850 · n=80/23r (top 0.68) | site 0.978 [0.775, 0.999] · repo 0.783 [0.521, 0.980] · unw 0.872 · n=78/24r (top 0.79) | site 0.765 [0.316, 0.997] · repo 0.712 [0.303, 0.974] · unw 0.806 · n=62/33r (top 0.28) | site 0.350 [0.086, 0.918] · repo 0.626 [0.176, 0.995] · unw 0.744 · n=43/17r (top 0.50) |
| L2 | F | site 0.840 [0.671, 0.978] · repo 0.968 [0.883, 0.996] · unw 0.875 · n=40/11r (top 0.27) | site 1.000 [1.000, 1.000] · repo 1.000 [1.000, 1.000] · unw 1.000 · n=14/4r (top 0.80) | site 0.927 [0.370, 0.999] · repo 0.590 [0.078, 0.992] · unw 0.824 · n=17/7r (top 0.74) | site 0.996 [0.981, 1.000] · repo 0.989 [0.931, 1.000] · unw 0.950 · n=20/10r (top 0.34) | site 1.000 [1.000, 1.000] · repo 1.000 [1.000, 1.000] · unw 1.000 · n=11/4r (top 0.88) |
| ADJ | P0 | site 0.913 [0.372, 0.992] · repo 0.541 [0.308, 0.914] · unw 0.784 · n=116/36r (top 0.73) | site 0.840 [0.273, 0.996] · repo 0.614 [0.285, 0.993] · unw 0.807 · n=83/23r (top 0.67) | site 0.730 [0.654, 0.877] · repo 0.648 [0.356, 0.930] · unw 0.677 · n=99/25r (top 0.81) | site 0.763 [0.181, 0.998] · repo 0.740 [0.329, 0.998] · unw 0.902 · n=51/31r (top 0.29) | site 0.313 [0.056, 0.996] · repo 0.635 [0.186, 0.999] · unw 0.732 · n=41/17r (top 0.54) |
| ADJ | P1 | site 0.877 [0.331, 0.975] · repo 0.523 [0.287, 0.902] · unw 0.732 · n=138/36r (top 0.70) | site 0.834 [0.275, 0.990] · repo 0.732 [0.326, 0.997] · unw 0.831 · n=83/23r (top 0.67) | site 0.987 [0.867, 0.999] · repo 0.789 [0.534, 0.984] · unw 0.852 · n=81/24r (top 0.79) | site 0.709 [0.258, 0.962] · repo 0.521 [0.211, 0.931] · unw 0.788 · n=66/33r (top 0.26) | site 0.301 [0.079, 0.918] · repo 0.624 [0.173, 0.994] · unw 0.732 · n=41/17r (top 0.54) |
| ADJ | P2 | site 0.902 [0.398, 0.978] · repo 0.572 [0.329, 0.917] · unw 0.789 · n=128/36r (top 0.72) | site 0.834 [0.275, 0.990] · repo 0.732 [0.326, 0.997] · unw 0.831 · n=83/23r (top 0.67) | site 0.987 [0.867, 0.999] · repo 0.789 [0.534, 0.984] · unw 0.852 · n=81/24r (top 0.79) | site 0.711 [0.258, 0.962] · repo 0.521 [0.211, 0.931] · unw 0.800 · n=65/33r (top 0.26) | site 0.301 [0.079, 0.918] · repo 0.624 [0.173, 0.994] · unw 0.732 · n=41/17r (top 0.54) |
| ADJ | P3 | site 0.939 [0.465, 0.996] · repo 0.725 [0.474, 0.973] · unw 0.828 · n=122/36r (top 0.75) | site 0.834 [0.275, 0.990] · repo 0.732 [0.326, 0.997] · unw 0.831 · n=83/23r (top 0.67) | site 0.987 [0.867, 0.999] · repo 0.789 [0.535, 0.984] · unw 0.885 · n=78/24r (top 0.79) | site 0.765 [0.316, 0.997] · repo 0.714 [0.303, 0.977] · unw 0.825 · n=63/33r (top 0.28) | site 0.301 [0.079, 0.918] · repo 0.624 [0.173, 0.994] · unw 0.732 · n=41/17r (top 0.54) |
| ADJ | F | site 0.840 [0.671, 0.978] · repo 0.968 [0.883, 0.996] · unw 0.875 · n=40/11r (top 0.27) | site 1.000 [1.000, 1.000] · repo 1.000 [1.000, 1.000] · unw 1.000 · n=14/4r (top 0.80) | site 0.927 [0.370, 0.999] · repo 0.590 [0.078, 0.992] · unw 0.824 · n=17/7r (top 0.74) | site 0.996 [0.981, 1.000] · repo 0.989 [0.931, 1.000] · unw 0.950 · n=20/10r (top 0.34) | site 1.000 [1.000, 1.000] · repo 1.000 [1.000, 1.000] · unw 1.000 · n=11/4r (top 0.88) |

| reference | level | needed class | required core axes | op sequence |
|---|---|---|---|---|
| L1 | P0 | site 0.585 [0.174, 0.826] · repo 0.661 [0.342, 0.921] · unw 0.656 · n=90/34r (top 0.80) | site 0.583 [0.138, 0.822] · repo 0.650 [0.323, 0.906] · unw 0.567 · n=90/34r (top 0.80) | site 0.599 [0.334, 0.947] · repo 0.703 [0.348, 0.939] · unw 0.778 · n=90/34r (top 0.80) |
| L1 | P1 | site 0.711 [0.660, 0.938] · repo 0.689 [0.393, 0.959] · unw 0.810 · n=100/35r (top 0.80) | site 0.704 [0.598, 0.895] · repo 0.674 [0.375, 0.923] · unw 0.710 · n=100/35r (top 0.80) | site 0.675 [0.358, 0.937] · repo 0.714 [0.404, 0.949] · unw 0.820 · n=100/35r (top 0.80) |
| L1 | P2 | site 0.711 [0.660, 0.938] · repo 0.689 [0.393, 0.959] · unw 0.810 · n=100/35r (top 0.80) | site 0.704 [0.598, 0.895] · repo 0.674 [0.375, 0.923] · unw 0.710 · n=100/35r (top 0.80) | site 0.675 [0.358, 0.937] · repo 0.714 [0.404, 0.949] · unw 0.820 · n=100/35r (top 0.80) |
| L1 | P3 | site 0.711 [0.660, 0.938] · repo 0.689 [0.393, 0.959] · unw 0.810 · n=100/35r (top 0.80) | site 0.704 [0.598, 0.895] · repo 0.674 [0.375, 0.923] · unw 0.710 · n=100/35r (top 0.80) | site 0.675 [0.358, 0.937] · repo 0.714 [0.404, 0.949] · unw 0.820 · n=100/35r (top 0.80) |
| L1 | F | site 0.600 [0.286, 0.956] · repo 0.629 [0.204, 0.956] · unw 0.727 · n=33/11r (top 0.35) | site 0.447 [0.219, 0.856] · repo 0.612 [0.188, 0.935] · unw 0.667 · n=33/11r (top 0.35) | site 0.733 [0.556, 0.955] · repo 0.657 [0.214, 0.990] · unw 0.788 · n=33/11r (top 0.35) |
| L2 | P0 | site 0.585 [0.171, 0.837] · repo 0.654 [0.351, 0.921] · unw 0.652 · n=89/33r (top 0.80) | site 0.583 [0.160, 0.819] · repo 0.644 [0.333, 0.905] · unw 0.551 · n=89/33r (top 0.80) | site 0.600 [0.321, 0.961] · repo 0.700 [0.371, 0.944] · unw 0.787 · n=89/33r (top 0.80) |
| L2 | P1 | site 0.711 [0.662, 0.938] · repo 0.689 [0.393, 0.959] · unw 0.788 · n=99/35r (top 0.80) | site 0.705 [0.600, 0.895] · repo 0.673 [0.374, 0.922] · unw 0.707 · n=99/35r (top 0.80) | site 0.677 [0.371, 0.956] · repo 0.715 [0.405, 0.951] · unw 0.838 · n=99/35r (top 0.80) |
| L2 | P2 | site 0.711 [0.662, 0.938] · repo 0.689 [0.393, 0.959] · unw 0.788 · n=99/35r (top 0.80) | site 0.705 [0.600, 0.895] · repo 0.673 [0.374, 0.922] · unw 0.707 · n=99/35r (top 0.80) | site 0.677 [0.371, 0.956] · repo 0.715 [0.405, 0.951] · unw 0.838 · n=99/35r (top 0.80) |
| L2 | P3 | site 0.711 [0.662, 0.938] · repo 0.689 [0.393, 0.959] · unw 0.788 · n=99/35r (top 0.80) | site 0.705 [0.600, 0.895] · repo 0.673 [0.374, 0.922] · unw 0.707 · n=99/35r (top 0.80) | site 0.677 [0.371, 0.956] · repo 0.715 [0.405, 0.951] · unw 0.838 · n=99/35r (top 0.80) |
| L2 | F | site 0.636 [0.343, 0.965] · repo 0.629 [0.204, 0.956] · unw 0.743 · n=35/11r (top 0.32) | site 0.497 [0.254, 0.882] · repo 0.612 [0.188, 0.935] · unw 0.686 · n=35/11r (top 0.32) | site 0.922 [0.767, 0.991] · repo 0.661 [0.214, 1.000] · unw 0.829 · n=35/11r (top 0.32) |
| ADJ | P0 | site 0.585 [0.182, 0.827] · repo 0.654 [0.337, 0.915] · unw 0.648 · n=91/34r (top 0.80) | site 0.583 [0.165, 0.822] · repo 0.645 [0.331, 0.903] · unw 0.560 · n=91/34r (top 0.80) | site 0.600 [0.337, 0.954] · repo 0.700 [0.345, 0.936] · unw 0.780 · n=91/34r (top 0.80) |
| ADJ | P1 | site 0.711 [0.662, 0.939] · repo 0.689 [0.393, 0.959] · unw 0.812 · n=101/35r (top 0.80) | site 0.705 [0.600, 0.895] · repo 0.674 [0.375, 0.923] · unw 0.713 · n=101/35r (top 0.80) | site 0.677 [0.371, 0.956] · repo 0.715 [0.404, 0.950] · unw 0.832 · n=101/35r (top 0.80) |
| ADJ | P2 | site 0.711 [0.662, 0.939] · repo 0.689 [0.393, 0.959] · unw 0.812 · n=101/35r (top 0.80) | site 0.705 [0.600, 0.895] · repo 0.674 [0.375, 0.923] · unw 0.713 · n=101/35r (top 0.80) | site 0.677 [0.371, 0.956] · repo 0.715 [0.404, 0.950] · unw 0.832 · n=101/35r (top 0.80) |
| ADJ | P3 | site 0.711 [0.662, 0.939] · repo 0.689 [0.393, 0.959] · unw 0.812 · n=101/35r (top 0.80) | site 0.705 [0.600, 0.895] · repo 0.674 [0.375, 0.923] · unw 0.713 · n=101/35r (top 0.80) | site 0.677 [0.371, 0.956] · repo 0.715 [0.404, 0.950] · unw 0.832 · n=101/35r (top 0.80) |
| ADJ | F | site 0.636 [0.343, 0.965] · repo 0.629 [0.204, 0.956] · unw 0.743 · n=35/11r (top 0.32) | site 0.497 [0.254, 0.882] · repo 0.612 [0.188, 0.935] · unw 0.686 · n=35/11r (top 0.32) | site 0.922 [0.767, 0.991] · repo 0.661 [0.214, 1.000] · unw 0.829 · n=35/11r (top 0.32) |

Share of each level's primary-scope detections that P1 also detects (weighted by 1/pi_i; the population that precision A speaks for): F 1.000 (4181/4184); P0 0.604 (35405/55101); P1 1.000 (41774/41774); P2 0.999 (40397/40424); P3 0.999 (39752/39779).

Differential error by build status (permutation over repositories):

| ref | level | outcome | groups | n | statistic | p_value | by_group |
|---|---|---|---|---|---|---|---|
| L1 | P0 | precision_A (hit vs miss) | failed/not attempted/ok | 116 | 0.90 | 0.965 | failed: miss rate 0.000 (n=20); not attempted: miss rate 0.093 (n=58); ok: miss rate 0.162 (n=38) |
| L1 | P0 | needed_class (proxy vs reference) | failed/not attempted/ok | 90 | 8.67 | 0.871 | failed: error 0.091 (n=17); not attempted: error 0.442 (n=41); ok: error 0.476 (n=32) |
| L1 | P1 | precision_A (hit vs miss) | failed/not attempted/ok | 138 | 1.75 | 0.968 | failed: miss rate 0.235 (n=26); not attempted: miss rate 0.112 (n=71); ok: miss rate 0.248 (n=41) |
| L1 | P1 | needed_class (proxy vs reference) | failed/not attempted/ok | 100 | 9.72 | 0.160 | failed: error 0.002 (n=19); not attempted: error 0.312 (n=48); ok: error 0.400 (n=33) |
| L1 | P2 | precision_A (hit vs miss) | failed/not attempted/ok | 128 | 3.00 | 0.939 | failed: miss rate 0.235 (n=26); not attempted: miss rate 0.083 (n=62); ok: miss rate 0.235 (n=40) |
| L1 | P2 | needed_class (proxy vs reference) | failed/not attempted/ok | 100 | 9.72 | 0.160 | failed: error 0.002 (n=19); not attempted: error 0.312 (n=48); ok: error 0.400 (n=33) |
| L1 | P3 | precision_A (hit vs miss) | failed/not attempted/ok | 122 | 1.02 | 0.907 | failed: miss rate 0.005 (n=25); not attempted: miss rate 0.065 (n=58); ok: miss rate 0.217 (n=39) |
| L1 | P3 | needed_class (proxy vs reference) | failed/not attempted/ok | 100 | 9.72 | 0.160 | failed: error 0.002 (n=19); not attempted: error 0.312 (n=48); ok: error 0.400 (n=33) |
| L2 | P0 | precision_A (hit vs miss) | failed/not attempted/ok | 116 | 0.83 | 0.965 | failed: miss rate 0.000 (n=20); not attempted: miss rate 0.093 (n=58); ok: miss rate 0.077 (n=38) |
| L2 | P0 | needed_class (proxy vs reference) | failed/not attempted/ok | 89 | 8.55 | 0.874 | failed: error 0.091 (n=16); not attempted: error 0.442 (n=39); ok: error 0.448 (n=34) |
| L2 | P1 | precision_A (hit vs miss) | failed/not attempted/ok | 138 | 1.59 | 0.969 | failed: miss rate 0.235 (n=26); not attempted: miss rate 0.112 (n=71); ok: miss rate 0.174 (n=41) |
| L2 | P1 | needed_class (proxy vs reference) | failed/not attempted/ok | 99 | 8.43 | 0.206 | failed: error 0.002 (n=18); not attempted: error 0.313 (n=46); ok: error 0.364 (n=35) |
| L2 | P2 | precision_A (hit vs miss) | failed/not attempted/ok | 128 | 2.80 | 0.944 | failed: miss rate 0.235 (n=26); not attempted: miss rate 0.084 (n=62); ok: miss rate 0.160 (n=40) |
| L2 | P2 | needed_class (proxy vs reference) | failed/not attempted/ok | 99 | 8.43 | 0.206 | failed: error 0.002 (n=18); not attempted: error 0.313 (n=46); ok: error 0.364 (n=35) |
| L2 | P3 | precision_A (hit vs miss) | failed/not attempted/ok | 122 | 0.64 | 0.931 | failed: miss rate 0.005 (n=25); not attempted: miss rate 0.065 (n=58); ok: miss rate 0.140 (n=39) |
| L2 | P3 | needed_class (proxy vs reference) | failed/not attempted/ok | 99 | 8.43 | 0.206 | failed: error 0.002 (n=18); not attempted: error 0.313 (n=46); ok: error 0.364 (n=35) |
| ADJ | P0 | precision_A (hit vs miss) | failed/not attempted/ok | 116 | 0.83 | 0.965 | failed: miss rate 0.000 (n=20); not attempted: miss rate 0.093 (n=58); ok: miss rate 0.077 (n=38) |
| ADJ | P0 | needed_class (proxy vs reference) | failed/not attempted/ok | 91 | 8.75 | 0.869 | failed: error 0.091 (n=17); not attempted: error 0.442 (n=40); ok: error 0.448 (n=34) |
| ADJ | P1 | precision_A (hit vs miss) | failed/not attempted/ok | 138 | 1.59 | 0.969 | failed: miss rate 0.235 (n=26); not attempted: miss rate 0.112 (n=71); ok: miss rate 0.174 (n=41) |
| ADJ | P1 | needed_class (proxy vs reference) | failed/not attempted/ok | 101 | 9.28 | 0.182 | failed: error 0.002 (n=19); not attempted: error 0.312 (n=47); ok: error 0.364 (n=35) |
| ADJ | P2 | precision_A (hit vs miss) | failed/not attempted/ok | 128 | 2.80 | 0.944 | failed: miss rate 0.235 (n=26); not attempted: miss rate 0.084 (n=62); ok: miss rate 0.160 (n=40) |
| ADJ | P2 | needed_class (proxy vs reference) | failed/not attempted/ok | 101 | 9.28 | 0.182 | failed: error 0.002 (n=19); not attempted: error 0.312 (n=47); ok: error 0.364 (n=35) |
| ADJ | P3 | precision_A (hit vs miss) | failed/not attempted/ok | 122 | 0.64 | 0.931 | failed: miss rate 0.005 (n=25); not attempted: miss rate 0.065 (n=58); ok: miss rate 0.140 (n=39) |
| ADJ | P3 | needed_class (proxy vs reference) | failed/not attempted/ok | 101 | 9.28 | 0.182 | failed: error 0.002 (n=19); not attempted: error 0.312 (n=47); ok: error 0.364 (n=35) |

Subgroups (build status, frame domain), all core fields and confusion matrices: `out/swift/accuracy_detection.csv`, `accuracy_fields.csv`, `confusion.csv`.

### Access sites and literal indices (unit-definition question)

| source | sites | access sites | access share | literal index | end-relative | other subscript | method (no subscript) | literal share of access | weighted (1/pi_i) |
|---|---|---|---|---|---|---|---|---|---|
| labels L1 (all labelled sites) | 177 | 88 | 0.497 | 12 |  | 10 | 66 | 0.136 | n/a |
| labels L2 (all labelled sites) | 172 | 83 | 0.483 | 12 |  | 10 | 61 | 0.145 | n/a |
| P1 records (primary scope, all eligible units) | 41774 | 22596 | 0.541 | 4408 | 1 | 7502 | 10685 | 0.195 | 0.246 |

### Proxy versus full (11 units where F built)

| level | scope | units | F_sites | level_sites | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|---|
| P0 | all | 11 | 4478 | 5284 | 3517 | 61 | 0.666 [0.501, 0.716] | 0.785 [0.681, 0.877] |
| P0 | primary | 11 | 3699 | 4245 | 2849 | 59 | 0.671 [0.554, 0.703] | 0.770 [0.645, 0.877] |
| P1 | all | 11 | 4478 | 4838 | 4475 | 0 | 0.925 [0.903, 0.981] | 0.999 [0.999, 1.000] |
| P1 | primary | 11 | 3699 | 3990 | 3696 | 0 | 0.926 [0.906, 0.979] | 0.999 [0.999, 1.000] |
| P2 | all | 11 | 4478 | 4631 | 4478 | 0 | 0.967 [0.949, 1.000] | 1.000 [1.000, 1.000] |
| P2 | primary | 11 | 3699 | 3852 | 3699 | 0 | 0.960 [0.944, 1.000] | 1.000 [1.000, 1.000] |
| P3 | all | 11 | 4478 | 4591 | 4455 | 0 | 0.970 [0.954, 1.000] | 0.995 [0.990, 0.999] |
| P3 | primary | 11 | 3699 | 3833 | 3697 | 0 | 0.965 [0.949, 1.000] | 0.999 [0.998, 1.000] |

| level | field | n | raw | kappa | test_unknown_share |
|---|---|---|---|---|---|
| P0 | kind_family | 3517 | 0.977 | 0.96 | 0.000 |
| P0 | stages.ops | 3517 | 0.902 | 0.89 | 0.001 |
| P0 | sources.structure.class | 3517 | 0.368 | 0.00 | 0.906 |
| P0 | needed_class | 3517 | 0.788 | 0.59 | 0.105 |
| P1 | kind_family | 4475 | 0.996 | 0.99 | 0.000 |
| P1 | stages.ops | 4475 | 0.993 | 0.99 | 0.001 |
| P1 | sources.structure.class | 4833 | 0.414 | 0.00 | 0.978 |
| P1 | needed_class | 4475 | 0.979 | 0.96 | 0.005 |
| P2 | kind_family | 4478 | 0.997 | 0.99 | 0.000 |
| P2 | stages.ops | 4478 | 0.995 | 0.99 | 0.001 |
| P2 | sources.structure.class | 4946 | 0.745 | 0.59 | 0.660 |
| P2 | needed_class | 4478 | 0.994 | 0.99 | 0.004 |
| P3 | kind_family | 4455 | 0.998 | 1.00 | 0.000 |
| P3 | stages.ops | 4455 | 0.997 | 1.00 | 0.000 |
| P3 | sources.structure.class | 4923 | 0.796 | 0.67 | 0.525 |
| P3 | needed_class | 4455 | 0.996 | 0.99 | 0.002 |

