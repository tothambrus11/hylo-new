## Pairwise comparison: test `p0-lexical` (P0) against reference `julia-typed` (F)

Repositories compared: 4; only in reference: 0; only in test: 0; commit conflicts: 0.

### Detection (schema.md 2.3)

`primary` drops records whose own context is not `src`, or is vendored or generated.

| Scope | Family | ref | test | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|
| all | (all) | 2933 | 2221 | 1992 | 15 | 0.897 | 0.679 |
| all | access | 1753 | 1478 | 1360 | 3 | 0.971 | 0.776 |
| all | library | 1010 | 460 | 468 | 12 | 0.854 | 0.463 |
| all | loop | 170 | 236 | 164 | 0 | 0.695 | 0.965 |
| all | recursion | 0 | 47 | 0 | 0 | 0.000 | n/a |
| primary | (all) | 2449 | 1704 | 1562 | 12 | 0.917 | 0.638 |
| primary | access | 1560 | 1275 | 1195 | 3 | 0.980 | 0.766 |
| primary | library | 803 | 274 | 282 | 9 | 0.832 | 0.351 |
| primary | loop | 86 | 118 | 85 | 0 | 0.720 | 0.988 |
| primary | recursion | 0 | 37 | 0 | 0 | 0.000 | n/a |

### Field agreement over 1992 exact matches (scope `all`)

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `kind` | 1992 | 1992 | 0.871 | 0.950 | 0.738 | 0.863 | 0.000 | 0.082 |
| `kind_family` | 1992 | 1992 | 0.962 | 0.962 | 0.917 | 0.951 | 0.000 | 0.000 |
| `stages.ops` | 1992 | 1992 | 0.715 | 0.715 | 0.604 | 0.711 | 0.000 | 0.000 |
| `stages.forms` | 1992 | 1992 | 0.825 | 0.825 | 0.606 | 0.820 | 0.000 | 0.000 |
| `terminal_op` | 1992 | 1992 | 0.821 | 0.821 | 0.746 | 0.816 | 0.000 | 0.000 |
| `uses` | 1992 | 1992 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `consumption.mode` | 1992 | 1992 | 0.172 | 1.000 | 0.131 | 0.065 | 0.040 | 0.868 |
| `consumption.into` | 1992 | 1992 | 0.843 | 0.930 | 0.000 | 0.835 | 0.093 | 0.000 |
| `early_exit` | 1992 | 1992 | 0.920 | 1.000 | 0.417 | 0.917 | 0.003 | 0.082 |
| `mutation` | 1992 | 1992 | 0.851 | 0.928 | 0.400 | 0.842 | 0.000 | 0.082 |
| `execution` | 1992 | 1992 | 0.690 | 0.690 | 0.000 | 0.580 | 0.000 | 0.000 |
| `escapes` | 1992 | 1992 | 0.003 | n/a | 0.000 | -0.331 | 0.003 | 1.000 |
| `escape_kinds` | 1992 | 1992 | 0.996 | 0.996 | 0.000 | 0.996 | 0.000 | 0.000 |
| `idiom` | 1992 | 1992 | 0.920 | 1.000 | 0.103 | 0.919 | 0.003 | 0.082 |
| `nest_depth` | 1992 | 1992 | 0.998 | 0.998 | 0.000 | 0.998 | 0.000 | 0.000 |
| `joint` | 1992 | 1992 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `retraversal_group` | 1992 | 1992 | 0.900 | 0.900 | 0.000 | 0.889 | 0.000 | 0.000 |
| `needed_class` | 1992 | 1992 | 0.621 | 0.669 | 0.368 | 0.557 | 0.007 | 0.082 |
| `sources.count` | 1992 | 1992 | 0.870 | 0.870 | 0.000 | 0.867 | 0.000 | 0.000 |
| `context.code_role` | 1992 | 1992 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.macro` | 1992 | 1992 | 0.884 | 0.884 | 0.781 | 0.842 | 0.000 | 0.000 |
| `context.vendored` | 1992 | 1992 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generated` | 1992 | 1992 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.header` | 1992 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.text_op` | 1992 | 4 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 1992 | 1992 | 0.877 | 0.877 | 0.000 | 0.861 | 0.000 | 0.000 |
| `context.generic.dynamic` | 1992 | 1992 | 0.877 | 0.877 | 0.000 | 0.861 | 0.000 | 0.000 |
| `sources.role` | 2361 | 1992 | 0.841 | 0.916 | 0.295 | 0.828 | 0.000 | 0.069 |
| `sources.structure.class` | 2361 | 1992 | 0.901 | n/a | 0.000 | 0.900 | 0.896 | 0.844 |
| `sources.structure.element_unit` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.006 | 0.000 |
| `sources.provided.passes` | 2361 | 1992 | 0.903 | n/a | 0.000 | 0.898 | 0.897 | 0.844 |
| `sources.provided.direction` | 2361 | 1992 | 0.903 | n/a | 0.000 | 0.900 | 0.897 | 0.844 |
| `sources.provided.access` | 2361 | 1992 | 0.903 | n/a | 0.000 | 0.900 | 0.897 | 0.844 |
| `sources.provided.size` | 2361 | 1992 | 0.903 | n/a | 0.000 | 0.900 | 0.897 | 0.844 |
| `sources.provided.position` | 2361 | 1992 | 0.903 | n/a | 0.000 | 0.898 | 0.897 | 0.844 |
| `sources.provided.stability` | 2361 | 1992 | 0.904 | n/a | 0.000 | 0.894 | 0.898 | 0.844 |
| `sources.provided.mutation` | 2361 | 1992 | 0.899 | n/a | 0.000 | 0.897 | 0.894 | 0.844 |
| `sources.provided.element` | 2361 | 1992 | 0.831 | n/a | 0.000 | 0.800 | 0.800 | 0.844 |
| `sources.provided.order` | 2361 | 1992 | 0.904 | n/a | 0.000 | 0.901 | 0.898 | 0.844 |
| `sources.required.passes` | 2361 | 1992 | 0.590 | 0.643 | -0.021 | 0.535 | 0.000 | 0.069 |
| `sources.required.direction` | 2361 | 1992 | 0.916 | 0.998 | 0.031 | 0.913 | 0.000 | 0.069 |
| `sources.required.access` | 2361 | 1992 | 0.702 | 0.757 | 0.477 | 0.592 | 0.006 | 0.069 |
| `sources.required.size` | 2361 | 1992 | 0.597 | 0.648 | 0.387 | 0.495 | 0.002 | 0.069 |
| `sources.required.position` | 2361 | 1992 | 0.918 | 1.000 | 0.000 | 0.911 | 0.000 | 0.069 |
| `sources.required.stability` | 2361 | 1992 | 0.918 | 1.000 | 0.000 | 0.911 | 0.000 | 0.069 |
| `sources.required.mutation` | 2361 | 1992 | 0.841 | 0.916 | 0.303 | 0.831 | 0.000 | 0.069 |
| `sources.required.element` | 2361 | 1992 | 0.918 | 1.000 | 0.000 | 0.911 | 0.000 | 0.069 |
| `sources.required.order` | 2361 | 1992 | 0.889 | 0.966 | 0.719 | 0.862 | 0.002 | 0.069 |
| `sources.used.passes` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.direction` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.access` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.006 | 0.000 |
| `sources.used.size` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.002 | 0.000 |
| `sources.used.position` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.mutation` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.element` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.order` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.002 | 0.000 |
| `sources.required_min.passes` | 2361 | 1992 | 0.918 | 1.000 | 0.012 | 0.914 | 0.000 | 0.069 |
| `sources.required_min.direction` | 2361 | 1992 | 0.918 | 1.000 | 0.000 | 0.911 | 0.000 | 0.069 |
| `sources.required_min.access` | 2361 | 1992 | 0.925 | 1.000 | 0.156 | 0.918 | 0.006 | 0.069 |
| `sources.required_min.size` | 2361 | 1992 | 0.901 | 0.979 | 0.775 | 0.874 | 0.002 | 0.069 |
| `sources.required_min.position` | 2361 | 1992 | 0.918 | 1.000 | 0.000 | 0.911 | 0.000 | 0.069 |
| `sources.required_min.stability` | 2361 | 1992 | 0.918 | 1.000 | 0.000 | 0.911 | 0.000 | 0.069 |
| `sources.required_min.mutation` | 2361 | 1992 | 0.841 | 0.916 | 0.303 | 0.833 | 0.000 | 0.069 |
| `sources.required_min.element` | 2361 | 1992 | 0.918 | 1.000 | 0.000 | 0.911 | 0.000 | 0.069 |
| `sources.required_min.order` | 2361 | 1992 | 0.889 | 0.966 | 0.719 | 0.862 | 0.002 | 0.069 |
| `sources.inner_required.passes` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.direction` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.access` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.size` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.position` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.stability` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.mutation` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.element` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.order` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.passes` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.105 | 0.000 |
| `sources.declared.direction` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.105 | 0.000 |
| `sources.declared.access` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.105 | 0.000 |
| `sources.declared.size` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.105 | 0.000 |
| `sources.declared.position` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.105 | 0.000 |
| `sources.declared.stability` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.106 | 0.000 |
| `sources.declared.mutation` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.106 | 0.000 |
| `sources.declared.element` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.012 | 0.000 |
| `sources.declared.order` | 2361 | 0 | n/a | n/a | n/a | n/a | 0.106 | 0.000 |
| `sources.satisfied.passes` | 2361 | 1992 | 0.903 | 0.903 | 0.000 | 0.893 | 0.000 | 0.000 |
| `sources.satisfied.direction` | 2361 | 1992 | 0.903 | 0.903 | 0.000 | 0.893 | 0.000 | 0.000 |
| `sources.satisfied.access` | 2361 | 1992 | 0.904 | 0.904 | 0.000 | 0.899 | 0.000 | 0.000 |
| `sources.satisfied.size` | 2361 | 1992 | 0.903 | 0.903 | 0.000 | 0.898 | 0.000 | 0.000 |
| `sources.satisfied.position` | 2361 | 1992 | 0.903 | 0.903 | 0.000 | 0.893 | 0.000 | 0.000 |
| `sources.satisfied.stability` | 2361 | 1992 | 0.904 | 0.904 | 0.000 | 0.894 | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 2361 | 1992 | 0.899 | 0.899 | 0.000 | 0.894 | 0.000 | 0.000 |
| `sources.satisfied.element` | 2361 | 1992 | 0.831 | 0.831 | 0.000 | 0.800 | 0.000 | 0.000 |
| `sources.satisfied.order` | 2361 | 1992 | 0.904 | 0.904 | 0.000 | 0.894 | 0.000 | 0.000 |

