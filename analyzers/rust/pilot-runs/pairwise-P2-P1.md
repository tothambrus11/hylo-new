## Pairwise comparison: test `rust-analyzer-ladder` (P1) against reference `rust-analyzer-ladder` (P2)

Repositories compared: 5; only in reference: 0; only in test: 0; commit conflicts: 0.

### Detection (schema.md 2.3)

`primary` drops records whose own context is not `src`, or is vendored or generated.

| Scope | Family | ref | test | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|
| all | (all) | 1824 | 1868 | 1824 | 0 | 0.976 | 1.000 |
| all | access | 799 | 834 | 799 | 0 | 0.972 | 1.000 |
| all | library | 685 | 694 | 685 | 0 | 0.970 | 1.000 |
| all | loop | 340 | 340 | 340 | 0 | 1.000 | 1.000 |
| primary | (all) | 1561 | 1600 | 1561 | 0 | 0.976 | 1.000 |
| primary | access | 653 | 685 | 653 | 0 | 0.968 | 1.000 |
| primary | library | 600 | 607 | 600 | 0 | 0.972 | 1.000 |
| primary | loop | 308 | 308 | 308 | 0 | 1.000 | 1.000 |

### Field agreement over 1824 exact matches (scope `all`)

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `kind` | 1824 | 1824 | 0.987 | 0.987 | 0.981 | 0.985 | 0.000 | 0.000 |
| `kind_family` | 1824 | 1824 | 0.988 | 0.988 | 0.981 | 0.982 | 0.000 | 0.000 |
| `stages.ops` | 1824 | 1824 | 0.988 | 0.990 | 0.987 | 0.988 | 0.026 | 0.027 |
| `stages.forms` | 1824 | 1824 | 0.993 | 0.995 | 0.990 | 0.993 | 0.061 | 0.062 |
| `terminal_op` | 1824 | 1824 | 0.989 | 0.990 | 0.988 | 0.989 | 0.026 | 0.027 |
| `uses` | 1824 | 1824 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `consumption.mode` | 1824 | 1824 | 0.997 | 0.997 | 0.996 | 0.997 | 0.060 | 0.060 |
| `consumption.into` | 1824 | 1824 | 0.956 | 1.000 | 0.717 | 0.955 | 0.039 | 0.082 |
| `early_exit` | 1824 | 1824 | 0.998 | 1.000 | 0.995 | 0.998 | 0.026 | 0.028 |
| `mutation` | 1824 | 1824 | 0.998 | 0.999 | 0.995 | 0.998 | 0.036 | 0.037 |
| `execution` | 1824 | 1824 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `escapes` | 1824 | 1824 | 0.998 | 0.998 | 0.983 | 0.997 | 0.000 | 0.000 |
| `escape_kinds` | 1824 | 1824 | 0.998 | 0.998 | 0.983 | 0.998 | 0.000 | 0.000 |
| `idiom` | 1824 | 1824 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `nest_depth` | 1824 | 1824 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `joint` | 1824 | 1824 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `retraversal_group` | 1824 | 1824 | 0.995 | 0.995 | 0.984 | 0.993 | 0.000 | 0.000 |
| `needed_class` | 1824 | 1824 | 0.992 | 0.993 | 0.985 | 0.990 | 0.028 | 0.030 |
| `sources.count` | 1824 | 1824 | 0.987 | 0.987 | 0.925 | 0.987 | 0.000 | 0.000 |
| `context.code_role` | 1824 | 1824 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.macro` | 1824 | 1824 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.vendored` | 1824 | 1824 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generated` | 1824 | 1824 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.header` | 1824 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.text_op` | 1824 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 1824 | 1824 | 0.999 | 0.999 | 0.000 | 0.999 | 0.000 | 0.000 |
| `context.generic.dynamic` | 1824 | 1824 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.role` | 2024 | 2001 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.structure.class` | 2024 | 2001 | 0.610 | n/a | 0.000 | 0.593 | 0.603 | 0.990 |
| `sources.structure.element_unit` | 2024 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 2024 | 6 | 1.000 | 1.000 | 1.000 | 1.000 | 0.001 | 0.001 |
| `sources.provided.passes` | 2024 | 2001 | 0.610 | n/a | 0.000 | 0.432 | 0.603 | 0.990 |
| `sources.provided.direction` | 2024 | 2001 | 0.610 | n/a | 0.000 | 0.563 | 0.603 | 0.990 |
| `sources.provided.access` | 2024 | 2001 | 0.610 | n/a | 0.000 | 0.563 | 0.603 | 0.990 |
| `sources.provided.size` | 2024 | 2001 | 0.610 | n/a | 0.000 | 0.563 | 0.603 | 0.990 |
| `sources.provided.position` | 2024 | 2001 | 0.610 | n/a | 0.000 | 0.537 | 0.603 | 0.990 |
| `sources.provided.stability` | 2024 | 2001 | 0.610 | n/a | 0.000 | 0.432 | 0.603 | 0.990 |
| `sources.provided.mutation` | 2024 | 2001 | 0.610 | n/a | 0.000 | 0.587 | 0.603 | 0.990 |
| `sources.provided.element` | 2024 | 2001 | 0.610 | n/a | 0.000 | 0.535 | 0.603 | 0.990 |
| `sources.provided.order` | 2024 | 2001 | 0.610 | n/a | 0.000 | 0.564 | 0.603 | 0.990 |
| `sources.required.passes` | 2024 | 2001 | 0.995 | 0.996 | 0.985 | 0.994 | 0.024 | 0.025 |
| `sources.required.direction` | 2024 | 2001 | 0.999 | 1.000 | 0.981 | 0.998 | 0.024 | 0.025 |
| `sources.required.access` | 2024 | 2001 | 0.995 | 0.996 | 0.980 | 0.994 | 0.025 | 0.027 |
| `sources.required.size` | 2024 | 2001 | 0.994 | 0.995 | 0.988 | 0.993 | 0.047 | 0.048 |
| `sources.required.position` | 2024 | 2001 | 0.999 | 1.000 | 0.970 | 0.998 | 0.024 | 0.025 |
| `sources.required.stability` | 2024 | 2001 | 0.999 | 1.000 | 0.969 | 0.998 | 0.024 | 0.025 |
| `sources.required.mutation` | 2024 | 2001 | 0.999 | 1.000 | 0.996 | 0.998 | 0.032 | 0.034 |
| `sources.required.element` | 2024 | 2001 | 0.994 | 0.995 | 0.919 | 0.993 | 0.024 | 0.025 |
| `sources.required.order` | 2024 | 2001 | 0.997 | 0.998 | 0.994 | 0.996 | 0.024 | 0.025 |
| `sources.used.passes` | 2024 | 359 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.direction` | 2024 | 359 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.used.access` | 2024 | 359 | 1.000 | 1.000 | 1.000 | 1.000 | 0.001 | 0.001 |
| `sources.used.size` | 2024 | 359 | 1.000 | 1.000 | 1.000 | 1.000 | 0.003 | 0.000 |
| `sources.used.position` | 2024 | 359 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 2024 | 359 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.used.mutation` | 2024 | 359 | 0.986 | 0.986 | 0.794 | 0.986 | 0.000 | 0.000 |
| `sources.used.element` | 2024 | 359 | 0.969 | 0.969 | 0.740 | 0.965 | 0.000 | 0.000 |
| `sources.used.order` | 2024 | 359 | 0.997 | 0.997 | 0.978 | 0.997 | 0.000 | 0.000 |
| `sources.required_min.passes` | 2024 | 2001 | 0.999 | 1.000 | 0.975 | 0.998 | 0.024 | 0.025 |
| `sources.required_min.direction` | 2024 | 2001 | 0.999 | 1.000 | 0.969 | 0.998 | 0.024 | 0.025 |
| `sources.required_min.access` | 2024 | 2001 | 0.999 | 1.000 | 0.971 | 0.998 | 0.025 | 0.027 |
| `sources.required_min.size` | 2024 | 2001 | 0.999 | 1.000 | 0.997 | 0.998 | 0.047 | 0.048 |
| `sources.required_min.position` | 2024 | 2001 | 0.999 | 1.000 | 0.970 | 0.998 | 0.024 | 0.025 |
| `sources.required_min.stability` | 2024 | 2001 | 0.999 | 1.000 | 0.969 | 0.998 | 0.024 | 0.025 |
| `sources.required_min.mutation` | 2024 | 2001 | 0.999 | 1.000 | 0.996 | 0.998 | 0.032 | 0.034 |
| `sources.required_min.element` | 2024 | 2001 | 0.994 | 0.995 | 0.919 | 0.993 | 0.024 | 0.025 |
| `sources.required_min.order` | 2024 | 2001 | 0.997 | 0.998 | 0.994 | 0.996 | 0.024 | 0.025 |
| `sources.inner_required.passes` | 2024 | 84 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.direction` | 2024 | 84 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.access` | 2024 | 84 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.size` | 2024 | 84 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.inner_required.position` | 2024 | 84 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.stability` | 2024 | 84 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.mutation` | 2024 | 84 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.element` | 2024 | 84 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.order` | 2024 | 84 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.passes` | 2024 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.direction` | 2024 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.access` | 2024 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.size` | 2024 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.position` | 2024 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.stability` | 2024 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.mutation` | 2024 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.element` | 2024 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.order` | 2024 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.satisfied.passes` | 2024 | 2001 | 0.610 | 0.610 | 0.000 | 0.432 | 0.000 | 0.000 |
| `sources.satisfied.direction` | 2024 | 2001 | 0.610 | 0.610 | 0.000 | 0.432 | 0.000 | 0.000 |
| `sources.satisfied.access` | 2024 | 2001 | 0.611 | 0.611 | 0.000 | 0.434 | 0.000 | 0.000 |
| `sources.satisfied.size` | 2024 | 2001 | 0.615 | 0.615 | 0.000 | 0.544 | 0.000 | 0.000 |
| `sources.satisfied.position` | 2024 | 2001 | 0.610 | 0.610 | 0.000 | 0.432 | 0.000 | 0.000 |
| `sources.satisfied.stability` | 2024 | 2001 | 0.610 | 0.610 | 0.000 | 0.432 | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 2024 | 2001 | 0.612 | 0.612 | 0.000 | 0.435 | 0.000 | 0.000 |
| `sources.satisfied.element` | 2024 | 2001 | 0.610 | 0.610 | 0.000 | 0.432 | 0.000 | 0.000 |
| `sources.satisfied.order` | 2024 | 2001 | 0.610 | 0.610 | 0.000 | 0.538 | 0.000 | 0.000 |

