## Pairwise comparison: test `cpp-frontend-p1` (P1) against reference `cpp-frontend-f` (F)

Repositories compared: 1; only in reference: 0; only in test: 3; commit conflicts: 0.

### Detection (schema.md 2.3)

`primary` drops records whose own context is not `src`, or is vendored or generated.

| Scope | Family | ref | test | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|
| all | (all) | 418 | 437 | 418 | 0 | 0.957 | 1.000 |
| all | access | 336 | 348 | 336 | 0 | 0.977 | 1.000 |
| all | library | 15 | 22 | 15 | 0 | 0.500 | 1.000 |
| all | loop | 67 | 67 | 67 | 0 | 1.000 | 1.000 |
| primary | (all) | 221 | 240 | 221 | 0 | 0.921 | 1.000 |
| primary | access | 162 | 173 | 162 | 0 | 0.954 | 1.000 |
| primary | library | 11 | 19 | 11 | 0 | 0.421 | 1.000 |
| primary | loop | 48 | 48 | 48 | 0 | 1.000 | 1.000 |

### Field agreement over 418 exact matches (scope `all`)

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `kind` | 418 | 418 | 0.990 | 0.990 | 0.971 | 0.990 | 0.002 | 0.002 |
| `kind_family` | 418 | 418 | 0.990 | 0.990 | 0.970 | 0.989 | 0.000 | 0.000 |
| `stages.ops` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `stages.forms` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `terminal_op` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `uses` | 418 | 418 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `consumption.mode` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `consumption.into` | 418 | 418 | 0.995 | 1.000 | 0.499 | 0.995 | 0.000 | 0.005 |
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
| `sources.count` | 418 | 418 | 0.986 | 0.986 | 0.868 | 0.985 | 0.000 | 0.000 |
| `context.code_role` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.macro` | 418 | 418 | 0.856 | 0.856 | 0.078 | 0.832 | 0.000 | 0.000 |
| `context.vendored` | 418 | 418 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generated` | 418 | 418 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.header` | 418 | 418 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.text_op` | 418 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 418 | 418 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generic.dynamic` | 418 | 418 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.role` | 449 | 443 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.structure.class` | 449 | 443 | 0.291 | n/a | 0.000 | 0.149 | 0.287 | 0.991 |
| `sources.structure.element_unit` | 449 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 449 | 72 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.provided.passes` | 449 | 443 | 0.291 | n/a | 0.000 | -0.307 | 0.287 | 0.991 |
| `sources.provided.direction` | 449 | 443 | 0.291 | n/a | 0.000 | -0.307 | 0.287 | 0.991 |
| `sources.provided.access` | 449 | 443 | 0.291 | n/a | 0.000 | -0.307 | 0.287 | 0.991 |
| `sources.provided.size` | 449 | 443 | 0.291 | n/a | 0.000 | 0.071 | 0.287 | 0.991 |
| `sources.provided.position` | 449 | 443 | 0.291 | n/a | 0.000 | -0.307 | 0.287 | 0.991 |
| `sources.provided.stability` | 449 | 443 | 0.291 | n/a | 0.000 | -0.307 | 0.287 | 0.991 |
| `sources.provided.mutation` | 449 | 443 | 0.291 | n/a | 0.000 | 0.057 | 0.287 | 0.991 |
| `sources.provided.element` | 449 | 443 | 0.291 | n/a | 0.000 | -0.307 | 0.287 | 0.991 |
| `sources.provided.order` | 449 | 443 | 0.291 | n/a | 0.000 | -0.307 | 0.287 | 0.991 |
| `sources.required.passes` | 449 | 443 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.direction` | 449 | 443 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.access` | 449 | 443 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.size` | 449 | 443 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.position` | 449 | 443 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required.stability` | 449 | 443 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required.mutation` | 449 | 443 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.element` | 449 | 443 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required.order` | 449 | 443 | 0.986 | 0.986 | 0.947 | 0.982 | 0.000 | 0.004 |
| `sources.used.passes` | 449 | 90 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.direction` | 449 | 90 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.access` | 449 | 90 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.size` | 449 | 90 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.position` | 449 | 90 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 449 | 90 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.used.mutation` | 449 | 90 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.element` | 449 | 90 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.order` | 449 | 90 | 0.933 | 0.933 | 0.831 | 0.891 | 0.000 | 0.000 |
| `sources.required_min.passes` | 449 | 443 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.direction` | 449 | 443 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.access` | 449 | 443 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.size` | 449 | 443 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.position` | 449 | 443 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.stability` | 449 | 443 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.mutation` | 449 | 443 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.element` | 449 | 443 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.required_min.order` | 449 | 443 | 0.986 | 0.986 | 0.947 | 0.982 | 0.000 | 0.004 |
| `sources.inner_required.passes` | 449 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.direction` | 449 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.access` | 449 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.size` | 449 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.position` | 449 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.stability` | 449 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.mutation` | 449 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.element` | 449 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.order` | 449 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.passes` | 449 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.direction` | 449 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.access` | 449 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.size` | 449 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.position` | 449 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.stability` | 449 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.mutation` | 449 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.element` | 449 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.order` | 449 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.passes` | 449 | 443 | 0.291 | 0.291 | 0.000 | -0.307 | 0.000 | 0.000 |
| `sources.satisfied.direction` | 449 | 443 | 0.291 | 0.291 | 0.000 | -0.307 | 0.000 | 0.000 |
| `sources.satisfied.access` | 449 | 443 | 0.291 | 0.291 | 0.000 | -0.307 | 0.000 | 0.000 |
| `sources.satisfied.size` | 449 | 443 | 0.291 | 0.291 | 0.000 | 0.080 | 0.000 | 0.000 |
| `sources.satisfied.position` | 449 | 443 | 0.291 | 0.291 | 0.000 | -0.307 | 0.000 | 0.000 |
| `sources.satisfied.stability` | 449 | 443 | 0.291 | 0.291 | 0.000 | -0.307 | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 449 | 443 | 0.291 | 0.291 | 0.000 | -0.307 | 0.000 | 0.000 |
| `sources.satisfied.element` | 449 | 443 | 0.291 | 0.291 | 0.000 | -0.307 | 0.000 | 0.000 |
| `sources.satisfied.order` | 449 | 443 | 0.291 | 0.291 | 0.000 | -0.307 | 0.000 | 0.000 |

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
| (no source) | 0 | 0 | 2 |
| multi | 4 | 0 | 314 |
| unknown | 0 | 0 | 129 |

**`sources.provided.direction`**

| ref \ test | (no source) | reverse_step | unknown |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| reverse_step | 4 | 0 | 314 |
| unknown | 0 | 0 | 129 |

**`sources.provided.access`**

| ref \ test | (no source) | contiguous | unknown |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| contiguous | 4 | 0 | 314 |
| unknown | 0 | 0 | 129 |

**`sources.provided.size`**

| ref \ test | (no source) | exact | none | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 2 |
| exact | 3 | 0 | 0 | 292 |
| none | 1 | 0 | 0 | 22 |
| unknown | 0 | 0 | 0 | 129 |

**`sources.provided.position`**

| ref \ test | (no source) | ordered | unknown |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| ordered | 4 | 0 | 314 |
| unknown | 0 | 0 | 129 |

**`sources.provided.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| none | 4 | 0 | 314 |
| unknown | 0 | 0 | 129 |

