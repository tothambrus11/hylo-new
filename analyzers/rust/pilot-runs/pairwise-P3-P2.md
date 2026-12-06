## Pairwise comparison: test `rust-analyzer-ladder` (P2) against reference `rust-analyzer-ladder` (P3)

Repositories compared: 5; only in reference: 0; only in test: 0; commit conflicts: 0.

### Detection (schema.md 2.3)

`primary` drops records whose own context is not `src`, or is vendored or generated.

| Scope | Family | ref | test | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|
| all | (all) | 1718 | 1824 | 1714 | 0 | 0.940 | 0.998 |
| all | access | 728 | 799 | 728 | 0 | 0.950 | 1.000 |
| all | library | 647 | 685 | 646 | 0 | 0.898 | 0.998 |
| all | loop | 343 | 340 | 340 | 0 | 1.000 | 0.991 |
| primary | (all) | 1469 | 1561 | 1467 | 0 | 0.940 | 0.999 |
| primary | access | 591 | 653 | 591 | 0 | 0.954 | 1.000 |
| primary | library | 569 | 600 | 568 | 0 | 0.893 | 0.998 |
| primary | loop | 309 | 308 | 308 | 0 | 1.000 | 0.997 |

### Field agreement over 1714 exact matches (scope `all`)

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `kind` | 1714 | 1714 | 0.974 | 0.974 | 0.962 | 0.970 | 0.000 | 0.000 |
| `kind_family` | 1714 | 1714 | 0.977 | 0.977 | 0.964 | 0.967 | 0.000 | 0.000 |
| `stages.ops` | 1714 | 1714 | 0.982 | 0.986 | 0.981 | 0.982 | 0.004 | 0.008 |
| `stages.forms` | 1714 | 1714 | 0.985 | 0.989 | 0.978 | 0.985 | 0.041 | 0.045 |
| `terminal_op` | 1714 | 1714 | 0.985 | 0.989 | 0.983 | 0.984 | 0.004 | 0.008 |
| `uses` | 1714 | 1714 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `consumption.mode` | 1714 | 1714 | 0.992 | 0.991 | 0.989 | 0.991 | 0.052 | 0.052 |
| `consumption.into` | 1714 | 1714 | 0.982 | 0.996 | 0.890 | 0.982 | 0.030 | 0.041 |
| `early_exit` | 1714 | 1714 | 0.996 | 1.000 | 0.988 | 0.995 | 0.004 | 0.008 |
| `mutation` | 1714 | 1714 | 0.996 | 1.000 | 0.990 | 0.996 | 0.014 | 0.018 |
| `execution` | 1714 | 1714 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `escapes` | 1714 | 1714 | 0.994 | 0.994 | 0.947 | 0.993 | 0.000 | 0.000 |
| `escape_kinds` | 1714 | 1714 | 0.994 | 0.994 | 0.948 | 0.993 | 0.000 | 0.000 |
| `idiom` | 1714 | 1714 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `nest_depth` | 1714 | 1714 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `joint` | 1714 | 1714 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `retraversal_group` | 1714 | 1714 | 0.994 | 0.994 | 0.980 | 0.990 | 0.000 | 0.000 |
| `needed_class` | 1714 | 1714 | 0.978 | 0.982 | 0.957 | 0.975 | 0.006 | 0.010 |
| `sources.count` | 1714 | 1714 | 0.959 | 0.959 | 0.792 | 0.956 | 0.000 | 0.000 |
| `context.code_role` | 1714 | 1714 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.macro` | 1714 | 1714 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.vendored` | 1714 | 1714 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generated` | 1714 | 1714 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.header` | 1714 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.text_op` | 1714 | 23 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 1714 | 1714 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.generic.dynamic` | 1714 | 1714 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.role` | 1960 | 1887 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.structure.class` | 1960 | 1887 | 0.656 | 0.996 | 0.527 | 0.630 | 0.228 | 0.563 |
| `sources.structure.element_unit` | 1960 | 107 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 1960 | 6 | 1.000 | 1.000 | 1.000 | 1.000 | 0.002 | 0.002 |
| `sources.provided.passes` | 1960 | 1887 | 0.657 | 1.000 | 0.367 | 0.337 | 0.228 | 0.563 |
| `sources.provided.direction` | 1960 | 1887 | 0.657 | 1.000 | 0.468 | 0.572 | 0.228 | 0.563 |
| `sources.provided.access` | 1960 | 1887 | 0.657 | 1.000 | 0.466 | 0.572 | 0.228 | 0.563 |
| `sources.provided.size` | 1960 | 1887 | 0.657 | 1.000 | 0.444 | 0.578 | 0.228 | 0.563 |
| `sources.provided.position` | 1960 | 1887 | 0.657 | 1.000 | 0.408 | 0.535 | 0.228 | 0.563 |
| `sources.provided.stability` | 1960 | 1887 | 0.657 | 1.000 | 0.367 | 0.337 | 0.228 | 0.563 |
| `sources.provided.mutation` | 1960 | 1887 | 0.655 | 0.995 | 0.523 | 0.611 | 0.228 | 0.563 |
| `sources.provided.element` | 1960 | 1887 | 0.657 | 1.000 | 0.444 | 0.522 | 0.228 | 0.563 |
| `sources.provided.order` | 1960 | 1887 | 0.657 | 1.000 | 0.409 | 0.584 | 0.228 | 0.563 |
| `sources.required.passes` | 1960 | 1887 | 0.991 | 0.995 | 0.972 | 0.990 | 0.004 | 0.007 |
| `sources.required.direction` | 1960 | 1887 | 0.996 | 1.000 | 0.923 | 0.996 | 0.004 | 0.007 |
| `sources.required.access` | 1960 | 1887 | 0.986 | 0.989 | 0.925 | 0.984 | 0.005 | 0.009 |
| `sources.required.size` | 1960 | 1887 | 0.993 | 0.996 | 0.985 | 0.991 | 0.028 | 0.031 |
| `sources.required.position` | 1960 | 1887 | 0.996 | 1.000 | 0.707 | 0.996 | 0.004 | 0.007 |
| `sources.required.stability` | 1960 | 1887 | 0.996 | 1.000 | 0.665 | 0.996 | 0.004 | 0.007 |
| `sources.required.mutation` | 1960 | 1887 | 0.996 | 1.000 | 0.991 | 0.996 | 0.012 | 0.016 |
| `sources.required.element` | 1960 | 1887 | 0.990 | 0.994 | 0.829 | 0.990 | 0.004 | 0.007 |
| `sources.required.order` | 1960 | 1887 | 0.993 | 0.997 | 0.985 | 0.991 | 0.004 | 0.007 |
| `sources.used.passes` | 1960 | 824 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.direction` | 1960 | 824 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.access` | 1960 | 824 | 1.000 | 1.000 | 1.000 | 1.000 | 0.002 | 0.002 |
| `sources.used.size` | 1960 | 824 | 0.996 | 0.996 | 0.993 | 0.996 | 0.010 | 0.004 |
| `sources.used.position` | 1960 | 824 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 1960 | 824 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.used.mutation` | 1960 | 824 | 0.995 | 0.995 | 0.988 | 0.995 | 0.000 | 0.000 |
| `sources.used.element` | 1960 | 824 | 0.982 | 0.982 | 0.537 | 0.981 | 0.000 | 0.000 |
| `sources.used.order` | 1960 | 824 | 0.994 | 0.994 | 0.988 | 0.988 | 0.000 | 0.000 |
| `sources.required_min.passes` | 1960 | 1887 | 0.996 | 1.000 | 0.840 | 0.996 | 0.004 | 0.007 |
| `sources.required_min.direction` | 1960 | 1887 | 0.996 | 1.000 | 0.665 | 0.996 | 0.004 | 0.007 |
| `sources.required_min.access` | 1960 | 1887 | 0.996 | 1.000 | 0.739 | 0.996 | 0.005 | 0.009 |
| `sources.required_min.size` | 1960 | 1887 | 0.994 | 0.998 | 0.987 | 0.992 | 0.028 | 0.031 |
| `sources.required_min.position` | 1960 | 1887 | 0.996 | 1.000 | 0.707 | 0.996 | 0.004 | 0.007 |
| `sources.required_min.stability` | 1960 | 1887 | 0.996 | 1.000 | 0.665 | 0.996 | 0.004 | 0.007 |
| `sources.required_min.mutation` | 1960 | 1887 | 0.996 | 1.000 | 0.991 | 0.996 | 0.012 | 0.016 |
| `sources.required_min.element` | 1960 | 1887 | 0.990 | 0.994 | 0.829 | 0.990 | 0.004 | 0.007 |
| `sources.required_min.order` | 1960 | 1887 | 0.993 | 0.997 | 0.985 | 0.991 | 0.004 | 0.007 |
| `sources.inner_required.passes` | 1960 | 81 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.direction` | 1960 | 81 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.access` | 1960 | 81 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.size` | 1960 | 81 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.inner_required.position` | 1960 | 81 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.stability` | 1960 | 81 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.mutation` | 1960 | 81 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.element` | 1960 | 81 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.order` | 1960 | 81 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.passes` | 1960 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.direction` | 1960 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.access` | 1960 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.size` | 1960 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.position` | 1960 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.stability` | 1960 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.mutation` | 1960 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.element` | 1960 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.order` | 1960 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.satisfied.passes` | 1960 | 1887 | 0.657 | 0.657 | 0.367 | 0.337 | 0.000 | 0.000 |
| `sources.satisfied.direction` | 1960 | 1887 | 0.657 | 0.657 | 0.367 | 0.337 | 0.000 | 0.000 |
| `sources.satisfied.access` | 1960 | 1887 | 0.657 | 0.657 | 0.368 | 0.336 | 0.000 | 0.000 |
| `sources.satisfied.size` | 1960 | 1887 | 0.668 | 0.668 | 0.388 | 0.561 | 0.000 | 0.000 |
| `sources.satisfied.position` | 1960 | 1887 | 0.657 | 0.657 | 0.367 | 0.337 | 0.000 | 0.000 |
| `sources.satisfied.stability` | 1960 | 1887 | 0.657 | 0.657 | 0.367 | 0.337 | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 1960 | 1887 | 0.664 | 0.664 | 0.379 | 0.348 | 0.000 | 0.000 |
| `sources.satisfied.element` | 1960 | 1887 | 0.657 | 0.657 | 0.367 | 0.548 | 0.000 | 0.000 |
| `sources.satisfied.order` | 1960 | 1887 | 0.657 | 0.657 | 0.370 | 0.547 | 0.000 | 0.000 |

### Confusion matrices (rows: reference, columns: test)

**`needed_class`**

| ref \ test | bidirectional | multipass | random | single | unknown |
|---|---|---|---|---|---|
| bidirectional | 32 | 0 | 0 | 0 | 0 |
| multipass | 0 | 338 | 0 | 0 | 3 |
| random | 0 | 0 | 172 | 0 | 0 |
| single | 0 | 9 | 21 | 1125 | 4 |
| unknown | 0 | 0 | 0 | 0 | 10 |

**`sources.provided.passes`**

| ref \ test | (no source) | multi | unknown |
|---|---|---|---|
| (no source) | 0 | 0 | 10 |
| multi | 63 | 794 | 647 |
| unknown | 0 | 0 | 446 |

**`sources.provided.direction`**

| ref \ test | (no source) | double_ended | forward | reverse_step | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 10 |
| double_ended | 55 | 121 | 0 | 0 | 138 |
| forward | 1 | 0 | 23 | 0 | 10 |
| reverse_step | 7 | 0 | 0 | 650 | 499 |
| unknown | 0 | 0 | 0 | 0 | 446 |

**`sources.provided.access`**

| ref \ test | (no source) | contiguous | random | sequential | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 10 |
| contiguous | 7 | 650 | 0 | 0 | 498 |
| random | 0 | 0 | 5 | 0 | 1 |
| sequential | 56 | 0 | 0 | 139 | 148 |
| unknown | 0 | 0 | 0 | 0 | 446 |

**`sources.provided.size`**

| ref \ test | (no source) | exact | finite | infinite | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 10 |
| exact | 8 | 682 | 0 | 0 | 573 |
| finite | 55 | 0 | 111 | 0 | 74 |
| infinite | 0 | 0 | 0 | 1 | 0 |
| unknown | 0 | 0 | 0 | 0 | 446 |

**`sources.provided.position`**

| ref \ test | (no source) | none | ordered | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 10 |
| none | 1 | 37 | 0 | 74 |
| ordered | 62 | 0 | 757 | 573 |
| unknown | 0 | 0 | 0 | 446 |

**`sources.provided.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| (no source) | 0 | 0 | 10 |
| none | 63 | 794 | 647 |
| unknown | 0 | 0 | 446 |

