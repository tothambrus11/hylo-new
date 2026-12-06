## Pairwise comparison: test `p0-lexical` (P0) against reference `oracle-cpp` (F)

Repositories compared: 1; only in reference: 0; only in test: 0; commit conflicts: 0.

### Detection (schema.md 2.3)

`primary` drops records whose own context is not `src`, or is vendored or generated.

| Scope | Family | ref | test | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|
| all | (all) | 113 | 153 | 101 | 1 | 0.660 | 0.894 |
| all | access | 13 | 41 | 12 | 1 | 0.341 | 0.923 |
| all | library | 57 | 65 | 46 | 0 | 0.677 | 0.807 |
| all | loop | 41 | 45 | 41 | 0 | 0.911 | 1.000 |
| all | recursion | 2 | 2 | 2 | 0 | 1.000 | 1.000 |
| primary | (all) | 110 | 150 | 98 | 1 | 0.653 | 0.891 |
| primary | access | 13 | 41 | 12 | 1 | 0.341 | 0.923 |
| primary | library | 57 | 65 | 46 | 0 | 0.677 | 0.807 |
| primary | loop | 38 | 42 | 38 | 0 | 0.905 | 1.000 |
| primary | recursion | 2 | 2 | 2 | 0 | 1.000 | 1.000 |

