## Pairwise comparison: test `rust-analyzer-ladder` (P2) against reference `rust-analyzer-ladder` (F)

Repositories compared: 5; only in reference: 0; only in test: 0; commit conflicts: 0.

### Detection (schema.md 2.3)

`primary` drops records whose own context is not `src`, or is vendored or generated.

| Scope | Family | ref | test | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|
| all | (all) | 1603 | 1824 | 1598 | 0 | 0.876 | 0.997 |
| all | access | 723 | 799 | 722 | 0 | 0.942 | 0.999 |
| all | library | 537 | 685 | 536 | 0 | 0.737 | 0.998 |
| all | loop | 343 | 340 | 340 | 0 | 1.000 | 0.991 |
| primary | (all) | 1361 | 1561 | 1358 | 0 | 0.870 | 0.998 |
| primary | access | 588 | 653 | 587 | 0 | 0.949 | 0.998 |
| primary | library | 464 | 600 | 463 | 0 | 0.717 | 0.998 |
| primary | loop | 309 | 308 | 308 | 0 | 1.000 | 0.997 |

### Field agreement over 1598 exact matches (scope `all`)

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `kind` | 1598 | 1598 | 0.971 | 0.971 | 0.957 | 0.967 | 0.000 | 0.000 |
| `kind_family` | 1598 | 1598 | 0.974 | 0.974 | 0.960 | 0.962 | 0.000 | 0.000 |
| `stages.ops` | 1598 | 1598 | 0.976 | 0.980 | 0.973 | 0.975 | 0.001 | 0.006 |
| `stages.forms` | 1598 | 1598 | 0.980 | 0.984 | 0.968 | 0.979 | 0.041 | 0.046 |
| `terminal_op` | 1598 | 1598 | 0.981 | 0.985 | 0.978 | 0.980 | 0.001 | 0.006 |
| `uses` | 1598 | 1598 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `consumption.mode` | 1598 | 1598 | 0.991 | 0.991 | 0.988 | 0.990 | 0.049 | 0.049 |
| `consumption.into` | 1598 | 1598 | 0.974 | 0.995 | 0.847 | 0.973 | 0.024 | 0.044 |
| `early_exit` | 1598 | 1598 | 0.996 | 1.000 | 0.988 | 0.995 | 0.001 | 0.006 |
| `mutation` | 1598 | 1598 | 0.996 | 1.000 | 0.990 | 0.995 | 0.012 | 0.016 |
| `execution` | 1598 | 1598 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `escapes` | 1598 | 1598 | 0.993 | 0.993 | 0.804 | 0.993 | 0.000 | 0.000 |
| `escape_kinds` | 1598 | 1598 | 0.993 | 0.993 | 0.804 | 0.993 | 0.000 | 0.000 |
| `idiom` | 1598 | 1598 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `nest_depth` | 1598 | 1598 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `joint` | 1598 | 1598 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `retraversal_group` | 1598 | 1598 | 0.970 | 0.970 | 0.889 | 0.959 | 0.000 | 0.000 |
| `needed_class` | 1598 | 1598 | 0.953 | 0.957 | 0.899 | 0.947 | 0.003 | 0.008 |
| `sources.count` | 1598 | 1598 | 0.946 | 0.946 | 0.743 | 0.941 | 0.000 | 0.000 |
| `context.code_role` | 1598 | 1598 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.macro` | 1598 | 1598 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.vendored` | 1598 | 1598 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generated` | 1598 | 1598 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.header` | 1598 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.text_op` | 1598 | 23 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 1598 | 1598 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.generic.dynamic` | 1598 | 1598 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.role` | 1852 | 1763 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.structure.class` | 1852 | 1763 | 0.584 | 0.996 | 0.456 | 0.553 | 0.129 | 0.530 |
| `sources.structure.element_unit` | 1852 | 107 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 1852 | 6 | 1.000 | 1.000 | 1.000 | 1.000 | 0.002 | 0.002 |
| `sources.provided.passes` | 1852 | 1763 | 0.586 | 1.000 | 0.228 | 0.247 | 0.129 | 0.530 |
| `sources.provided.direction` | 1852 | 1763 | 0.586 | 1.000 | 0.373 | 0.485 | 0.129 | 0.530 |
| `sources.provided.access` | 1852 | 1763 | 0.586 | 1.000 | 0.371 | 0.485 | 0.129 | 0.530 |
| `sources.provided.size` | 1852 | 1763 | 0.586 | 1.000 | 0.341 | 0.493 | 0.129 | 0.530 |
| `sources.provided.position` | 1852 | 1763 | 0.586 | 1.000 | 0.287 | 0.447 | 0.129 | 0.530 |
| `sources.provided.stability` | 1852 | 1763 | 0.586 | 1.000 | 0.228 | 0.247 | 0.129 | 0.530 |
| `sources.provided.mutation` | 1852 | 1763 | 0.584 | 0.995 | 0.451 | 0.529 | 0.129 | 0.530 |
| `sources.provided.element` | 1852 | 1763 | 0.586 | 1.000 | 0.341 | 0.428 | 0.129 | 0.530 |
| `sources.provided.order` | 1852 | 1763 | 0.586 | 1.000 | 0.288 | 0.502 | 0.129 | 0.530 |
| `sources.required.passes` | 1852 | 1763 | 0.971 | 0.975 | 0.892 | 0.968 | 0.001 | 0.005 |
| `sources.required.direction` | 1852 | 1763 | 0.996 | 1.000 | 0.914 | 0.996 | 0.001 | 0.005 |
| `sources.required.access` | 1852 | 1763 | 0.985 | 0.989 | 0.921 | 0.983 | 0.003 | 0.006 |
| `sources.required.size` | 1852 | 1763 | 0.993 | 0.996 | 0.985 | 0.991 | 0.026 | 0.030 |
| `sources.required.position` | 1852 | 1763 | 0.996 | 1.000 | 0.499 | 0.996 | 0.001 | 0.005 |
| `sources.required.stability` | 1852 | 1763 | 0.996 | 1.000 | 0.362 | 0.996 | 0.001 | 0.005 |
| `sources.required.mutation` | 1852 | 1763 | 0.996 | 1.000 | 0.991 | 0.996 | 0.010 | 0.014 |
| `sources.required.element` | 1852 | 1763 | 0.990 | 0.994 | 0.812 | 0.990 | 0.001 | 0.005 |
| `sources.required.order` | 1852 | 1763 | 0.991 | 0.995 | 0.982 | 0.989 | 0.001 | 0.005 |
| `sources.used.passes` | 1852 | 822 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.direction` | 1852 | 822 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.access` | 1852 | 822 | 1.000 | 1.000 | 1.000 | 1.000 | 0.002 | 0.002 |
| `sources.used.size` | 1852 | 822 | 0.999 | 0.999 | 0.998 | 0.999 | 0.010 | 0.004 |
| `sources.used.position` | 1852 | 822 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 1852 | 822 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.used.mutation` | 1852 | 822 | 0.995 | 0.995 | 0.988 | 0.995 | 0.000 | 0.000 |
| `sources.used.element` | 1852 | 822 | 0.981 | 0.981 | 0.491 | 0.980 | 0.000 | 0.000 |
| `sources.used.order` | 1852 | 822 | 0.995 | 0.995 | 0.990 | 0.990 | 0.000 | 0.000 |
| `sources.required_min.passes` | 1852 | 1763 | 0.996 | 1.000 | 0.793 | 0.996 | 0.001 | 0.005 |
| `sources.required_min.direction` | 1852 | 1763 | 0.996 | 1.000 | 0.362 | 0.996 | 0.001 | 0.005 |
| `sources.required_min.access` | 1852 | 1763 | 0.996 | 1.000 | 0.587 | 0.996 | 0.003 | 0.006 |
| `sources.required_min.size` | 1852 | 1763 | 0.994 | 0.998 | 0.988 | 0.993 | 0.026 | 0.030 |
| `sources.required_min.position` | 1852 | 1763 | 0.996 | 1.000 | 0.499 | 0.996 | 0.001 | 0.005 |
| `sources.required_min.stability` | 1852 | 1763 | 0.996 | 1.000 | 0.362 | 0.996 | 0.001 | 0.005 |
| `sources.required_min.mutation` | 1852 | 1763 | 0.996 | 1.000 | 0.991 | 0.996 | 0.010 | 0.014 |
| `sources.required_min.element` | 1852 | 1763 | 0.990 | 0.994 | 0.812 | 0.990 | 0.001 | 0.005 |
| `sources.required_min.order` | 1852 | 1763 | 0.991 | 0.995 | 0.982 | 0.989 | 0.001 | 0.005 |
| `sources.inner_required.passes` | 1852 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.direction` | 1852 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.access` | 1852 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.size` | 1852 | 78 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.inner_required.position` | 1852 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.stability` | 1852 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.mutation` | 1852 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.element` | 1852 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.order` | 1852 | 78 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.passes` | 1852 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.direction` | 1852 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.access` | 1852 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.size` | 1852 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.position` | 1852 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.stability` | 1852 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.mutation` | 1852 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.element` | 1852 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.order` | 1852 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.satisfied.passes` | 1852 | 1763 | 0.586 | 0.586 | 0.228 | 0.247 | 0.000 | 0.000 |
| `sources.satisfied.direction` | 1852 | 1763 | 0.586 | 0.586 | 0.228 | 0.247 | 0.000 | 0.000 |
| `sources.satisfied.access` | 1852 | 1763 | 0.586 | 0.586 | 0.229 | 0.246 | 0.000 | 0.000 |
| `sources.satisfied.size` | 1852 | 1763 | 0.597 | 0.597 | 0.254 | 0.477 | 0.000 | 0.000 |
| `sources.satisfied.position` | 1852 | 1763 | 0.586 | 0.586 | 0.228 | 0.247 | 0.000 | 0.000 |
| `sources.satisfied.stability` | 1852 | 1763 | 0.586 | 0.586 | 0.228 | 0.247 | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 1852 | 1763 | 0.593 | 0.593 | 0.242 | 0.255 | 0.000 | 0.000 |
| `sources.satisfied.element` | 1852 | 1763 | 0.586 | 0.586 | 0.228 | 0.465 | 0.000 | 0.000 |
| `sources.satisfied.order` | 1852 | 1763 | 0.586 | 0.586 | 0.231 | 0.465 | 0.000 | 0.000 |

### Confusion matrices (rows: reference, columns: test)

**`needed_class`**

| ref \ test | bidirectional | multipass | random | single | unknown |
|---|---|---|---|---|---|
| bidirectional | 32 | 0 | 0 | 0 | 0 |
| multipass | 0 | 225 | 0 | 0 | 3 |
| random | 0 | 0 | 168 | 0 | 0 |
| single | 0 | 46 | 22 | 1093 | 4 |
| unknown | 0 | 0 | 0 | 0 | 5 |

**`sources.provided.passes`**

| ref \ test | (no source) | multi | unknown |
|---|---|---|---|
| (no source) | 0 | 0 | 12 |
| multi | 77 | 794 | 730 |
| unknown | 0 | 0 | 239 |

**`sources.provided.direction`**

| ref \ test | (no source) | double_ended | forward | reverse_step | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 12 |
| double_ended | 66 | 121 | 0 | 0 | 153 |
| forward | 1 | 0 | 23 | 0 | 12 |
| reverse_step | 10 | 0 | 0 | 650 | 565 |
| unknown | 0 | 0 | 0 | 0 | 239 |

**`sources.provided.access`**

| ref \ test | (no source) | contiguous | random | sequential | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 12 |
| contiguous | 10 | 650 | 0 | 0 | 564 |
| random | 0 | 0 | 5 | 0 | 1 |
| sequential | 67 | 0 | 0 | 139 | 165 |
| unknown | 0 | 0 | 0 | 0 | 239 |

**`sources.provided.size`**

| ref \ test | (no source) | exact | finite | infinite | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 12 |
| exact | 11 | 682 | 0 | 0 | 641 |
| finite | 66 | 0 | 111 | 0 | 89 |
| infinite | 0 | 0 | 0 | 1 | 0 |
| unknown | 0 | 0 | 0 | 0 | 239 |

**`sources.provided.position`**

| ref \ test | (no source) | none | ordered | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 12 |
| none | 1 | 37 | 0 | 76 |
| ordered | 76 | 0 | 757 | 654 |
| unknown | 0 | 0 | 0 | 239 |

**`sources.provided.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| (no source) | 0 | 0 | 12 |
| none | 77 | 794 | 730 |
| unknown | 0 | 0 | 239 |