### Confusion matrices (rows: reference, columns: test)

**`needed_class`**

| ref \ test | bidirectional | multipass | random | single | unknown |
|---|---|---|---|---|---|
| bidirectional | 2 | 0 | 3 | 0 | 2 |
| multipass | 0 | 1 | 2 | 161 | 21 |
| random | 0 | 0 | 792 | 14 | 18 |
| single | 0 | 0 | 425 | 428 | 109 |
| unknown | 0 | 0 | 0 | 0 | 14 |

**`sources.provided.passes`**

| ref \ test | (no source) | multi | single | unknown |
|---|---|---|---|---|
| multi | 50 | 0 | 0 | 191 |
| single | 0 | 0 | 0 | 2 |
| unknown | 319 | 0 | 0 | 1799 |

**`sources.provided.direction`**

| ref \ test | (no source) | forward | reverse_only | reverse_step | unknown |
|---|---|---|---|---|---|
| forward | 5 | 0 | 0 | 0 | 4 |
| reverse_only | 0 | 0 | 0 | 0 | 1 |
| reverse_step | 45 | 0 | 0 | 0 | 188 |
| unknown | 319 | 0 | 0 | 0 | 1799 |

**`sources.provided.access`**

| ref \ test | (no source) | contiguous | random | sequential | unknown |
|---|---|---|---|---|---|
| contiguous | 36 | 0 | 0 | 0 | 133 |
| random | 8 | 0 | 0 | 0 | 49 |
| sequential | 6 | 0 | 0 | 0 | 11 |
| unknown | 319 | 0 | 0 | 0 | 1799 |