### Confusion matrices (rows: reference, columns: test)

**`needed_class`**

| ref \ test | bidirectional | multipass | random | single | unknown |
|---|---|---|---|---|---|
| bidirectional | 32 | 0 | 0 | 0 | 0 |
| multipass | 0 | 342 | 0 | 5 | 3 |
| random | 0 | 0 | 229 | 0 | 0 |
| single | 0 | 0 | 7 | 1155 | 0 |
| unknown | 0 | 0 | 0 | 0 | 51 |

**`sources.provided.passes`**

| ref \ test | (no source) | multi | unknown |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| multi | 21 | 0 | 780 |
| unknown | 0 | 0 | 1221 |

**`sources.provided.direction`**

| ref \ test | (no source) | double_ended | forward | reverse_step | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 2 |
| double_ended | 15 | 0 | 0 | 0 | 110 |
| forward | 0 | 0 | 0 | 0 | 23 |
| reverse_step | 6 | 0 | 0 | 0 | 647 |
| unknown | 0 | 0 | 0 | 0 | 1221 |

**`sources.provided.access`**

| ref \ test | (no source) | contiguous | random | sequential | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 2 |
| contiguous | 6 | 0 | 0 | 0 | 647 |
| random | 3 | 0 | 0 | 0 | 2 |
| sequential | 12 | 0 | 0 | 0 | 131 |
| unknown | 0 | 0 | 0 | 0 | 1221 |