**`sources.provided.mutation`**

| ref \ test | (no source) | [] | [append,structural] | [assign,structural] | [structural] | [swap,assign,append,structural] | [swap,assign] | unknown |
|---|---|---|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 12 |
| [] | 24 | 230 | 1 | 0 | 0 | 0 | 0 | 97 |
| [append,structural] | 45 | 0 | 57 | 0 | 0 | 0 | 0 | 39 |
| [assign,structural] | 0 | 0 | 0 | 23 | 0 | 0 | 0 | 70 |
| [structural] | 1 | 0 | 0 | 0 | 9 | 0 | 0 | 6 |
| [swap,assign,append,structural] | 7 | 3 | 0 | 0 | 0 | 451 | 0 | 514 |
| [swap,assign] | 0 | 0 | 0 | 0 | 0 | 0 | 20 | 4 |
| unknown | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 239 |

**`sources.provided.element`**

| ref \ test | (no source) | reference | unknown | value |
|---|---|---|---|---|
| (no source) | 0 | 0 | 12 | 0 |
| reference | 11 | 682 | 641 | 0 |
| unknown | 0 | 0 | 239 | 0 |
| value | 66 | 0 | 89 | 112 |

**`sources.provided.order`**

| ref \ test | (no source) | none | sequenced | sorted | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 12 |
| none | 1 | 22 | 0 | 0 | 12 |
| sequenced | 76 | 0 | 757 | 0 | 654 |
| sorted | 0 | 0 | 0 | 15 | 64 |
| unknown | 0 | 0 | 0 | 0 | 239 |

