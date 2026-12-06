## swift

- L1: parts part1 (98 labels, 105 answers), part2 (85 labels, 105 answers); tasks missing: A 0 of 138, B 0 of 72; sample-A site matches {'exact': 100, 'line': 3, 'relocated': 1}; anchor-differs notes: 2 labels, 1 answers; same site in both parts: 6 (5 identical on all compared fields); data fixes: {"label commit missing or 'unknown' (filled from units-status)": 8}.
- L2: parts part1 (95 labels, 105 answers), part2 (83 labels, 105 answers); tasks missing: A 0 of 138, B 0 of 72; sample-A site matches {'exact': 99, 'line': 2, 'relocated': 1}; anchor-differs notes: 3 labels, 1 answers; same site in both parts: 6 (5 identical on all compared fields); data fixes: {"label commit missing or 'unknown' (filled from units-status)": 8}.

### Labeller agreement, sample A

Site versus no site over 138 tasks answered by both: raw 0.986 [0.962, 1.000], kappa 0.962 [0.903, 1.000], AC1 0.977 [0.939, 1.000]; confusion (rows L1, columns L2) {"site": {"site": 102.0, "nosite": 2.0}, "nosite": {"nosite": 34.0}}.

| field | n | repos | raw agreement [95% CI] | kappa | AC1 | corpus L1 vs L2 (agreement-v1.md) |
|---|---|---|---|---|---|---|
| `anchor` | 102 | 35 | 0.971 [0.928, 0.998] | 0.00 [0.00, 0.00] | 0.97 [0.92, 1.00] | – |
| `kind_family` | 102 | 35 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | – |
| `kind` | 102 | 35 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | – |
| `stages.ops` | 102 | 35 | 0.980 [0.954, 1.000] | 0.98 [0.95, 1.00] | 0.98 [0.95, 1.00] | – |
| `sources.count` | 102 | 35 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | – |
| `sources.role` | 115 | 35 | 0.983 [0.953, 1.000] | 0.93 [0.81, 1.00] | 0.98 [0.94, 1.00] | – |
| `sources.structure.class` | 115 | 35 | 0.983 [0.963, 1.000] | 0.96 [0.92, 1.00] | 0.98 [0.96, 1.00] | – |
| `sources.required.passes` | 115 | 35 | 0.957 [0.924, 0.992] | 0.88 [0.82, 0.98] | 0.95 [0.90, 0.99] | – |
| `sources.required.direction` | 115 | 35 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | – |
| `sources.required.access` | 115 | 35 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | – |
| `sources.required.size` | 115 | 35 | 0.991 [0.973, 1.000] | 0.98 [0.95, 1.00] | 0.99 [0.96, 1.00] | – |
| `sources.required.position` | 115 | 35 | 0.991 [0.972, 1.000] | 0.80 [0.65, 1.00] | 0.99 [0.97, 1.00] | – |
| `sources.required.stability` | 115 | 35 | 1.000 [1.000, 1.000] | n/a | n/a | – |
| `sources.required.mutation` | 115 | 35 | 0.991 [0.975, 1.000] | 0.96 [0.87, 1.00] | 0.99 [0.97, 1.00] | – |
| `sources.required.element` | 115 | 35 | 1.000 [1.000, 1.000] | n/a | n/a | – |
| `sources.required.order` | 115 | 35 | 0.965 [0.912, 0.991] | 0.93 [0.82, 0.98] | 0.93 [0.82, 0.98] | – |
| `required.all_axes` | 102 | 35 | 0.912 [0.845, 0.961] | 0.00 [0.00, 0.00] | 0.90 [0.82, 0.96] | – |
| `needed_class` | 102 | 35 | 0.961 [0.931, 0.991] | 0.94 [0.89, 0.99] | 0.95 [0.91, 0.99] | – |
| `consumption.mode` | 102 | 35 | 0.990 [0.971, 1.000] | 0.98 [0.94, 1.00] | 0.99 [0.97, 1.00] | – |
| `early_exit` | 102 | 35 | 1.000 [1.000, 1.000] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | – |
| `mutation` | 102 | 35 | 0.990 [0.972, 1.000] | 0.96 [0.86, 1.00] | 0.99 [0.97, 1.00] | – |
| `escapes` | 102 | 35 | 1.000 [1.000, 1.000] | n/a | n/a | – |
| `context.code_role` | 102 | 35 | 0.961 [0.910, 0.990] | 0.91 [0.81, 0.98] | 0.95 [0.89, 0.99] | – |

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

72 regions answered by both (28 with a site from either; 70 with identical site sets). Sites: L1 83, L2 80; exact matches 80, near matches 0, only L1 3, only L2 0; Dice 0.982 [0.951, 1.000].