**`sources.provided.mutation`**

| ref \ test | (no source) | [swap,assign,append,structural] | [swap,assign] | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 2 |
| [swap,assign,append,structural] | 1 | 0 | 0 | 252 |
| [swap,assign] | 3 | 0 | 0 | 62 |
| unknown | 0 | 0 | 0 | 129 |

**`sources.provided.element`**

| ref \ test | (no source) | reference | unknown |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| reference | 4 | 0 | 314 |
| unknown | 0 | 0 | 129 |

**`sources.provided.order`**

| ref \ test | (no source) | sequenced | unknown |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| sequenced | 4 | 0 | 314 |
| unknown | 0 | 0 | 129 |

**`sources.required.passes`**

| ref \ test | (no source) | multi | restartable | single |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 2 |
| multi | 0 | 2 | 0 | 0 |
| restartable | 0 | 0 | 21 | 0 |
| single | 4 | 0 | 0 | 420 |

**`sources.required.direction`**

| ref \ test | (no source) | forward | reverse_step |
|---|---|---|---|
| (no source) | 0 | 2 | 0 |
| forward | 4 | 441 | 0 |
| reverse_step | 0 | 0 | 2 |

**`sources.required.access`**

| ref \ test | (no source) | contiguous | random | sequential |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 2 |
| contiguous | 0 | 80 | 0 | 0 |
| random | 0 | 0 | 45 | 0 |
| sequential | 4 | 0 | 0 | 318 |

