## Pairwise comparison: test `rust-analyzer-ladder` (P3) against reference `rust-analyzer-ladder` (F)

Repositories compared: 5; only in reference: 0; only in test: 0; commit conflicts: 0.

### Detection (schema.md 2.3)

`primary` drops records whose own context is not `src`, or is vendored or generated.

| Scope | Family | ref | test | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|
| all | (all) | 1603 | 1718 | 1602 | 0 | 0.932 | 0.999 |
| all | access | 723 | 728 | 722 | 0 | 0.992 | 0.999 |
| all | library | 537 | 647 | 537 | 0 | 0.830 | 1.000 |
| all | loop | 343 | 343 | 343 | 0 | 1.000 | 1.000 |
| primary | (all) | 1361 | 1469 | 1360 | 0 | 0.926 | 0.999 |
| primary | access | 588 | 591 | 587 | 0 | 0.995 | 0.998 |
| primary | library | 464 | 569 | 464 | 0 | 0.814 | 1.000 |
| primary | loop | 309 | 309 | 309 | 0 | 1.000 | 1.000 |

### Field agreement over 1602 exact matches (scope `all`)

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `kind` | 1602 | 1602 | 0.999 | 0.999 | 0.998 | 0.999 | 0.000 | 0.000 |
| `kind_family` | 1602 | 1602 | 0.999 | 0.999 | 0.998 | 0.998 | 0.000 | 0.000 |
| `stages.ops` | 1602 | 1602 | 0.994 | 0.994 | 0.994 | 0.994 | 0.001 | 0.001 |
| `stages.forms` | 1602 | 1602 | 0.996 | 0.995 | 0.993 | 0.995 | 0.041 | 0.041 |
| `terminal_op` | 1602 | 1602 | 0.997 | 0.997 | 0.996 | 0.997 | 0.001 | 0.001 |
| `uses` | 1602 | 1602 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `consumption.mode` | 1602 | 1602 | 1.000 | 1.000 | 1.000 | 1.000 | 0.049 | 0.049 |
| `consumption.into` | 1602 | 1602 | 0.993 | 1.000 | 0.960 | 0.993 | 0.024 | 0.031 |
| `early_exit` | 1602 | 1602 | 1.000 | 1.000 | 1.000 | 1.000 | 0.001 | 0.001 |
| `mutation` | 1602 | 1602 | 1.000 | 1.000 | 1.000 | 1.000 | 0.012 | 0.012 |
| `execution` | 1602 | 1602 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `escapes` | 1602 | 1602 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `escape_kinds` | 1602 | 1602 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `idiom` | 1602 | 1602 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `nest_depth` | 1602 | 1602 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `joint` | 1602 | 1602 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `retraversal_group` | 1602 | 1602 | 0.977 | 0.977 | 0.913 | 0.969 | 0.000 | 0.000 |
| `needed_class` | 1602 | 1602 | 0.976 | 0.976 | 0.947 | 0.973 | 0.003 | 0.003 |
| `sources.count` | 1602 | 1602 | 0.990 | 0.990 | 0.958 | 0.989 | 0.000 | 0.000 |
| `context.code_role` | 1602 | 1602 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.macro` | 1602 | 1602 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.vendored` | 1602 | 1602 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generated` | 1602 | 1602 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.header` | 1602 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.text_op` | 1602 | 57 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 1602 | 1602 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.generic.dynamic` | 1602 | 1602 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.role` | 1846 | 1830 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.structure.class` | 1846 | 1830 | 0.955 | 1.000 | 0.932 | 0.951 | 0.129 | 0.176 |
| `sources.structure.element_unit` | 1846 | 236 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 1846 | 6 | 1.000 | 1.000 | 1.000 | 1.000 | 0.002 | 0.002 |
| `sources.provided.passes` | 1846 | 1830 | 0.955 | 1.000 | 0.826 | 0.939 | 0.129 | 0.176 |
| `sources.provided.direction` | 1846 | 1830 | 0.955 | 1.000 | 0.913 | 0.945 | 0.129 | 0.176 |
| `sources.provided.access` | 1846 | 1830 | 0.955 | 1.000 | 0.912 | 0.945 | 0.129 | 0.176 |
| `sources.provided.size` | 1846 | 1830 | 0.955 | 1.000 | 0.900 | 0.947 | 0.129 | 0.176 |
| `sources.provided.position` | 1846 | 1830 | 0.955 | 1.000 | 0.873 | 0.945 | 0.129 | 0.176 |
| `sources.provided.stability` | 1846 | 1830 | 0.955 | 1.000 | 0.826 | 0.939 | 0.129 | 0.176 |
| `sources.provided.mutation` | 1846 | 1830 | 0.955 | 1.000 | 0.931 | 0.949 | 0.129 | 0.176 |
| `sources.provided.element` | 1846 | 1830 | 0.955 | 1.000 | 0.900 | 0.941 | 0.129 | 0.176 |
| `sources.provided.order` | 1846 | 1830 | 0.955 | 1.000 | 0.874 | 0.948 | 0.129 | 0.176 |
| `sources.required.passes` | 1846 | 1830 | 0.980 | 0.980 | 0.922 | 0.978 | 0.001 | 0.001 |
| `sources.required.direction` | 1846 | 1830 | 1.000 | 1.000 | 1.000 | 1.000 | 0.001 | 0.001 |
| `sources.required.access` | 1846 | 1830 | 1.000 | 1.000 | 1.000 | 1.000 | 0.003 | 0.003 |
| `sources.required.size` | 1846 | 1830 | 0.999 | 0.999 | 0.998 | 0.999 | 0.027 | 0.027 |
| `sources.required.position` | 1846 | 1830 | 1.000 | 1.000 | 1.000 | 1.000 | 0.001 | 0.001 |
| `sources.required.stability` | 1846 | 1830 | 1.000 | 1.000 | 1.000 | 1.000 | 0.001 | 0.001 |
| `sources.required.mutation` | 1846 | 1830 | 1.000 | 1.000 | 1.000 | 1.000 | 0.010 | 0.010 |
| `sources.required.element` | 1846 | 1830 | 1.000 | 1.000 | 1.000 | 1.000 | 0.001 | 0.001 |
| `sources.required.order` | 1846 | 1830 | 0.997 | 0.997 | 0.994 | 0.996 | 0.001 | 0.001 |
| `sources.used.passes` | 1846 | 1183 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.direction` | 1846 | 1183 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.access` | 1846 | 1183 | 1.000 | 1.000 | 1.000 | 1.000 | 0.002 | 0.002 |
| `sources.used.size` | 1846 | 1183 | 0.999 | 0.999 | 0.998 | 0.999 | 0.010 | 0.010 |
| `sources.used.position` | 1846 | 1183 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 1846 | 1183 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.used.mutation` | 1846 | 1183 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.element` | 1846 | 1183 | 0.999 | 0.999 | 0.967 | 0.999 | 0.000 | 0.000 |
| `sources.used.order` | 1846 | 1183 | 0.998 | 0.998 | 0.997 | 0.997 | 0.000 | 0.000 |
| `sources.required_min.passes` | 1846 | 1830 | 1.000 | 1.000 | 1.000 | 1.000 | 0.001 | 0.001 |
| `sources.required_min.direction` | 1846 | 1830 | 1.000 | 1.000 | 1.000 | 1.000 | 0.001 | 0.001 |
| `sources.required_min.access` | 1846 | 1830 | 1.000 | 1.000 | 1.000 | 1.000 | 0.003 | 0.003 |
| `sources.required_min.size` | 1846 | 1830 | 0.999 | 0.999 | 0.998 | 0.999 | 0.027 | 0.027 |
| `sources.required_min.position` | 1846 | 1830 | 1.000 | 1.000 | 1.000 | 1.000 | 0.001 | 0.001 |
| `sources.required_min.stability` | 1846 | 1830 | 1.000 | 1.000 | 1.000 | 1.000 | 0.001 | 0.001 |
| `sources.required_min.mutation` | 1846 | 1830 | 1.000 | 1.000 | 1.000 | 1.000 | 0.010 | 0.010 |
| `sources.required_min.element` | 1846 | 1830 | 1.000 | 1.000 | 1.000 | 1.000 | 0.001 | 0.001 |
| `sources.required_min.order` | 1846 | 1830 | 0.997 | 0.997 | 0.994 | 0.996 | 0.001 | 0.001 |
| `sources.inner_required.passes` | 1846 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.direction` | 1846 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.access` | 1846 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.size` | 1846 | 78 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.inner_required.position` | 1846 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.stability` | 1846 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.mutation` | 1846 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.element` | 1846 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.order` | 1846 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.passes` | 1846 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.direction` | 1846 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.access` | 1846 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.size` | 1846 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.position` | 1846 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.stability` | 1846 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.mutation` | 1846 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.element` | 1846 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.order` | 1846 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.satisfied.passes` | 1846 | 1830 | 0.955 | 0.955 | 0.826 | 0.939 | 0.000 | 0.000 |
| `sources.satisfied.direction` | 1846 | 1830 | 0.955 | 0.955 | 0.826 | 0.939 | 0.000 | 0.000 |
| `sources.satisfied.access` | 1846 | 1830 | 0.955 | 0.955 | 0.827 | 0.939 | 0.000 | 0.000 |
| `sources.satisfied.size` | 1846 | 1830 | 0.955 | 0.955 | 0.841 | 0.947 | 0.000 | 0.000 |
| `sources.satisfied.position` | 1846 | 1830 | 0.955 | 0.955 | 0.826 | 0.939 | 0.000 | 0.000 |
| `sources.satisfied.stability` | 1846 | 1830 | 0.955 | 0.955 | 0.826 | 0.939 | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 1846 | 1830 | 0.955 | 0.955 | 0.834 | 0.938 | 0.000 | 0.000 |
| `sources.satisfied.element` | 1846 | 1830 | 0.955 | 0.955 | 0.827 | 0.948 | 0.000 | 0.000 |
| `sources.satisfied.order` | 1846 | 1830 | 0.955 | 0.955 | 0.828 | 0.948 | 0.000 | 0.000 |