### Field agreement over 101 exact matches (scope `all`)

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `kind` | 101 | 101 | 0.535 | 0.900 | 0.442 | 0.477 | 0.000 | 0.406 |
| `kind_family` | 101 | 101 | 0.980 | 0.980 | 0.968 | 0.975 | 0.000 | 0.000 |
| `stages.ops` | 101 | 101 | 0.842 | 0.842 | 0.808 | 0.838 | 0.000 | 0.000 |
| `stages.forms` | 101 | 101 | 0.891 | 0.891 | 0.770 | 0.880 | 0.000 | 0.000 |
| `terminal_op` | 101 | 101 | 0.931 | 0.931 | 0.913 | 0.929 | 0.000 | 0.000 |
| `uses` | 101 | 101 | 0.990 | 0.990 | 0.000 | 0.990 | 0.000 | 0.000 |
| `consumption.mode` | 101 | 101 | 0.574 | 0.983 | 0.469 | 0.524 | 0.000 | 0.416 |
| `consumption.into` | 101 | 101 | 0.990 | 0.990 | 0.000 | 0.990 | 0.000 | 0.000 |
| `early_exit` | 101 | 101 | 0.564 | 0.983 | 0.263 | 0.474 | 0.000 | 0.426 |
| `mutation` | 101 | 101 | 0.535 | 0.931 | 0.340 | 0.467 | 0.000 | 0.426 |
| `execution` | 101 | 101 | 0.990 | 0.990 | 0.000 | 0.990 | 0.000 | 0.000 |
| `escapes` | 101 | 101 | 0.020 | 1.000 | 0.001 | -0.324 | 0.000 | 0.980 |
| `escape_kinds` | 101 | 101 | 0.960 | 0.960 | 0.000 | 0.960 | 0.000 | 0.000 |
| `idiom` | 101 | 101 | 0.584 | 0.983 | 0.256 | 0.552 | 0.000 | 0.406 |
| `nest_depth` | 101 | 101 | 0.980 | 0.980 | 0.000 | 0.980 | 0.000 | 0.000 |
| `joint` | 101 | 101 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `retraversal_group` | 101 | 101 | 0.921 | 0.921 | 0.000 | 0.914 | 0.000 | 0.000 |
| `needed_class` | 101 | 101 | 0.475 | 0.828 | 0.275 | 0.371 | 0.000 | 0.426 |
| `sources.count` | 101 | 101 | 0.891 | 0.891 | 0.000 | 0.885 | 0.000 | 0.000 |
| `context.code_role` | 101 | 101 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.macro` | 101 | 101 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.vendored` | 101 | 101 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.generated` | 101 | 101 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.header` | 101 | 101 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.text_op` | 101 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 101 | 101 | 0.970 | 0.970 | 0.000 | 0.969 | 0.000 | 0.000 |
| `context.generic.dynamic` | 101 | 101 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.role` | 114 | 101 | 0.535 | 0.931 | 0.308 | 0.420 | 0.000 | 0.377 |
| `sources.structure.class` | 114 | 101 | 0.040 | n/a | 0.000 | -0.045 | 0.035 | 0.886 |
| `sources.structure.element_unit` | 114 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 114 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.provided.passes` | 114 | 101 | 0.030 | n/a | 0.000 | -0.297 | 0.026 | 0.886 |
| `sources.provided.direction` | 114 | 101 | 0.030 | n/a | 0.000 | -0.306 | 0.026 | 0.886 |
| `sources.provided.access` | 114 | 101 | 0.030 | n/a | 0.000 | -0.179 | 0.026 | 0.886 |
| `sources.provided.size` | 114 | 101 | 0.030 | n/a | 0.000 | -0.302 | 0.026 | 0.886 |
| `sources.provided.position` | 114 | 101 | 0.030 | n/a | 0.000 | -0.175 | 0.026 | 0.886 |
| `sources.provided.stability` | 114 | 101 | 0.040 | n/a | 0.000 | -0.288 | 0.035 | 0.886 |
| `sources.provided.mutation` | 114 | 101 | 0.040 | n/a | 0.000 | -0.109 | 0.035 | 0.886 |
| `sources.provided.element` | 114 | 101 | 0.040 | n/a | 0.000 | -0.156 | 0.035 | 0.886 |
| `sources.provided.order` | 114 | 101 | 0.040 | n/a | 0.000 | -0.288 | 0.035 | 0.886 |
| `sources.required.passes` | 114 | 101 | 0.485 | 0.845 | 0.162 | 0.370 | 0.000 | 0.377 |
| `sources.required.direction` | 114 | 101 | 0.564 | 0.983 | 0.192 | 0.508 | 0.000 | 0.377 |
| `sources.required.access` | 114 | 101 | 0.545 | 0.948 | 0.213 | 0.454 | 0.000 | 0.377 |
| `sources.required.size` | 114 | 101 | 0.495 | 0.862 | 0.349 | 0.342 | 0.000 | 0.377 |
| `sources.required.position` | 114 | 101 | 0.505 | 0.879 | -0.063 | 0.431 | 0.000 | 0.377 |
| `sources.required.stability` | 114 | 101 | 0.574 | 1.000 | 0.013 | 0.486 | 0.000 | 0.377 |
| `sources.required.mutation` | 114 | 101 | 0.545 | 0.948 | 0.339 | 0.481 | 0.000 | 0.377 |
| `sources.required.element` | 114 | 101 | 0.574 | 1.000 | 0.047 | 0.481 | 0.000 | 0.377 |
| `sources.required.order` | 114 | 101 | 0.455 | 0.939 | 0.277 | 0.303 | 0.000 | 0.456 |
| `sources.used.passes` | 114 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.direction` | 114 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.access` | 114 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.size` | 114 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.position` | 114 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 114 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.mutation` | 114 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.element` | 114 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.order` | 114 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.passes` | 114 | 101 | 0.495 | 0.862 | 0.091 | 0.337 | 0.000 | 0.377 |
| `sources.required_min.direction` | 114 | 101 | 0.574 | 1.000 | 0.000 | 0.360 | 0.000 | 0.377 |
| `sources.required_min.access` | 114 | 101 | 0.574 | 1.000 | 0.035 | 0.484 | 0.000 | 0.377 |
| `sources.required_min.size` | 114 | 101 | 0.515 | 0.897 | 0.325 | 0.385 | 0.000 | 0.377 |
| `sources.required_min.position` | 114 | 101 | 0.505 | 0.879 | -0.063 | 0.431 | 0.000 | 0.377 |
| `sources.required_min.stability` | 114 | 101 | 0.574 | 1.000 | 0.013 | 0.486 | 0.000 | 0.377 |
| `sources.required_min.mutation` | 114 | 101 | 0.545 | 0.948 | 0.339 | 0.481 | 0.000 | 0.377 |
| `sources.required_min.element` | 114 | 101 | 0.574 | 1.000 | 0.047 | 0.481 | 0.000 | 0.377 |
| `sources.required_min.order` | 114 | 101 | 0.465 | 0.959 | 0.289 | 0.317 | 0.000 | 0.456 |
| `sources.inner_required.passes` | 114 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.direction` | 114 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.access` | 114 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.size` | 114 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.position` | 114 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.stability` | 114 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.mutation` | 114 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.element` | 114 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.order` | 114 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.passes` | 114 | 0 | n/a | n/a | n/a | n/a | 0.018 | 0.000 |
| `sources.declared.direction` | 114 | 0 | n/a | n/a | n/a | n/a | 0.018 | 0.000 |
| `sources.declared.access` | 114 | 0 | n/a | n/a | n/a | n/a | 0.018 | 0.000 |
| `sources.declared.size` | 114 | 0 | n/a | n/a | n/a | n/a | 0.018 | 0.000 |
| `sources.declared.position` | 114 | 0 | n/a | n/a | n/a | n/a | 0.018 | 0.000 |
| `sources.declared.stability` | 114 | 0 | n/a | n/a | n/a | n/a | 0.026 | 0.000 |
| `sources.declared.mutation` | 114 | 0 | n/a | n/a | n/a | n/a | 0.026 | 0.000 |
| `sources.declared.element` | 114 | 0 | n/a | n/a | n/a | n/a | 0.026 | 0.000 |
| `sources.declared.order` | 114 | 0 | n/a | n/a | n/a | n/a | 0.026 | 0.000 |
| `sources.satisfied.passes` | 114 | 101 | 0.030 | 0.030 | 0.000 | -0.939 | 0.000 | 0.000 |
| `sources.satisfied.direction` | 114 | 101 | 0.030 | 0.030 | 0.000 | -0.939 | 0.000 | 0.000 |
| `sources.satisfied.access` | 114 | 101 | 0.030 | 0.030 | 0.000 | -0.939 | 0.000 | 0.000 |
| `sources.satisfied.size` | 114 | 101 | 0.030 | 0.030 | 0.000 | -0.302 | 0.000 | 0.000 |
| `sources.satisfied.position` | 114 | 101 | 0.030 | 0.030 | 0.000 | -0.939 | 0.000 | 0.000 |
| `sources.satisfied.stability` | 114 | 101 | 0.040 | 0.040 | 0.000 | -0.918 | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 114 | 101 | 0.040 | 0.040 | 0.000 | -0.918 | 0.000 | 0.000 |
| `sources.satisfied.element` | 114 | 101 | 0.040 | 0.040 | 0.000 | -0.918 | 0.000 | 0.000 |
| `sources.satisfied.order` | 114 | 101 | 0.040 | 0.040 | 0.000 | -0.299 | 0.000 | 0.000 |

