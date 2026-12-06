## Pairwise comparison: test `cpp-frontend-p3` (P3) against reference `cpp-frontend-f` (F)

Repositories compared: 1; only in reference: 0; only in test: 3; commit conflicts: 0.

### Detection (schema.md 2.3)

`primary` drops records whose own context is not `src`, or is vendored or generated.

| Scope | Family | ref | test | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|
| all | (all) | 418 | 426 | 418 | 0 | 0.981 | 1.000 |
| all | access | 336 | 344 | 336 | 0 | 0.977 | 1.000 |
| all | library | 15 | 15 | 15 | 0 | 1.000 | 1.000 |
| all | loop | 67 | 67 | 67 | 0 | 1.000 | 1.000 |
| primary | (all) | 221 | 229 | 221 | 0 | 0.965 | 1.000 |
| primary | access | 162 | 170 | 162 | 0 | 0.953 | 1.000 |
| primary | library | 11 | 11 | 11 | 0 | 1.000 | 1.000 |
| primary | loop | 48 | 48 | 48 | 0 | 1.000 | 1.000 |

### Field agreement over 418 exact matches (scope `all`)

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `kind` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.002 | 0.002 |
| `kind_family` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `stages.ops` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `stages.forms` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `terminal_op` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `uses` | 418 | 418 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `consumption.mode` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `consumption.into` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `early_exit` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `mutation` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `execution` | 418 | 418 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `escapes` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `escape_kinds` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `idiom` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `nest_depth` | 418 | 418 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `joint` | 418 | 418 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `retraversal_group` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `needed_class` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.count` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.code_role` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.macro` | 418 | 418 | 0.988 | 0.988 | 0.952 | 0.984 | 0.000 | 0.000 |
| `context.vendored` | 418 | 418 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generated` | 418 | 418 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.header` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.text_op` | 418 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 418 | 418 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generic.dynamic` | 418 | 418 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.role` | 447 | 447 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.structure.class` | 447 | 447 | 0.978 | 1.000 | 0.962 | 0.972 | 0.289 | 0.280 |
| `sources.structure.element_unit` | 447 | 249 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 447 | 72 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.provided.passes` | 447 | 447 | 0.978 | 1.000 | 0.945 | 0.962 | 0.289 | 0.280 |
| `sources.provided.direction` | 447 | 447 | 0.978 | 1.000 | 0.945 | 0.962 | 0.289 | 0.280 |
| `sources.provided.access` | 447 | 447 | 0.978 | 1.000 | 0.945 | 0.962 | 0.289 | 0.280 |
| `sources.provided.size` | 447 | 447 | 0.978 | 1.000 | 0.953 | 0.971 | 0.289 | 0.280 |
| `sources.provided.position` | 447 | 447 | 0.978 | 1.000 | 0.945 | 0.962 | 0.289 | 0.280 |
| `sources.provided.stability` | 447 | 447 | 0.978 | 1.000 | 0.945 | 0.962 | 0.289 | 0.280 |
| `sources.provided.mutation` | 447 | 447 | 0.978 | 1.000 | 0.961 | 0.969 | 0.289 | 0.280 |
| `sources.provided.element` | 447 | 447 | 0.978 | 1.000 | 0.945 | 0.962 | 0.289 | 0.280 |
| `sources.provided.order` | 447 | 447 | 0.978 | 1.000 | 0.945 | 0.962 | 0.289 | 0.280 |
| `sources.required.passes` | 447 | 447 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.direction` | 447 | 447 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.access` | 447 | 447 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.size` | 447 | 447 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.position` | 447 | 447 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required.stability` | 447 | 447 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required.mutation` | 447 | 447 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.element` | 447 | 447 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.order` | 447 | 447 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.passes` | 447 | 117 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.direction` | 447 | 117 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.access` | 447 | 117 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.size` | 447 | 117 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.position` | 447 | 117 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 447 | 117 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.used.mutation` | 447 | 117 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.element` | 447 | 117 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.order` | 447 | 117 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.passes` | 447 | 447 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.direction` | 447 | 447 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.access` | 447 | 447 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.size` | 447 | 447 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.position` | 447 | 447 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.stability` | 447 | 447 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.mutation` | 447 | 447 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.element` | 447 | 447 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.order` | 447 | 447 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.inner_required.passes` | 447 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.direction` | 447 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.access` | 447 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.size` | 447 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.position` | 447 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.stability` | 447 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.mutation` | 447 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.element` | 447 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.order` | 447 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.passes` | 447 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.direction` | 447 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.access` | 447 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.size` | 447 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.position` | 447 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.stability` | 447 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.mutation` | 447 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.element` | 447 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.order` | 447 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.passes` | 447 | 447 | 0.978 | 0.978 | 0.945 | 0.962 | 0.000 | 0.000 |
| `sources.satisfied.direction` | 447 | 447 | 0.978 | 0.978 | 0.945 | 0.962 | 0.000 | 0.000 |
| `sources.satisfied.access` | 447 | 447 | 0.978 | 0.978 | 0.945 | 0.962 | 0.000 | 0.000 |
| `sources.satisfied.size` | 447 | 447 | 0.978 | 0.978 | 0.946 | 0.972 | 0.000 | 0.000 |
| `sources.satisfied.position` | 447 | 447 | 0.978 | 0.978 | 0.945 | 0.962 | 0.000 | 0.000 |
| `sources.satisfied.stability` | 447 | 447 | 0.978 | 0.978 | 0.945 | 0.962 | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 447 | 447 | 0.978 | 0.978 | 0.945 | 0.962 | 0.000 | 0.000 |
| `sources.satisfied.element` | 447 | 447 | 0.978 | 0.978 | 0.945 | 0.962 | 0.000 | 0.000 |
| `sources.satisfied.order` | 447 | 447 | 0.978 | 0.978 | 0.945 | 0.962 | 0.000 | 0.000 |