### Confusion matrices (rows: reference, columns: test)

**`needed_class`**

| ref \ test | bidirectional | multipass | random | single | unknown |
|---|---|---|---|---|---|
| bidirectional | 32 | 0 | 0 | 0 | 0 |
| multipass | 0 | 229 | 0 | 0 | 0 |
| random | 0 | 0 | 168 | 0 | 0 |
| single | 0 | 37 | 1 | 1130 | 0 |
| unknown | 0 | 0 | 0 | 0 | 5 |

**`sources.provided.passes`**

| ref \ test | (no source) | multi | unknown |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| multi | 14 | 1508 | 83 |
| unknown | 0 | 0 | 239 |

**`sources.provided.direction`**

| ref \ test | (no source) | double_ended | forward | reverse_step | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 2 |
| double_ended | 11 | 314 | 0 | 0 | 15 |
| forward | 0 | 0 | 34 | 0 | 2 |
| reverse_step | 3 | 0 | 0 | 1160 | 66 |
| unknown | 0 | 0 | 0 | 0 | 239 |

**`sources.provided.access`**

| ref \ test | (no source) | contiguous | random | sequential | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 2 |
| contiguous | 3 | 1159 | 0 | 0 | 66 |
| random | 0 | 0 | 6 | 0 | 0 |
| sequential | 11 | 0 | 0 | 343 | 17 |
| unknown | 0 | 0 | 0 | 0 | 239 |

