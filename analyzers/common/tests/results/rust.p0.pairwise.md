## Pairwise comparison: test `p0-lexical` (P0) against reference `oracle-rust` (F)

Repositories compared: 1; only in reference: 0; only in test: 0; commit conflicts: 0.

### Detection (schema.md 2.3)

`primary` drops records whose own context is not `src`, or is vendored or generated.

| Scope | Family | ref | test | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|
| all | (all) | 105 | 144 | 96 | 6 | 0.667 | 0.914 |
| all | access | 11 | 37 | 9 | 1 | 0.270 | 0.818 |
| all | library | 54 | 65 | 47 | 5 | 0.708 | 0.870 |
| all | loop | 38 | 40 | 38 | 0 | 0.950 | 1.000 |
| all | recursion | 2 | 2 | 2 | 0 | 1.000 | 1.000 |
| primary | (all) | 102 | 140 | 93 | 6 | 0.664 | 0.912 |
| primary | access | 11 | 36 | 9 | 1 | 0.278 | 0.818 |
| primary | library | 54 | 65 | 47 | 5 | 0.708 | 0.870 |
| primary | loop | 35 | 37 | 35 | 0 | 0.946 | 1.000 |
| primary | recursion | 2 | 2 | 2 | 0 | 1.000 | 1.000 |

