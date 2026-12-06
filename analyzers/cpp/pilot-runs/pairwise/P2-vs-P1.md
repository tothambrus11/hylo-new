## Pairwise comparison: test `cpp-frontend-p1` (P1) against reference `cpp-frontend-p2` (P2)

Repositories compared: 4; only in reference: 0; only in test: 0; commit conflicts: 0.

### Detection (schema.md 2.3)

`primary` drops records whose own context is not `src`, or is vendored or generated.

| Scope | Family | ref | test | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|
| all | (all) | 2185 | 2196 | 2185 | 0 | 0.995 | 1.000 |
| all | access | 1700 | 1709 | 1700 | 0 | 0.999 | 1.000 |
| all | library | 248 | 250 | 248 | 0 | 0.960 | 1.000 |
| all | loop | 237 | 237 | 237 | 0 | 1.000 | 1.000 |
| primary | (all) | 1790 | 1801 | 1790 | 0 | 0.994 | 1.000 |
| primary | access | 1424 | 1431 | 1424 | 0 | 0.999 | 1.000 |
| primary | library | 154 | 158 | 154 | 0 | 0.937 | 1.000 |
| primary | loop | 212 | 212 | 212 | 0 | 1.000 | 1.000 |

### Field agreement over 2185 exact matches (scope `all`)

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `kind` | 2185 | 2185 | 0.996 | 0.996 | 0.990 | 0.996 | 0.000 | 0.000 |
| `kind_family` | 2185 | 2185 | 0.996 | 0.996 | 0.990 | 0.996 | 0.000 | 0.000 |
| `stages.ops` | 2185 | 2185 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `stages.forms` | 2185 | 2185 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `terminal_op` | 2185 | 2185 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `uses` | 2185 | 2185 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `consumption.mode` | 2185 | 2185 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `consumption.into` | 2185 | 2185 | 0.994 | 1.000 | 0.757 | 0.994 | 0.006 | 0.012 |
| `early_exit` | 2185 | 2185 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `mutation` | 2185 | 2185 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `execution` | 2185 | 2185 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `escapes` | 2185 | 2185 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `escape_kinds` | 2185 | 2185 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `idiom` | 2185 | 2185 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `nest_depth` | 2185 | 2185 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `joint` | 2185 | 2185 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `retraversal_group` | 2185 | 2185 | 0.998 | 0.998 | 0.976 | 0.997 | 0.000 | 0.000 |
| `needed_class` | 2185 | 2185 | 0.997 | 0.997 | 0.995 | 0.997 | 0.000 | 0.000 |
| `sources.count` | 2185 | 2185 | 0.992 | 0.992 | 0.920 | 0.991 | 0.000 | 0.000 |
| `context.code_role` | 2185 | 2185 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.macro` | 2185 | 2185 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.vendored` | 2185 | 2185 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generated` | 2185 | 2185 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.header` | 2185 | 2185 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.text_op` | 2185 | 86 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 2185 | 2185 | 1.000 | 1.000 | 0.000 | 1.000 | 0.000 | 0.000 |
| `context.generic.dynamic` | 2185 | 2185 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.role` | 2322 | 2304 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.structure.class` | 2322 | 2304 | 0.433 | n/a | 0.000 | 0.399 | 0.430 | 0.995 |
| `sources.structure.element_unit` | 2322 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 2322 | 219 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.provided.passes` | 2322 | 2304 | 0.436 | n/a | 0.000 | 0.052 | 0.432 | 0.995 |
| `sources.provided.direction` | 2322 | 2304 | 0.436 | n/a | 0.000 | 0.292 | 0.432 | 0.995 |
| `sources.provided.access` | 2322 | 2304 | 0.436 | n/a | 0.000 | 0.346 | 0.432 | 0.995 |
| `sources.provided.size` | 2322 | 2304 | 0.436 | n/a | 0.000 | 0.291 | 0.432 | 0.995 |
| `sources.provided.position` | 2322 | 2304 | 0.436 | n/a | 0.000 | 0.292 | 0.432 | 0.995 |
| `sources.provided.stability` | 2322 | 2304 | 0.436 | n/a | 0.000 | 0.292 | 0.432 | 0.995 |
| `sources.provided.mutation` | 2322 | 2304 | 0.436 | n/a | 0.000 | 0.365 | 0.432 | 0.995 |
| `sources.provided.element` | 2322 | 2304 | 0.436 | n/a | 0.000 | 0.292 | 0.432 | 0.995 |
| `sources.provided.order` | 2322 | 2304 | 0.436 | n/a | 0.000 | 0.348 | 0.432 | 0.995 |
| `sources.required.passes` | 2322 | 2304 | 1.000 | 1.000 | 0.996 | 1.000 | 0.000 | 0.000 |
| `sources.required.direction` | 2322 | 2304 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.access` | 2322 | 2304 | 0.999 | 0.999 | 0.998 | 0.999 | 0.000 | 0.000 |
| `sources.required.size` | 2322 | 2304 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.position` | 2322 | 2304 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.stability` | 2322 | 2304 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.mutation` | 2322 | 2304 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.element` | 2322 | 2304 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.order` | 2322 | 2304 | 0.993 | 0.994 | 0.971 | 0.993 | 0.002 | 0.005 |
| `sources.used.passes` | 2322 | 289 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.direction` | 2322 | 289 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.access` | 2322 | 289 | 0.993 | 0.993 | 0.985 | 0.987 | 0.000 | 0.000 |
| `sources.used.size` | 2322 | 289 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.position` | 2322 | 289 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 2322 | 289 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.mutation` | 2322 | 289 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.element` | 2322 | 289 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.order` | 2322 | 289 | 0.955 | 0.955 | 0.857 | 0.934 | 0.000 | 0.000 |
| `sources.required_min.passes` | 2322 | 2304 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.direction` | 2322 | 2304 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.access` | 2322 | 2304 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.size` | 2322 | 2304 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.position` | 2322 | 2304 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.stability` | 2322 | 2304 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.mutation` | 2322 | 2304 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.element` | 2322 | 2304 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.order` | 2322 | 2304 | 0.993 | 0.994 | 0.970 | 0.993 | 0.002 | 0.005 |
| `sources.inner_required.passes` | 2322 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.direction` | 2322 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.access` | 2322 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.size` | 2322 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.position` | 2322 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.stability` | 2322 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.mutation` | 2322 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.element` | 2322 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.order` | 2322 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.passes` | 2322 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.direction` | 2322 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.access` | 2322 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.size` | 2322 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.position` | 2322 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.stability` | 2322 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.mutation` | 2322 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.element` | 2322 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.order` | 2322 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.satisfied.passes` | 2322 | 2304 | 0.436 | 0.436 | 0.000 | 0.052 | 0.000 | 0.000 |
| `sources.satisfied.direction` | 2322 | 2304 | 0.436 | 0.436 | 0.000 | 0.052 | 0.000 | 0.000 |
| `sources.satisfied.access` | 2322 | 2304 | 0.436 | 0.436 | 0.000 | 0.052 | 0.000 | 0.000 |
| `sources.satisfied.size` | 2322 | 2304 | 0.436 | 0.436 | 0.000 | 0.292 | 0.000 | 0.000 |
| `sources.satisfied.position` | 2322 | 2304 | 0.436 | 0.436 | 0.000 | 0.052 | 0.000 | 0.000 |
| `sources.satisfied.stability` | 2322 | 2304 | 0.436 | 0.436 | 0.000 | 0.052 | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 2322 | 2304 | 0.436 | 0.436 | 0.000 | 0.052 | 0.000 | 0.000 |
| `sources.satisfied.element` | 2322 | 2304 | 0.436 | 0.436 | 0.000 | 0.052 | 0.000 | 0.000 |
| `sources.satisfied.order` | 2322 | 2304 | 0.436 | 0.436 | 0.000 | 0.292 | 0.000 | 0.000 |

