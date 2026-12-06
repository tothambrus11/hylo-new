## Pairwise comparison: test `cpp-frontend-p2` (P2) against reference `cpp-frontend-p3` (P3)

Repositories compared: 4; only in reference: 0; only in test: 0; commit conflicts: 0.

### Detection (schema.md 2.3)

`primary` drops records whose own context is not `src`, or is vendored or generated.

| Scope | Family | ref | test | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|
| all | (all) | 2111 | 2185 | 2111 | 0 | 0.966 | 1.000 |
| all | access | 1647 | 1700 | 1647 | 0 | 0.972 | 1.000 |
| all | library | 227 | 248 | 227 | 0 | 0.891 | 1.000 |
| all | loop | 237 | 237 | 237 | 0 | 1.000 | 1.000 |
| primary | (all) | 1716 | 1790 | 1716 | 0 | 0.959 | 1.000 |
| primary | access | 1371 | 1424 | 1371 | 0 | 0.967 | 1.000 |
| primary | library | 133 | 154 | 133 | 0 | 0.825 | 1.000 |
| primary | loop | 212 | 212 | 212 | 0 | 1.000 | 1.000 |

### Field agreement over 2111 exact matches (scope `all`)

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `kind` | 2111 | 2111 | 0.997 | 0.997 | 0.992 | 0.997 | 0.000 | 0.000 |
| `kind_family` | 2111 | 2111 | 0.997 | 0.997 | 0.992 | 0.997 | 0.000 | 0.000 |
| `stages.ops` | 2111 | 2111 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `stages.forms` | 2111 | 2111 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `terminal_op` | 2111 | 2111 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `uses` | 2111 | 2111 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `consumption.mode` | 2111 | 2111 | 0.998 | 0.998 | 0.997 | 0.998 | 0.000 | 0.000 |
| `consumption.into` | 2111 | 2111 | 0.997 | 1.000 | 0.856 | 0.997 | 0.001 | 0.004 |
| `early_exit` | 2111 | 2111 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `mutation` | 2111 | 2111 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `execution` | 2111 | 2111 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `escapes` | 2111 | 2111 | 0.998 | 0.998 | 0.985 | 0.998 | 0.000 | 0.000 |
| `escape_kinds` | 2111 | 2111 | 0.998 | 0.998 | 0.985 | 0.998 | 0.000 | 0.000 |
| `idiom` | 2111 | 2111 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `nest_depth` | 2111 | 2111 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `joint` | 2111 | 2111 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `retraversal_group` | 2111 | 2111 | 0.998 | 0.998 | 0.981 | 0.998 | 0.000 | 0.000 |
| `needed_class` | 2111 | 2111 | 0.998 | 0.998 | 0.996 | 0.998 | 0.000 | 0.000 |
| `sources.count` | 2111 | 2111 | 0.996 | 0.996 | 0.961 | 0.996 | 0.000 | 0.000 |
| `context.code_role` | 2111 | 2111 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.macro` | 2111 | 2111 | 0.974 | 0.974 | 0.476 | 0.973 | 0.000 | 0.000 |
| `context.vendored` | 2111 | 2111 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generated` | 2111 | 2111 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.header` | 2111 | 2111 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.text_op` | 2111 | 64 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 2111 | 2111 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.generic.dynamic` | 2111 | 2111 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.role` | 2249 | 2240 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.structure.class` | 2249 | 2240 | 0.847 | 1.000 | 0.800 | 0.836 | 0.259 | 0.411 |
| `sources.structure.element_unit` | 2249 | 407 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 2249 | 219 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.provided.passes` | 2249 | 2240 | 0.851 | 1.000 | 0.677 | 0.808 | 0.265 | 0.414 |
| `sources.provided.direction` | 2249 | 2240 | 0.851 | 1.000 | 0.679 | 0.808 | 0.265 | 0.414 |
| `sources.provided.access` | 2249 | 2240 | 0.851 | 1.000 | 0.713 | 0.821 | 0.265 | 0.414 |
| `sources.provided.size` | 2249 | 2240 | 0.851 | 1.000 | 0.690 | 0.806 | 0.265 | 0.414 |
| `sources.provided.position` | 2249 | 2240 | 0.851 | 1.000 | 0.692 | 0.824 | 0.265 | 0.414 |
| `sources.provided.stability` | 2249 | 2240 | 0.851 | 1.000 | 0.690 | 0.806 | 0.265 | 0.414 |
| `sources.provided.mutation` | 2249 | 2240 | 0.851 | 1.000 | 0.779 | 0.829 | 0.265 | 0.414 |
| `sources.provided.element` | 2249 | 2240 | 0.851 | 1.000 | 0.683 | 0.825 | 0.265 | 0.414 |
| `sources.provided.order` | 2249 | 2240 | 0.851 | 1.000 | 0.681 | 0.825 | 0.265 | 0.414 |
| `sources.required.passes` | 2249 | 2240 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.direction` | 2249 | 2240 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.access` | 2249 | 2240 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.size` | 2249 | 2240 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.position` | 2249 | 2240 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required.stability` | 2249 | 2240 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.mutation` | 2249 | 2240 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.element` | 2249 | 2240 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.order` | 2249 | 2240 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.passes` | 2249 | 1034 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.direction` | 2249 | 1034 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.access` | 2249 | 1034 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.size` | 2249 | 1034 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.position` | 2249 | 1034 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 2249 | 1034 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.mutation` | 2249 | 1034 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.element` | 2249 | 1034 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.order` | 2249 | 1034 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.passes` | 2249 | 2240 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.direction` | 2249 | 2240 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.access` | 2249 | 2240 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.size` | 2249 | 2240 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.position` | 2249 | 2240 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.stability` | 2249 | 2240 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.mutation` | 2249 | 2240 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.element` | 2249 | 2240 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.order` | 2249 | 2240 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.inner_required.passes` | 2249 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.direction` | 2249 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.access` | 2249 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.size` | 2249 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.position` | 2249 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.stability` | 2249 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.mutation` | 2249 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.element` | 2249 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.order` | 2249 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.passes` | 2249 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.direction` | 2249 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.access` | 2249 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.size` | 2249 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.position` | 2249 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.stability` | 2249 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.mutation` | 2249 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.element` | 2249 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.declared.order` | 2249 | 2 | 1.000 | n/a | n/a | n/a | 0.001 | 0.001 |
| `sources.satisfied.passes` | 2249 | 2240 | 0.851 | 0.851 | 0.677 | 0.730 | 0.000 | 0.000 |
| `sources.satisfied.direction` | 2249 | 2240 | 0.851 | 0.851 | 0.677 | 0.730 | 0.000 | 0.000 |
| `sources.satisfied.access` | 2249 | 2240 | 0.851 | 0.851 | 0.677 | 0.730 | 0.000 | 0.000 |
| `sources.satisfied.size` | 2249 | 2240 | 0.851 | 0.851 | 0.678 | 0.808 | 0.000 | 0.000 |
| `sources.satisfied.position` | 2249 | 2240 | 0.851 | 0.851 | 0.677 | 0.730 | 0.000 | 0.000 |
| `sources.satisfied.stability` | 2249 | 2240 | 0.851 | 0.851 | 0.678 | 0.808 | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 2249 | 2240 | 0.851 | 0.851 | 0.677 | 0.730 | 0.000 | 0.000 |
| `sources.satisfied.element` | 2249 | 2240 | 0.851 | 0.851 | 0.677 | 0.730 | 0.000 | 0.000 |
| `sources.satisfied.order` | 2249 | 2240 | 0.851 | 0.851 | 0.678 | 0.808 | 0.000 | 0.000 |

### Confusion matrices (rows: reference, columns: test)

**`needed_class`**

| ref \ test | bidirectional | multipass | random | single |
|---|---|---|---|---|
| bidirectional | 22 | 0 | 0 | 0 |
| multipass | 0 | 93 | 0 | 4 |
| random | 0 | 0 | 709 | 0 |
| single | 0 | 0 | 0 | 1283 |

**`sources.provided.passes`**

| ref \ test | (no source) | multi | single | unknown |
|---|---|---|---|---|
| multi | 9 | 1310 | 0 | 332 |
| single | 0 | 0 | 0 | 1 |
| unknown | 0 | 0 | 0 | 597 |

**`sources.provided.direction`**

| ref \ test | (no source) | forward | reverse_step | unknown |
|---|---|---|---|---|
| forward | 0 | 3 | 0 | 1 |
| reverse_step | 9 | 0 | 1307 | 332 |
| unknown | 0 | 0 | 0 | 597 |

**`sources.provided.access`**

| ref \ test | (no source) | contiguous | random | sequential | unknown |
|---|---|---|---|---|---|
| contiguous | 9 | 1244 | 0 | 0 | 253 |
| random | 0 | 0 | 62 | 0 | 6 |
| sequential | 0 | 0 | 0 | 4 | 74 |
| unknown | 0 | 0 | 0 | 0 | 597 |

**`sources.provided.size`**

| ref \ test | (no source) | exact | none | unknown |
|---|---|---|---|---|
| exact | 8 | 1280 | 0 | 328 |
| none | 1 | 0 | 30 | 5 |
| unknown | 0 | 0 | 0 | 597 |

**`sources.provided.position`**

| ref \ test | (no source) | equality | none | ordered | unknown |
|---|---|---|---|---|---|
| equality | 0 | 4 | 0 | 0 | 73 |
| none | 0 | 0 | 0 | 0 | 1 |
| ordered | 9 | 0 | 0 | 1306 | 259 |
| unknown | 0 | 0 | 0 | 0 | 597 |

**`sources.provided.stability`**

| ref \ test | (no source) | none | stable | unknown |
|---|---|---|---|---|
| none | 9 | 1309 | 0 | 260 |
| stable | 0 | 0 | 1 | 73 |
| unknown | 0 | 0 | 0 | 597 |

**`sources.provided.mutation`**

| ref \ test | (no source) | [] | [assign,structural] | [structural] | [swap,assign,append,structural] | [swap,assign] | unknown |
|---|---|---|---|---|---|---|---|
| [] | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| [assign,structural] | 0 | 0 | 3 | 0 | 0 | 0 | 12 |
| [structural] | 0 | 0 | 0 | 1 | 0 | 0 | 2 |
| [swap,assign,append,structural] | 4 | 0 | 0 | 0 | 726 | 0 | 288 |
| [swap,assign] | 5 | 0 | 0 | 0 | 0 | 580 | 30 |
| unknown | 0 | 0 | 0 | 0 | 0 | 0 | 597 |

**`sources.provided.element`**

| ref \ test | (no source) | proxy | reference | unknown | value |
|---|---|---|---|---|---|
| proxy | 0 | 11 | 0 | 6 | 0 |
| reference | 9 | 0 | 1299 | 326 | 0 |
| unknown | 0 | 0 | 0 | 597 | 0 |
| value | 0 | 0 | 0 | 1 | 0 |

**`sources.provided.order`**

| ref \ test | (no source) | none | sequenced | sorted | unknown |
|---|---|---|---|---|---|
| none | 0 | 3 | 0 | 0 | 0 |
| sequenced | 9 | 0 | 1306 | 0 | 319 |
| sorted | 0 | 0 | 0 | 1 | 14 |
| unknown | 0 | 0 | 0 | 0 | 597 |

**`sources.required.passes`**

| ref \ test | (no source) | multi | restartable | single |
|---|---|---|---|---|
| multi | 0 | 7 | 0 | 0 |
| restartable | 4 | 0 | 106 | 0 |
| single | 5 | 0 | 0 | 2127 |

**`sources.required.direction`**

| ref \ test | (no source) | double_ended | forward | reverse_only | reverse_step |
|---|---|---|---|---|---|
| double_ended | 0 | 5 | 0 | 0 | 0 |
| forward | 9 | 0 | 2212 | 0 | 0 |
| reverse_only | 0 | 0 | 0 | 17 | 0 |
| reverse_step | 0 | 0 | 0 | 0 | 6 |

**`sources.required.access`**

| ref \ test | (no source) | contiguous | random | sequential |
|---|---|---|---|---|
| contiguous | 0 | 154 | 0 | 0 |
| random | 0 | 0 | 592 | 0 |
| sequential | 9 | 0 | 0 | 1494 |

**`sources.required.size`**

| ref \ test | (no source) | exact | finite | none |
|---|---|---|---|---|
| exact | 0 | 384 | 0 | 0 |
| finite | 6 | 0 | 165 | 0 |
| none | 3 | 0 | 0 | 1691 |

**`sources.required.position`**

| ref \ test | (no source) | none |
|---|---|---|
| none | 9 | 2240 |

**`sources.required.stability`**

| ref \ test | (no source) | none | stable |
|---|---|---|---|
| none | 9 | 2237 | 0 |
| stable | 0 | 0 | 3 |

**`sources.required.mutation`**

| ref \ test | (no source) | [] | [append] | [assign] | [structural] | [swap] |
|---|---|---|---|---|---|---|
| [] | 9 | 1243 | 0 | 0 | 0 | 0 |
| [append] | 0 | 0 | 132 | 0 | 0 | 0 |
| [assign] | 0 | 0 | 0 | 607 | 0 | 0 |
| [structural] | 0 | 0 | 0 | 0 | 248 | 0 |
| [swap] | 0 | 0 | 0 | 0 | 0 | 10 |

**`sources.required.element`**

| ref \ test | (no source) | reference | value |
|---|---|---|---|
| reference | 0 | 157 | 0 |
| value | 9 | 0 | 2083 |

**`sources.required.order`**

| ref \ test | (no source) | none | sequenced |
|---|---|---|---|
| none | 0 | 1966 | 0 |
| sequenced | 9 | 0 | 274 |

**`sources.satisfied.passes`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 9 | 1310 | 333 |
| undecidable | 0 | 0 | 597 |

**`sources.satisfied.direction`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 9 | 1310 | 333 |
| undecidable | 0 | 0 | 597 |

**`sources.satisfied.access`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 9 | 1310 | 333 |
| undecidable | 0 | 0 | 597 |

**`sources.satisfied.size`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| False | 1 | 2 | 0 | 1 |
| True | 8 | 0 | 1308 | 332 |
| undecidable | 0 | 0 | 0 | 597 |

**`sources.satisfied.position`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 9 | 1310 | 333 |
| undecidable | 0 | 0 | 597 |

**`sources.satisfied.stability`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| False | 0 | 0 | 0 | 3 |
| True | 9 | 0 | 1310 | 330 |
| undecidable | 0 | 0 | 0 | 597 |

**`sources.satisfied.mutation`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 9 | 1310 | 333 |
| undecidable | 0 | 0 | 597 |

**`sources.satisfied.element`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 9 | 1310 | 333 |
| undecidable | 0 | 0 | 597 |

**`sources.satisfied.order`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| False | 0 | 3 | 0 | 0 |
| True | 9 | 0 | 1307 | 333 |
| undecidable | 0 | 0 | 0 | 597 |

