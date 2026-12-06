## Pairwise comparison: test `rust-analyzer-ladder` (P1) against reference `rust-analyzer-ladder` (F)

Repositories compared: 5; only in reference: 0; only in test: 0; commit conflicts: 0.

### Detection (schema.md 2.3)

`primary` drops records whose own context is not `src`, or is vendored or generated.

| Scope | Family | ref | test | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|
| all | (all) | 1603 | 1868 | 1598 | 0 | 0.855 | 0.997 |
| all | access | 723 | 834 | 722 | 0 | 0.917 | 0.999 |
| all | library | 537 | 694 | 536 | 0 | 0.710 | 0.998 |
| all | loop | 343 | 340 | 340 | 0 | 1.000 | 0.991 |
| primary | (all) | 1361 | 1600 | 1358 | 0 | 0.849 | 0.998 |
| primary | access | 588 | 685 | 587 | 0 | 0.920 | 0.998 |
| primary | library | 464 | 607 | 463 | 0 | 0.692 | 0.998 |
| primary | loop | 309 | 308 | 308 | 0 | 1.000 | 0.997 |

### Field agreement over 1598 exact matches (scope `all`)

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `kind` | 1598 | 1598 | 0.956 | 0.956 | 0.934 | 0.949 | 0.000 | 0.000 |
| `kind_family` | 1598 | 1598 | 0.961 | 0.961 | 0.938 | 0.942 | 0.000 | 0.000 |
| `stages.ops` | 1598 | 1598 | 0.963 | 0.969 | 0.959 | 0.963 | 0.001 | 0.008 |
| `stages.forms` | 1598 | 1598 | 0.973 | 0.978 | 0.958 | 0.972 | 0.041 | 0.048 |
| `terminal_op` | 1598 | 1598 | 0.969 | 0.975 | 0.965 | 0.968 | 0.001 | 0.008 |
| `uses` | 1598 | 1598 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `consumption.mode` | 1598 | 1598 | 0.989 | 0.988 | 0.984 | 0.988 | 0.049 | 0.049 |
| `consumption.into` | 1598 | 1598 | 0.931 | 1.000 | 0.600 | 0.929 | 0.024 | 0.091 |
| `early_exit` | 1598 | 1598 | 0.994 | 1.000 | 0.983 | 0.993 | 0.001 | 0.008 |
| `mutation` | 1598 | 1598 | 0.994 | 1.000 | 0.986 | 0.993 | 0.012 | 0.018 |
| `execution` | 1598 | 1598 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `escapes` | 1598 | 1598 | 0.991 | 0.991 | 0.749 | 0.990 | 0.000 | 0.000 |
| `escape_kinds` | 1598 | 1598 | 0.991 | 0.991 | 0.750 | 0.990 | 0.000 | 0.000 |
| `idiom` | 1598 | 1598 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `nest_depth` | 1598 | 1598 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `joint` | 1598 | 1598 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `retraversal_group` | 1598 | 1598 | 0.964 | 0.964 | 0.868 | 0.951 | 0.000 | 0.000 |
| `needed_class` | 1598 | 1598 | 0.944 | 0.949 | 0.879 | 0.936 | 0.003 | 0.009 |
| `sources.count` | 1598 | 1598 | 0.934 | 0.934 | 0.675 | 0.929 | 0.000 | 0.000 |
| `context.code_role` | 1598 | 1598 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.macro` | 1598 | 1598 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.vendored` | 1598 | 1598 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generated` | 1598 | 1598 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.header` | 1598 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.text_op` | 1598 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 1598 | 1598 | 0.999 | 0.999 | 0.000 | 0.999 | 0.000 | 0.000 |
| `context.generic.dynamic` | 1598 | 1598 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.role` | 1853 | 1745 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.structure.class` | 1853 | 1745 | 0.137 | n/a | 0.000 | 0.083 | 0.129 | 0.949 |
| `sources.structure.element_unit` | 1853 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 1853 | 6 | 1.000 | 1.000 | 1.000 | 1.000 | 0.002 | 0.002 |
| `sources.provided.passes` | 1853 | 1745 | 0.137 | n/a | 0.000 | -0.694 | 0.129 | 0.949 |
| `sources.provided.direction` | 1853 | 1745 | 0.137 | n/a | 0.000 | -0.057 | 0.129 | 0.949 |
| `sources.provided.access` | 1853 | 1745 | 0.137 | n/a | 0.000 | -0.057 | 0.129 | 0.949 |
| `sources.provided.size` | 1853 | 1745 | 0.137 | n/a | 0.000 | -0.049 | 0.129 | 0.949 |
| `sources.provided.position` | 1853 | 1745 | 0.137 | n/a | 0.000 | -0.163 | 0.129 | 0.949 |
| `sources.provided.stability` | 1853 | 1745 | 0.137 | n/a | 0.000 | -0.694 | 0.129 | 0.949 |
| `sources.provided.mutation` | 1853 | 1745 | 0.137 | n/a | 0.000 | 0.043 | 0.129 | 0.949 |
| `sources.provided.element` | 1853 | 1745 | 0.137 | n/a | 0.000 | -0.175 | 0.129 | 0.949 |
| `sources.provided.order` | 1853 | 1745 | 0.137 | n/a | 0.000 | -0.042 | 0.129 | 0.949 |
| `sources.required.passes` | 1853 | 1745 | 0.965 | 0.971 | 0.868 | 0.962 | 0.001 | 0.006 |
| `sources.required.direction` | 1853 | 1745 | 0.994 | 1.000 | 0.876 | 0.994 | 0.001 | 0.006 |
| `sources.required.access` | 1853 | 1745 | 0.979 | 0.984 | 0.892 | 0.976 | 0.003 | 0.008 |
| `sources.required.size` | 1853 | 1745 | 0.986 | 0.991 | 0.971 | 0.983 | 0.026 | 0.032 |
| `sources.required.position` | 1853 | 1745 | 0.994 | 1.000 | 0.410 | 0.994 | 0.001 | 0.006 |
| `sources.required.stability` | 1853 | 1745 | 0.994 | 1.000 | 0.284 | 0.994 | 0.001 | 0.006 |
| `sources.required.mutation` | 1853 | 1745 | 0.994 | 1.000 | 0.987 | 0.994 | 0.010 | 0.016 |
| `sources.required.element` | 1853 | 1745 | 0.982 | 0.988 | 0.652 | 0.982 | 0.001 | 0.006 |
| `sources.required.order` | 1853 | 1745 | 0.988 | 0.994 | 0.975 | 0.984 | 0.001 | 0.006 |
| `sources.used.passes` | 1853 | 347 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.direction` | 1853 | 347 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.access` | 1853 | 347 | 1.000 | 1.000 | 1.000 | 1.000 | 0.002 | 0.002 |
| `sources.used.size` | 1853 | 347 | 0.997 | 0.997 | 0.994 | 0.995 | 0.010 | 0.000 |
| `sources.used.position` | 1853 | 347 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 1853 | 347 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.used.mutation` | 1853 | 347 | 0.974 | 0.974 | 0.562 | 0.973 | 0.000 | 0.000 |
| `sources.used.element` | 1853 | 347 | 0.928 | 0.928 | 0.181 | 0.921 | 0.000 | 0.000 |
| `sources.used.order` | 1853 | 347 | 0.994 | 0.994 | 0.920 | 0.994 | 0.000 | 0.000 |
| `sources.required_min.passes` | 1853 | 1745 | 0.994 | 1.000 | 0.728 | 0.994 | 0.001 | 0.006 |
| `sources.required_min.direction` | 1853 | 1745 | 0.994 | 1.000 | 0.284 | 0.994 | 0.001 | 0.006 |
| `sources.required_min.access` | 1853 | 1745 | 0.994 | 1.000 | 0.498 | 0.994 | 0.003 | 0.008 |
| `sources.required_min.size` | 1853 | 1745 | 0.993 | 0.998 | 0.984 | 0.990 | 0.026 | 0.032 |
| `sources.required_min.position` | 1853 | 1745 | 0.994 | 1.000 | 0.410 | 0.994 | 0.001 | 0.006 |
| `sources.required_min.stability` | 1853 | 1745 | 0.994 | 1.000 | 0.284 | 0.994 | 0.001 | 0.006 |
| `sources.required_min.mutation` | 1853 | 1745 | 0.994 | 1.000 | 0.987 | 0.994 | 0.010 | 0.016 |
| `sources.required_min.element` | 1853 | 1745 | 0.982 | 0.988 | 0.652 | 0.982 | 0.001 | 0.006 |
| `sources.required_min.order` | 1853 | 1745 | 0.988 | 0.994 | 0.975 | 0.984 | 0.001 | 0.006 |
| `sources.inner_required.passes` | 1853 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.direction` | 1853 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.access` | 1853 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.size` | 1853 | 78 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.inner_required.position` | 1853 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.stability` | 1853 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.mutation` | 1853 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.element` | 1853 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.order` | 1853 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.passes` | 1853 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.direction` | 1853 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.access` | 1853 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.size` | 1853 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.position` | 1853 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.stability` | 1853 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.mutation` | 1853 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.element` | 1853 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.order` | 1853 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.satisfied.passes` | 1853 | 1745 | 0.137 | 0.137 | 0.000 | -0.694 | 0.000 | 0.000 |
| `sources.satisfied.direction` | 1853 | 1745 | 0.137 | 0.137 | 0.000 | -0.694 | 0.000 | 0.000 |
| `sources.satisfied.access` | 1853 | 1745 | 0.138 | 0.138 | 0.000 | -0.692 | 0.000 | 0.000 |
| `sources.satisfied.size` | 1853 | 1745 | 0.154 | 0.154 | 0.000 | -0.119 | 0.000 | 0.000 |
| `sources.satisfied.position` | 1853 | 1745 | 0.137 | 0.137 | 0.000 | -0.694 | 0.000 | 0.000 |
| `sources.satisfied.stability` | 1853 | 1745 | 0.137 | 0.137 | 0.000 | -0.694 | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 1853 | 1745 | 0.146 | 0.146 | 0.000 | -0.672 | 0.000 | 0.000 |
| `sources.satisfied.element` | 1853 | 1745 | 0.137 | 0.137 | 0.000 | -0.144 | 0.000 | 0.000 |
| `sources.satisfied.order` | 1853 | 1745 | 0.137 | 0.137 | 0.000 | -0.144 | 0.000 | 0.000 |

