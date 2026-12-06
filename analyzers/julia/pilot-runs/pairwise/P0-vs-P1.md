## Pairwise comparison: test `p0-lexical` (P0) against reference `julia-syntax` (P1)

Repositories compared: 4; only in reference: 0; only in test: 0; commit conflicts: 0.

### Detection (schema.md 2.3)

`primary` drops records whose own context is not `src`, or is vendored or generated.

| Scope | Family | ref | test | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|
| all | (all) | 2940 | 2221 | 1999 | 15 | 0.900 | 0.680 |
| all | access | 1761 | 1478 | 1368 | 3 | 0.976 | 0.777 |
| all | library | 1009 | 460 | 467 | 12 | 0.854 | 0.463 |
| all | loop | 170 | 236 | 164 | 0 | 0.695 | 0.965 |
| all | recursion | 0 | 47 | 0 | 0 | 0.000 | n/a |
| primary | (all) | 2454 | 1704 | 1567 | 12 | 0.920 | 0.639 |
| primary | access | 1565 | 1275 | 1200 | 3 | 0.984 | 0.767 |
| primary | library | 803 | 274 | 282 | 9 | 0.832 | 0.351 |
| primary | loop | 86 | 118 | 85 | 0 | 0.720 | 0.988 |
| primary | recursion | 0 | 37 | 0 | 0 | 0.000 | n/a |