### Confusion matrices (rows: reference, columns: test)

**`needed_class`**

| ref \ test | bidirectional | multipass | random | single |
|---|---|---|---|---|
| bidirectional | 22 | 0 | 0 | 0 |
| multipass | 0 | 99 | 1 | 3 |
| random | 0 | 0 | 738 | 0 |
| single | 0 | 1 | 1 | 1320 |

**`sources.provided.passes`**

| ref \ test | (no source) | multi | unknown |
|---|---|---|---|
| (no source) | 0 | 0 | 6 |
| multi | 12 | 0 | 1300 |
| unknown | 0 | 0 | 1004 |

**`sources.provided.direction`**

| ref \ test | (no source) | forward | reverse_step | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 6 |
| forward | 0 | 0 | 0 | 3 |
| reverse_step | 12 | 0 | 0 | 1297 |
| unknown | 0 | 0 | 0 | 1004 |

**`sources.provided.access`**

| ref \ test | (no source) | contiguous | random | sequential | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 6 |
| contiguous | 12 | 0 | 0 | 0 | 1234 |
| random | 0 | 0 | 0 | 0 | 62 |
| sequential | 0 | 0 | 0 | 0 | 4 |
| unknown | 0 | 0 | 0 | 0 | 1004 |

**`sources.provided.size`**