**`sources.provided.size`**

| ref \ test | (no source) | exact | finite | infinite | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 2 |
| exact | 6 | 0 | 0 | 0 | 679 |
| finite | 15 | 0 | 0 | 0 | 100 |
| infinite | 0 | 0 | 0 | 0 | 1 |
| unknown | 0 | 0 | 0 | 0 | 1221 |

**`sources.provided.position`**

| ref \ test | (no source) | none | ordered | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 2 |
| none | 3 | 0 | 0 | 34 |
| ordered | 18 | 0 | 0 | 746 |
| unknown | 0 | 0 | 0 | 1221 |

**`sources.provided.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| none | 21 | 0 | 780 |
| unknown | 0 | 0 | 1221 |

**`sources.provided.mutation`**

| ref \ test | (no source) | [] | [append,structural] | [assign,structural] | [structural] | [swap,assign,append,structural] | [swap,assign] | unknown |
|---|---|---|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| [] | 15 | 0 | 0 | 0 | 0 | 0 | 0 | 222 |
| [append,structural] | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 56 |
| [assign,structural] | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 23 |
| [structural] | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 9 |
| [swap,assign,append,structural] | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 450 |
| [swap,assign] | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 20 |
| unknown | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1221 |

**`sources.provided.element`**

| ref \ test | (no source) | reference | unknown | value |
|---|---|---|---|---|
| (no source) | 0 | 0 | 2 | 0 |
| reference | 6 | 0 | 679 | 0 |
| unknown | 0 | 0 | 1221 | 0 |
| value | 15 | 0 | 101 | 0 |

**`sources.provided.order`**

| ref \ test | (no source) | none | sequenced | sorted | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 0 | 2 |
| none | 0 | 0 | 0 | 0 | 22 |
| sequenced | 18 | 0 | 0 | 0 | 746 |
| sorted | 3 | 0 | 0 | 0 | 12 |
| unknown | 0 | 0 | 0 | 0 | 1221 |

**`sources.required.passes`**

| ref \ test | (no source) | multi | restartable | single | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 2 | 0 |
| multi | 3 | 11 | 0 | 0 | 3 |
| restartable | 2 | 0 | 351 | 4 | 0 |
| single | 16 | 0 | 3 | 1581 | 0 |
| unknown | 0 | 0 | 0 | 0 | 48 |

**`sources.required.direction`**

| ref \ test | (no source) | forward | reverse_only | reverse_step | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 2 | 0 | 0 | 0 |
| forward | 19 | 1916 | 0 | 0 | 3 |
| reverse_only | 2 | 0 | 33 | 0 | 0 |
| reverse_step | 0 | 0 | 0 | 1 | 0 |
| unknown | 0 | 0 | 0 | 0 | 48 |

**`sources.required.access`**

| ref \ test | (no source) | random | sequential | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 2 | 0 |
| random | 3 | 229 | 0 | 0 |
| sequential | 18 | 7 | 1711 | 3 |
| unknown | 0 | 0 | 0 | 51 |

**`sources.required.size`**

| ref \ test | (no source) | exact | finite | none | unknown |
|---|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 2 | 0 |
| exact | 0 | 98 | 0 | 0 | 0 |
| finite | 10 | 9 | 456 | 0 | 0 |
| none | 11 | 0 | 0 | 1340 | 3 |
| unknown | 0 | 0 | 0 | 0 | 95 |

**`sources.required.position`**

| ref \ test | (no source) | equality | none | unknown |
|---|---|---|---|---|
| (no source) | 0 | 0 | 2 | 0 |
| equality | 0 | 1 | 0 | 0 |
| none | 21 | 0 | 1949 | 3 |
| unknown | 0 | 0 | 0 | 48 |

**`sources.required.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| (no source) | 0 | 2 | 0 |
| none | 21 | 1950 | 3 |
| unknown | 0 | 0 | 48 |