**`sources.required.passes`**

| ref \ test | (no source) | multi | restartable | single | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 4 | 8 | 0 |
| multi | 2 | 16 | 0 | 0 | 3 |
| restartable | 0 | 0 | 231 | 0 | 0 |
| single | 75 | 0 | 44 | 1463 | 4 |
| unknown | 0 | 0 | 0 | 0 | 2 |

**`sources.required.direction`**

| ref \ test | (no source) | forward | reverse_only | reverse_step | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 12 | 0 | 0 | 0 |
| forward | 77 | 1718 | 0 | 0 | 7 |
| reverse_only | 0 | 0 | 35 | 0 | 0 |
| reverse_step | 0 | 0 | 0 | 1 | 0 |
| unknown | 0 | 0 | 0 | 0 | 2 |

**`sources.required.access`**

| ref \ test | (no source) | random | sequential | unknown |
|---|---|---|---|---|
| (no source) | 0 | 2 | 10 | 0 |
| random | 0 | 171 | 0 | 0 |
| sequential | 77 | 20 | 1560 | 7 |
| unknown | 0 | 0 | 0 | 5 |

**`sources.required.size`**

| ref \ test | (no source) | exact | finite | none | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 1 | 11 | 0 |
| exact | 0 | 95 | 0 | 0 | 0 |
| finite | 35 | 3 | 461 | 1 | 2 |
| none | 42 | 0 | 2 | 1145 | 5 |
| unknown | 0 | 0 | 0 | 0 | 49 |