**`sources.provided.size`**

| ref \ test | (no source) | exact | finite | infinite | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 2 |
| exact | 3 | 1267 | 0 | 0 | 68 |
| finite | 11 | 0 | 240 | 0 | 15 |
| infinite | 0 | 0 | 0 | 1 | 0 |
| unknown | 0 | 0 | 0 | 0 | 239 |

**`sources.provided.position`**

| ref \ test | (no source) | none | ordered | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 2 |
| none | 0 | 112 | 0 | 2 |
| ordered | 14 | 0 | 1396 | 81 |
| unknown | 0 | 0 | 0 | 239 |

**`sources.provided.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| none | 14 | 1508 | 83 |
| unknown | 0 | 0 | 239 |

**`sources.provided.mutation`**

| ref \ test | (no source) | [] | [append,structural] | [assign,structural] | [structural] | [swap,assign,append,structural] | [swap,assign] | unknown |
|---|---|---|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| [] | 9 | 293 | 0 | 0 | 0 | 0 | 0 | 50 |
| [append,structural] | 4 | 0 | 135 | 0 | 0 | 0 | 0 | 2 |
| [assign,structural] | 0 | 0 | 0 | 93 | 0 | 0 | 0 | 0 |
| [structural] | 0 | 0 | 0 | 0 | 14 | 0 | 0 | 2 |
| [swap,assign,append,structural] | 1 | 0 | 0 | 0 | 0 | 950 | 0 | 28 |
| [swap,assign] | 0 | 0 | 0 | 0 | 0 | 0 | 23 | 1 |
| unknown | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 239 |

**`sources.provided.element`**

| ref \ test | (no source) | reference | unknown | value |
|---|---|---|---|---|
| (no source) | 0 | 0 | 2 | 0 |
| reference | 3 | 1267 | 68 | 0 |
| unknown | 0 | 0 | 239 | 0 |
| value | 11 | 0 | 15 | 241 |

**`sources.provided.order`**

| ref \ test | (no source) | none | sequenced | sorted | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 2 |
| none | 0 | 33 | 0 | 0 | 2 |
| sequenced | 14 | 0 | 1396 | 0 | 81 |
| sorted | 0 | 0 | 0 | 79 | 0 |
| unknown | 0 | 0 | 0 | 0 | 239 |

**`sources.required.passes`**

| ref \ test | (no source) | multi | restartable | single | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 2 | 0 |
| multi | 0 | 21 | 0 | 0 | 0 |
| restartable | 0 | 0 | 232 | 0 | 0 |
| single | 14 | 0 | 37 | 1538 | 0 |
| unknown | 0 | 0 | 0 | 0 | 2 |

**`sources.required.direction`**

| ref \ test | (no source) | forward | reverse_only | reverse_step | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 2 | 0 | 0 | 0 |
| forward | 14 | 1792 | 0 | 0 | 0 |
| reverse_only | 0 | 0 | 35 | 0 | 0 |
| reverse_step | 0 | 0 | 0 | 1 | 0 |
| unknown | 0 | 0 | 0 | 0 | 2 |

**`sources.required.access`**

| ref \ test | (no source) | random | sequential | unknown |
|---|---|---|---|---|
| (no source) | 0 | 1 | 1 | 0 |
| random | 0 | 171 | 0 | 0 |
| sequential | 14 | 0 | 1654 | 0 |
| unknown | 0 | 0 | 0 | 5 |

**`sources.required.size`**

| ref \ test | (no source) | exact | finite | none | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 2 | 0 |
| exact | 0 | 95 | 0 | 0 | 0 |
| finite | 2 | 0 | 501 | 1 | 0 |
| none | 12 | 0 | 1 | 1183 | 0 |
| unknown | 0 | 0 | 0 | 0 | 49 |

**`sources.required.position`**

| ref \ test | (no source) | equality | none | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 2 | 0 |
| equality | 0 | 3 | 0 | 0 |
| none | 14 | 0 | 1825 | 0 |
| unknown | 0 | 0 | 0 | 2 |

**`sources.required.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| (no source) | 0 | 2 | 0 |
| none | 14 | 1828 | 0 |
| unknown | 0 | 0 | 2 |