**`sources.provided.mutation`**

| ref \ test | (no source) | [] | [append,structural] | [assign,structural] | [structural] | [swap,assign,append,structural] | [swap,assign] | unknown |
|---|---|---|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 10 |
| [] | 15 | 230 | 1 | 0 | 0 | 0 | 0 | 47 |
| [append,structural] | 41 | 0 | 57 | 0 | 0 | 0 | 0 | 37 |
| [assign,structural] | 0 | 0 | 0 | 23 | 0 | 0 | 0 | 70 |
| [structural] | 1 | 0 | 0 | 0 | 9 | 0 | 0 | 4 |
| [swap,assign,append,structural] | 6 | 3 | 0 | 0 | 0 | 451 | 0 | 486 |
| [swap,assign] | 0 | 0 | 0 | 0 | 0 | 0 | 20 | 3 |
| unknown | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 446 |

**`sources.provided.element`**

| ref \ test | (no source) | reference | unknown | value |
|---|---|---|---|---|
| (no source) | 0 | 0 | 10 | 0 |
| reference | 8 | 682 | 573 | 0 |
| unknown | 0 | 0 | 446 | 0 |
| value | 55 | 0 | 74 | 112 |

**`sources.provided.order`**

| ref \ test | (no source) | none | sequenced | sorted | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 10 |
| none | 1 | 22 | 0 | 0 | 10 |
| sequenced | 62 | 0 | 757 | 0 | 573 |
| sorted | 0 | 0 | 0 | 15 | 64 |
| unknown | 0 | 0 | 0 | 0 | 446 |