### Confusion matrices (rows: reference, columns: test)

**`needed_class`**

| ref \ test | bidirectional | multipass | random | single | unknown |
|---|---|---|---|---|---|
| bidirectional | 3 | 0 | 0 | 0 | 6 |
| multipass | 0 | 3 | 0 | 7 | 6 |
| random | 0 | 0 | 9 | 2 | 3 |
| single | 0 | 0 | 1 | 33 | 28 |

**`sources.provided.passes`**

| ref \ test | (no source) | multi | single | unknown |
|---|---|---|---|---|
| multi | 13 | 0 | 0 | 97 |
| single | 0 | 0 | 0 | 1 |
| unknown | 0 | 0 | 0 | 3 |

**`sources.provided.direction`**

| ref \ test | (no source) | forward | reverse_step | unknown |
|---|---|---|---|---|
| forward | 0 | 0 | 0 | 3 |
| reverse_step | 13 | 0 | 0 | 95 |
| unknown | 0 | 0 | 0 | 3 |

**`sources.provided.access`**

| ref \ test | (no source) | contiguous | random | sequential | unknown |
|---|---|---|---|---|---|
| contiguous | 13 | 0 | 0 | 0 | 91 |
| random | 0 | 0 | 0 | 0 | 2 |
| sequential | 0 | 0 | 0 | 0 | 5 |
| unknown | 0 | 0 | 0 | 0 | 3 |

**`sources.provided.size`**

| ref \ test | (no source) | exact | none | unknown |
|---|---|---|---|---|
| exact | 13 | 0 | 0 | 96 |
| none | 0 | 0 | 0 | 2 |
| unknown | 0 | 0 | 0 | 3 |

**`sources.provided.position`**

| ref \ test | (no source) | equality | none | ordered | unknown |
|---|---|---|---|---|---|
| equality | 0 | 0 | 0 | 0 | 4 |
| none | 0 | 0 | 0 | 0 | 1 |
| ordered | 13 | 0 | 0 | 0 | 93 |
| unknown | 0 | 0 | 0 | 0 | 3 |

**`sources.provided.stability`**

| ref \ test | (no source) | none | stable | unknown |
|---|---|---|---|---|
| none | 13 | 0 | 0 | 95 |
| stable | 0 | 0 | 0 | 2 |
| unknown | 0 | 0 | 0 | 4 |

**`sources.provided.mutation`**

| ref \ test | (no source) | [] | [assign,structural] | [swap,assign,append,structural] | [swap,assign] | unknown |
|---|---|---|---|---|---|---|
| [] | 0 | 0 | 0 | 0 | 0 | 5 |
| [assign,structural] | 0 | 0 | 0 | 0 | 0 | 2 |
| [swap,assign,append,structural] | 13 | 0 | 0 | 0 | 0 | 89 |
| [swap,assign] | 0 | 0 | 0 | 0 | 0 | 1 |
| unknown | 0 | 0 | 0 | 0 | 0 | 4 |

**`sources.provided.element`**

| ref \ test | (no source) | proxy | reference | unknown | value |
|---|---|---|---|---|---|
| proxy | 0 | 0 | 0 | 1 | 0 |
| reference | 13 | 0 | 0 | 95 | 0 |
| unknown | 0 | 0 | 0 | 4 | 0 |
| value | 0 | 0 | 0 | 1 | 0 |