| ref \ test | (no source) | exact | none | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 6 |
| exact | 12 | 0 | 0 | 1270 |
| none | 0 | 0 | 0 | 30 |
| unknown | 0 | 0 | 0 | 1004 |

**`sources.provided.position`**

| ref \ test | (no source) | equality | ordered | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 6 |
| equality | 0 | 0 | 0 | 4 |
| ordered | 12 | 0 | 0 | 1296 |
| unknown | 0 | 0 | 0 | 1004 |

**`sources.provided.stability`**

| ref \ test | (no source) | none | stable | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 6 |
| none | 12 | 0 | 0 | 1299 |
| stable | 0 | 0 | 0 | 1 |
| unknown | 0 | 0 | 0 | 1004 |

**`sources.provided.mutation`**

| ref \ test | (no source) | [assign,structural] | [structural] | [swap,assign,append,structural] | [swap,assign] | unknown |
|---|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 0 | 6 |
| [assign,structural] | 0 | 0 | 0 | 0 | 0 | 3 |
| [structural] | 0 | 0 | 0 | 0 | 0 | 1 |
| [swap,assign,append,structural] | 10 | 0 | 0 | 0 | 0 | 718 |
| [swap,assign] | 2 | 0 | 0 | 0 | 0 | 578 |
| unknown | 0 | 0 | 0 | 0 | 0 | 1004 |

**`sources.provided.element`**

| ref \ test | (no source) | proxy | reference | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 6 |
| proxy | 0 | 0 | 0 | 11 |
| reference | 12 | 0 | 0 | 1289 |
| unknown | 0 | 0 | 0 | 1004 |

**`sources.provided.order`**

| ref \ test | (no source) | none | sequenced | sorted | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 6 |
| none | 0 | 0 | 0 | 0 | 3 |
| sequenced | 12 | 0 | 0 | 0 | 1296 |
| sorted | 0 | 0 | 0 | 0 | 1 |
| unknown | 0 | 0 | 0 | 0 | 1004 |

**`sources.required.passes`**

| ref \ test | (no source) | multi | restartable | single |
|---|---|---|---|---|
| (no source) | 0 | 0 | 1 | 5 |
| multi | 0 | 11 | 0 | 0 |
| restartable | 3 | 0 | 108 | 1 |
| single | 9 | 0 | 0 | 2184 |

**`sources.required.direction`**