### Confusion matrices (rows: reference, columns: test)

**`needed_class`**

| ref \ test | multipass | random | single |
|---|---|---|---|
| multipass | 20 | 0 | 0 |
| random | 0 | 125 | 0 |
| single | 0 | 0 | 273 |

**`sources.provided.passes`**

| ref \ test | multi | unknown |
|---|---|---|
| multi | 315 | 3 |
| unknown | 7 | 122 |

**`sources.provided.direction`**

| ref \ test | reverse_step | unknown |
|---|---|---|
| reverse_step | 315 | 3 |
| unknown | 7 | 122 |

**`sources.provided.access`**

| ref \ test | contiguous | unknown |
|---|---|---|
| contiguous | 315 | 3 |
| unknown | 7 | 122 |

**`sources.provided.size`**

| ref \ test | exact | none | unknown |
|---|---|---|---|
| exact | 292 | 0 | 3 |
| none | 0 | 23 | 0 |
| unknown | 7 | 0 | 122 |

**`sources.provided.position`**

| ref \ test | ordered | unknown |
|---|---|---|
| ordered | 315 | 3 |
| unknown | 7 | 122 |

**`sources.provided.stability`**

| ref \ test | none | unknown |
|---|---|---|
| none | 315 | 3 |
| unknown | 7 | 122 |

**`sources.provided.mutation`**

| ref \ test | [swap,assign,append,structural] | [swap,assign] | unknown |
|---|---|---|---|
| [swap,assign,append,structural] | 250 | 0 | 3 |
| [swap,assign] | 0 | 65 | 0 |
| unknown | 7 | 0 | 122 |

**`sources.provided.element`**

| ref \ test | reference | unknown |
|---|---|---|
| reference | 315 | 3 |
| unknown | 7 | 122 |

**`sources.provided.order`**

| ref \ test | sequenced | unknown |
|---|---|---|
| sequenced | 315 | 3 |
| unknown | 7 | 122 |

**`sources.required.passes`**

| ref \ test | multi | restartable | single |
|---|---|---|---|
| multi | 2 | 0 | 0 |
| restartable | 0 | 21 | 0 |
| single | 0 | 0 | 424 |

**`sources.required.direction`**

| ref \ test | forward | reverse_step |
|---|---|---|
| forward | 445 | 0 |
| reverse_step | 0 | 2 |

**`sources.required.access`**

| ref \ test | contiguous | random | sequential |
|---|---|---|---|
| contiguous | 80 | 0 | 0 |
| random | 0 | 45 | 0 |
| sequential | 0 | 0 | 322 |

**`sources.required.size`**

| ref \ test | exact | finite | none |
|---|---|---|---|
| exact | 176 | 0 | 0 |
| finite | 0 | 24 | 0 |
| none | 0 | 0 | 247 |

**`sources.required.position`**

| ref \ test | none |
|---|---|
| none | 447 |

**`sources.required.stability`**

| ref \ test | none |
|---|---|
| none | 447 |

**`sources.required.mutation`**

| ref \ test | [] | [append] | [assign] | [structural] | [swap] |
|---|---|---|---|---|---|
| [] | 334 | 0 | 0 | 0 | 0 |
| [append] | 0 | 41 | 0 | 0 | 0 |
| [assign] | 0 | 0 | 41 | 0 | 0 |
| [structural] | 0 | 0 | 0 | 29 | 0 |
| [swap] | 0 | 0 | 0 | 0 | 2 |

**`sources.required.element`**

| ref \ test | reference | value |
|---|---|---|
| reference | 83 | 0 |
| value | 0 | 364 |

**`sources.required.order`**

| ref \ test | none | sequenced |
|---|---|---|
| none | 380 | 0 |
| sequenced | 0 | 67 |

**`sources.satisfied.passes`**

| ref \ test | True | undecidable |
|---|---|---|
| True | 315 | 3 |
| undecidable | 7 | 122 |

**`sources.satisfied.direction`**

| ref \ test | True | undecidable |
|---|---|---|
| True | 315 | 3 |
| undecidable | 7 | 122 |

**`sources.satisfied.access`**

| ref \ test | True | undecidable |
|---|---|---|
| True | 315 | 3 |
| undecidable | 7 | 122 |

**`sources.satisfied.size`**

| ref \ test | False | True | undecidable |
|---|---|---|---|
| False | 2 | 0 | 0 |
| True | 0 | 313 | 3 |
| undecidable | 0 | 7 | 122 |

**`sources.satisfied.position`**

| ref \ test | True | undecidable |
|---|---|---|
| True | 315 | 3 |
| undecidable | 7 | 122 |

**`sources.satisfied.stability`**

| ref \ test | True | undecidable |
|---|---|---|
| True | 315 | 3 |
| undecidable | 7 | 122 |

**`sources.satisfied.mutation`**

| ref \ test | True | undecidable |
|---|---|---|
| True | 315 | 3 |
| undecidable | 7 | 122 |

**`sources.satisfied.element`**

| ref \ test | True | undecidable |
|---|---|---|
| True | 315 | 3 |
| undecidable | 7 | 122 |

**`sources.satisfied.order`**

| ref \ test | True | undecidable |
|---|---|---|
| True | 315 | 3 |
| undecidable | 7 | 122 |