**`sources.required.passes`**

| ref \ test | (no source) | multi | restartable | single | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 1 | 9 | 0 |
| multi | 2 | 16 | 0 | 0 | 3 |
| restartable | 0 | 0 | 344 | 0 | 0 |
| single | 61 | 0 | 10 | 1503 | 4 |
| unknown | 0 | 0 | 0 | 0 | 7 |

**`sources.required.direction`**

| ref \ test | (no source) | forward | reverse_only | reverse_step | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 10 | 0 | 0 | 0 |
| forward | 63 | 1837 | 0 | 0 | 7 |
| reverse_only | 0 | 0 | 35 | 0 | 0 |
| reverse_step | 0 | 0 | 0 | 1 | 0 |
| unknown | 0 | 0 | 0 | 0 | 7 |

**`sources.required.access`**

| ref \ test | (no source) | random | sequential | unknown |
|---|---|---|---|---|
| (no source) | 0 | 1 | 9 | 0 |
| random | 0 | 175 | 0 | 0 |
| sequential | 63 | 20 | 1675 | 7 |
| unknown | 0 | 0 | 0 | 10 |

**`sources.required.size`**

| ref \ test | (no source) | exact | finite | none | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 4 | 6 | 0 |
| exact | 0 | 95 | 0 | 0 | 0 |
| finite | 33 | 3 | 463 | 3 | 2 |
| none | 30 | 0 | 1 | 1261 | 5 |
| unknown | 0 | 0 | 0 | 0 | 54 |

