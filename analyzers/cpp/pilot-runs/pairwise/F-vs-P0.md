## Pairwise comparison: test `p0-lexical` (P0) against reference `cpp-frontend-f` (F)

Repositories compared: 1; only in reference: 0; only in test: 3; commit conflicts: 0.

### Detection (schema.md 2.3)

`primary` drops records whose own context is not `src`, or is vendored or generated.

| Scope | Family | ref | test | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|
| all | (all) | 418 | 617 | 379 | 7 | 0.614 | 0.907 |
| all | access | 336 | 452 | 303 | 7 | 0.666 | 0.902 |
| all | library | 15 | 16 | 9 | 0 | 0.688 | 0.600 |
| all | loop | 67 | 140 | 67 | 0 | 0.479 | 1.000 |
| all | recursion | 0 | 9 | 0 | 0 | 0.000 | n/a |
| primary | (all) | 221 | 332 | 204 | 2 | 0.614 | 0.923 |
| primary | access | 162 | 226 | 150 | 2 | 0.659 | 0.926 |
| primary | library | 11 | 8 | 6 | 0 | 0.875 | 0.545 |
| primary | loop | 48 | 89 | 48 | 0 | 0.539 | 1.000 |
| primary | recursion | 0 | 9 | 0 | 0 | 0.000 | n/a |