### Confusion matrices (rows: reference, columns: test)

**`needed_class`**

| ref \ test | bidirectional | multipass | random | single | unknown |
|---|---|---|---|---|---|
| bidirectional | 32 | 0 | 0 | 0 | 0 |
| multipass | 0 | 217 | 0 | 5 | 6 |
| random | 0 | 0 | 168 | 0 | 0 |
| single | 0 | 46 | 29 | 1086 | 4 |
| unknown | 0 | 0 | 0 | 0 | 5 |

**`sources.provided.passes`**

| ref \ test | (no source) | multi | unknown |
|---|---|---|---|
| (no source) | 0 | 0 | 13 |
| multi | 95 | 0 | 1506 |
| unknown | 0 | 0 | 239 |

**`sources.provided.direction`**

| ref \ test | (no source) | double_ended | forward | reverse_step | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 13 |
| double_ended | 78 | 0 | 0 | 0 | 262 |
| forward | 1 | 0 | 0 | 0 | 35 |
| reverse_step | 16 | 0 | 0 | 0 | 1209 |
| unknown | 0 | 0 | 0 | 0 | 239 |

**`sources.provided.access`**

| ref \ test | (no source) | contiguous | random | sequential | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 13 |
| contiguous | 16 | 0 | 0 | 0 | 1208 |
| random | 3 | 0 | 0 | 0 | 3 |
| sequential | 76 | 0 | 0 | 0 | 295 |
| unknown | 0 | 0 | 0 | 0 | 239 |