### Field agreement over 96 exact matches (scope `all`)

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `kind` | 96 | 96 | 0.562 | 0.931 | 0.487 | 0.507 | 0.000 | 0.396 |
| `kind_family` | 96 | 96 | 0.990 | 0.990 | 0.983 | 0.987 | 0.000 | 0.000 |
| `stages.ops` | 96 | 96 | 0.833 | 0.860 | 0.803 | 0.830 | 0.000 | 0.031 |
| `stages.forms` | 96 | 96 | 0.823 | 0.849 | 0.726 | 0.811 | 0.000 | 0.031 |
| `terminal_op` | 96 | 96 | 0.948 | 0.978 | 0.935 | 0.946 | 0.000 | 0.031 |
| `uses` | 96 | 96 | 0.990 | 0.990 | 0.000 | 0.989 | 0.000 | 0.000 |
| `consumption.mode` | 96 | 96 | 0.521 | 0.980 | 0.419 | 0.463 | 0.000 | 0.469 |
| `consumption.into` | 96 | 96 | 0.854 | 0.854 | 0.000 | 0.844 | 0.000 | 0.000 |
| `early_exit` | 96 | 96 | 0.521 | 0.962 | 0.209 | 0.420 | 0.000 | 0.458 |
| `mutation` | 96 | 96 | 0.521 | 0.962 | 0.294 | 0.456 | 0.000 | 0.458 |
| `execution` | 96 | 96 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `escapes` | 96 | 96 | 0.021 | 1.000 | 0.001 | -0.323 | 0.000 | 0.979 |
| `escape_kinds` | 96 | 96 | 0.958 | 0.958 | 0.000 | 0.957 | 0.000 | 0.000 |
| `idiom` | 96 | 96 | 0.594 | 0.983 | 0.257 | 0.563 | 0.000 | 0.396 |
| `nest_depth` | 96 | 96 | 0.979 | 0.979 | 0.000 | 0.979 | 0.000 | 0.000 |
| `joint` | 96 | 96 | 0.990 | 0.990 | 0.000 | 0.989 | 0.000 | 0.000 |
| `retraversal_group` | 96 | 96 | 0.917 | 0.917 | 0.000 | 0.909 | 0.000 | 0.000 |
| `needed_class` | 96 | 96 | 0.448 | 0.827 | 0.222 | 0.344 | 0.000 | 0.458 |
| `sources.count` | 96 | 96 | 0.885 | 0.885 | 0.000 | 0.879 | 0.000 | 0.000 |
| `context.code_role` | 96 | 96 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.macro` | 96 | 96 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.vendored` | 96 | 96 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.generated` | 96 | 96 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.header` | 96 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.text_op` | 96 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 96 | 96 | 0.990 | 0.990 | 0.000 | 0.989 | 0.000 | 0.000 |
| `context.generic.dynamic` | 96 | 96 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.role` | 108 | 96 | 0.562 | 0.964 | 0.304 | 0.463 | 0.000 | 0.370 |
| `sources.structure.class` | 108 | 96 | 0.021 | n/a | 0.000 | -0.037 | 0.019 | 0.889 |
| `sources.structure.element_unit` | 108 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 108 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.provided.passes` | 108 | 96 | 0.010 | n/a | 0.000 | -0.324 | 0.009 | 0.889 |
| `sources.provided.direction` | 108 | 96 | 0.010 | n/a | 0.000 | -0.210 | 0.009 | 0.889 |
| `sources.provided.access` | 108 | 96 | 0.010 | n/a | 0.000 | -0.210 | 0.009 | 0.889 |
| `sources.provided.size` | 108 | 96 | 0.010 | n/a | 0.000 | -0.141 | 0.009 | 0.889 |
| `sources.provided.position` | 108 | 96 | 0.010 | n/a | 0.000 | -0.345 | 0.009 | 0.889 |
| `sources.provided.stability` | 108 | 96 | 0.021 | n/a | 0.000 | -0.957 | 0.019 | 0.889 |
| `sources.provided.mutation` | 108 | 96 | 0.010 | n/a | 0.000 | -0.114 | 0.009 | 0.889 |
| `sources.provided.element` | 108 | 96 | 0.010 | n/a | 0.000 | -0.345 | 0.009 | 0.889 |
| `sources.provided.order` | 108 | 96 | 0.010 | n/a | 0.000 | -0.197 | 0.009 | 0.889 |
| `sources.required.passes` | 108 | 96 | 0.469 | 0.865 | 0.136 | 0.352 | 0.000 | 0.407 |
| `sources.required.direction` | 108 | 96 | 0.531 | 0.981 | 0.141 | 0.472 | 0.000 | 0.407 |
| `sources.required.access` | 108 | 96 | 0.510 | 0.942 | 0.148 | 0.420 | 0.000 | 0.407 |
| `sources.required.size` | 108 | 96 | 0.500 | 0.923 | 0.338 | 0.356 | 0.000 | 0.407 |
| `sources.required.position` | 108 | 96 | 0.490 | 0.904 | -0.025 | 0.409 | 0.000 | 0.407 |
| `sources.required.stability` | 108 | 96 | 0.542 | 1.000 | 0.000 | 0.291 | 0.000 | 0.407 |
| `sources.required.mutation` | 108 | 96 | 0.521 | 0.962 | 0.286 | 0.458 | 0.000 | 0.407 |
| `sources.required.element` | 108 | 96 | 0.531 | 0.981 | 0.023 | 0.422 | 0.000 | 0.407 |
| `sources.required.order` | 108 | 96 | 0.469 | 0.978 | 0.310 | 0.316 | 0.000 | 0.463 |
| `sources.used.passes` | 108 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.direction` | 108 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.access` | 108 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.size` | 108 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.position` | 108 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 108 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.mutation` | 108 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.element` | 108 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.order` | 108 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.passes` | 108 | 96 | 0.479 | 0.885 | 0.078 | 0.317 | 0.000 | 0.407 |
| `sources.required_min.direction` | 108 | 96 | 0.542 | 1.000 | 0.000 | 0.291 | 0.000 | 0.407 |
| `sources.required_min.access` | 108 | 96 | 0.542 | 1.000 | 0.033 | 0.438 | 0.000 | 0.407 |
| `sources.required_min.size` | 108 | 96 | 0.510 | 0.942 | 0.310 | 0.382 | 0.000 | 0.407 |
| `sources.required_min.position` | 108 | 96 | 0.490 | 0.904 | -0.025 | 0.409 | 0.000 | 0.407 |
| `sources.required_min.stability` | 108 | 96 | 0.542 | 1.000 | 0.000 | 0.291 | 0.000 | 0.407 |
| `sources.required_min.mutation` | 108 | 96 | 0.521 | 0.962 | 0.286 | 0.458 | 0.000 | 0.407 |
| `sources.required_min.element` | 108 | 96 | 0.531 | 0.981 | 0.023 | 0.422 | 0.000 | 0.407 |
| `sources.required_min.order` | 108 | 96 | 0.469 | 0.978 | 0.308 | 0.316 | 0.000 | 0.463 |
| `sources.inner_required.passes` | 108 | 1 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.direction` | 108 | 1 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.access` | 108 | 1 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.size` | 108 | 1 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.position` | 108 | 1 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.stability` | 108 | 1 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.mutation` | 108 | 1 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.element` | 108 | 1 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.order` | 108 | 1 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.passes` | 108 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.direction` | 108 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.access` | 108 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.size` | 108 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.position` | 108 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.stability` | 108 | 0 | n/a | n/a | n/a | n/a | 0.009 | 0.000 |
| `sources.declared.mutation` | 108 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.element` | 108 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.order` | 108 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.passes` | 108 | 96 | 0.010 | 0.010 | 0.000 | -0.979 | 0.000 | 0.000 |
| `sources.satisfied.direction` | 108 | 96 | 0.010 | 0.010 | 0.000 | -0.979 | 0.000 | 0.000 |
| `sources.satisfied.access` | 108 | 96 | 0.010 | 0.010 | 0.000 | -0.979 | 0.000 | 0.000 |
| `sources.satisfied.size` | 108 | 96 | 0.010 | 0.010 | 0.000 | -0.324 | 0.000 | 0.000 |
| `sources.satisfied.position` | 108 | 96 | 0.010 | 0.010 | 0.000 | -0.979 | 0.000 | 0.000 |
| `sources.satisfied.stability` | 108 | 96 | 0.021 | 0.021 | 0.000 | -0.957 | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 108 | 96 | 0.010 | 0.010 | 0.000 | -0.979 | 0.000 | 0.000 |
| `sources.satisfied.element` | 108 | 96 | 0.010 | 0.010 | 0.000 | -0.979 | 0.000 | 0.000 |
| `sources.satisfied.order` | 108 | 96 | 0.010 | 0.010 | 0.000 | -0.328 | 0.000 | 0.000 |