Known systematic splits (codebook defects, not labeller error): code role: capitalised Examples/Example/Demo directory (Swift): 4 sample-A pairs. Agreement without them: rows `known systematic split = none` above.

Adjudication items: 28 (`adjudication/swift/items.md`).

### Analyzer accuracy against the labels (headline)

| reference | level | precision A (on L∩P1) | recall B | precision B | needed class | required core axes | op sequence |
|---|---|---|---|---|---|---|---|
| L1 | P0 | 0.913 [0.473, 0.981] (n=116) | 0.840 [0.242, 1.000] (n=83) | 0.730 [0.642, 0.879] (n=99) | 0.585 [0.263, 0.843] (n=90) | 0.583 [0.209, 0.837] (n=90) | 0.599 [0.299, 0.926] (n=90) |
| L1 | P1 | 0.876 [0.458, 0.962] (n=138) | 0.834 [0.259, 0.988] (n=83) | 0.987 [0.869, 1.000] (n=81) | 0.711 [0.674, 0.960] (n=100) | 0.704 [0.615, 0.855] (n=100) | 0.675 [0.541, 0.914] (n=100) |
| L1 | P2 | 0.901 [0.534, 0.973] (n=128) | 0.834 [0.259, 0.988] (n=83) | 0.987 [0.869, 1.000] (n=81) | 0.711 [0.674, 0.960] (n=100) | 0.704 [0.615, 0.855] (n=100) | 0.675 [0.541, 0.914] (n=100) |
| L1 | P3 | 0.938 [0.564, 0.992] (n=122) | 0.834 [0.259, 0.988] (n=83) | 0.987 [0.869, 1.000] (n=78) | 0.711 [0.674, 0.960] (n=100) | 0.704 [0.615, 0.855] (n=100) | 0.675 [0.541, 0.914] (n=100) |
| L1 | F | 0.765 [0.500, 0.952] (n=40) | 1.000 [1.000, 1.000] (n=14) | 0.927 [0.435, 0.990] (n=17) | 0.600 [0.263, 0.961] (n=33) | 0.447 [0.169, 0.820] (n=33) | 0.733 [0.525, 0.969] (n=33) |
| L2 | P0 | 0.913 [0.476, 0.982] (n=116) | 0.844 [0.246, 1.000] (n=80) | 0.716 [0.625, 0.848] (n=99) | 0.585 [0.174, 0.842] (n=89) | 0.583 [0.161, 0.836] (n=89) | 0.600 [0.272, 0.950] (n=89) |
| L2 | P1 | 0.877 [0.462, 0.964] (n=138) | 0.846 [0.264, 0.992] (n=80) | 0.978 [0.764, 1.000] (n=81) | 0.711 [0.675, 0.959] (n=99) | 0.705 [0.615, 0.854] (n=99) | 0.677 [0.546, 0.921] (n=99) |
| L2 | P2 | 0.902 [0.540, 0.973] (n=128) | 0.846 [0.264, 0.992] (n=80) | 0.978 [0.764, 1.000] (n=81) | 0.711 [0.675, 0.959] (n=99) | 0.705 [0.615, 0.854] (n=99) | 0.677 [0.546, 0.921] (n=99) |
| L2 | P3 | 0.939 [0.568, 0.993] (n=122) | 0.846 [0.264, 0.992] (n=80) | 0.978 [0.764, 1.000] (n=78) | 0.711 [0.675, 0.959] (n=99) | 0.705 [0.615, 0.854] (n=99) | 0.677 [0.546, 0.921] (n=99) |
| L2 | F | 0.840 [0.669, 0.975] (n=40) | 1.000 [1.000, 1.000] (n=14) | 0.927 [0.435, 0.990] (n=17) | 0.636 [0.413, 0.971] (n=35) | 0.497 [0.304, 0.838] (n=35) | 0.922 [0.773, 0.991] (n=35) |

Share of each level's primary-scope detections that P1 also detects (weighted by 1/pi_i; the population that precision A speaks for): F 1.000 (4181/4184); P0 0.604 (35405/55101); P1 1.000 (41774/41774); P2 0.999 (40397/40424); P3 0.999 (39752/39779).

Differential error by build status (permutation over repositories):