**`sources.provided.size`**

| ref \ test | (no source) | exact | finite | infinite | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 13 |
| exact | 17 | 0 | 0 | 0 | 1317 |
| finite | 78 | 0 | 0 | 0 | 188 |
| infinite | 0 | 0 | 0 | 0 | 1 |
| unknown | 0 | 0 | 0 | 0 | 239 |

**`sources.provided.position`**

| ref \ test | (no source) | none | ordered | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 13 |
| none | 4 | 0 | 0 | 110 |
| ordered | 91 | 0 | 0 | 1396 |
| unknown | 0 | 0 | 0 | 239 |

**`sources.provided.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| (no source) | 0 | 0 | 13 |
| none | 95 | 0 | 1506 |
| unknown | 0 | 0 | 239 |

**`sources.provided.mutation`**

| ref \ test | (no source) | [] | [append,structural] | [assign,structural] | [structural] | [swap,assign,append,structural] | [swap,assign] | unknown |
|---|---|---|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 13 |
| [] | 36 | 0 | 0 | 0 | 0 | 0 | 0 | 316 |
| [append,structural] | 47 | 0 | 0 | 0 | 0 | 0 | 0 | 94 |
| [assign,structural] | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 93 |
| [structural] | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 15 |
| [swap,assign,append,structural] | 11 | 0 | 0 | 0 | 0 | 0 | 0 | 964 |
| [swap,assign] | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 24 |
| unknown | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 239 |

**`sources.provided.element`**

| ref \ test | (no source) | reference | unknown | value |
|---|---|---|---|---|
| (no source) | 0 | 0 | 13 | 0 |
| reference | 17 | 0 | 1317 | 0 |
| unknown | 0 | 0 | 239 | 0 |
| value | 78 | 0 | 189 | 0 |

**`sources.provided.order`**

| ref \ test | (no source) | none | sequenced | sorted | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 13 |
| none | 1 | 0 | 0 | 0 | 34 |
| sequenced | 91 | 0 | 0 | 0 | 1396 |
| sorted | 3 | 0 | 0 | 0 | 76 |
| unknown | 0 | 0 | 0 | 0 | 239 |

**`sources.required.passes`**

| ref \ test | (no source) | multi | restartable | single | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 4 | 9 | 0 |
| multi | 5 | 10 | 0 | 0 | 6 |
| restartable | 2 | 0 | 225 | 4 | 0 |
| single | 88 | 0 | 47 | 1447 | 4 |
| unknown | 0 | 0 | 0 | 0 | 2 |

**`sources.required.direction`**

| ref \ test | (no source) | forward | reverse_only | reverse_step | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 13 | 0 | 0 | 0 |
| forward | 93 | 1699 | 0 | 0 | 10 |
| reverse_only | 2 | 0 | 33 | 0 | 0 |
| reverse_step | 0 | 0 | 0 | 1 | 0 |
| unknown | 0 | 0 | 0 | 0 | 2 |

**`sources.required.access`**

| ref \ test | (no source) | random | sequential | unknown |
|---|---|---|---|---|
| (no source) | 0 | 2 | 11 | 0 |
| random | 3 | 168 | 0 | 0 |
| sequential | 92 | 27 | 1535 | 10 |
| unknown | 0 | 0 | 0 | 5 |

**`sources.required.size`**

| ref \ test | (no source) | exact | finite | none | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 1 | 12 | 0 |
| exact | 0 | 95 | 0 | 0 | 0 |
| finite | 45 | 12 | 442 | 1 | 2 |
| none | 50 | 0 | 2 | 1134 | 8 |
| unknown | 0 | 0 | 0 | 0 | 49 |

**`sources.required.position`**

| ref \ test | (no source) | equality | none | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 13 | 0 |
| equality | 0 | 0 | 0 | 3 |
| none | 95 | 0 | 1733 | 7 |
| unknown | 0 | 0 | 0 | 2 |

**`sources.required.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| (no source) | 0 | 13 | 0 |
| none | 95 | 1733 | 10 |
| unknown | 0 | 0 | 2 |