### Field agreement over 379 exact matches (scope `all`)

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `kind` | 379 | 379 | 0.805 | 0.974 | 0.464 | 0.793 | 0.003 | 0.177 |
| `kind_family` | 379 | 379 | 0.979 | 0.979 | 0.937 | 0.975 | 0.000 | 0.000 |
| `stages.ops` | 379 | 379 | 0.871 | 0.871 | 0.846 | 0.864 | 0.000 | 0.000 |
| `stages.forms` | 379 | 379 | 0.918 | 0.918 | 0.718 | 0.913 | 0.000 | 0.000 |
| `terminal_op` | 379 | 379 | 0.879 | 0.879 | 0.855 | 0.870 | 0.000 | 0.000 |
| `uses` | 379 | 379 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `consumption.mode` | 379 | 379 | 0.298 | 1.000 | 0.258 | 0.171 | 0.000 | 0.702 |
| `consumption.into` | 379 | 379 | 0.995 | 0.995 | 0.000 | 0.995 | 0.000 | 0.000 |
| `early_exit` | 379 | 379 | 0.823 | 1.000 | 0.356 | 0.811 | 0.000 | 0.177 |
| `mutation` | 379 | 379 | 0.739 | 0.897 | 0.407 | 0.714 | 0.000 | 0.177 |
| `execution` | 379 | 379 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `escapes` | 379 | 379 | 0.000 | n/a | 0.000 | -0.405 | 0.000 | 1.000 |
| `escape_kinds` | 379 | 379 | 0.810 | 0.810 | 0.000 | 0.798 | 0.000 | 0.000 |
| `idiom` | 379 | 379 | 0.823 | 1.000 | 0.079 | 0.815 | 0.000 | 0.177 |
| `nest_depth` | 379 | 379 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `joint` | 379 | 379 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `retraversal_group` | 379 | 379 | 0.945 | 0.945 | 0.000 | 0.941 | 0.000 | 0.000 |
| `needed_class` | 379 | 379 | 0.654 | 0.795 | 0.454 | 0.568 | 0.000 | 0.177 |
| `sources.count` | 379 | 379 | 0.939 | 0.939 | 0.000 | 0.938 | 0.000 | 0.000 |
| `context.code_role` | 379 | 379 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.macro` | 379 | 379 | 0.844 | 0.844 | 0.102 | 0.814 | 0.000 | 0.000 |
| `context.vendored` | 379 | 379 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generated` | 379 | 379 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.header` | 379 | 379 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.text_op` | 379 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 379 | 379 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generic.dynamic` | 379 | 379 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.role` | 406 | 379 | 0.744 | 0.904 | 0.398 | 0.703 | 0.000 | 0.165 |
| `sources.structure.class` | 406 | 379 | 0.274 | n/a | 0.000 | 0.128 | 0.256 | 0.933 |
| `sources.structure.element_unit` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.provided.passes` | 406 | 379 | 0.274 | n/a | 0.000 | -0.350 | 0.256 | 0.933 |
| `sources.provided.direction` | 406 | 379 | 0.274 | n/a | 0.000 | -0.350 | 0.256 | 0.933 |
| `sources.provided.access` | 406 | 379 | 0.274 | n/a | 0.000 | -0.350 | 0.256 | 0.933 |
| `sources.provided.size` | 406 | 379 | 0.274 | n/a | 0.000 | 0.047 | 0.256 | 0.933 |
| `sources.provided.position` | 406 | 379 | 0.274 | n/a | 0.000 | -0.350 | 0.256 | 0.933 |
| `sources.provided.stability` | 406 | 379 | 0.274 | n/a | 0.000 | -0.350 | 0.256 | 0.933 |
| `sources.provided.mutation` | 406 | 379 | 0.274 | n/a | 0.000 | 0.032 | 0.256 | 0.933 |
| `sources.provided.element` | 406 | 379 | 0.274 | n/a | 0.000 | -0.350 | 0.256 | 0.933 |
| `sources.provided.order` | 406 | 379 | 0.274 | n/a | 0.000 | -0.350 | 0.256 | 0.933 |
| `sources.required.passes` | 406 | 379 | 0.823 | 1.000 | 0.200 | 0.810 | 0.000 | 0.165 |
| `sources.required.direction` | 406 | 379 | 0.823 | 1.000 | 0.051 | 0.807 | 0.000 | 0.165 |
| `sources.required.access` | 406 | 379 | 0.654 | 0.795 | 0.506 | 0.558 | 0.000 | 0.165 |
| `sources.required.size` | 406 | 379 | 0.810 | 0.984 | 0.690 | 0.762 | 0.000 | 0.165 |
| `sources.required.position` | 406 | 379 | 0.823 | 1.000 | 0.000 | 0.789 | 0.000 | 0.165 |
| `sources.required.stability` | 406 | 379 | 0.823 | 1.000 | 0.000 | 0.789 | 0.000 | 0.165 |
| `sources.required.mutation` | 406 | 379 | 0.744 | 0.904 | 0.407 | 0.721 | 0.000 | 0.165 |
| `sources.required.element` | 406 | 379 | 0.821 | 0.997 | 0.619 | 0.768 | 0.000 | 0.165 |
| `sources.required.order` | 406 | 379 | 0.823 | 1.000 | 0.376 | 0.796 | 0.000 | 0.165 |
| `sources.used.passes` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.direction` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.access` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.size` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.position` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.mutation` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.element` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.order` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.passes` | 406 | 379 | 0.823 | 1.000 | 0.051 | 0.807 | 0.000 | 0.165 |
| `sources.required_min.direction` | 406 | 379 | 0.823 | 1.000 | 0.000 | 0.789 | 0.000 | 0.165 |
| `sources.required_min.access` | 406 | 379 | 0.821 | 0.997 | 0.619 | 0.768 | 0.000 | 0.165 |
| `sources.required_min.size` | 406 | 379 | 0.810 | 0.984 | 0.726 | 0.754 | 0.000 | 0.165 |
| `sources.required_min.position` | 406 | 379 | 0.823 | 1.000 | 0.000 | 0.789 | 0.000 | 0.165 |
| `sources.required_min.stability` | 406 | 379 | 0.823 | 1.000 | 0.000 | 0.789 | 0.000 | 0.165 |
| `sources.required_min.mutation` | 406 | 379 | 0.744 | 0.904 | 0.407 | 0.721 | 0.000 | 0.165 |
| `sources.required_min.element` | 406 | 379 | 0.821 | 0.997 | 0.619 | 0.768 | 0.000 | 0.165 |
| `sources.required_min.order` | 406 | 379 | 0.823 | 1.000 | 0.376 | 0.796 | 0.000 | 0.165 |
| `sources.inner_required.passes` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.direction` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.access` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.size` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.position` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.stability` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.mutation` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.element` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.order` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.passes` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.direction` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.access` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.size` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.position` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.stability` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.mutation` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.element` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.order` | 406 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.passes` | 406 | 379 | 0.274 | 0.274 | 0.000 | -0.350 | 0.000 | 0.000 |
| `sources.satisfied.direction` | 406 | 379 | 0.274 | 0.274 | 0.000 | -0.350 | 0.000 | 0.000 |
| `sources.satisfied.access` | 406 | 379 | 0.274 | 0.274 | 0.000 | -0.350 | 0.000 | 0.000 |
| `sources.satisfied.size` | 406 | 379 | 0.274 | 0.274 | 0.000 | 0.056 | 0.000 | 0.000 |
| `sources.satisfied.position` | 406 | 379 | 0.274 | 0.274 | 0.000 | -0.350 | 0.000 | 0.000 |
| `sources.satisfied.stability` | 406 | 379 | 0.274 | 0.274 | 0.000 | -0.350 | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 406 | 379 | 0.274 | 0.274 | 0.000 | -0.350 | 0.000 | 0.000 |
| `sources.satisfied.element` | 406 | 379 | 0.274 | 0.274 | 0.000 | -0.350 | 0.000 | 0.000 |
| `sources.satisfied.order` | 406 | 379 | 0.274 | 0.274 | 0.000 | -0.350 | 0.000 | 0.000 |

### Confusion matrices (rows: reference, columns: test)

**`needed_class`**

| ref \ test | multipass | random | single | unknown |
|---|---|---|---|---|
| multipass | 0 | 0 | 0 | 20 |
| random | 0 | 122 | 0 | 2 |
| single | 0 | 64 | 126 | 45 |

**`sources.provided.passes`**

| ref \ test | (no source) | multi | unknown |
|---|---|---|---|
| multi | 27 | 0 | 275 |
| unknown | 0 | 0 | 104 |

**`sources.provided.direction`**

| ref \ test | (no source) | reverse_step | unknown |
|---|---|---|---|
| reverse_step | 27 | 0 | 275 |
| unknown | 0 | 0 | 104 |

**`sources.provided.access`**

| ref \ test | (no source) | contiguous | unknown |
|---|---|---|---|
| contiguous | 27 | 0 | 275 |
| unknown | 0 | 0 | 104 |

**`sources.provided.size`**

| ref \ test | (no source) | exact | none | unknown |
|---|---|---|---|---|
| exact | 20 | 0 | 0 | 259 |
| none | 7 | 0 | 0 | 16 |
| unknown | 0 | 0 | 0 | 104 |

**`sources.provided.position`**

| ref \ test | (no source) | ordered | unknown |
|---|---|---|---|
| ordered | 27 | 0 | 275 |
| unknown | 0 | 0 | 104 |

**`sources.provided.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| none | 27 | 0 | 275 |
| unknown | 0 | 0 | 104 |