**`sources.required.mutation`**

| ref \ test | (no source) | [] | [append] | [assign] | [structural] | [swap] | unknown |
|---|---|---|---|---|---|---|---|
| (no source) | 0 | 1 | 0 | 0 | 1 | 0 | 0 |
| [] | 21 | 1474 | 0 | 0 | 0 | 0 | 3 |
| [append] | 0 | 0 | 350 | 0 | 0 | 0 | 0 |
| [assign] | 0 | 0 | 0 | 28 | 0 | 0 | 0 |
| [structural] | 0 | 0 | 0 | 0 | 80 | 0 | 0 |
| [swap] | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| unknown | 0 | 0 | 0 | 0 | 0 | 0 | 65 |

**`sources.required.element`**

| ref \ test | (no source) | reference | unknown | value |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 2 |
| reference | 0 | 28 | 0 | 10 |
| unknown | 0 | 0 | 48 | 0 |
| value | 21 | 0 | 3 | 1912 |

**`sources.required.order`**

| ref \ test | (no source) | none | sequenced | unknown |
|---|---|---|---|---|
| (no source) | 0 | 1 | 1 | 0 |
| none | 10 | 1242 | 3 | 0 |
| sequenced | 11 | 0 | 705 | 3 |
| unknown | 0 | 0 | 0 | 48 |

**`sources.satisfied.passes`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| True | 21 | 0 | 780 |
| undecidable | 0 | 0 | 1221 |

**`sources.satisfied.direction`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| True | 21 | 0 | 780 |
| undecidable | 0 | 0 | 1221 |

**`sources.satisfied.access`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| True | 21 | 0 | 778 |
| undecidable | 0 | 0 | 1223 |

**`sources.satisfied.size`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 2 |
| False | 0 | 0 | 0 | 1 |
| True | 21 | 0 | 0 | 769 |
| undecidable | 0 | 0 | 0 | 1231 |

**`sources.satisfied.position`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| True | 21 | 0 | 780 |
| undecidable | 0 | 0 | 1221 |

**`sources.satisfied.stability`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| True | 21 | 0 | 780 |
| undecidable | 0 | 0 | 1221 |

**`sources.satisfied.mutation`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| True | 21 | 0 | 777 |
| undecidable | 0 | 0 | 1224 |

**`sources.satisfied.element`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| (no source) | 0 | 0 | 2 |
| True | 21 | 0 | 780 |
| undecidable | 0 | 0 | 1221 |

**`sources.satisfied.order`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| (no source) | 0 | 0 | 0 | 2 |
| False | 0 | 0 | 0 | 3 |
| True | 21 | 0 | 0 | 777 |
| undecidable | 0 | 0 | 0 | 1221 |