**`sources.provided.order`**

| ref \ test | (no source) | none | sequenced | unknown |
|---|---|---|---|---|
| none | 0 | 0 | 0 | 2 |
| sequenced | 13 | 0 | 0 | 95 |
| unknown | 0 | 0 | 0 | 4 |

**`sources.required.passes`**

| ref \ test | (no source) | multi | restartable | single | unknown |
|---|---|---|---|---|---|
| multi | 1 | 7 | 0 | 7 | 3 |
| restartable | 0 | 0 | 0 | 1 | 7 |
| single | 12 | 1 | 0 | 42 | 33 |

**`sources.required.direction`**

| ref \ test | (no source) | double_ended | forward | reverse_only | reverse_step | unknown |
|---|---|---|---|---|---|---|
| double_ended | 0 | 1 | 0 | 0 | 0 | 1 |
| forward | 12 | 0 | 52 | 0 | 1 | 37 |
| reverse_only | 1 | 0 | 0 | 2 | 0 | 4 |
| reverse_step | 0 | 0 | 0 | 0 | 2 | 1 |

**`sources.required.access`**

| ref \ test | (no source) | contiguous | random | sequential | unknown |
|---|---|---|---|---|---|
| contiguous | 0 | 1 | 0 | 0 | 0 |
| random | 1 | 0 | 8 | 2 | 3 |
| sequential | 12 | 0 | 1 | 46 | 40 |

**`sources.required.size`**

| ref \ test | (no source) | exact | finite | none | unknown |
|---|---|---|---|---|---|
| exact | 2 | 7 | 1 | 1 | 3 |
| finite | 6 | 1 | 22 | 4 | 34 |
| none | 5 | 0 | 1 | 21 | 6 |

**`sources.required.position`**

| ref \ test | (no source) | equality | none | ordered | unknown |
|---|---|---|---|---|---|
| equality | 0 | 0 | 5 | 0 | 0 |
| none | 13 | 0 | 51 | 0 | 43 |
| ordered | 0 | 0 | 2 | 0 | 0 |

**`sources.required.stability`**

| ref \ test | (no source) | none | stable | unknown |
|---|---|---|---|---|
| none | 13 | 58 | 0 | 42 |
| stable | 0 | 0 | 0 | 1 |

**`sources.required.mutation`**

| ref \ test | (no source) | [] | [append] | [assign] | [structural] | [swap] | unknown |
|---|---|---|---|---|---|---|---|
| [] | 9 | 39 | 0 | 0 | 0 | 1 | 36 |
| [append] | 4 | 0 | 1 | 0 | 1 | 0 | 0 |
| [assign] | 0 | 1 | 0 | 5 | 0 | 0 | 4 |
| [structural] | 0 | 0 | 0 | 0 | 5 | 0 | 3 |
| [swap] | 0 | 0 | 0 | 0 | 0 | 5 | 0 |

**`sources.required.element`**

| ref \ test | (no source) | reference | unknown | value |
|---|---|---|---|---|
| reference | 0 | 1 | 1 | 0 |
| value | 13 | 0 | 42 | 57 |

**`sources.required.order`**

| ref \ test | (no source) | none | sequenced | sorted | unknown |
|---|---|---|---|---|---|
| none | 9 | 32 | 2 | 0 | 28 |
| sequenced | 3 | 1 | 11 | 0 | 23 |
| sorted | 1 | 0 | 0 | 3 | 1 |

**`sources.satisfied.passes`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 13 | 0 | 98 |
| undecidable | 0 | 0 | 3 |

**`sources.satisfied.direction`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 13 | 0 | 98 |
| undecidable | 0 | 0 | 3 |

**`sources.satisfied.access`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 13 | 0 | 98 |
| undecidable | 0 | 0 | 3 |

**`sources.satisfied.size`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| False | 0 | 0 | 0 | 2 |
| True | 13 | 0 | 0 | 96 |
| undecidable | 0 | 0 | 0 | 3 |

**`sources.satisfied.position`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 13 | 0 | 98 |
| undecidable | 0 | 0 | 3 |

**`sources.satisfied.stability`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 13 | 0 | 97 |
| undecidable | 0 | 0 | 4 |

**`sources.satisfied.mutation`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 13 | 0 | 97 |
| undecidable | 0 | 0 | 4 |

**`sources.satisfied.element`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 13 | 0 | 97 |
| undecidable | 0 | 0 | 4 |

**`sources.satisfied.order`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| False | 1 | 0 | 0 | 5 |
| True | 12 | 0 | 0 | 92 |
| undecidable | 0 | 0 | 0 | 4 |