### Field agreement over 1999 exact matches (scope `all`)

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `kind` | 1999 | 1999 | 0.872 | 0.950 | 0.739 | 0.864 | 0.000 | 0.082 |
| `kind_family` | 1999 | 1999 | 0.963 | 0.963 | 0.918 | 0.952 | 0.000 | 0.000 |
| `stages.ops` | 1999 | 1999 | 0.713 | 0.713 | 0.601 | 0.709 | 0.000 | 0.000 |
| `stages.forms` | 1999 | 1999 | 0.822 | 0.822 | 0.601 | 0.817 | 0.000 | 0.000 |
| `terminal_op` | 1999 | 1999 | 0.818 | 0.818 | 0.743 | 0.813 | 0.000 | 0.000 |
| `uses` | 1999 | 1999 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `consumption.mode` | 1999 | 1999 | 0.172 | 1.000 | 0.130 | 0.065 | 0.040 | 0.868 |
| `consumption.into` | 1999 | 1999 | 0.844 | 1.000 | 0.000 | 0.818 | 0.156 | 0.000 |
| `early_exit` | 1999 | 1999 | 0.920 | 1.000 | 0.417 | 0.918 | 0.003 | 0.082 |
| `mutation` | 1999 | 1999 | 0.848 | 0.924 | 0.393 | 0.838 | 0.000 | 0.082 |
| `execution` | 1999 | 1999 | 0.691 | 0.691 | 0.000 | 0.582 | 0.000 | 0.000 |
| `escapes` | 1999 | 1999 | 0.003 | n/a | 0.000 | -0.331 | 0.003 | 1.000 |
| `escape_kinds` | 1999 | 1999 | 0.996 | 0.996 | 0.000 | 0.996 | 0.000 | 0.000 |
| `idiom` | 1999 | 1999 | 0.920 | 1.000 | 0.094 | 0.919 | 0.003 | 0.082 |
| `nest_depth` | 1999 | 1999 | 0.998 | 0.998 | 0.000 | 0.998 | 0.000 | 0.000 |
| `joint` | 1999 | 1999 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `retraversal_group` | 1999 | 1999 | 0.900 | 0.900 | 0.000 | 0.889 | 0.000 | 0.000 |
| `needed_class` | 1999 | 1999 | 0.622 | 0.670 | 0.369 | 0.559 | 0.007 | 0.082 |
| `sources.count` | 1999 | 1999 | 0.870 | 0.870 | 0.000 | 0.867 | 0.000 | 0.000 |
| `context.code_role` | 1999 | 1999 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.macro` | 1999 | 1999 | 0.884 | 0.884 | 0.782 | 0.842 | 0.000 | 0.000 |
| `context.vendored` | 1999 | 1999 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generated` | 1999 | 1999 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.header` | 1999 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.text_op` | 1999 | 4 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 1999 | 1999 | 0.894 | 0.894 | 0.000 | 0.883 | 0.000 | 0.000 |
| `context.generic.dynamic` | 1999 | 1999 | 0.894 | 0.894 | 0.000 | 0.883 | 0.000 | 0.000 |
| `sources.role` | 2368 | 1999 | 0.852 | 0.928 | 0.382 | 0.839 | 0.000 | 0.069 |
| `sources.structure.class` | 2368 | 1999 | 1.000 | n/a | n/a | n/a | 1.000 | 0.844 |
| `sources.structure.element_unit` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.006 | 0.000 |
| `sources.provided.passes` | 2368 | 1999 | 1.000 | n/a | n/a | n/a | 1.000 | 0.844 |
| `sources.provided.direction` | 2368 | 1999 | 1.000 | n/a | n/a | n/a | 1.000 | 0.844 |
| `sources.provided.access` | 2368 | 1999 | 1.000 | n/a | n/a | n/a | 1.000 | 0.844 |
| `sources.provided.size` | 2368 | 1999 | 1.000 | n/a | n/a | n/a | 1.000 | 0.844 |
| `sources.provided.position` | 2368 | 1999 | 1.000 | n/a | n/a | n/a | 1.000 | 0.844 |
| `sources.provided.stability` | 2368 | 1999 | 1.000 | n/a | n/a | n/a | 1.000 | 0.844 |
| `sources.provided.mutation` | 2368 | 1999 | 1.000 | n/a | n/a | n/a | 1.000 | 0.844 |
| `sources.provided.element` | 2368 | 1999 | 0.939 | n/a | 0.000 | 0.935 | 0.907 | 0.844 |
| `sources.provided.order` | 2368 | 1999 | 1.000 | n/a | n/a | n/a | 1.000 | 0.844 |
| `sources.required.passes` | 2368 | 1999 | 0.592 | 0.645 | -0.021 | 0.537 | 0.000 | 0.069 |
| `sources.required.direction` | 2368 | 1999 | 0.916 | 0.998 | 0.031 | 0.913 | 0.000 | 0.069 |
| `sources.required.access` | 2368 | 1999 | 0.703 | 0.758 | 0.479 | 0.594 | 0.006 | 0.069 |
| `sources.required.size` | 2368 | 1999 | 0.613 | 0.665 | 0.403 | 0.516 | 0.002 | 0.069 |
| `sources.required.position` | 2368 | 1999 | 0.918 | 1.000 | 0.000 | 0.911 | 0.000 | 0.069 |
| `sources.required.stability` | 2368 | 1999 | 0.918 | 1.000 | 0.000 | 0.911 | 0.000 | 0.069 |
| `sources.required.mutation` | 2368 | 1999 | 0.852 | 0.928 | 0.390 | 0.843 | 0.000 | 0.069 |
| `sources.required.element` | 2368 | 1999 | 0.918 | 1.000 | 0.000 | 0.911 | 0.000 | 0.069 |
| `sources.required.order` | 2368 | 1999 | 0.903 | 0.981 | 0.749 | 0.881 | 0.002 | 0.069 |
| `sources.used.passes` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.direction` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.access` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.006 | 0.000 |
| `sources.used.size` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.002 | 0.000 |
| `sources.used.position` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.mutation` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.element` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.order` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.002 | 0.000 |
| `sources.required_min.passes` | 2368 | 1999 | 0.918 | 1.000 | 0.012 | 0.915 | 0.000 | 0.069 |
| `sources.required_min.direction` | 2368 | 1999 | 0.918 | 1.000 | 0.000 | 0.911 | 0.000 | 0.069 |
| `sources.required_min.access` | 2368 | 1999 | 0.925 | 1.000 | 0.156 | 0.918 | 0.006 | 0.069 |
| `sources.required_min.size` | 2368 | 1999 | 0.915 | 0.995 | 0.804 | 0.892 | 0.002 | 0.069 |
| `sources.required_min.position` | 2368 | 1999 | 0.918 | 1.000 | 0.000 | 0.911 | 0.000 | 0.069 |
| `sources.required_min.stability` | 2368 | 1999 | 0.918 | 1.000 | 0.000 | 0.911 | 0.000 | 0.069 |
| `sources.required_min.mutation` | 2368 | 1999 | 0.852 | 0.928 | 0.390 | 0.844 | 0.000 | 0.069 |
| `sources.required_min.element` | 2368 | 1999 | 0.918 | 1.000 | 0.000 | 0.911 | 0.000 | 0.069 |
| `sources.required_min.order` | 2368 | 1999 | 0.903 | 0.981 | 0.749 | 0.881 | 0.002 | 0.069 |
| `sources.inner_required.passes` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.direction` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.access` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.size` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.position` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.stability` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.mutation` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.element` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.order` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.passes` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.093 | 0.000 |
| `sources.declared.direction` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.093 | 0.000 |
| `sources.declared.access` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.093 | 0.000 |
| `sources.declared.size` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.093 | 0.000 |
| `sources.declared.position` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.093 | 0.000 |
| `sources.declared.stability` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.093 | 0.000 |
| `sources.declared.mutation` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.093 | 0.000 |
| `sources.declared.element` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.order` | 2368 | 0 | n/a | n/a | n/a | n/a | 0.093 | 0.000 |
| `sources.satisfied.passes` | 2368 | 1999 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.direction` | 2368 | 1999 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.access` | 2368 | 1999 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.size` | 2368 | 1999 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.position` | 2368 | 1999 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.stability` | 2368 | 1999 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 2368 | 1999 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.element` | 2368 | 1999 | 0.939 | 0.939 | 0.000 | 0.935 | 0.000 | 0.000 |
| `sources.satisfied.order` | 2368 | 1999 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |

### Confusion matrices (rows: reference, columns: test)

**`needed_class`**

| ref \ test | bidirectional | multipass | random | single | unknown |
|---|---|---|---|---|---|
| bidirectional | 2 | 0 | 3 | 0 | 2 |
| multipass | 0 | 1 | 2 | 161 | 21 |
| random | 0 | 0 | 799 | 14 | 18 |
| single | 0 | 0 | 425 | 428 | 109 |
| unknown | 0 | 0 | 0 | 0 | 14 |

**`sources.provided.passes`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 369 | 1999 |

**`sources.provided.direction`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 369 | 1999 |

**`sources.provided.access`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 369 | 1999 |

**`sources.provided.size`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 369 | 1999 |

**`sources.provided.position`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 369 | 1999 |

**`sources.provided.stability`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 369 | 1999 |

**`sources.provided.mutation`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 369 | 1999 |

**`sources.provided.element`**

| ref \ test | (no source) | unknown | value |
|---|---|---|---|
| unknown | 270 | 1877 | 0 |
| value | 99 | 122 | 0 |

**`sources.provided.order`**

| ref \ test | (no source) | unknown |
|---|---|---|
| unknown | 369 | 1999 |

**`sources.required.passes`**

| ref \ test | (no source) | multi | restartable | single | unknown |
|---|---|---|---|---|---|
| multi | 15 | 1 | 0 | 604 | 13 |
| restartable | 183 | 0 | 0 | 48 | 26 |
| single | 171 | 0 | 0 | 1182 | 125 |

**`sources.required.direction`**

| ref \ test | (no source) | forward | reverse_only | reverse_step | unknown |
|---|---|---|---|---|---|
| forward | 368 | 1830 | 0 | 0 | 162 |
| reverse_only | 0 | 3 | 2 | 0 | 2 |
| reverse_step | 1 | 0 | 0 | 0 | 0 |

**`sources.required.access`**

| ref \ test | (no source) | random | sequential | unknown |
|---|---|---|---|---|
| random | 24 | 799 | 14 | 17 |
| sequential | 345 | 430 | 592 | 132 |
| unknown | 0 | 0 | 0 | 15 |

**`sources.required.size`**

| ref \ test | (no source) | exact | finite | none | unknown |
|---|---|---|---|---|---|
| exact | 15 | 92 | 4 | 601 | 13 |
| finite | 322 | 0 | 327 | 3 | 104 |
| none | 32 | 0 | 6 | 802 | 42 |
| unknown | 0 | 0 | 0 | 0 | 5 |

**`sources.required.position`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| none | 369 | 1835 | 164 |

**`sources.required.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| none | 369 | 1835 | 164 |