**`sources.provided.size`**

| ref \ test | (no source) | exact | finite | none | unknown |
|---|---|---|---|---|---|
| exact | 49 | 0 | 0 | 0 | 185 |
| finite | 1 | 0 | 0 | 0 | 6 |
| none | 0 | 0 | 0 | 0 | 2 |
| unknown | 319 | 0 | 0 | 0 | 1799 |

**`sources.provided.position`**

| ref \ test | (no source) | none | ordered | unknown |
|---|---|---|---|---|
| none | 5 | 0 | 0 | 5 |
| ordered | 45 | 0 | 0 | 188 |
| unknown | 319 | 0 | 0 | 1799 |

**`sources.provided.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| none | 49 | 0 | 192 |
| unknown | 320 | 0 | 1800 |

**`sources.provided.mutation`**

| ref \ test | (no source) | [] | [structural] | [swap,assign,append,structural] | [swap,assign] | unknown |
|---|---|---|---|---|---|---|
| [] | 8 | 0 | 0 | 0 | 0 | 65 |
| [structural] | 5 | 0 | 0 | 0 | 0 | 3 |
| [swap,assign,append,structural] | 36 | 0 | 0 | 0 | 0 | 106 |
| [swap,assign] | 0 | 0 | 0 | 0 | 0 | 27 |
| unknown | 320 | 0 | 0 | 0 | 0 | 1791 |

**`sources.provided.element`**

| ref \ test | (no source) | unknown | value |
|---|---|---|---|
| unknown | 233 | 1655 | 0 |
| value | 136 | 337 | 0 |

**`sources.provided.order`**

| ref \ test | (no source) | none | sequenced | sorted | unknown |
|---|---|---|---|---|---|
| none | 5 | 0 | 0 | 0 | 1 |
| sequenced | 38 | 0 | 0 | 0 | 157 |
| sorted | 7 | 0 | 0 | 0 | 33 |
| unknown | 319 | 0 | 0 | 0 | 1801 |

**`sources.required.passes`**

| ref \ test | (no source) | multi | restartable | single | unknown |
|---|---|---|---|---|---|
| multi | 15 | 1 | 0 | 604 | 13 |
| restartable | 183 | 0 | 0 | 48 | 26 |
| single | 171 | 0 | 0 | 1175 | 125 |

**`sources.required.direction`**

| ref \ test | (no source) | forward | reverse_only | reverse_step | unknown |
|---|---|---|---|---|---|
| forward | 368 | 1823 | 0 | 0 | 162 |
| reverse_only | 0 | 3 | 2 | 0 | 2 |
| reverse_step | 1 | 0 | 0 | 0 | 0 |

**`sources.required.access`**

| ref \ test | (no source) | random | sequential | unknown |
|---|---|---|---|---|
| random | 24 | 792 | 14 | 17 |
| sequential | 345 | 430 | 592 | 132 |
| unknown | 0 | 0 | 0 | 15 |

**`sources.required.size`**

| ref \ test | (no source) | exact | finite | none | unknown |
|---|---|---|---|---|---|
| exact | 15 | 91 | 4 | 601 | 13 |
| finite | 293 | 1 | 327 | 31 | 105 |
| none | 61 | 0 | 6 | 767 | 41 |
| unknown | 0 | 0 | 0 | 0 | 5 |

**`sources.required.position`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| none | 369 | 1828 | 164 |

**`sources.required.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| none | 369 | 1828 | 164 |

