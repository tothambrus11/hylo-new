## Pairwise comparison: test `cpp-frontend-p2` (P2) against reference `cpp-frontend-f` (F)

Repositories compared: 1; only in reference: 0; only in test: 3; commit conflicts: 0.

### Detection (schema.md 2.3)

`primary` drops records whose own context is not `src`, or is vendored or generated.

| Scope | Family | ref | test | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|
| all | (all) | 418 | 430 | 418 | 0 | 0.972 | 1.000 |
| all | access | 336 | 345 | 336 | 0 | 0.977 | 1.000 |
| all | library | 15 | 18 | 15 | 0 | 0.778 | 1.000 |
| all | loop | 67 | 67 | 67 | 0 | 1.000 | 1.000 |
| primary | (all) | 221 | 233 | 221 | 0 | 0.948 | 1.000 |
| primary | access | 162 | 171 | 162 | 0 | 0.953 | 1.000 |
| primary | library | 11 | 14 | 11 | 0 | 0.714 | 1.000 |
| primary | loop | 48 | 48 | 48 | 0 | 1.000 | 1.000 |

### Field agreement over 418 exact matches (scope `all`)

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `kind` | 418 | 418 | 0.998 | 0.998 | 0.993 | 0.997 | 0.002 | 0.002 |
| `kind_family` | 418 | 418 | 0.998 | 0.998 | 0.993 | 0.997 | 0.000 | 0.000 |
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
| `sources.count` | 418 | 418 | 0.998 | 0.998 | 0.978 | 0.998 | 0.000 | 0.000 |
| `context.code_role` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.macro` | 418 | 418 | 0.856 | 0.856 | 0.078 | 0.832 | 0.000 | 0.000 |
| `context.vendored` | 418 | 418 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generated` | 418 | 418 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.header` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.text_op` | 418 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 418 | 418 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generic.dynamic` | 418 | 418 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.role` | 447 | 446 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.structure.class` | 447 | 446 | 0.939 | 1.000 | 0.897 | 0.925 | 0.289 | 0.349 |
| `sources.structure.element_unit` | 447 | 243 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 447 | 72 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.provided.passes` | 447 | 446 | 0.939 | 1.000 | 0.861 | 0.893 | 0.289 | 0.349 |
| `sources.provided.direction` | 447 | 446 | 0.939 | 1.000 | 0.861 | 0.893 | 0.289 | 0.349 |
| `sources.provided.access` | 447 | 446 | 0.939 | 1.000 | 0.861 | 0.893 | 0.289 | 0.349 |
| `sources.provided.size` | 447 | 446 | 0.939 | 1.000 | 0.878 | 0.920 | 0.289 | 0.349 |
| `sources.provided.position` | 447 | 446 | 0.939 | 1.000 | 0.861 | 0.893 | 0.289 | 0.349 |
| `sources.provided.stability` | 447 | 446 | 0.939 | 1.000 | 0.861 | 0.893 | 0.289 | 0.349 |
| `sources.provided.mutation` | 447 | 446 | 0.939 | 1.000 | 0.897 | 0.914 | 0.289 | 0.349 |
| `sources.provided.element` | 447 | 446 | 0.939 | 1.000 | 0.861 | 0.893 | 0.289 | 0.349 |
| `sources.provided.order` | 447 | 446 | 0.939 | 1.000 | 0.861 | 0.893 | 0.289 | 0.349 |
| `sources.required.passes` | 447 | 446 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.direction` | 447 | 446 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.access` | 447 | 446 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.size` | 447 | 446 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.position` | 447 | 446 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required.stability` | 447 | 446 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required.mutation` | 447 | 446 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.element` | 447 | 446 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.order` | 447 | 446 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.passes` | 447 | 110 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.direction` | 447 | 110 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.access` | 447 | 110 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.size` | 447 | 110 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.position` | 447 | 110 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 447 | 110 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.used.mutation` | 447 | 110 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.element` | 447 | 110 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.order` | 447 | 110 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.passes` | 447 | 446 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.direction` | 447 | 446 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.access` | 447 | 446 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.size` | 447 | 446 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.position` | 447 | 446 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.stability` | 447 | 446 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.mutation` | 447 | 446 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.element` | 447 | 446 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.order` | 447 | 446 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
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
| `sources.satisfied.passes` | 447 | 446 | 0.939 | 0.939 | 0.861 | 0.893 | 0.000 | 0.000 |
| `sources.satisfied.direction` | 447 | 446 | 0.939 | 0.939 | 0.861 | 0.893 | 0.000 | 0.000 |
| `sources.satisfied.access` | 447 | 446 | 0.939 | 0.939 | 0.861 | 0.893 | 0.000 | 0.000 |
| `sources.satisfied.size` | 447 | 446 | 0.939 | 0.939 | 0.862 | 0.922 | 0.000 | 0.000 |
| `sources.satisfied.position` | 447 | 446 | 0.939 | 0.939 | 0.861 | 0.893 | 0.000 | 0.000 |
| `sources.satisfied.stability` | 447 | 446 | 0.939 | 0.939 | 0.861 | 0.893 | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 447 | 446 | 0.939 | 0.939 | 0.861 | 0.893 | 0.000 | 0.000 |
| `sources.satisfied.element` | 447 | 446 | 0.939 | 0.939 | 0.861 | 0.893 | 0.000 | 0.000 |
| `sources.satisfied.order` | 447 | 446 | 0.939 | 0.939 | 0.861 | 0.893 | 0.000 | 0.000 |

### Confusion matrices (rows: reference, columns: test)

**`needed_class`**

| ref \ test | multipass | random | single |
|---|---|---|---|
| multipass | 20 | 0 | 0 |
| random | 0 | 125 | 0 |
| single | 0 | 0 | 273 |

**`sources.provided.passes`**

| ref \ test | (no source) | multi | unknown |
|---|---|---|---|
| multi | 1 | 290 | 27 |
| unknown | 0 | 0 | 129 |

**`sources.provided.direction`**

| ref \ test | (no source) | reverse_step | unknown |
|---|---|---|---|
| reverse_step | 1 | 290 | 27 |
| unknown | 0 | 0 | 129 |

**`sources.provided.access`**

| ref \ test | (no source) | contiguous | unknown |
|---|---|---|---|
| contiguous | 1 | 290 | 27 |
| unknown | 0 | 0 | 129 |

**`sources.provided.size`**

| ref \ test | (no source) | exact | none | unknown |
|---|---|---|---|---|
| exact | 0 | 269 | 0 | 26 |
| none | 1 | 0 | 21 | 1 |
| unknown | 0 | 0 | 0 | 129 |

**`sources.provided.position`**

| ref \ test | (no source) | ordered | unknown |
|---|---|---|---|
| ordered | 1 | 290 | 27 |
| unknown | 0 | 0 | 129 |

**`sources.provided.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| none | 1 | 290 | 27 |
| unknown | 0 | 0 | 129 |