| ref | level | outcome | groups | n | statistic | p_value | by_group |
|---|---|---|---|---|---|---|---|
| L1 | P0 | precision_A (hit vs miss) | failed/not attempted/ok | 116 | 221832.34 | 0.940 | failed: miss rate 1.000 (n=20); not attempted: miss rate 1.000 (n=58); ok: miss rate 1.000 (n=38) |
| L1 | P0 | needed_class (proxy vs reference) | failed/not attempted/ok | 90 | 2519826.42 | 0.800 | failed: error 0.091 (n=17); not attempted: error 0.442 (n=41); ok: error 0.476 (n=32) |
| L1 | P1 | precision_A (hit vs miss) | failed/not attempted/ok | 138 | 380470.43 | 1.000 | failed: miss rate 1.000 (n=26); not attempted: miss rate 1.000 (n=71); ok: miss rate 1.000 (n=41) |
| L1 | P1 | needed_class (proxy vs reference) | failed/not attempted/ok | 100 | 2552746.18 | 0.140 | failed: error 0.002 (n=19); not attempted: error 0.312 (n=48); ok: error 0.400 (n=33) |
| L1 | P2 | precision_A (hit vs miss) | failed/not attempted/ok | 128 | 682875.38 | 0.980 | failed: miss rate 1.000 (n=26); not attempted: miss rate 1.000 (n=62); ok: miss rate 1.000 (n=40) |
| L1 | P2 | needed_class (proxy vs reference) | failed/not attempted/ok | 100 | 2552746.18 | 0.140 | failed: error 0.002 (n=19); not attempted: error 0.312 (n=48); ok: error 0.400 (n=33) |
| L1 | P3 | precision_A (hit vs miss) | failed/not attempted/ok | 122 | 233146.04 | 0.900 | failed: miss rate 1.000 (n=25); not attempted: miss rate 1.000 (n=58); ok: miss rate 1.000 (n=39) |
| L1 | P3 | needed_class (proxy vs reference) | failed/not attempted/ok | 100 | 2552746.18 | 0.140 | failed: error 0.002 (n=19); not attempted: error 0.312 (n=48); ok: error 0.400 (n=33) |
| L2 | P0 | precision_A (hit vs miss) | failed/not attempted/ok | 116 | 205740.95 | 0.940 | failed: miss rate 1.000 (n=20); not attempted: miss rate 1.000 (n=58); ok: miss rate 1.000 (n=38) |
| L2 | P0 | needed_class (proxy vs reference) | failed/not attempted/ok | 89 | 2513205.70 | 0.800 | failed: error 0.091 (n=16); not attempted: error 0.442 (n=39); ok: error 0.448 (n=34) |
| L2 | P1 | precision_A (hit vs miss) | failed/not attempted/ok | 138 | 346104.95 | 1.000 | failed: miss rate 1.000 (n=26); not attempted: miss rate 1.000 (n=71); ok: miss rate 1.000 (n=41) |
| L2 | P1 | needed_class (proxy vs reference) | failed/not attempted/ok | 99 | 2237609.41 | 0.220 | failed: error 0.002 (n=18); not attempted: error 0.313 (n=46); ok: error 0.364 (n=35) |
| L2 | P2 | precision_A (hit vs miss) | failed/not attempted/ok | 128 | 636789.63 | 0.980 | failed: miss rate 1.000 (n=26); not attempted: miss rate 1.000 (n=62); ok: miss rate 1.000 (n=40) |
| L2 | P2 | needed_class (proxy vs reference) | failed/not attempted/ok | 99 | 2237609.41 | 0.220 | failed: error 0.002 (n=18); not attempted: error 0.313 (n=46); ok: error 0.364 (n=35) |
| L2 | P3 | precision_A (hit vs miss) | failed/not attempted/ok | 122 | 147148.92 | 0.940 | failed: miss rate 1.000 (n=25); not attempted: miss rate 1.000 (n=58); ok: miss rate 1.000 (n=39) |
| L2 | P3 | needed_class (proxy vs reference) | failed/not attempted/ok | 99 | 2237609.41 | 0.220 | failed: error 0.002 (n=18); not attempted: error 0.313 (n=46); ok: error 0.364 (n=35) |

Subgroups (build status, frame domain), all core fields and confusion matrices: `out/swift/accuracy_detection.csv`, `accuracy_fields.csv`, `confusion.csv`.

### Access sites and literal indices (unit-definition question)

| source | sites | access sites | access share | literal index | end-relative | other subscript | method (no subscript) | literal share of access | weighted (1/pi_i) |
|---|---|---|---|---|---|---|---|---|---|
| labels L1 (all labelled sites) | 177 | 88 | 0.497 | 12 |  | 10 | 66 | 0.136 | n/a |
| labels L2 (all labelled sites) | 172 | 83 | 0.483 | 12 |  | 10 | 61 | 0.145 | n/a |
| P1 records (primary scope, all eligible units) | 41774 | 22596 | 0.541 | 4408 | 1 | 7502 | 10685 | 0.195 | 0.246 |

