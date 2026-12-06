## Pairwise comparison: test `p0-lexical` (P0) against reference `cpp-frontend-p3` (P3)

Repositories compared: 4; only in reference: 0; only in test: 0; commit conflicts: 0.

### Detection (schema.md 2.3)

`primary` drops records whose own context is not `src`, or is vendored or generated.

| Scope | Family | ref | test | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|
| all | (all) | 2111 | 2641 | 1912 | 9 | 0.724 | 0.906 |
| all | access | 1647 | 1869 | 1464 | 7 | 0.811 | 0.889 |
| all | library | 227 | 268 | 211 | 2 | 0.597 | 0.930 |
| all | loop | 237 | 464 | 237 | 0 | 0.511 | 1.000 |
| all | recursion | 0 | 40 | 0 | 0 | 0.000 | n/a |
| primary | (all) | 1716 | 2115 | 1539 | 4 | 0.728 | 0.897 |
| primary | access | 1371 | 1538 | 1209 | 2 | 0.819 | 0.882 |
| primary | library | 133 | 131 | 118 | 2 | 0.511 | 0.887 |
| primary | loop | 212 | 406 | 212 | 0 | 0.522 | 1.000 |
| primary | recursion | 0 | 40 | 0 | 0 | 0.000 | n/a |

### Field agreement over 1912 exact matches (scope `all`)

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `kind` | 1912 | 1912 | 0.838 | 0.956 | 0.582 | 0.827 | 0.001 | 0.124 |
| `kind_family` | 1912 | 1912 | 0.963 | 0.963 | 0.899 | 0.954 | 0.000 | 0.000 |
| `stages.ops` | 1912 | 1912 | 0.598 | 0.598 | 0.562 | 0.591 | 0.000 | 0.000 |
| `stages.forms` | 1912 | 1912 | 0.674 | 0.674 | 0.348 | 0.662 | 0.000 | 0.000 |
| `terminal_op` | 1912 | 1912 | 0.629 | 0.629 | 0.591 | 0.617 | 0.000 | 0.000 |
| `uses` | 1912 | 1912 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `consumption.mode` | 1912 | 1912 | 0.240 | 1.000 | 0.189 | 0.150 | 0.000 | 0.760 |
| `consumption.into` | 1912 | 1912 | 0.991 | 0.992 | 0.000 | 0.991 | 0.001 | 0.000 |
| `early_exit` | 1912 | 1912 | 0.874 | 0.998 | 0.484 | 0.867 | 0.000 | 0.124 |
| `mutation` | 1912 | 1912 | 0.574 | 0.656 | 0.237 | 0.525 | 0.000 | 0.124 |
| `execution` | 1912 | 1912 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `escapes` | 1912 | 1912 | 0.000 | n/a | 0.000 | -0.364 | 0.000 | 1.000 |
| `escape_kinds` | 1912 | 1912 | 0.927 | 0.927 | 0.000 | 0.926 | 0.000 | 0.000 |
| `idiom` | 1912 | 1912 | 0.876 | 1.000 | 0.109 | 0.874 | 0.000 | 0.124 |
| `nest_depth` | 1912 | 1912 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `joint` | 1912 | 1912 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `retraversal_group` | 1912 | 1912 | 0.942 | 0.942 | 0.000 | 0.939 | 0.000 | 0.000 |
| `needed_class` | 1912 | 1912 | 0.652 | 0.744 | 0.436 | 0.592 | 0.000 | 0.124 |
| `sources.count` | 1912 | 1912 | 0.936 | 0.936 | 0.000 | 0.935 | 0.000 | 0.000 |
| `context.code_role` | 1912 | 1912 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.macro` | 1912 | 1912 | 0.971 | 0.971 | 0.470 | 0.969 | 0.000 | 0.000 |
| `context.vendored` | 1912 | 1912 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generated` | 1912 | 1912 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.header` | 1912 | 1912 | 0.994 | 0.994 | 0.975 | 0.993 | 0.000 | 0.000 |
| `context.text_op` | 1912 | 54 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 1912 | 1912 | 0.999 | 0.999 | 0.000 | 0.999 | 0.000 | 0.000 |
| `context.generic.dynamic` | 1912 | 1912 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.role` | 2044 | 1912 | 0.577 | 0.659 | 0.205 | 0.493 | 0.000 | 0.116 |
| `sources.structure.class` | 2044 | 1912 | 0.202 | n/a | 0.000 | 0.157 | 0.204 | 0.935 |
| `sources.structure.element_unit` | 2044 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 2044 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.provided.passes` | 2044 | 1912 | 0.210 | n/a | 0.000 | -0.038 | 0.211 | 0.935 |
| `sources.provided.direction` | 2044 | 1912 | 0.210 | n/a | 0.000 | -0.038 | 0.211 | 0.935 |
| `sources.provided.access` | 2044 | 1912 | 0.210 | n/a | 0.000 | 0.051 | 0.211 | 0.935 |
| `sources.provided.size` | 2044 | 1912 | 0.210 | n/a | 0.000 | -0.041 | 0.211 | 0.935 |
| `sources.provided.position` | 2044 | 1912 | 0.210 | n/a | 0.000 | 0.055 | 0.211 | 0.935 |
| `sources.provided.stability` | 2044 | 1912 | 0.210 | n/a | 0.000 | -0.047 | 0.211 | 0.935 |
| `sources.provided.mutation` | 2044 | 1912 | 0.210 | n/a | 0.000 | 0.112 | 0.211 | 0.935 |
| `sources.provided.element` | 2044 | 1912 | 0.210 | n/a | 0.000 | 0.059 | 0.211 | 0.935 |
| `sources.provided.order` | 2044 | 1912 | 0.210 | n/a | 0.000 | 0.060 | 0.211 | 0.935 |
| `sources.required.passes` | 2044 | 1912 | 0.850 | 0.971 | 0.122 | 0.842 | 0.000 | 0.116 |
| `sources.required.direction` | 2044 | 1912 | 0.876 | 1.000 | 0.155 | 0.872 | 0.000 | 0.116 |
| `sources.required.access` | 2044 | 1912 | 0.679 | 0.776 | 0.509 | 0.596 | 0.000 | 0.116 |
| `sources.required.size` | 2044 | 1912 | 0.866 | 0.989 | 0.714 | 0.842 | 0.000 | 0.116 |
| `sources.required.position` | 2044 | 1912 | 0.876 | 1.000 | 0.000 | 0.860 | 0.000 | 0.116 |
| `sources.required.stability` | 2044 | 1912 | 0.876 | 1.000 | 0.011 | 0.868 | 0.000 | 0.116 |
| `sources.required.mutation` | 2044 | 1912 | 0.576 | 0.658 | 0.229 | 0.528 | 0.000 | 0.116 |
| `sources.required.element` | 2044 | 1912 | 0.876 | 0.999 | 0.524 | 0.857 | 0.000 | 0.116 |
| `sources.required.order` | 2044 | 1912 | 0.849 | 0.970 | 0.410 | 0.828 | 0.000 | 0.116 |
| `sources.used.passes` | 2044 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.direction` | 2044 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.access` | 2044 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.size` | 2044 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.position` | 2044 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 2044 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.mutation` | 2044 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.element` | 2044 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.order` | 2044 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.passes` | 2044 | 1912 | 0.876 | 1.000 | 0.080 | 0.868 | 0.000 | 0.116 |
| `sources.required_min.direction` | 2044 | 1912 | 0.876 | 1.000 | 0.000 | 0.860 | 0.000 | 0.116 |
| `sources.required_min.access` | 2044 | 1912 | 0.876 | 0.999 | 0.524 | 0.857 | 0.000 | 0.116 |
| `sources.required_min.size` | 2044 | 1912 | 0.867 | 0.989 | 0.720 | 0.842 | 0.000 | 0.116 |
| `sources.required_min.position` | 2044 | 1912 | 0.876 | 1.000 | 0.000 | 0.860 | 0.000 | 0.116 |
| `sources.required_min.stability` | 2044 | 1912 | 0.876 | 1.000 | 0.011 | 0.868 | 0.000 | 0.116 |
| `sources.required_min.mutation` | 2044 | 1912 | 0.576 | 0.658 | 0.229 | 0.528 | 0.000 | 0.116 |
| `sources.required_min.element` | 2044 | 1912 | 0.876 | 0.999 | 0.524 | 0.857 | 0.000 | 0.116 |
| `sources.required_min.order` | 2044 | 1912 | 0.850 | 0.970 | 0.411 | 0.829 | 0.000 | 0.116 |
| `sources.inner_required.passes` | 2044 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.direction` | 2044 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.access` | 2044 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.size` | 2044 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.position` | 2044 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.stability` | 2044 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.mutation` | 2044 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.element` | 2044 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.order` | 2044 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.passes` | 2044 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.direction` | 2044 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.access` | 2044 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.size` | 2044 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.position` | 2044 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.stability` | 2044 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.mutation` | 2044 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.element` | 2044 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.order` | 2044 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.satisfied.passes` | 2044 | 1912 | 0.210 | 0.210 | 0.000 | -0.513 | 0.000 | 0.000 |
| `sources.satisfied.direction` | 2044 | 1912 | 0.210 | 0.210 | 0.000 | -0.513 | 0.000 | 0.000 |
| `sources.satisfied.access` | 2044 | 1912 | 0.210 | 0.210 | 0.000 | -0.513 | 0.000 | 0.000 |
| `sources.satisfied.size` | 2044 | 1912 | 0.210 | 0.210 | 0.000 | -0.038 | 0.000 | 0.000 |
| `sources.satisfied.position` | 2044 | 1912 | 0.210 | 0.210 | 0.000 | -0.513 | 0.000 | 0.000 |
| `sources.satisfied.stability` | 2044 | 1912 | 0.210 | 0.210 | 0.000 | -0.038 | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 2044 | 1912 | 0.210 | 0.210 | 0.000 | -0.513 | 0.000 | 0.000 |
| `sources.satisfied.element` | 2044 | 1912 | 0.210 | 0.210 | 0.000 | -0.513 | 0.000 | 0.000 |
| `sources.satisfied.order` | 2044 | 1912 | 0.210 | 0.210 | 0.000 | -0.038 | 0.000 | 0.000 |

### Confusion matrices (rows: reference, columns: test)

**`needed_class`**

| ref \ test | bidirectional | multipass | random | single | unknown |
|---|---|---|---|---|---|
| bidirectional | 16 | 0 | 0 | 0 | 5 |
| multipass | 0 | 1 | 0 | 53 | 42 |
| random | 0 | 0 | 688 | 6 | 8 |
| single | 0 | 0 | 370 | 541 | 182 |

**`sources.provided.passes`**

| ref \ test | (no source) | multi | single | unknown |
|---|---|---|---|---|
| multi | 103 | 0 | 0 | 1509 |
| single | 0 | 0 | 0 | 1 |
| unknown | 29 | 0 | 0 | 402 |

**`sources.provided.direction`**

| ref \ test | (no source) | forward | reverse_step | unknown |
|---|---|---|---|---|
| forward | 0 | 0 | 0 | 4 |
| reverse_step | 103 | 0 | 0 | 1506 |
| unknown | 29 | 0 | 0 | 402 |

**`sources.provided.access`**

| ref \ test | (no source) | contiguous | random | sequential | unknown |
|---|---|---|---|---|---|
| contiguous | 97 | 0 | 0 | 0 | 1373 |
| random | 3 | 0 | 0 | 0 | 63 |
| sequential | 3 | 0 | 0 | 0 | 74 |
| unknown | 29 | 0 | 0 | 0 | 402 |

**`sources.provided.size`**

| ref \ test | (no source) | exact | none | unknown |
|---|---|---|---|---|
| exact | 92 | 0 | 0 | 1485 |
| none | 11 | 0 | 0 | 25 |
| unknown | 29 | 0 | 0 | 402 |

**`sources.provided.position`**

| ref \ test | (no source) | equality | none | ordered | unknown |
|---|---|---|---|---|---|
| equality | 3 | 0 | 0 | 0 | 73 |
| none | 0 | 0 | 0 | 0 | 1 |
| ordered | 100 | 0 | 0 | 0 | 1436 |
| unknown | 29 | 0 | 0 | 0 | 402 |

**`sources.provided.stability`**

| ref \ test | (no source) | none | stable | unknown |
|---|---|---|---|---|
| none | 100 | 0 | 0 | 1440 |
| stable | 3 | 0 | 0 | 70 |
| unknown | 29 | 0 | 0 | 402 |

**`sources.provided.mutation`**

| ref \ test | (no source) | [] | [assign,structural] | [structural] | [swap,assign,append,structural] | [swap,assign] | unknown |
|---|---|---|---|---|---|---|---|
| [] | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| [assign,structural] | 3 | 0 | 0 | 0 | 0 | 0 | 12 |
| [structural] | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| [swap,assign,append,structural] | 65 | 0 | 0 | 0 | 0 | 0 | 917 |
| [swap,assign] | 35 | 0 | 0 | 0 | 0 | 0 | 578 |
| unknown | 29 | 0 | 0 | 0 | 0 | 0 | 402 |

**`sources.provided.element`**

| ref \ test | (no source) | proxy | reference | unknown | value |
|---|---|---|---|---|---|
| proxy | 1 | 0 | 0 | 16 | 0 |
| reference | 102 | 0 | 0 | 1493 | 0 |
| unknown | 29 | 0 | 0 | 402 | 0 |
| value | 0 | 0 | 0 | 1 | 0 |

**`sources.provided.order`**

| ref \ test | (no source) | none | sequenced | sorted | unknown |
|---|---|---|---|---|---|
| none | 0 | 0 | 0 | 0 | 3 |
| sequenced | 100 | 0 | 0 | 0 | 1496 |
| sorted | 3 | 0 | 0 | 0 | 11 |
| unknown | 29 | 0 | 0 | 0 | 402 |

**`sources.required.passes`**

| ref \ test | (no source) | multi | restartable | single | unknown |
|---|---|---|---|---|---|
| multi | 0 | 6 | 0 | 1 | 0 |
| restartable | 21 | 0 | 0 | 48 | 40 |
| single | 111 | 0 | 0 | 1620 | 197 |

**`sources.required.direction`**

| ref \ test | (no source) | double_ended | forward | reverse_only | reverse_step | unknown |
|---|---|---|---|---|---|---|
| double_ended | 0 | 5 | 0 | 0 | 0 | 0 |
| forward | 131 | 0 | 1654 | 0 | 0 | 232 |
| reverse_only | 1 | 0 | 0 | 11 | 0 | 4 |
| reverse_step | 0 | 0 | 0 | 0 | 5 | 1 |

**`sources.required.access`**

| ref \ test | (no source) | contiguous | random | sequential | unknown |
|---|---|---|---|---|---|
| contiguous | 0 | 153 | 0 | 0 | 0 |
| random | 35 | 0 | 535 | 6 | 8 |
| sequential | 97 | 1 | 369 | 611 | 229 |

**`sources.required.size`**

| ref \ test | (no source) | exact | finite | none | unknown |
|---|---|---|---|---|---|
| exact | 3 | 357 | 0 | 0 | 0 |
| finite | 27 | 1 | 31 | 3 | 99 |
| none | 102 | 9 | 6 | 1268 | 138 |

**`sources.required.position`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| none | 132 | 1675 | 237 |

**`sources.required.stability`**

| ref \ test | (no source) | none | stable | unknown |
|---|---|---|---|---|
| none | 132 | 1675 | 0 | 234 |
| stable | 0 | 0 | 0 | 3 |

**`sources.required.mutation`**

| ref \ test | (no source) | [] | [append] | [assign] | [structural] | [swap] | unknown |
|---|---|---|---|---|---|---|---|
| [] | 104 | 902 | 1 | 0 | 1 | 0 | 201 |
| [append] | 10 | 4 | 100 | 0 | 2 | 0 | 0 |
| [assign] | 12 | 560 | 0 | 3 | 0 | 0 | 32 |
| [structural] | 6 | 5 | 0 | 0 | 87 | 0 | 4 |
| [swap] | 0 | 0 | 0 | 0 | 0 | 10 | 0 |

**`sources.required.element`**

| ref \ test | (no source) | reference | unknown | value |
|---|---|---|---|---|
| reference | 3 | 153 | 0 | 0 |
| value | 129 | 1 | 237 | 1521 |

**`sources.required.order`**

| ref \ test | (no source) | none | sequenced | unknown |
|---|---|---|---|---|
| none | 77 | 1596 | 47 | 48 |
| sequenced | 55 | 4 | 28 | 189 |

**`sources.satisfied.passes`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 103 | 0 | 1510 |
| undecidable | 29 | 0 | 402 |

**`sources.satisfied.direction`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 103 | 0 | 1510 |
| undecidable | 29 | 0 | 402 |

**`sources.satisfied.access`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 103 | 0 | 1510 |
| undecidable | 29 | 0 | 402 |

**`sources.satisfied.size`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| False | 2 | 0 | 0 | 2 |
| True | 101 | 0 | 0 | 1508 |
| undecidable | 29 | 0 | 0 | 402 |

**`sources.satisfied.position`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 103 | 0 | 1510 |
| undecidable | 29 | 0 | 402 |

**`sources.satisfied.stability`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| False | 0 | 0 | 0 | 3 |
| True | 103 | 0 | 0 | 1507 |
| undecidable | 29 | 0 | 0 | 402 |

**`sources.satisfied.mutation`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 103 | 0 | 1510 |
| undecidable | 29 | 0 | 402 |

**`sources.satisfied.element`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 103 | 0 | 1510 |
| undecidable | 29 | 0 | 402 |

**`sources.satisfied.order`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| False | 0 | 0 | 0 | 3 |
| True | 103 | 0 | 0 | 1507 |
| undecidable | 29 | 0 | 0 | 402 |