**`sources.required.mutation`**

| ref \ test | (no source) | [] | [append] | [assign] | [structural] | unknown |
|---|---|---|---|---|---|---|
| [] | 311 | 1605 | 28 | 0 | 0 | 133 |
| [append] | 34 | 1 | 63 | 0 | 0 | 1 |
| [assign] | 24 | 124 | 0 | 4 | 0 | 30 |
| [structural] | 0 | 0 | 0 | 0 | 3 | 0 |

**`sources.required.element`**

| ref \ test | (no source) | unknown | value |
|---|---|---|---|
| value | 369 | 164 | 1828 |

**`sources.required.order`**

| ref \ test | (no source) | none | sequenced | unknown |
|---|---|---|---|---|
| none | 66 | 1441 | 19 | 48 |
| sequenced | 303 | 43 | 325 | 111 |
| unknown | 0 | 0 | 0 | 5 |

**`sources.satisfied.passes`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 50 | 0 | 193 |
| undecidable | 319 | 0 | 1799 |

**`sources.satisfied.direction`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 50 | 0 | 193 |
| undecidable | 319 | 0 | 1799 |

**`sources.satisfied.access`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| False | 0 | 0 | 0 | 1 |
| True | 50 | 0 | 0 | 191 |
| undecidable | 319 | 0 | 0 | 1800 |

**`sources.satisfied.size`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| False | 0 | 0 | 0 | 3 |
| True | 50 | 0 | 0 | 190 |
| undecidable | 319 | 0 | 0 | 1799 |

**`sources.satisfied.position`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 50 | 0 | 193 |
| undecidable | 319 | 0 | 1799 |

**`sources.satisfied.stability`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 49 | 0 | 192 |
| undecidable | 320 | 0 | 1800 |

**`sources.satisfied.mutation`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| False | 0 | 0 | 0 | 1 |
| True | 49 | 0 | 0 | 200 |
| undecidable | 320 | 0 | 0 | 1791 |

**`sources.satisfied.element`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 136 | 0 | 337 |
| undecidable | 233 | 0 | 1655 |

**`sources.satisfied.order`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| False | 3 | 0 | 0 | 0 |
| True | 47 | 0 | 0 | 191 |
| undecidable | 319 | 0 | 0 | 1801 |