### Confusion matrices (rows: reference, columns: test)

**`needed_class`**

| ref \ test | bidirectional | multipass | random | single | unknown |
|---|---|---|---|---|---|
| bidirectional | 2 | 0 | 0 | 0 | 6 |
| multipass | 0 | 2 | 0 | 6 | 8 |
| random | 0 | 0 | 5 | 0 | 3 |
| single | 0 | 0 | 3 | 34 | 27 |

**`sources.provided.passes`**

| ref \ test | (no source) | multi | single | unknown |
|---|---|---|---|---|
| multi | 12 | 0 | 0 | 94 |
| single | 0 | 0 | 0 | 1 |
| unknown | 0 | 0 | 0 | 1 |

**`sources.provided.direction`**

| ref \ test | (no source) | double_ended | forward | reverse_step | unknown |
|---|---|---|---|---|---|
| double_ended | 1 | 0 | 0 | 0 | 7 |
| forward | 1 | 0 | 0 | 0 | 3 |
| reverse_step | 10 | 0 | 0 | 0 | 85 |
| unknown | 0 | 0 | 0 | 0 | 1 |

**`sources.provided.access`**

| ref \ test | (no source) | contiguous | random | sequential | unknown |
|---|---|---|---|---|---|
| contiguous | 10 | 0 | 0 | 0 | 85 |
| random | 1 | 0 | 0 | 0 | 1 |
| sequential | 1 | 0 | 0 | 0 | 9 |
| unknown | 0 | 0 | 0 | 0 | 1 |

**`sources.provided.size`**

| ref \ test | (no source) | exact | finite | infinite | none | unknown |
|---|---|---|---|---|---|---|
| exact | 11 | 0 | 0 | 0 | 0 | 89 |
| finite | 0 | 0 | 0 | 0 | 0 | 4 |
| infinite | 1 | 0 | 0 | 0 | 0 | 1 |
| none | 0 | 0 | 0 | 0 | 0 | 1 |
| unknown | 0 | 0 | 0 | 0 | 0 | 1 |

**`sources.provided.position`**

| ref \ test | (no source) | none | ordered | unknown |
|---|---|---|---|---|
| none | 2 | 0 | 0 | 6 |
| ordered | 10 | 0 | 0 | 89 |
| unknown | 0 | 0 | 0 | 1 |