**`sources.required.mutation`**

| ref \ test | (no source) | [] | [append] | [assign] | [structural] | [swap] | unknown |
|---|---|---|---|---|---|---|---|
| (no source) | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| [] | 14 | 1363 | 0 | 0 | 0 | 0 | 0 |
| [append] | 0 | 0 | 347 | 0 | 0 | 0 | 0 |
| [assign] | 0 | 0 | 0 | 28 | 0 | 0 | 0 |
| [structural] | 0 | 0 | 0 | 0 | 72 | 0 | 0 |
| [swap] | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| unknown | 0 | 0 | 0 | 0 | 0 | 0 | 19 |

**`sources.required.element`**

| ref \ test | (no source) | reference | unknown | value |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 2 |
| reference | 0 | 50 | 0 | 0 |
| unknown | 0 | 0 | 2 | 0 |
| value | 14 | 0 | 0 | 1778 |

**`sources.required.order`**

| ref \ test | (no source) | none | sequenced | unknown |
|---|---|---|---|---|
| (no source) | 0 | 2 | 0 | 0 |
| none | 12 | 1092 | 4 | 0 |
| sequenced | 2 | 1 | 731 | 0 |
| unknown | 0 | 0 | 0 | 2 |

**`sources.satisfied.passes`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| True | 14 | 1508 | 83 |
| undecidable | 0 | 0 | 239 |

**`sources.satisfied.direction`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| True | 14 | 1508 | 83 |
| undecidable | 0 | 0 | 239 |

**`sources.satisfied.access`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| True | 14 | 1506 | 83 |
| undecidable | 0 | 0 | 241 |

**`sources.satisfied.size`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 2 |
| False | 0 | 3 | 0 | 0 |
| True | 14 | 0 | 1475 | 83 |
| undecidable | 0 | 0 | 0 | 269 |

**`sources.satisfied.position`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| True | 14 | 1508 | 83 |
| undecidable | 0 | 0 | 239 |

**`sources.satisfied.stability`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| True | 14 | 1508 | 83 |
| undecidable | 0 | 0 | 239 |

**`sources.satisfied.mutation`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| True | 14 | 1492 | 83 |
| undecidable | 0 | 0 | 255 |

**`sources.satisfied.element`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 2 |
| False | 0 | 2 | 0 | 0 |
| True | 14 | 0 | 1506 | 83 |
| undecidable | 0 | 0 | 0 | 239 |

**`sources.satisfied.order`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 2 |
| False | 0 | 4 | 0 | 0 |
| True | 14 | 0 | 1504 | 83 |
| undecidable | 0 | 0 | 0 | 239 |

