## Pairwise comparison: test `rust-analyzer-ladder` (P0) against reference `rust-analyzer-ladder` (P1)

Repositories compared: 5; only in reference: 0; only in test: 0; commit conflicts: 0.

### Detection (schema.md 2.3)

`primary` drops records whose own context is not `src`, or is vendored or generated.

| Scope | Family | ref | test | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|
| all | (all) | 1868 | 2327 | 1550 | 24 | 0.666 | 0.830 |
| all | access | 834 | 998 | 722 | 9 | 0.712 | 0.866 |
| all | library | 694 | 757 | 488 | 15 | 0.659 | 0.703 |
| all | loop | 340 | 565 | 340 | 0 | 0.602 | 1.000 |
| all | recursion | 0 | 7 | 0 | 0 | 0.000 | n/a |
| primary | (all) | 1600 | 1967 | 1334 | 23 | 0.678 | 0.834 |
| primary | access | 685 | 816 | 585 | 9 | 0.711 | 0.854 |
| primary | library | 607 | 660 | 441 | 14 | 0.676 | 0.727 |
| primary | loop | 308 | 484 | 308 | 0 | 0.636 | 1.000 |
| primary | recursion | 0 | 7 | 0 | 0 | 0.000 | n/a |

### Field agreement over 1550 exact matches (scope `all`)

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `kind` | 1550 | 1550 | 0.744 | 0.953 | 0.643 | 0.710 | 0.000 | 0.219 |
| `kind_family` | 1550 | 1550 | 0.981 | 0.981 | 0.971 | 0.973 | 0.000 | 0.000 |
| `stages.ops` | 1550 | 1550 | 0.891 | 0.897 | 0.879 | 0.890 | 0.026 | 0.017 |
| `stages.forms` | 1550 | 1550 | 0.823 | 0.860 | 0.718 | 0.821 | 0.063 | 0.017 |
| `terminal_op` | 1550 | 1550 | 0.975 | 0.984 | 0.972 | 0.975 | 0.026 | 0.017 |
| `uses` | 1550 | 1550 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `consumption.mode` | 1550 | 1550 | 0.457 | 0.985 | 0.388 | 0.400 | 0.044 | 0.580 |
| `consumption.into` | 1550 | 1550 | 0.947 | 1.000 | 0.000 | 0.944 | 0.053 | 0.000 |
| `early_exit` | 1550 | 1550 | 0.764 | 0.990 | 0.512 | 0.720 | 0.026 | 0.238 |
| `mutation` | 1550 | 1550 | 0.773 | 0.987 | 0.598 | 0.745 | 0.037 | 0.238 |
| `execution` | 1550 | 1550 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `escapes` | 1550 | 1550 | 0.000 | n/a | 0.000 | -0.363 | 0.000 | 1.000 |
| `escape_kinds` | 1550 | 1550 | 0.930 | 0.930 | 0.000 | 0.929 | 0.000 | 0.000 |
| `idiom` | 1550 | 1550 | 0.781 | 1.000 | 0.060 | 0.773 | 0.000 | 0.219 |
| `nest_depth` | 1550 | 1550 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `joint` | 1550 | 1550 | 0.997 | 0.997 | 0.000 | 0.997 | 0.000 | 0.000 |
| `retraversal_group` | 1550 | 1550 | 0.811 | 0.811 | 0.000 | 0.772 | 0.000 | 0.000 |
| `needed_class` | 1550 | 1550 | 0.629 | 0.808 | 0.359 | 0.569 | 0.028 | 0.238 |
| `sources.count` | 1550 | 1550 | 0.906 | 0.906 | 0.000 | 0.904 | 0.000 | 0.000 |
| `context.code_role` | 1550 | 1550 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.macro` | 1550 | 1550 | 0.991 | 0.991 | 0.909 | 0.990 | 0.000 | 0.000 |
| `context.vendored` | 1550 | 1550 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generated` | 1550 | 1550 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.header` | 1550 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.text_op` | 1550 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 1550 | 1550 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generic.dynamic` | 1550 | 1550 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.role` | 1715 | 1550 | 0.769 | 0.985 | 0.549 | 0.724 | 0.000 | 0.198 |
| `sources.structure.class` | 1715 | 1550 | 1.000 | n/a | n/a | n/a | 1.000 | 0.904 |
| `sources.structure.element_unit` | 1715 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 1715 | 0 | n/a | n/a | n/a | n/a | 0.002 | 0.000 |
| `sources.provided.passes` | 1715 | 1550 | 1.000 | n/a | n/a | n/a | 1.000 | 0.904 |
| `sources.provided.direction` | 1715 | 1550 | 1.000 | n/a | n/a | n/a | 1.000 | 0.904 |
| `sources.provided.access` | 1715 | 1550 | 1.000 | n/a | n/a | n/a | 1.000 | 0.904 |
| `sources.provided.size` | 1715 | 1550 | 1.000 | n/a | n/a | n/a | 1.000 | 0.904 |
| `sources.provided.position` | 1715 | 1550 | 1.000 | n/a | n/a | n/a | 1.000 | 0.904 |
| `sources.provided.stability` | 1715 | 1550 | 1.000 | n/a | n/a | n/a | 1.000 | 0.904 |
| `sources.provided.mutation` | 1715 | 1550 | 1.000 | n/a | n/a | n/a | 1.000 | 0.904 |
| `sources.provided.element` | 1715 | 1550 | 1.000 | n/a | n/a | n/a | 1.000 | 0.904 |
| `sources.provided.order` | 1715 | 1550 | 1.000 | n/a | n/a | n/a | 1.000 | 0.904 |
| `sources.required.passes` | 1715 | 1550 | 0.639 | 0.824 | 0.099 | 0.587 | 0.024 | 0.215 |
| `sources.required.direction` | 1715 | 1550 | 0.770 | 0.998 | 0.179 | 0.749 | 0.024 | 0.215 |
| `sources.required.access` | 1715 | 1550 | 0.757 | 0.978 | 0.450 | 0.692 | 0.026 | 0.215 |
| `sources.required.size` | 1715 | 1550 | 0.697 | 0.934 | 0.476 | 0.626 | 0.048 | 0.215 |
| `sources.required.position` | 1715 | 1550 | 0.771 | 0.999 | 0.093 | 0.741 | 0.024 | 0.215 |
| `sources.required.stability` | 1715 | 1550 | 0.772 | 1.000 | 0.093 | 0.704 | 0.024 | 0.215 |
| `sources.required.mutation` | 1715 | 1550 | 0.772 | 0.986 | 0.575 | 0.746 | 0.034 | 0.215 |
| `sources.required.element` | 1715 | 1550 | 0.772 | 1.000 | 0.118 | 0.741 | 0.024 | 0.215 |
| `sources.required.order` | 1715 | 1550 | 0.729 | 0.945 | 0.519 | 0.628 | 0.024 | 0.216 |
| `sources.used.passes` | 1715 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.direction` | 1715 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.access` | 1715 | 0 | n/a | n/a | n/a | n/a | 0.002 | 0.000 |
| `sources.used.size` | 1715 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.position` | 1715 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 1715 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.mutation` | 1715 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.element` | 1715 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.order` | 1715 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.passes` | 1715 | 1550 | 0.770 | 0.998 | 0.126 | 0.739 | 0.024 | 0.215 |
| `sources.required_min.direction` | 1715 | 1550 | 0.772 | 1.000 | 0.093 | 0.704 | 0.024 | 0.215 |
| `sources.required_min.access` | 1715 | 1550 | 0.774 | 1.000 | 0.105 | 0.706 | 0.026 | 0.215 |
| `sources.required_min.size` | 1715 | 1550 | 0.697 | 0.934 | 0.455 | 0.584 | 0.048 | 0.215 |
| `sources.required_min.position` | 1715 | 1550 | 0.771 | 0.999 | 0.093 | 0.741 | 0.024 | 0.215 |
| `sources.required_min.stability` | 1715 | 1550 | 0.772 | 1.000 | 0.093 | 0.704 | 0.024 | 0.215 |
| `sources.required_min.mutation` | 1715 | 1550 | 0.772 | 0.986 | 0.575 | 0.746 | 0.034 | 0.215 |
| `sources.required_min.element` | 1715 | 1550 | 0.772 | 1.000 | 0.118 | 0.741 | 0.024 | 0.215 |
| `sources.required_min.order` | 1715 | 1550 | 0.729 | 0.945 | 0.519 | 0.628 | 0.024 | 0.216 |
| `sources.inner_required.passes` | 1715 | 50 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.direction` | 1715 | 50 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.access` | 1715 | 50 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.size` | 1715 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.inner_required.position` | 1715 | 50 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.stability` | 1715 | 50 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.mutation` | 1715 | 50 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.element` | 1715 | 50 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.order` | 1715 | 50 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.passes` | 1715 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.direction` | 1715 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.access` | 1715 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.size` | 1715 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.position` | 1715 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.stability` | 1715 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.mutation` | 1715 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.element` | 1715 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.order` | 1715 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.passes` | 1715 | 1550 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.direction` | 1715 | 1550 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.access` | 1715 | 1550 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.size` | 1715 | 1550 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.position` | 1715 | 1550 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.stability` | 1715 | 1550 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 1715 | 1550 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.element` | 1715 | 1550 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.order` | 1715 | 1550 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |

### Confusion matrices (rows: reference, columns: test)

**`needed_class`**

| ref \ test | bidirectional | multipass | random | single | unknown |
|---|---|---|---|---|---|
| bidirectional | 22 | 0 | 0 | 0 | 3 |
| multipass | 0 | 8 | 3 | 196 | 74 |
| random | 0 | 0 | 179 | 0 | 10 |
| single | 2 | 0 | 23 | 735 | 251 |
| unknown | 0 | 0 | 0 | 13 | 31 |

**`sources.provided.passes`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 165 | 1550 |

**`sources.provided.direction`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 165 | 1550 |

**`sources.provided.access`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 165 | 1550 |

**`sources.provided.size`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 165 | 1550 |

**`sources.provided.position`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 165 | 1550 |

**`sources.provided.stability`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 165 | 1550 |

**`sources.provided.mutation`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 165 | 1550 |

**`sources.provided.element`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 165 | 1550 |

**`sources.provided.order`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 165 | 1550 |

**`sources.required.passes`**

| ref \ test | (no source) | multi | restartable | single | unknown |
|---|---|---|---|---|---|
| multi | 0 | 9 | 0 | 2 | 0 |
| restartable | 6 | 0 | 0 | 203 | 79 |
| single | 159 | 0 | 0 | 954 | 262 |
| unknown | 0 | 0 | 0 | 13 | 28 |