**`sources.required.mutation`**

| ref \ test | (no source) | [] | [append] | [assign] | [structural] | unknown |
|---|---|---|---|---|---|---|
| [] | 340 | 1605 | 0 | 0 | 0 | 132 |
| [append] | 5 | 1 | 91 | 0 | 0 | 2 |
| [assign] | 24 | 131 | 0 | 4 | 0 | 30 |
| [structural] | 0 | 0 | 0 | 0 | 3 | 0 |

**`sources.required.element`**

| ref \ test | (no source) | unknown | value |
|---|---|---|---|
| value | 369 | 164 | 1835 |

**`sources.required.order`**

| ref \ test | (no source) | none | sequenced | unknown |
|---|---|---|---|---|
| none | 39 | 1476 | 19 | 52 |
| sequenced | 330 | 15 | 325 | 107 |
| unknown | 0 | 0 | 0 | 5 |

**`sources.satisfied.passes`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 369 | 1999 |

**`sources.satisfied.direction`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 369 | 1999 |

**`sources.satisfied.access`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 369 | 1999 |

**`sources.satisfied.size`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 369 | 1999 |

**`sources.satisfied.position`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 369 | 1999 |

**`sources.satisfied.stability`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 369 | 1999 |

**`sources.satisfied.mutation`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 369 | 1999 |

**`sources.satisfied.element`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 99 | 0 | 122 |
| undecidable | 270 | 0 | 1877 |

**`sources.satisfied.order`**

| ref \ test | (no source) | undecidable |
|---|---|---|
| undecidable | 369 | 1999 |