**`sources.provided.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| none | 12 | 0 | 94 |
| unknown | 0 | 0 | 2 |

**`sources.provided.mutation`**

| ref \ test | (no source) | [] | [assign,structural] | [structural] | [swap,assign,append,structural] | [swap,assign] | unknown |
|---|---|---|---|---|---|---|---|
| [] | 1 | 0 | 0 | 0 | 0 | 0 | 9 |
| [assign,structural] | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| [structural] | 1 | 0 | 0 | 0 | 0 | 0 | 1 |
| [swap,assign,append,structural] | 10 | 0 | 0 | 0 | 0 | 0 | 82 |
| [swap,assign] | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| unknown | 0 | 0 | 0 | 0 | 0 | 0 | 1 |

**`sources.provided.element`**

| ref \ test | (no source) | reference | unknown | value |
|---|---|---|---|---|
| reference | 11 | 0 | 89 | 0 |
| unknown | 0 | 0 | 1 | 0 |
| value | 1 | 0 | 6 | 0 |

**`sources.provided.order`**

| ref \ test | (no source) | none | sequenced | sorted | unknown |
|---|---|---|---|---|---|
| none | 0 | 0 | 0 | 0 | 1 |
| sequenced | 10 | 0 | 0 | 0 | 91 |
| sorted | 2 | 0 | 0 | 0 | 3 |
| unknown | 0 | 0 | 0 | 0 | 1 |

**`sources.required.passes`**

| ref \ test | (no source) | multi | restartable | single | unknown |
|---|---|---|---|---|---|
| multi | 0 | 4 | 0 | 5 | 5 |
| restartable | 0 | 0 | 0 | 1 | 7 |
| single | 12 | 1 | 0 | 41 | 32 |

**`sources.required.direction`**

| ref \ test | (no source) | double_ended | forward | reverse_only | reverse_step | unknown |
|---|---|---|---|---|---|---|
| double_ended | 0 | 1 | 0 | 0 | 0 | 1 |
| forward | 11 | 0 | 48 | 0 | 1 | 38 |
| reverse_only | 1 | 0 | 0 | 1 | 0 | 4 |
| reverse_step | 0 | 0 | 0 | 0 | 1 | 1 |

**`sources.required.access`**

| ref \ test | (no source) | contiguous | random | sequential | unknown |
|---|---|---|---|---|---|
| contiguous | 0 | 1 | 0 | 0 | 0 |
| random | 0 | 0 | 4 | 0 | 3 |
| sequential | 12 | 0 | 3 | 44 | 41 |

**`sources.required.size`**

| ref \ test | (no source) | exact | finite | none | unknown |
|---|---|---|---|---|---|
| exact | 1 | 5 | 0 | 0 | 3 |
| finite | 7 | 1 | 27 | 2 | 32 |
| none | 4 | 0 | 1 | 16 | 9 |

**`sources.required.position`**

| ref \ test | (no source) | equality | none | ordered | unknown |
|---|---|---|---|---|---|
| equality | 0 | 0 | 5 | 0 | 0 |
| none | 12 | 0 | 47 | 0 | 42 |
| ordered | 0 | 0 | 0 | 0 | 2 |

**`sources.required.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| none | 12 | 52 | 44 |

**`sources.required.mutation`**

| ref \ test | (no source) | [] | [append] | [assign] | [structural] | [swap] | unknown |
|---|---|---|---|---|---|---|---|
| [] | 10 | 38 | 0 | 0 | 0 | 1 | 37 |
| [append] | 2 | 0 | 2 | 0 | 0 | 0 | 0 |
| [assign] | 0 | 1 | 0 | 2 | 0 | 0 | 5 |
| [structural] | 0 | 0 | 0 | 0 | 5 | 0 | 2 |
| [swap] | 0 | 0 | 0 | 0 | 0 | 3 | 0 |

**`sources.required.element`**

| ref \ test | (no source) | reference | unknown | value |
|---|---|---|---|---|
| reference | 0 | 1 | 0 | 1 |
| value | 12 | 0 | 44 | 50 |

**`sources.required.order`**

| ref \ test | (no source) | none | sequenced | sorted | unknown |
|---|---|---|---|---|---|
| none | 6 | 25 | 0 | 0 | 25 |
| sequenced | 5 | 1 | 19 | 0 | 23 |
| sorted | 1 | 0 | 0 | 1 | 2 |

**`sources.satisfied.passes`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 12 | 0 | 95 |
| undecidable | 0 | 0 | 1 |

**`sources.satisfied.direction`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 12 | 0 | 95 |
| undecidable | 0 | 0 | 1 |

**`sources.satisfied.access`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 12 | 0 | 95 |
| undecidable | 0 | 0 | 1 |

**`sources.satisfied.size`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| False | 0 | 0 | 0 | 1 |
| True | 12 | 0 | 0 | 94 |
| undecidable | 0 | 0 | 0 | 1 |

**`sources.satisfied.position`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 12 | 0 | 95 |
| undecidable | 0 | 0 | 1 |

**`sources.satisfied.stability`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 12 | 0 | 94 |
| undecidable | 0 | 0 | 2 |

**`sources.satisfied.mutation`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 12 | 0 | 95 |
| undecidable | 0 | 0 | 1 |

**`sources.satisfied.element`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 12 | 0 | 95 |
| undecidable | 0 | 0 | 1 |

**`sources.satisfied.order`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| False | 0 | 0 | 0 | 2 |
| True | 12 | 0 | 0 | 93 |
| undecidable | 0 | 0 | 0 | 1 |