**`sources.required.direction`**

| ref \ test | (no source) | forward | reverse_only | reverse_step | unknown |
|---|---|---|---|---|---|
| forward | 165 | 1143 | 2 | 0 | 338 |
| reverse_only | 0 | 0 | 22 | 0 | 3 |
| reverse_step | 0 | 0 | 0 | 1 | 0 |
| unknown | 0 | 13 | 0 | 0 | 28 |

**`sources.required.access`**

| ref \ test | (no source) | random | sequential | unknown |
|---|---|---|---|---|
| random | 0 | 179 | 0 | 10 |
| sequential | 165 | 26 | 963 | 328 |
| unknown | 0 | 0 | 13 | 31 |

**`sources.required.size`**

| ref \ test | (no source) | exact | finite | none | unknown |
|---|---|---|---|---|---|
| exact | 0 | 101 | 0 | 0 | 0 |
| finite | 23 | 0 | 124 | 10 | 208 |
| none | 142 | 2 | 62 | 827 | 133 |
| unknown | 0 | 0 | 9 | 46 | 28 |

**`sources.required.position`**

| ref \ test | (no source) | equality | none | unknown |
|---|---|---|---|---|
| equality | 0 | 0 | 1 | 0 |
| none | 165 | 0 | 1167 | 341 |
| unknown | 0 | 0 | 13 | 28 |

**`sources.required.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| none | 165 | 1168 | 341 |
| unknown | 0 | 13 | 28 |

**`sources.required.mutation`**

| ref \ test | (no source) | [] | [append] | [assign] | [structural] | [swap] | unknown |
|---|---|---|---|---|---|---|---|
| [] | 47 | 859 | 3 | 0 | 2 | 0 | 309 |
| [append] | 90 | 7 | 234 | 0 | 0 | 0 | 0 |
| [assign] | 0 | 4 | 0 | 8 | 0 | 0 | 14 |
| [structural] | 28 | 0 | 0 | 0 | 50 | 0 | 1 |
| [swap] | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| unknown | 0 | 12 | 1 | 0 | 0 | 0 | 45 |

**`sources.required.element`**

| ref \ test | (no source) | reference | unknown | value |
|---|---|---|---|---|
| reference | 14 | 0 | 14 | 0 |
| unknown | 0 | 0 | 28 | 13 |
| value | 151 | 0 | 327 | 1168 |

**`sources.required.order`**

| ref \ test | (no source) | none | sequenced | unknown |
|---|---|---|---|---|
| none | 124 | 894 | 42 | 36 |
| sequenced | 41 | 22 | 208 | 307 |
| unknown | 0 | 5 | 8 | 28 |

**`sources.satisfied.passes`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 165 | 1550 |

**`sources.satisfied.direction`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 165 | 1550 |

**`sources.satisfied.access`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 165 | 1550 |

**`sources.satisfied.size`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 165 | 1550 |

**`sources.satisfied.position`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 165 | 1550 |

**`sources.satisfied.stability`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 165 | 1550 |

**`sources.satisfied.mutation`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 165 | 1550 |

**`sources.satisfied.element`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 165 | 1550 |

**`sources.satisfied.order`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 165 | 1550 |