**`sources.required.size`**

| ref \ test | (no source) | exact | finite | none |
|---|---|---|---|---|
| (no source) | 0 | 0 | 2 | 0 |
| exact | 0 | 176 | 0 | 0 |
| finite | 4 | 0 | 20 | 0 |
| none | 0 | 0 | 0 | 247 |

**`sources.required.position`**

| ref \ test | (no source) | none |
|---|---|---|
| (no source) | 0 | 2 |
| none | 4 | 443 |

**`sources.required.stability`**

| ref \ test | (no source) | none |
|---|---|---|
| (no source) | 0 | 2 |
| none | 4 | 443 |

**`sources.required.mutation`**

| ref \ test | (no source) | [] | [append] | [assign] | [structural] | [swap] |
|---|---|---|---|---|---|---|
| (no source) | 0 | 2 | 0 | 0 | 0 | 0 |
| [] | 4 | 330 | 0 | 0 | 0 | 0 |
| [append] | 0 | 0 | 41 | 0 | 0 | 0 |
| [assign] | 0 | 0 | 0 | 41 | 0 | 0 |
| [structural] | 0 | 0 | 0 | 0 | 29 | 0 |
| [swap] | 0 | 0 | 0 | 0 | 0 | 2 |

**`sources.required.element`**

| ref \ test | (no source) | reference | value |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| reference | 0 | 83 | 0 |
| value | 4 | 0 | 360 |

**`sources.required.order`**

| ref \ test | (no source) | none | sequenced | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 2 |
| none | 0 | 374 | 6 | 0 |
| sequenced | 4 | 0 | 63 | 0 |

**`sources.satisfied.passes`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| True | 4 | 0 | 314 |
| undecidable | 0 | 0 | 129 |

**`sources.satisfied.direction`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| True | 4 | 0 | 314 |
| undecidable | 0 | 0 | 129 |

**`sources.satisfied.access`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| True | 4 | 0 | 314 |
| undecidable | 0 | 0 | 129 |

**`sources.satisfied.size`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 2 |
| False | 1 | 0 | 0 | 1 |
| True | 3 | 0 | 0 | 313 |
| undecidable | 0 | 0 | 0 | 129 |

**`sources.satisfied.position`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| True | 4 | 0 | 314 |
| undecidable | 0 | 0 | 129 |

**`sources.satisfied.stability`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| True | 4 | 0 | 314 |
| undecidable | 0 | 0 | 129 |

**`sources.satisfied.mutation`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| True | 4 | 0 | 314 |
| undecidable | 0 | 0 | 129 |

**`sources.satisfied.element`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| True | 4 | 0 | 314 |
| undecidable | 0 | 0 | 129 |

**`sources.satisfied.order`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| True | 4 | 0 | 314 |
| undecidable | 0 | 0 | 129 |