**`sources.provided.mutation`**

| ref \ test | (no source) | [swap,assign,append,structural] | [swap,assign] | unknown |
|---|---|---|---|---|
| [swap,assign,append,structural] | 0 | 229 | 0 | 24 |
| [swap,assign] | 1 | 0 | 61 | 3 |
| unknown | 0 | 0 | 0 | 129 |

**`sources.provided.element`**

| ref \ test | (no source) | reference | unknown |
|---|---|---|---|
| reference | 1 | 290 | 27 |
| unknown | 0 | 0 | 129 |

**`sources.provided.order`**

| ref \ test | (no source) | sequenced | unknown |
|---|---|---|---|
| sequenced | 1 | 290 | 27 |
| unknown | 0 | 0 | 129 |

**`sources.required.passes`**

| ref \ test | (no source) | multi | restartable | single |
|---|---|---|---|---|
| multi | 0 | 2 | 0 | 0 |
| restartable | 0 | 0 | 21 | 0 |
| single | 1 | 0 | 0 | 423 |

**`sources.required.direction`**

| ref \ test | (no source) | forward | reverse_step |
|---|---|---|---|
| forward | 1 | 444 | 0 |
| reverse_step | 0 | 0 | 2 |

**`sources.required.access`**

| ref \ test | (no source) | contiguous | random | sequential |
|---|---|---|---|---|
| contiguous | 0 | 80 | 0 | 0 |
| random | 0 | 0 | 45 | 0 |
| sequential | 1 | 0 | 0 | 321 |

**`sources.required.size`**

| ref \ test | (no source) | exact | finite | none |
|---|---|---|---|---|
| exact | 0 | 176 | 0 | 0 |
| finite | 1 | 0 | 23 | 0 |
| none | 0 | 0 | 0 | 247 |

**`sources.required.position`**

| ref \ test | (no source) | none |
|---|---|---|
| none | 1 | 446 |

**`sources.required.stability`**

| ref \ test | (no source) | none |
|---|---|---|
| none | 1 | 446 |

**`sources.required.mutation`**

| ref \ test | (no source) | [] | [append] | [assign] | [structural] | [swap] |
|---|---|---|---|---|---|---|
| [] | 1 | 333 | 0 | 0 | 0 | 0 |
| [append] | 0 | 0 | 41 | 0 | 0 | 0 |
| [assign] | 0 | 0 | 0 | 41 | 0 | 0 |
| [structural] | 0 | 0 | 0 | 0 | 29 | 0 |
| [swap] | 0 | 0 | 0 | 0 | 0 | 2 |

**`sources.required.element`**

| ref \ test | (no source) | reference | value |
|---|---|---|---|
| reference | 0 | 83 | 0 |
| value | 1 | 0 | 363 |

**`sources.required.order`**

| ref \ test | (no source) | none | sequenced |
|---|---|---|---|
| none | 0 | 380 | 0 |
| sequenced | 1 | 0 | 66 |

**`sources.satisfied.passes`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 1 | 290 | 27 |
| undecidable | 0 | 0 | 129 |

**`sources.satisfied.direction`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 1 | 290 | 27 |
| undecidable | 0 | 0 | 129 |

**`sources.satisfied.access`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 1 | 290 | 27 |
| undecidable | 0 | 0 | 129 |

**`sources.satisfied.size`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| False | 1 | 1 | 0 | 0 |
| True | 0 | 0 | 289 | 27 |
| undecidable | 0 | 0 | 0 | 129 |

**`sources.satisfied.position`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 1 | 290 | 27 |
| undecidable | 0 | 0 | 129 |

**`sources.satisfied.stability`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 1 | 290 | 27 |
| undecidable | 0 | 0 | 129 |

**`sources.satisfied.mutation`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 1 | 290 | 27 |
| undecidable | 0 | 0 | 129 |

**`sources.satisfied.element`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 1 | 290 | 27 |
| undecidable | 0 | 0 | 129 |

**`sources.satisfied.order`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 1 | 290 | 27 |
| undecidable | 0 | 0 | 129 |