| ref \ test | (no source) | double_ended | forward | reverse_only | reverse_step |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 6 | 0 | 0 |
| double_ended | 0 | 5 | 0 | 0 | 0 |
| forward | 12 | 0 | 2276 | 0 | 0 |
| reverse_only | 0 | 0 | 0 | 17 | 0 |
| reverse_step | 0 | 0 | 0 | 0 | 6 |

**`sources.required.access`**

| ref \ test | (no source) | contiguous | random | sequential |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 6 |
| contiguous | 0 | 154 | 0 | 0 |
| random | 0 | 0 | 621 | 0 |
| sequential | 12 | 0 | 2 | 1527 |

**`sources.required.size`**

| ref \ test | (no source) | exact | finite | none |
|---|---|---|---|---|
| (no source) | 0 | 0 | 6 | 0 |
| exact | 0 | 389 | 0 | 0 |
| finite | 10 | 0 | 163 | 0 |
| none | 2 | 0 | 0 | 1752 |

**`sources.required.position`**

| ref \ test | (no source) | equality | none |
|---|---|---|---|
| (no source) | 0 | 0 | 6 |
| equality | 0 | 2 | 0 |
| none | 12 | 0 | 2302 |

**`sources.required.stability`**

| ref \ test | (no source) | none | stable |
|---|---|---|---|
| (no source) | 0 | 6 | 0 |
| none | 12 | 2301 | 0 |
| stable | 0 | 0 | 3 |

**`sources.required.mutation`**

| ref \ test | (no source) | [] | [append] | [assign] | [structural] | [swap] |
|---|---|---|---|---|---|---|
| (no source) | 0 | 6 | 0 | 0 | 0 | 0 |
| [] | 12 | 1274 | 0 | 0 | 0 | 0 |
| [append] | 0 | 0 | 132 | 0 | 0 | 0 |
| [assign] | 0 | 0 | 0 | 623 | 0 | 0 |
| [structural] | 0 | 0 | 0 | 0 | 265 | 0 |
| [swap] | 0 | 0 | 0 | 0 | 0 | 10 |

**`sources.required.element`**

| ref \ test | (no source) | reference | value |
|---|---|---|---|
| (no source) | 0 | 0 | 6 |
| reference | 0 | 157 | 0 |
| value | 12 | 0 | 2147 |

**`sources.required.order`**

| ref \ test | (no source) | none | sequenced | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 6 |
| none | 2 | 2006 | 13 | 2 |
| sequenced | 10 | 0 | 279 | 0 |
| unknown | 0 | 0 | 0 | 4 |

**`sources.satisfied.passes`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 6 |
| True | 12 | 0 | 1300 |
| undecidable | 0 | 0 | 1004 |

**`sources.satisfied.direction`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 6 |
| True | 12 | 0 | 1300 |
| undecidable | 0 | 0 | 1004 |

**`sources.satisfied.access`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 6 |
| True | 12 | 0 | 1300 |
| undecidable | 0 | 0 | 1004 |

**`sources.satisfied.size`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 6 |
| False | 0 | 0 | 0 | 2 |
| True | 12 | 0 | 0 | 1298 |
| undecidable | 0 | 0 | 0 | 1004 |

**`sources.satisfied.position`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 6 |
| True | 12 | 0 | 1300 |
| undecidable | 0 | 0 | 1004 |

**`sources.satisfied.stability`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 6 |
| True | 12 | 0 | 1300 |
| undecidable | 0 | 0 | 1004 |

**`sources.satisfied.mutation`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 6 |
| True | 12 | 0 | 1300 |
| undecidable | 0 | 0 | 1004 |

**`sources.satisfied.element`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 6 |
| True | 12 | 0 | 1300 |
| undecidable | 0 | 0 | 1004 |

**`sources.satisfied.order`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 6 |
| False | 0 | 0 | 0 | 3 |
| True | 12 | 0 | 0 | 1297 |
| undecidable | 0 | 0 | 0 | 1004 |