**`sources.required.position`**

| ref \ test | (no source) | equality | none | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 10 | 0 |
| equality | 0 | 0 | 0 | 3 |
| none | 63 | 0 | 1873 | 4 |
| unknown | 0 | 0 | 0 | 7 |

**`sources.required.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| (no source) | 0 | 10 | 0 |
| none | 63 | 1873 | 7 |
| unknown | 0 | 0 | 7 |

**`sources.required.mutation`**

| ref \ test | (no source) | [] | [append] | [assign] | [structural] | [swap] | unknown |
|---|---|---|---|---|---|---|---|
| (no source) | 0 | 10 | 0 | 0 | 0 | 0 | 0 |
| [] | 63 | 1405 | 0 | 0 | 0 | 0 | 7 |
| [append] | 0 | 0 | 347 | 0 | 0 | 0 | 0 |
| [assign] | 0 | 0 | 0 | 28 | 0 | 0 | 0 |
| [structural] | 0 | 0 | 0 | 0 | 75 | 0 | 0 |
| [swap] | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| unknown | 0 | 0 | 0 | 0 | 0 | 0 | 24 |

**`sources.required.element`**

| ref \ test | (no source) | reference | unknown | value |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 10 |
| reference | 1 | 38 | 0 | 11 |
| unknown | 0 | 0 | 7 | 0 |
| value | 62 | 0 | 7 | 1824 |

**`sources.required.order`**

| ref \ test | (no source) | none | sequenced | unknown |
|---|---|---|---|---|
| (no source) | 0 | 6 | 4 | 0 |
| none | 28 | 1176 | 3 | 0 |
| sequenced | 35 | 3 | 691 | 7 |
| unknown | 0 | 0 | 0 | 7 |

**`sources.satisfied.passes`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 10 |
| True | 63 | 794 | 647 |
| undecidable | 0 | 0 | 446 |

**`sources.satisfied.direction`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 10 |
| True | 63 | 794 | 647 |
| undecidable | 0 | 0 | 446 |

**`sources.satisfied.access`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 10 |
| True | 63 | 792 | 647 |
| undecidable | 0 | 0 | 448 |

**`sources.satisfied.size`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 10 |
| False | 0 | 1 | 0 | 2 |
| True | 63 | 0 | 783 | 625 |
| undecidable | 0 | 0 | 0 | 476 |

**`sources.satisfied.position`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 10 |
| True | 63 | 794 | 647 |
| undecidable | 0 | 0 | 446 |

**`sources.satisfied.stability`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 10 |
| True | 63 | 794 | 647 |
| undecidable | 0 | 0 | 446 |

**`sources.satisfied.mutation`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 10 |
| True | 63 | 791 | 634 |
| undecidable | 0 | 0 | 462 |

**`sources.satisfied.element`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 10 |
| False | 1 | 0 | 0 | 1 |
| True | 62 | 0 | 794 | 646 |
| undecidable | 0 | 0 | 0 | 446 |

**`sources.satisfied.order`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 10 |
| False | 0 | 3 | 0 | 1 |
| True | 63 | 0 | 791 | 646 |
| undecidable | 0 | 0 | 0 | 446 |