**`sources.required.mutation`**

| ref \ test | (no source) | [] | [append] | [assign] | [structural] | [swap] | unknown |
|---|---|---|---|---|---|---|---|
| (no source) | 0 | 13 | 0 | 0 | 0 | 0 | 0 |
| [] | 95 | 1268 | 0 | 0 | 0 | 0 | 10 |
| [append] | 0 | 0 | 347 | 0 | 0 | 0 | 0 |
| [assign] | 0 | 0 | 0 | 28 | 0 | 0 | 0 |
| [structural] | 0 | 0 | 0 | 0 | 72 | 0 | 0 |
| [swap] | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| unknown | 0 | 0 | 0 | 0 | 0 | 0 | 19 |

**`sources.required.element`**

| ref \ test | (no source) | reference | unknown | value |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 13 |
| reference | 1 | 28 | 0 | 21 |
| unknown | 0 | 0 | 2 | 0 |
| value | 94 | 0 | 10 | 1684 |

**`sources.required.order`**

| ref \ test | (no source) | none | sequenced | unknown |
|---|---|---|---|---|
| (no source) | 0 | 11 | 2 | 0 |
| none | 47 | 1051 | 10 | 0 |
| sequenced | 48 | 1 | 671 | 10 |
| unknown | 0 | 0 | 0 | 2 |

**`sources.satisfied.passes`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 13 |
| True | 95 | 0 | 1506 |
| undecidable | 0 | 0 | 239 |

**`sources.satisfied.direction`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 13 |
| True | 95 | 0 | 1506 |
| undecidable | 0 | 0 | 239 |

**`sources.satisfied.access`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 13 |
| True | 95 | 0 | 1504 |
| undecidable | 0 | 0 | 241 |

**`sources.satisfied.size`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 13 |
| False | 0 | 0 | 0 | 3 |
| True | 95 | 0 | 0 | 1473 |
| undecidable | 0 | 0 | 0 | 269 |

**`sources.satisfied.position`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 13 |
| True | 95 | 0 | 1506 |
| undecidable | 0 | 0 | 239 |

**`sources.satisfied.stability`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 13 |
| True | 95 | 0 | 1506 |
| undecidable | 0 | 0 | 239 |

**`sources.satisfied.mutation`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 13 |
| True | 95 | 0 | 1490 |
| undecidable | 0 | 0 | 255 |

**`sources.satisfied.element`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 13 |
| False | 1 | 0 | 0 | 1 |
| True | 94 | 0 | 0 | 1505 |
| undecidable | 0 | 0 | 0 | 239 |

**`sources.satisfied.order`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 13 |
| False | 0 | 0 | 0 | 4 |
| True | 95 | 0 | 0 | 1502 |
| undecidable | 0 | 0 | 0 | 239 |