**`sources.provided.mutation`**

| ref \ test | (no source) | [swap,assign,append,structural] | [swap,assign] | unknown |
|---|---|---|---|---|
| [swap,assign,append,structural] | 12 | 0 | 0 | 227 |
| [swap,assign] | 15 | 0 | 0 | 48 |
| unknown | 0 | 0 | 0 | 104 |

**`sources.provided.element`**

| ref \ test | (no source) | reference | unknown |
|---|---|---|---|
| reference | 27 | 0 | 275 |
| unknown | 0 | 0 | 104 |

**`sources.provided.order`**

| ref \ test | (no source) | sequenced | unknown |
|---|---|---|---|
| sequenced | 27 | 0 | 275 |
| unknown | 0 | 0 | 104 |

**`sources.required.passes`**

| ref \ test | (no source) | multi | restartable | single | unknown |
|---|---|---|---|---|---|
| multi | 0 | 2 | 0 | 0 | 0 |
| restartable | 5 | 0 | 0 | 0 | 16 |
| single | 22 | 0 | 0 | 310 | 51 |

**`sources.required.direction`**

| ref \ test | (no source) | forward | reverse_step | unknown |
|---|---|---|---|---|
| forward | 27 | 310 | 0 | 67 |
| reverse_step | 0 | 0 | 2 | 0 |

**`sources.required.access`**

| ref \ test | (no source) | contiguous | random | sequential | unknown |
|---|---|---|---|---|---|
| contiguous | 0 | 79 | 0 | 0 | 0 |
| random | 0 | 0 | 43 | 0 | 2 |
| sequential | 27 | 1 | 63 | 126 | 65 |

**`sources.required.size`**

| ref \ test | (no source) | exact | finite | none | unknown |
|---|---|---|---|---|---|
| exact | 0 | 161 | 0 | 0 | 0 |
| finite | 3 | 0 | 0 | 0 | 19 |
| none | 24 | 3 | 2 | 146 | 48 |

**`sources.required.position`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| none | 27 | 312 | 67 |

**`sources.required.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| none | 27 | 312 | 67 |

**`sources.required.mutation`**

| ref \ test | (no source) | [] | [append] | [assign] | [structural] | [swap] | unknown |
|---|---|---|---|---|---|---|---|
| [] | 19 | 241 | 0 | 0 | 0 | 0 | 57 |
| [append] | 1 | 1 | 25 | 0 | 0 | 0 | 0 |
| [assign] | 5 | 27 | 0 | 0 | 0 | 0 | 9 |
| [structural] | 2 | 2 | 0 | 0 | 14 | 0 | 1 |
| [swap] | 0 | 0 | 0 | 0 | 0 | 2 | 0 |

**`sources.required.element`**

| ref \ test | (no source) | reference | unknown | value |
|---|---|---|---|---|
| reference | 3 | 79 | 0 | 0 |
| value | 24 | 1 | 67 | 232 |

**`sources.required.order`**

| ref \ test | (no source) | none | sequenced | unknown |
|---|---|---|---|---|
| none | 11 | 312 | 0 | 18 |
| sequenced | 16 | 0 | 0 | 49 |

**`sources.satisfied.passes`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 27 | 0 | 275 |
| undecidable | 0 | 0 | 104 |

**`sources.satisfied.direction`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 27 | 0 | 275 |
| undecidable | 0 | 0 | 104 |

**`sources.satisfied.access`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 27 | 0 | 275 |
| undecidable | 0 | 0 | 104 |

**`sources.satisfied.size`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| False | 1 | 0 | 0 | 1 |
| True | 26 | 0 | 0 | 274 |
| undecidable | 0 | 0 | 0 | 104 |

**`sources.satisfied.position`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 27 | 0 | 275 |
| undecidable | 0 | 0 | 104 |

**`sources.satisfied.stability`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 27 | 0 | 275 |
| undecidable | 0 | 0 | 104 |

**`sources.satisfied.mutation`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 27 | 0 | 275 |
| undecidable | 0 | 0 | 104 |

**`sources.satisfied.element`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 27 | 0 | 275 |
| undecidable | 0 | 0 | 104 |

**`sources.satisfied.order`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 27 | 0 | 275 |
| undecidable | 0 | 0 | 104 |

