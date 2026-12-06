## Pairwise comparison: test `cpp-frontend-p1` (P1) against reference `cpp-frontend-p3` (P3)

Repositories compared: 4; only in reference: 0; only in test: 0; commit conflicts: 0.

### Detection (schema.md 2.3)

`primary` drops records whose own context is not `src`, or is vendored or generated.

| Scope | Family | ref | test | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|
| all | (all) | 2111 | 2196 | 2111 | 0 | 0.961 | 1.000 |
| all | access | 1647 | 1709 | 1647 | 0 | 0.972 | 1.000 |
| all | library | 227 | 250 | 227 | 0 | 0.852 | 1.000 |
| all | loop | 237 | 237 | 237 | 0 | 1.000 | 1.000 |
| primary | (all) | 1716 | 1801 | 1716 | 0 | 0.953 | 1.000 |
| primary | access | 1371 | 1431 | 1371 | 0 | 0.966 | 1.000 |
| primary | library | 133 | 158 | 133 | 0 | 0.766 | 1.000 |
| primary | loop | 212 | 212 | 212 | 0 | 1.000 | 1.000 |

### Field agreement over 2111 exact matches (scope `all`)

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `kind` | 2111 | 2111 | 0.993 | 0.993 | 0.982 | 0.993 | 0.000 | 0.000 |
| `kind_family` | 2111 | 2111 | 0.993 | 0.993 | 0.982 | 0.992 | 0.000 | 0.000 |
| `stages.ops` | 2111 | 2111 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `stages.forms` | 2111 | 2111 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `terminal_op` | 2111 | 2111 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `uses` | 2111 | 2111 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `consumption.mode` | 2111 | 2111 | 0.998 | 0.998 | 0.997 | 0.998 | 0.000 | 0.000 |
| `consumption.into` | 2111 | 2111 | 0.991 | 1.000 | 0.545 | 0.991 | 0.001 | 0.010 |
| `early_exit` | 2111 | 2111 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `mutation` | 2111 | 2111 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `execution` | 2111 | 2111 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `escapes` | 2111 | 2111 | 0.998 | 0.998 | 0.985 | 0.998 | 0.000 | 0.000 |
| `escape_kinds` | 2111 | 2111 | 0.998 | 0.998 | 0.985 | 0.998 | 0.000 | 0.000 |
| `idiom` | 2111 | 2111 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `nest_depth` | 2111 | 2111 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `joint` | 2111 | 2111 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `retraversal_group` | 2111 | 2111 | 0.997 | 0.997 | 0.966 | 0.996 | 0.000 | 0.000 |
| `needed_class` | 2111 | 2111 | 0.996 | 0.996 | 0.993 | 0.995 | 0.000 | 0.000 |
| `sources.count` | 2111 | 2111 | 0.990 | 0.990 | 0.903 | 0.989 | 0.000 | 0.000 |
| `context.code_role` | 2111 | 2111 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.macro` | 2111 | 2111 | 0.974 | 0.974 | 0.476 | 0.973 | 0.000 | 0.000 |
| `context.vendored` | 2111 | 2111 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generated` | 2111 | 2111 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.header` | 2111 | 2111 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.text_op` | 2111 | 64 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 2111 | 2111 | 1.000 | 1.000 | 0.000 | 1.000 | 0.000 | 0.000 |
| `context.generic.dynamic` | 2111 | 2111 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.role` | 2252 | 2230 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.structure.class` | 2252 | 2230 | 0.261 | n/a | 0.000 | 0.221 | 0.258 | 0.992 |
| `sources.structure.element_unit` | 2252 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 2252 | 219 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.provided.passes` | 2252 | 2230 | 0.268 | n/a | 0.000 | 0.046 | 0.265 | 0.992 |
| `sources.provided.direction` | 2252 | 2230 | 0.268 | n/a | 0.000 | 0.046 | 0.265 | 0.992 |
| `sources.provided.access` | 2252 | 2230 | 0.268 | n/a | 0.000 | 0.126 | 0.265 | 0.992 |
| `sources.provided.size` | 2252 | 2230 | 0.268 | n/a | 0.000 | 0.043 | 0.265 | 0.992 |
| `sources.provided.position` | 2252 | 2230 | 0.268 | n/a | 0.000 | 0.129 | 0.265 | 0.992 |
| `sources.provided.stability` | 2252 | 2230 | 0.268 | n/a | 0.000 | 0.039 | 0.265 | 0.992 |
| `sources.provided.mutation` | 2252 | 2230 | 0.268 | n/a | 0.000 | 0.181 | 0.265 | 0.992 |
| `sources.provided.element` | 2252 | 2230 | 0.268 | n/a | 0.000 | 0.133 | 0.265 | 0.992 |
| `sources.provided.order` | 2252 | 2230 | 0.268 | n/a | 0.000 | 0.133 | 0.265 | 0.992 |
| `sources.required.passes` | 2252 | 2230 | 1.000 | 1.000 | 0.995 | 1.000 | 0.000 | 0.000 |
| `sources.required.direction` | 2252 | 2230 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.access` | 2252 | 2230 | 0.999 | 0.999 | 0.998 | 0.999 | 0.000 | 0.000 |
| `sources.required.size` | 2252 | 2230 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.position` | 2252 | 2230 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required.stability` | 2252 | 2230 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.mutation` | 2252 | 2230 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.element` | 2252 | 2230 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.order` | 2252 | 2230 | 0.993 | 0.994 | 0.969 | 0.992 | 0.000 | 0.002 |
| `sources.used.passes` | 2252 | 289 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.direction` | 2252 | 289 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.access` | 2252 | 289 | 0.993 | 0.993 | 0.985 | 0.987 | 0.000 | 0.000 |
| `sources.used.size` | 2252 | 289 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.position` | 2252 | 289 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 2252 | 289 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.mutation` | 2252 | 289 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.element` | 2252 | 289 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.order` | 2252 | 289 | 0.955 | 0.955 | 0.857 | 0.934 | 0.000 | 0.000 |
| `sources.required_min.passes` | 2252 | 2230 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.direction` | 2252 | 2230 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.access` | 2252 | 2230 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.size` | 2252 | 2230 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.position` | 2252 | 2230 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.stability` | 2252 | 2230 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.mutation` | 2252 | 2230 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.element` | 2252 | 2230 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.order` | 2252 | 2230 | 0.993 | 0.994 | 0.969 | 0.992 | 0.000 | 0.002 |
| `sources.inner_required.passes` | 2252 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.direction` | 2252 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.access` | 2252 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.size` | 2252 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.position` | 2252 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.stability` | 2252 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.mutation` | 2252 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.element` | 2252 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.order` | 2252 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.passes` | 2252 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.direction` | 2252 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.access` | 2252 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.size` | 2252 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.position` | 2252 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.stability` | 2252 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.mutation` | 2252 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.element` | 2252 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.order` | 2252 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.satisfied.passes` | 2252 | 2230 | 0.268 | 0.268 | 0.000 | -0.367 | 0.000 | 0.000 |
| `sources.satisfied.direction` | 2252 | 2230 | 0.268 | 0.268 | 0.000 | -0.367 | 0.000 | 0.000 |
| `sources.satisfied.access` | 2252 | 2230 | 0.268 | 0.268 | 0.000 | -0.367 | 0.000 | 0.000 |
| `sources.satisfied.size` | 2252 | 2230 | 0.268 | 0.268 | 0.000 | 0.046 | 0.000 | 0.000 |
| `sources.satisfied.position` | 2252 | 2230 | 0.268 | 0.268 | 0.000 | -0.367 | 0.000 | 0.000 |
| `sources.satisfied.stability` | 2252 | 2230 | 0.268 | 0.268 | 0.000 | 0.046 | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 2252 | 2230 | 0.268 | 0.268 | 0.000 | -0.367 | 0.000 | 0.000 |
| `sources.satisfied.element` | 2252 | 2230 | 0.268 | 0.268 | 0.000 | -0.367 | 0.000 | 0.000 |
| `sources.satisfied.order` | 2252 | 2230 | 0.268 | 0.268 | 0.000 | 0.046 | 0.000 | 0.000 |

### Confusion matrices (rows: reference, columns: test)

**`needed_class`**

| ref \ test | bidirectional | multipass | random | single |
|---|---|---|---|---|
| bidirectional | 22 | 0 | 0 | 0 |
| multipass | 0 | 91 | 1 | 5 |
| random | 0 | 0 | 709 | 0 |
| single | 0 | 1 | 1 | 1281 |

**`sources.provided.passes`**

| ref \ test | (no source) | multi | single | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 3 |
| multi | 19 | 0 | 0 | 1632 |
| single | 0 | 0 | 0 | 1 |
| unknown | 0 | 0 | 0 | 597 |

**`sources.provided.direction`**

| ref \ test | (no source) | forward | reverse_step | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 3 |
| forward | 0 | 0 | 0 | 4 |
| reverse_step | 19 | 0 | 0 | 1629 |
| unknown | 0 | 0 | 0 | 597 |

**`sources.provided.access`**

| ref \ test | (no source) | contiguous | random | sequential | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 3 |
| contiguous | 19 | 0 | 0 | 0 | 1487 |
| random | 0 | 0 | 0 | 0 | 68 |
| sequential | 0 | 0 | 0 | 0 | 78 |
| unknown | 0 | 0 | 0 | 0 | 597 |

**`sources.provided.size`**

| ref \ test | (no source) | exact | none | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 3 |
| exact | 18 | 0 | 0 | 1598 |
| none | 1 | 0 | 0 | 35 |
| unknown | 0 | 0 | 0 | 597 |

**`sources.provided.position`**

| ref \ test | (no source) | equality | none | ordered | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 3 |
| equality | 0 | 0 | 0 | 0 | 77 |
| none | 0 | 0 | 0 | 0 | 1 |
| ordered | 19 | 0 | 0 | 0 | 1555 |
| unknown | 0 | 0 | 0 | 0 | 597 |

**`sources.provided.stability`**

| ref \ test | (no source) | none | stable | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 3 |
| none | 19 | 0 | 0 | 1559 |
| stable | 0 | 0 | 0 | 74 |
| unknown | 0 | 0 | 0 | 597 |

**`sources.provided.mutation`**

| ref \ test | (no source) | [] | [assign,structural] | [structural] | [swap,assign,append,structural] | [swap,assign] | unknown |
|---|---|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 0 | 0 | 3 |
| [] | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| [assign,structural] | 0 | 0 | 0 | 0 | 0 | 0 | 15 |
| [structural] | 0 | 0 | 0 | 0 | 0 | 0 | 3 |
| [swap,assign,append,structural] | 12 | 0 | 0 | 0 | 0 | 0 | 1006 |
| [swap,assign] | 7 | 0 | 0 | 0 | 0 | 0 | 608 |
| unknown | 0 | 0 | 0 | 0 | 0 | 0 | 597 |

**`sources.provided.element`**

| ref \ test | (no source) | proxy | reference | unknown | value |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 3 | 0 |
| proxy | 0 | 0 | 0 | 17 | 0 |
| reference | 19 | 0 | 0 | 1615 | 0 |
| unknown | 0 | 0 | 0 | 597 | 0 |
| value | 0 | 0 | 0 | 1 | 0 |

**`sources.provided.order`**

| ref \ test | (no source) | none | sequenced | sorted | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 3 |
| none | 0 | 0 | 0 | 0 | 3 |
| sequenced | 19 | 0 | 0 | 0 | 1615 |
| sorted | 0 | 0 | 0 | 0 | 15 |
| unknown | 0 | 0 | 0 | 0 | 597 |

**`sources.required.passes`**

| ref \ test | (no source) | multi | restartable | single |
|---|---|---|---|---|
| (no source) | 0 | 0 | 1 | 2 |
| multi | 0 | 7 | 0 | 0 |
| restartable | 5 | 0 | 104 | 1 |
| single | 14 | 0 | 0 | 2118 |

**`sources.required.direction`**

| ref \ test | (no source) | double_ended | forward | reverse_only | reverse_step |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 3 | 0 | 0 |
| double_ended | 0 | 5 | 0 | 0 | 0 |
| forward | 19 | 0 | 2202 | 0 | 0 |
| reverse_only | 0 | 0 | 0 | 17 | 0 |
| reverse_step | 0 | 0 | 0 | 0 | 6 |

**`sources.required.access`**

| ref \ test | (no source) | contiguous | random | sequential |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 3 |
| contiguous | 0 | 154 | 0 | 0 |
| random | 0 | 0 | 592 | 0 |
| sequential | 19 | 0 | 2 | 1482 |

**`sources.required.size`**

| ref \ test | (no source) | exact | finite | none |
|---|---|---|---|---|
| (no source) | 0 | 0 | 3 | 0 |
| exact | 0 | 384 | 0 | 0 |
| finite | 15 | 0 | 156 | 0 |
| none | 4 | 0 | 0 | 1690 |

**`sources.required.position`**

| ref \ test | (no source) | none |
|---|---|---|
| (no source) | 0 | 3 |
| none | 19 | 2230 |

**`sources.required.stability`**

| ref \ test | (no source) | none | stable |
|---|---|---|---|
| (no source) | 0 | 3 | 0 |
| none | 19 | 2227 | 0 |
| stable | 0 | 0 | 3 |

**`sources.required.mutation`**

| ref \ test | (no source) | [] | [append] | [assign] | [structural] | [swap] |
|---|---|---|---|---|---|---|
| (no source) | 0 | 3 | 0 | 0 | 0 | 0 |
| [] | 19 | 1233 | 0 | 0 | 0 | 0 |
| [append] | 0 | 0 | 132 | 0 | 0 | 0 |
| [assign] | 0 | 0 | 0 | 607 | 0 | 0 |
| [structural] | 0 | 0 | 0 | 0 | 248 | 0 |
| [swap] | 0 | 0 | 0 | 0 | 0 | 10 |

**`sources.required.element`**

| ref \ test | (no source) | reference | value |
|---|---|---|---|
| (no source) | 0 | 0 | 3 |
| reference | 0 | 157 | 0 |
| value | 19 | 0 | 2073 |

**`sources.required.order`**

| ref \ test | (no source) | none | sequenced | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 3 |
| none | 1 | 1950 | 13 | 2 |
| sequenced | 18 | 0 | 265 | 0 |

**`sources.satisfied.passes`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 3 |
| True | 19 | 0 | 1633 |
| undecidable | 0 | 0 | 597 |

**`sources.satisfied.direction`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 3 |
| True | 19 | 0 | 1633 |
| undecidable | 0 | 0 | 597 |

**`sources.satisfied.access`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 3 |
| True | 19 | 0 | 1633 |
| undecidable | 0 | 0 | 597 |

**`sources.satisfied.size`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 3 |
| False | 1 | 0 | 0 | 3 |
| True | 18 | 0 | 0 | 1630 |
| undecidable | 0 | 0 | 0 | 597 |

**`sources.satisfied.position`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 3 |
| True | 19 | 0 | 1633 |
| undecidable | 0 | 0 | 597 |

**`sources.satisfied.stability`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 3 |
| False | 0 | 0 | 0 | 3 |
| True | 19 | 0 | 0 | 1630 |
| undecidable | 0 | 0 | 0 | 597 |

**`sources.satisfied.mutation`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 3 |
| True | 19 | 0 | 1633 |
| undecidable | 0 | 0 | 597 |

**`sources.satisfied.element`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 3 |
| True | 19 | 0 | 1633 |
| undecidable | 0 | 0 | 597 |

**`sources.satisfied.order`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 3 |
| False | 0 | 0 | 0 | 3 |
| True | 19 | 0 | 0 | 1630 |
| undecidable | 0 | 0 | 0 | 597 |

