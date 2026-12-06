## Pairwise comparison: test `p0-lexical` (P0) against reference `cpp-frontend-p1` (P1)

Repositories compared: 4; only in reference: 0; only in test: 0; commit conflicts: 0.

### Detection (schema.md 2.3)

`primary` drops records whose own context is not `src`, or is vendored or generated.

| Scope | Family | ref | test | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|
| all | (all) | 2196 | 2641 | 1979 | 9 | 0.749 | 0.901 |
| all | access | 1709 | 1869 | 1522 | 7 | 0.835 | 0.891 |
| all | library | 250 | 268 | 220 | 2 | 0.679 | 0.880 |
| all | loop | 237 | 464 | 237 | 0 | 0.511 | 1.000 |
| all | recursion | 0 | 40 | 0 | 0 | 0.000 | n/a |
| primary | (all) | 1801 | 2115 | 1606 | 4 | 0.759 | 0.892 |
| primary | access | 1431 | 1538 | 1265 | 2 | 0.849 | 0.884 |
| primary | library | 158 | 131 | 129 | 2 | 0.679 | 0.816 |
| primary | loop | 212 | 406 | 212 | 0 | 0.522 | 1.000 |
| primary | recursion | 0 | 40 | 0 | 0 | 0.000 | n/a |

### Field agreement over 1979 exact matches (scope `all`)

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `kind` | 1979 | 1979 | 0.848 | 0.963 | 0.607 | 0.838 | 0.001 | 0.120 |
| `kind_family` | 1979 | 1979 | 0.969 | 0.969 | 0.915 | 0.962 | 0.000 | 0.000 |
| `stages.ops` | 1979 | 1979 | 0.596 | 0.596 | 0.561 | 0.589 | 0.000 | 0.000 |
| `stages.forms` | 1979 | 1979 | 0.675 | 0.675 | 0.353 | 0.663 | 0.000 | 0.000 |
| `terminal_op` | 1979 | 1979 | 0.626 | 0.626 | 0.588 | 0.614 | 0.000 | 0.000 |
| `uses` | 1979 | 1979 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `consumption.mode` | 1979 | 1979 | 0.241 | 1.000 | 0.188 | 0.164 | 0.000 | 0.759 |
| `consumption.into` | 1979 | 1979 | 0.988 | 1.000 | 0.000 | 0.988 | 0.012 | 0.000 |
| `early_exit` | 1979 | 1979 | 0.879 | 0.998 | 0.518 | 0.871 | 0.000 | 0.120 |
| `mutation` | 1979 | 1979 | 0.581 | 0.660 | 0.252 | 0.532 | 0.000 | 0.120 |
| `execution` | 1979 | 1979 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `escapes` | 1979 | 1979 | 0.000 | n/a | 0.000 | -0.364 | 0.000 | 1.000 |
| `escape_kinds` | 1979 | 1979 | 0.927 | 0.927 | 0.000 | 0.926 | 0.000 | 0.000 |
| `idiom` | 1979 | 1979 | 0.880 | 1.000 | 0.109 | 0.879 | 0.000 | 0.120 |
| `nest_depth` | 1979 | 1979 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `joint` | 1979 | 1979 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `retraversal_group` | 1979 | 1979 | 0.944 | 0.944 | 0.000 | 0.941 | 0.000 | 0.000 |
| `needed_class` | 1979 | 1979 | 0.658 | 0.748 | 0.442 | 0.600 | 0.000 | 0.120 |
| `sources.count` | 1979 | 1979 | 0.946 | 0.946 | 0.000 | 0.945 | 0.000 | 0.000 |
| `context.code_role` | 1979 | 1979 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.macro` | 1979 | 1979 | 0.999 | 0.999 | 0.981 | 0.999 | 0.000 | 0.000 |
| `context.vendored` | 1979 | 1979 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generated` | 1979 | 1979 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.header` | 1979 | 1979 | 0.994 | 0.994 | 0.975 | 0.993 | 0.000 | 0.000 |
| `context.text_op` | 1979 | 73 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 1979 | 1979 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generic.dynamic` | 1979 | 1979 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.role` | 2096 | 1979 | 0.585 | 0.665 | 0.224 | 0.502 | 0.000 | 0.113 |
| `sources.structure.class` | 2096 | 1979 | 1.000 | n/a | n/a | n/a | 1.000 | 0.944 |
| `sources.structure.element_unit` | 2096 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 2096 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.provided.passes` | 2096 | 1979 | 1.000 | n/a | n/a | n/a | 1.000 | 0.944 |
| `sources.provided.direction` | 2096 | 1979 | 1.000 | n/a | n/a | n/a | 1.000 | 0.944 |
| `sources.provided.access` | 2096 | 1979 | 1.000 | n/a | n/a | n/a | 1.000 | 0.944 |
| `sources.provided.size` | 2096 | 1979 | 1.000 | n/a | n/a | n/a | 1.000 | 0.944 |
| `sources.provided.position` | 2096 | 1979 | 1.000 | n/a | n/a | n/a | 1.000 | 0.944 |
| `sources.provided.stability` | 2096 | 1979 | 1.000 | n/a | n/a | n/a | 1.000 | 0.944 |
| `sources.provided.mutation` | 2096 | 1979 | 1.000 | n/a | n/a | n/a | 1.000 | 0.944 |
| `sources.provided.element` | 2096 | 1979 | 1.000 | n/a | n/a | n/a | 1.000 | 0.944 |
| `sources.provided.order` | 2096 | 1979 | 1.000 | n/a | n/a | n/a | 1.000 | 0.944 |
| `sources.required.passes` | 2096 | 1979 | 0.851 | 0.967 | 0.120 | 0.843 | 0.000 | 0.113 |
| `sources.required.direction` | 2096 | 1979 | 0.880 | 1.000 | 0.155 | 0.876 | 0.000 | 0.113 |
| `sources.required.access` | 2096 | 1979 | 0.687 | 0.781 | 0.516 | 0.607 | 0.000 | 0.113 |
| `sources.required.size` | 2096 | 1979 | 0.871 | 0.989 | 0.720 | 0.847 | 0.000 | 0.113 |
| `sources.required.position` | 2096 | 1979 | 0.879 | 0.999 | -0.001 | 0.872 | 0.000 | 0.113 |
| `sources.required.stability` | 2096 | 1979 | 0.880 | 1.000 | 0.011 | 0.873 | 0.000 | 0.113 |
| `sources.required.mutation` | 2096 | 1979 | 0.585 | 0.664 | 0.246 | 0.537 | 0.000 | 0.113 |
| `sources.required.element` | 2096 | 1979 | 0.880 | 0.999 | 0.526 | 0.863 | 0.000 | 0.113 |
| `sources.required.order` | 2096 | 1979 | 0.849 | 0.966 | 0.432 | 0.827 | 0.001 | 0.113 |
| `sources.used.passes` | 2096 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.direction` | 2096 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.access` | 2096 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.size` | 2096 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.position` | 2096 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 2096 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.mutation` | 2096 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.element` | 2096 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.order` | 2096 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.passes` | 2096 | 1979 | 0.879 | 0.999 | 0.078 | 0.871 | 0.000 | 0.113 |
| `sources.required_min.direction` | 2096 | 1979 | 0.880 | 1.000 | 0.000 | 0.865 | 0.000 | 0.113 |
| `sources.required_min.access` | 2096 | 1979 | 0.880 | 0.999 | 0.526 | 0.863 | 0.000 | 0.113 |
| `sources.required_min.size` | 2096 | 1979 | 0.872 | 0.990 | 0.726 | 0.848 | 0.000 | 0.113 |
| `sources.required_min.position` | 2096 | 1979 | 0.879 | 0.999 | -0.001 | 0.872 | 0.000 | 0.113 |
| `sources.required_min.stability` | 2096 | 1979 | 0.880 | 1.000 | 0.011 | 0.873 | 0.000 | 0.113 |
| `sources.required_min.mutation` | 2096 | 1979 | 0.585 | 0.664 | 0.247 | 0.537 | 0.000 | 0.113 |
| `sources.required_min.element` | 2096 | 1979 | 0.880 | 0.999 | 0.526 | 0.863 | 0.000 | 0.113 |
| `sources.required_min.order` | 2096 | 1979 | 0.850 | 0.966 | 0.433 | 0.828 | 0.001 | 0.113 |
| `sources.inner_required.passes` | 2096 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.direction` | 2096 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.access` | 2096 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.size` | 2096 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.position` | 2096 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.stability` | 2096 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.mutation` | 2096 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.element` | 2096 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.order` | 2096 | 3 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.passes` | 2096 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.direction` | 2096 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.access` | 2096 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.size` | 2096 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.position` | 2096 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.stability` | 2096 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.mutation` | 2096 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.element` | 2096 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.order` | 2096 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.passes` | 2096 | 1979 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.direction` | 2096 | 1979 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.access` | 2096 | 1979 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.size` | 2096 | 1979 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.position` | 2096 | 1979 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.stability` | 2096 | 1979 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 2096 | 1979 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.element` | 2096 | 1979 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.order` | 2096 | 1979 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |

### Confusion matrices (rows: reference, columns: test)

**`needed_class`**

| ref \ test | bidirectional | multipass | random | single | unknown |
|---|---|---|---|---|---|
| bidirectional | 16 | 0 | 0 | 0 | 5 |
| multipass | 0 | 1 | 0 | 57 | 41 |
| random | 0 | 0 | 710 | 12 | 10 |
| single | 0 | 0 | 370 | 576 | 181 |

**`sources.provided.passes`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 117 | 1979 |

**`sources.provided.direction`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 117 | 1979 |

**`sources.provided.access`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 117 | 1979 |

**`sources.provided.size`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 117 | 1979 |

**`sources.provided.position`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 117 | 1979 |

**`sources.provided.stability`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 117 | 1979 |

**`sources.provided.mutation`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 117 | 1979 |

**`sources.provided.element`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 117 | 1979 |

**`sources.provided.order`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 117 | 1979 |

**`sources.required.passes`**

| ref \ test | (no source) | multi | restartable | single | unknown |
|---|---|---|---|---|---|
| multi | 0 | 6 | 0 | 4 | 0 |
| restartable | 15 | 0 | 0 | 53 | 41 |
| single | 102 | 0 | 0 | 1679 | 196 |

**`sources.required.direction`**

| ref \ test | (no source) | double_ended | forward | reverse_only | reverse_step | unknown |
|---|---|---|---|---|---|---|
| double_ended | 0 | 5 | 0 | 0 | 0 | 0 |
| forward | 116 | 0 | 1721 | 0 | 0 | 232 |
| reverse_only | 1 | 0 | 0 | 11 | 0 | 4 |
| reverse_step | 0 | 0 | 0 | 0 | 5 | 1 |

**`sources.required.access`**

| ref \ test | (no source) | contiguous | random | sequential | unknown |
|---|---|---|---|---|---|
| contiguous | 0 | 153 | 0 | 0 | 0 |
| random | 35 | 0 | 557 | 12 | 10 |
| sequential | 82 | 1 | 369 | 650 | 227 |

**`sources.required.size`**

| ref \ test | (no source) | exact | finite | none | unknown |
|---|---|---|---|---|---|
| exact | 3 | 361 | 0 | 0 | 0 |
| finite | 15 | 2 | 34 | 2 | 99 |
| none | 99 | 9 | 6 | 1328 | 138 |

**`sources.required.position`**

| ref \ test | (no source) | equality | none | unknown |
|---|---|---|---|---|
| equality | 0 | 0 | 2 | 0 |
| none | 117 | 0 | 1740 | 237 |

**`sources.required.stability`**

| ref \ test | (no source) | none | stable | unknown |
|---|---|---|---|---|
| none | 117 | 1742 | 0 | 234 |
| stable | 0 | 0 | 0 | 3 |

**`sources.required.mutation`**

| ref \ test | (no source) | [] | [append] | [assign] | [structural] | [swap] | unknown |
|---|---|---|---|---|---|---|---|
| [] | 88 | 938 | 0 | 0 | 1 | 0 | 201 |
| [append] | 11 | 2 | 101 | 0 | 2 | 0 | 0 |
| [assign] | 12 | 575 | 0 | 3 | 0 | 0 | 32 |
| [structural] | 6 | 5 | 0 | 0 | 105 | 0 | 4 |
| [swap] | 0 | 0 | 0 | 0 | 0 | 10 | 0 |

**`sources.required.element`**

| ref \ test | (no source) | reference | unknown | value |
|---|---|---|---|---|
| reference | 3 | 153 | 0 | 0 |
| value | 114 | 1 | 237 | 1588 |

**`sources.required.order`**

| ref \ test | (no source) | none | sequenced | unknown |
|---|---|---|---|---|
| none | 75 | 1642 | 57 | 35 |
| sequenced | 40 | 3 | 39 | 202 |
| unknown | 2 | 1 | 0 | 0 |

**`sources.satisfied.passes`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 117 | 1979 |

**`sources.satisfied.direction`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 117 | 1979 |

**`sources.satisfied.access`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 117 | 1979 |

**`sources.satisfied.size`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 117 | 1979 |

**`sources.satisfied.position`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 117 | 1979 |

**`sources.satisfied.stability`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 117 | 1979 |

**`sources.satisfied.mutation`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 117 | 1979 |

**`sources.satisfied.element`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 117 | 1979 |

**`sources.satisfied.order`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 117 | 1979 |

