## Pairwise comparison: test `julia-syntax` (P2) against reference `julia-typed` (F)

Repositories compared: 4; only in reference: 0; only in test: 0; commit conflicts: 0.

### Detection (schema.md 2.3)

`primary` drops records whose own context is not `src`, or is vendored or generated.

| Scope | Family | ref | test | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|
| all | (all) | 2933 | 2933 | 2933 | 0 | 1.000 | 1.000 |
| all | access | 1753 | 1753 | 1753 | 0 | 1.000 | 1.000 |
| all | library | 1010 | 1010 | 1010 | 0 | 1.000 | 1.000 |
| all | loop | 170 | 170 | 170 | 0 | 1.000 | 1.000 |
| primary | (all) | 2449 | 2449 | 2449 | 0 | 1.000 | 1.000 |
| primary | access | 1560 | 1560 | 1560 | 0 | 1.000 | 1.000 |
| primary | library | 803 | 803 | 803 | 0 | 1.000 | 1.000 |
| primary | loop | 86 | 86 | 86 | 0 | 1.000 | 1.000 |

### Field agreement over 2933 exact matches (scope `all`)

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `kind` | 2933 | 2933 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `kind_family` | 2933 | 2933 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `stages.ops` | 2933 | 2933 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `stages.forms` | 2933 | 2933 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `terminal_op` | 2933 | 2933 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `uses` | 2933 | 2933 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `consumption.mode` | 2933 | 2933 | 1.000 | 1.000 | 1.000 | 1.000 | 0.033 | 0.033 |
| `consumption.into` | 2933 | 2933 | 1.000 | 1.000 | 1.000 | 1.000 | 0.240 | 0.240 |
| `early_exit` | 2933 | 2933 | 1.000 | 1.000 | 1.000 | 1.000 | 0.002 | 0.002 |
| `mutation` | 2933 | 2933 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `execution` | 2933 | 2933 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `escapes` | 2933 | 2933 | 1.000 | 1.000 | 1.000 | 1.000 | 0.002 | 0.002 |
| `escape_kinds` | 2933 | 2933 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `idiom` | 2933 | 2933 | 1.000 | 1.000 | 1.000 | 1.000 | 0.002 | 0.002 |
| `nest_depth` | 2933 | 2933 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `joint` | 2933 | 2933 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `retraversal_group` | 2933 | 2933 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `needed_class` | 2933 | 2933 | 1.000 | 1.000 | 1.000 | 1.000 | 0.005 | 0.005 |
| `sources.count` | 2933 | 2933 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.code_role` | 2933 | 2933 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.macro` | 2933 | 2933 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.vendored` | 2933 | 2933 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generated` | 2933 | 2933 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.header` | 2933 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.text_op` | 2933 | 4 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 2933 | 2933 | 0.998 | 0.998 | 0.990 | 0.997 | 0.000 | 0.000 |
| `context.generic.dynamic` | 2933 | 2933 | 0.998 | 0.998 | 0.990 | 0.997 | 0.000 | 0.000 |
| `sources.role` | 3671 | 3671 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.structure.class` | 3671 | 3671 | 0.995 | 1.000 | 0.963 | 0.995 | 0.928 | 0.933 |
| `sources.structure.element_unit` | 3671 | 5 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 3671 | 89 | 1.000 | 1.000 | 1.000 | 1.000 | 0.004 | 0.004 |
| `sources.provided.passes` | 3671 | 3671 | 0.998 | 1.000 | 0.981 | 0.997 | 0.929 | 0.932 |
| `sources.provided.direction` | 3671 | 3671 | 0.998 | 1.000 | 0.981 | 0.997 | 0.929 | 0.932 |
| `sources.provided.access` | 3671 | 3671 | 0.998 | 1.000 | 0.981 | 0.997 | 0.929 | 0.932 |
| `sources.provided.size` | 3671 | 3671 | 0.998 | 1.000 | 0.981 | 0.997 | 0.929 | 0.932 |
| `sources.provided.position` | 3671 | 3671 | 0.998 | 1.000 | 0.981 | 0.997 | 0.929 | 0.932 |
| `sources.provided.stability` | 3671 | 3671 | 0.998 | 1.000 | 0.981 | 0.997 | 0.930 | 0.932 |
| `sources.provided.mutation` | 3671 | 3671 | 0.995 | 1.000 | 0.963 | 0.995 | 0.927 | 0.932 |
| `sources.provided.element` | 3671 | 3671 | 0.995 | 1.000 | 0.982 | 0.993 | 0.839 | 0.844 |
| `sources.provided.order` | 3671 | 3671 | 0.998 | 1.000 | 0.981 | 0.997 | 0.930 | 0.932 |
| `sources.required.passes` | 3671 | 3671 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.direction` | 3671 | 3671 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.access` | 3671 | 3671 | 1.000 | 1.000 | 1.000 | 1.000 | 0.004 | 0.004 |
| `sources.required.size` | 3671 | 3671 | 1.000 | 1.000 | 1.000 | 1.000 | 0.001 | 0.001 |
| `sources.required.position` | 3671 | 3671 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required.stability` | 3671 | 3671 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required.mutation` | 3671 | 3671 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.element` | 3671 | 3671 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required.order` | 3671 | 3671 | 1.000 | 1.000 | 1.000 | 1.000 | 0.001 | 0.001 |
| `sources.used.passes` | 3671 | 325 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.direction` | 3671 | 325 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.access` | 3671 | 325 | 1.000 | 1.000 | 1.000 | 1.000 | 0.004 | 0.004 |
| `sources.used.size` | 3671 | 325 | 1.000 | 1.000 | 1.000 | 1.000 | 0.001 | 0.001 |
| `sources.used.position` | 3671 | 325 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 3671 | 325 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.used.mutation` | 3671 | 325 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.element` | 3671 | 325 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.used.order` | 3671 | 325 | 1.000 | 1.000 | 1.000 | 1.000 | 0.001 | 0.001 |
| `sources.required_min.passes` | 3671 | 3671 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.direction` | 3671 | 3671 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.access` | 3671 | 3671 | 1.000 | 1.000 | 1.000 | 1.000 | 0.004 | 0.004 |
| `sources.required_min.size` | 3671 | 3671 | 1.000 | 1.000 | 1.000 | 1.000 | 0.001 | 0.001 |
| `sources.required_min.position` | 3671 | 3671 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.stability` | 3671 | 3671 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.mutation` | 3671 | 3671 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.element` | 3671 | 3671 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.order` | 3671 | 3671 | 1.000 | 1.000 | 1.000 | 1.000 | 0.001 | 0.001 |
| `sources.inner_required.passes` | 3671 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.direction` | 3671 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.access` | 3671 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.size` | 3671 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.position` | 3671 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.stability` | 3671 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.mutation` | 3671 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.element` | 3671 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.order` | 3671 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.passes` | 3671 | 350 | 1.000 | 1.000 | 1.000 | 1.000 | 0.095 | 0.094 |
| `sources.declared.direction` | 3671 | 350 | 1.000 | 1.000 | 1.000 | 1.000 | 0.095 | 0.094 |
| `sources.declared.access` | 3671 | 350 | 1.000 | 1.000 | 1.000 | 1.000 | 0.095 | 0.094 |
| `sources.declared.size` | 3671 | 350 | 1.000 | 1.000 | 1.000 | 1.000 | 0.095 | 0.094 |
| `sources.declared.position` | 3671 | 350 | 1.000 | 1.000 | 1.000 | 1.000 | 0.095 | 0.094 |
| `sources.declared.stability` | 3671 | 350 | 1.000 | 1.000 | 1.000 | 1.000 | 0.096 | 0.094 |
| `sources.declared.mutation` | 3671 | 350 | 1.000 | 1.000 | 1.000 | 1.000 | 0.096 | 0.094 |
| `sources.declared.element` | 3671 | 350 | 1.000 | 1.000 | 1.000 | 1.000 | 0.008 | 0.006 |
| `sources.declared.order` | 3671 | 350 | 1.000 | 1.000 | 1.000 | 1.000 | 0.096 | 0.094 |
| `sources.satisfied.passes` | 3671 | 3671 | 0.998 | 0.998 | 0.981 | 0.997 | 0.000 | 0.000 |
| `sources.satisfied.direction` | 3671 | 3671 | 0.998 | 0.998 | 0.981 | 0.997 | 0.000 | 0.000 |
| `sources.satisfied.access` | 3671 | 3671 | 0.998 | 0.998 | 0.981 | 0.997 | 0.000 | 0.000 |
| `sources.satisfied.size` | 3671 | 3671 | 0.998 | 0.998 | 0.981 | 0.997 | 0.000 | 0.000 |
| `sources.satisfied.position` | 3671 | 3671 | 0.998 | 0.998 | 0.981 | 0.997 | 0.000 | 0.000 |
| `sources.satisfied.stability` | 3671 | 3671 | 0.998 | 0.998 | 0.981 | 0.997 | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 3671 | 3671 | 0.995 | 0.995 | 0.963 | 0.995 | 0.000 | 0.000 |
| `sources.satisfied.element` | 3671 | 3671 | 0.995 | 0.995 | 0.982 | 0.993 | 0.000 | 0.000 |
| `sources.satisfied.order` | 3671 | 3671 | 0.998 | 0.998 | 0.981 | 0.997 | 0.000 | 0.000 |

### Confusion matrices (rows: reference, columns: test)

**`needed_class`**

| ref \ test | bidirectional | multipass | random | single | unknown |
|---|---|---|---|---|---|
| bidirectional | 13 | 0 | 0 | 0 | 0 |
| multipass | 0 | 425 | 0 | 0 | 0 |
| random | 0 | 0 | 1131 | 0 | 0 |
| single | 0 | 0 | 0 | 1350 | 0 |
| unknown | 0 | 0 | 0 | 0 | 14 |

**`sources.provided.passes`**

| ref \ test | multi | single | unknown |
|---|---|---|---|
| multi | 249 | 0 | 9 |
| single | 0 | 2 | 0 |
| unknown | 0 | 0 | 3411 |

**`sources.provided.direction`**

| ref \ test | forward | reverse_only | reverse_step | unknown |
|---|---|---|---|---|
| forward | 11 | 0 | 0 | 0 |
| reverse_only | 0 | 1 | 0 | 0 |
| reverse_step | 0 | 0 | 239 | 9 |
| unknown | 0 | 0 | 0 | 3411 |

**`sources.provided.access`**

| ref \ test | contiguous | random | sequential | unknown |
|---|---|---|---|---|
| contiguous | 179 | 0 | 0 | 0 |
| random | 0 | 53 | 0 | 9 |
| sequential | 0 | 0 | 19 | 0 |
| unknown | 0 | 0 | 0 | 3411 |

**`sources.provided.size`**

| ref \ test | exact | finite | none | unknown |
|---|---|---|---|---|
| exact | 242 | 0 | 0 | 9 |
| finite | 0 | 7 | 0 | 0 |
| none | 0 | 0 | 2 | 0 |
| unknown | 0 | 0 | 0 | 3411 |

**`sources.provided.position`**

| ref \ test | none | ordered | unknown |
|---|---|---|---|
| none | 12 | 0 | 0 |
| ordered | 0 | 239 | 9 |
| unknown | 0 | 0 | 3411 |

**`sources.provided.stability`**

| ref \ test | none | unknown |
|---|---|---|
| none | 249 | 9 |
| unknown | 0 | 3413 |

**`sources.provided.mutation`**

| ref \ test | [] | [structural] | [swap,assign,append,structural] | [swap,assign] | unknown |
|---|---|---|---|---|---|
| [] | 60 | 0 | 0 | 0 | 18 |
| [structural] | 0 | 10 | 0 | 0 | 0 |
| [swap,assign,append,structural] | 0 | 0 | 152 | 0 | 0 |
| [swap,assign] | 0 | 0 | 0 | 27 | 0 |
| unknown | 0 | 0 | 0 | 0 | 3404 |

**`sources.provided.element`**

| ref \ test | unknown | value |
|---|---|---|
| unknown | 3080 | 0 |
| value | 18 | 573 |

**`sources.provided.order`**

| ref \ test | none | sequenced | sorted | unknown |
|---|---|---|---|---|
| none | 8 | 0 | 0 | 0 |
| sequenced | 0 | 197 | 0 | 9 |
| sorted | 0 | 0 | 44 | 0 |
| unknown | 0 | 0 | 0 | 3413 |

**`sources.required.passes`**

| ref \ test | multi | restartable | single |
|---|---|---|---|
| multi | 864 | 0 | 0 |
| restartable | 0 | 611 | 0 |
| single | 0 | 0 | 2196 |

**`sources.required.direction`**

| ref \ test | forward | reverse_only | reverse_step |
|---|---|---|---|
| forward | 3657 | 0 | 0 |
| reverse_only | 0 | 13 | 0 |
| reverse_step | 0 | 0 | 1 |

**`sources.required.access`**

| ref \ test | random | sequential | unknown |
|---|---|---|---|
| random | 1157 | 0 | 0 |
| sequential | 0 | 2499 | 0 |
| unknown | 0 | 0 | 15 |

**`sources.required.size`**

| ref \ test | exact | finite | none | unknown |
|---|---|---|---|---|
| exact | 957 | 0 | 0 | 0 |
| finite | 0 | 1671 | 0 | 0 |
| none | 0 | 0 | 1038 | 0 |
| unknown | 0 | 0 | 0 | 5 |

**`sources.required.position`**

| ref \ test | none |
|---|---|
| none | 3671 |

**`sources.required.stability`**

| ref \ test | none |
|---|---|
| none | 3671 |

**`sources.required.mutation`**

| ref \ test | [] | [append] | [assign] | [structural] |
|---|---|---|---|---|
| [] | 3308 | 0 | 0 | 0 |
| [append] | 0 | 100 | 0 | 0 |
| [assign] | 0 | 0 | 256 | 0 |
| [structural] | 0 | 0 | 0 | 7 |

**`sources.required.element`**

| ref \ test | value |
|---|---|
| value | 3671 |

**`sources.required.order`**

| ref \ test | none | sequenced | unknown |
|---|---|---|---|
| none | 1942 | 0 | 0 |
| sequenced | 0 | 1724 | 0 |
| unknown | 0 | 0 | 5 |

**`sources.satisfied.passes`**

| ref \ test | True | undecidable |
|---|---|---|
| True | 251 | 9 |
| undecidable | 0 | 3411 |

**`sources.satisfied.direction`**

| ref \ test | True | undecidable |
|---|---|---|
| True | 251 | 9 |
| undecidable | 0 | 3411 |

**`sources.satisfied.access`**

| ref \ test | False | True | undecidable |
|---|---|---|---|
| False | 1 | 0 | 0 |
| True | 0 | 249 | 9 |
| undecidable | 0 | 0 | 3412 |

**`sources.satisfied.size`**

| ref \ test | False | True | undecidable |
|---|---|---|---|
| False | 3 | 0 | 0 |
| True | 0 | 248 | 9 |
| undecidable | 0 | 0 | 3411 |

**`sources.satisfied.position`**

| ref \ test | True | undecidable |
|---|---|---|
| True | 251 | 9 |
| undecidable | 0 | 3411 |

**`sources.satisfied.stability`**

| ref \ test | True | undecidable |
|---|---|---|
| True | 249 | 9 |
| undecidable | 0 | 3413 |

**`sources.satisfied.mutation`**

| ref \ test | False | True | undecidable |
|---|---|---|---|
| False | 3 | 0 | 0 |
| True | 0 | 246 | 18 |
| undecidable | 0 | 0 | 3404 |

**`sources.satisfied.element`**

| ref \ test | True | undecidable |
|---|---|---|
| True | 573 | 18 |
| undecidable | 0 | 3080 |

**`sources.satisfied.order`**

| ref \ test | False | True | undecidable |
|---|---|---|---|
| False | 3 | 0 | 0 |
| True | 0 | 246 | 9 |
| undecidable | 0 | 0 | 3413 |