**`sources.required.position`**

| ref \ test | (no source) | equality | none | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 12 | 0 |
| equality | 0 | 0 | 0 | 3 |
| none | 77 | 0 | 1754 | 4 |
| unknown | 0 | 0 | 0 | 2 |

**`sources.required.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| (no source) | 0 | 12 | 0 |
| none | 77 | 1754 | 7 |
| unknown | 0 | 0 | 2 |

**`sources.required.mutation`**

| ref \ test | (no source) | [] | [append] | [assign] | [structural] | [swap] | unknown |
|---|---|---|---|---|---|---|---|
| (no source) | 0 | 12 | 0 | 0 | 0 | 0 | 0 |
| [] | 77 | 1289 | 0 | 0 | 0 | 0 | 7 |
| [append] | 0 | 0 | 347 | 0 | 0 | 0 | 0 |
| [assign] | 0 | 0 | 0 | 28 | 0 | 0 | 0 |
| [structural] | 0 | 0 | 0 | 0 | 72 | 0 | 0 |
| [swap] | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| unknown | 0 | 0 | 0 | 0 | 0 | 0 | 19 |

**`sources.required.element`**

| ref \ test | (no source) | reference | unknown | value |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 12 |
| reference | 1 | 38 | 0 | 11 |
| unknown | 0 | 0 | 2 | 0 |
| value | 76 | 0 | 7 | 1705 |

**`sources.required.order`**

| ref \ test | (no source) | none | sequenced | unknown |
|---|---|---|---|---|
| (no source) | 0 | 11 | 1 | 0 |
| none | 40 | 1061 | 7 | 0 |
| sequenced | 37 | 1 | 685 | 7 |
| unknown | 0 | 0 | 0 | 2 |

**`sources.satisfied.passes`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 12 |
| True | 77 | 794 | 730 |
| undecidable | 0 | 0 | 239 |

**`sources.satisfied.direction`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 12 |
| True | 77 | 794 | 730 |
| undecidable | 0 | 0 | 239 |

**`sources.satisfied.access`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 12 |
| True | 77 | 792 | 730 |
| undecidable | 0 | 0 | 241 |

**`sources.satisfied.size`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 12 |
| False | 0 | 1 | 0 | 2 |
| True | 77 | 0 | 783 | 708 |
| undecidable | 0 | 0 | 0 | 269 |

**`sources.satisfied.position`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 12 |
| True | 77 | 794 | 730 |
| undecidable | 0 | 0 | 239 |

**`sources.satisfied.stability`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 12 |
| True | 77 | 794 | 730 |
| undecidable | 0 | 0 | 239 |

**`sources.satisfied.mutation`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 12 |
| True | 77 | 791 | 717 |
| undecidable | 0 | 0 | 255 |

**`sources.satisfied.element`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 12 |
| False | 1 | 0 | 0 | 1 |
| True | 76 | 0 | 794 | 729 |
| undecidable | 0 | 0 | 0 | 239 |

**`sources.satisfied.order`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 12 |
| False | 0 | 3 | 0 | 1 |
| True | 77 | 0 | 791 | 729 |
| undecidable | 0 | 0 | 0 | 239 |

