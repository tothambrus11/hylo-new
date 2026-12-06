# Pairwise comparison of the levels on the pilot repositories

`compare.py pairwise` (schema.md section 2.3) on the records of the four pilot repositories (StructUtils.jl, ResumableFunctions.jl, IQPwn, topo_1D_PhC), all levels re-run on 2026-12-06 with the same front-end and engine code; per-pair details (confusion matrices, kappa, AC1, per-repository figures) are in the `*-vs-*.md` files beside this summary. Test = left level, reference = right level.

## Detection

| test vs ref | precision | recall | exact matches | near matches |
|---|---|---|---|---|
| P0 vs P1 | 0.900 | 0.680 | 1999 | 15 |
| P1 vs P2 | 0.998 | 1.000 | 2933 | 0 |
| P2 vs P3 | 1.000 | 1.000 | 2933 | 0 |
| P3 vs F | 1.000 | 1.000 | 2933 | 0 |
| P0 vs F | 0.897 | 0.679 | 1992 | 15 |
| P1 vs F | 0.998 | 1.000 | 2933 | 0 |
| P2 vs F | 1.000 | 1.000 | 2933 | 0 |

## Field agreement over exact matches (raw agreement over pairs where both are present; in brackets: unknown share of test / reference)

| field | P0 vs P1 | P1 vs P2 | P2 vs P3 | P3 vs F | P0 vs F | P1 vs F | P2 vs F |
|---|---|---|---|---|---|---|---|
| `kind` | 87 % (8/0) | 100 % (0/0) | 100 % (0/0) | 100 % (0/0) | 87 % (8/0) | 100 % (0/0) | 100 % (0/0) |
| `stages.ops` | 71 % (0/0) | 100 % (0/0) | 100 % (0/0) | 100 % (0/0) | 72 % (0/0) | 100 % (0/0) | 100 % (0/0) |
| `consumption.mode` | 17 % (87/4) | 100 % (3/3) | 100 % (3/3) | 100 % (3/3) | 17 % (87/4) | 100 % (3/3) | 100 % (3/3) |
| `escapes` | 0 % (100/0) | 100 % (0/0) | 100 % (0/0) | 100 % (0/0) | 0 % (100/0) | 100 % (0/0) | 100 % (0/0) |
| `needed_class` | 62 % (8/1) | 100 % (0/0) | 100 % (0/0) | 100 % (0/0) | 62 % (8/1) | 100 % (0/0) | 100 % (0/0) |
| `sources.structure.class` | 100 % (84/100) | 93 % (100/93) | 100 % (93/93) | 100 % (93/93) | 90 % (84/90) | 93 % (100/93) | 100 % (93/93) |
| `sources.provided.access` | 100 % (84/100) | 93 % (100/93) | 100 % (93/93) | 100 % (93/93) | 90 % (84/90) | 93 % (100/93) | 100 % (93/93) |
| `sources.provided.passes` | 100 % (84/100) | 93 % (100/93) | 100 % (93/93) | 100 % (93/93) | 90 % (84/90) | 93 % (100/93) | 100 % (93/93) |
| `sources.required.passes` | 59 % (7/0) | 100 % (0/0) | 100 % (0/0) | 100 % (0/0) | 59 % (7/0) | 100 % (0/0) | 100 % (0/0) |
| `sources.required.direction` | 92 % (7/0) | 100 % (0/0) | 100 % (0/0) | 100 % (0/0) | 92 % (7/0) | 100 % (0/0) | 100 % (0/0) |
| `sources.required.access` | 70 % (7/1) | 100 % (0/0) | 100 % (0/0) | 100 % (0/0) | 70 % (7/1) | 100 % (0/0) | 100 % (0/0) |
| `sources.required.size` | 61 % (7/0) | 100 % (0/0) | 100 % (0/0) | 100 % (0/0) | 60 % (7/0) | 100 % (0/0) | 100 % (0/0) |
| `sources.required.order` | 90 % (7/0) | 100 % (0/0) | 100 % (0/0) | 100 % (0/0) | 89 % (7/0) | 100 % (0/0) | 100 % (0/0) |
| `context.generic.in_generic_definition` | 89 % (0/0) | 99 % (0/0) | 100 % (0/0) | 100 % (0/0) | 88 % (0/0) | 99 % (0/0) | 100 % (0/0) |
