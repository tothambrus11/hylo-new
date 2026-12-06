## Pairwise comparison: test `rust-analyzer-ladder` (P0) against reference `rust-analyzer-ladder` (F)

Repositories compared: 5; only in reference: 0; only in test: 0; commit conflicts: 0.

### Detection (schema.md 2.3)

`primary` drops records whose own context is not `src`, or is vendored or generated.

| Scope | Family | ref | test | exact | near | precision | recall |
|---|---|---|---|---|---|---|---|
| all | (all) | 1603 | 2327 | 1369 | 20 | 0.588 | 0.854 |
| all | access | 723 | 998 | 624 | 9 | 0.656 | 0.863 |
| all | library | 537 | 757 | 402 | 11 | 0.490 | 0.749 |
| all | loop | 343 | 565 | 343 | 0 | 0.607 | 1.000 |
| all | recursion | 0 | 7 | 0 | 0 | 0.000 | n/a |
| primary | (all) | 1361 | 1967 | 1160 | 19 | 0.590 | 0.852 |
| primary | access | 588 | 816 | 495 | 9 | 0.650 | 0.842 |
| primary | library | 464 | 660 | 356 | 10 | 0.486 | 0.767 |
| primary | loop | 309 | 484 | 309 | 0 | 0.638 | 1.000 |
| primary | recursion | 0 | 7 | 0 | 0 | 0.000 | n/a |

### Field agreement over 1369 exact matches (scope `all`)

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `kind` | 1369 | 1369 | 0.673 | 0.899 | 0.551 | 0.631 | 0.000 | 0.251 |
| `kind_family` | 1369 | 1369 | 0.945 | 0.945 | 0.914 | 0.919 | 0.000 | 0.000 |
| `stages.ops` | 1369 | 1369 | 0.866 | 0.871 | 0.849 | 0.865 | 0.000 | 0.006 |
| `stages.forms` | 1369 | 1369 | 0.838 | 0.879 | 0.710 | 0.835 | 0.041 | 0.006 |
| `terminal_op` | 1369 | 1369 | 0.960 | 0.965 | 0.954 | 0.959 | 0.000 | 0.006 |
| `uses` | 1369 | 1369 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `consumption.mode` | 1369 | 1369 | 0.497 | 0.984 | 0.422 | 0.450 | 0.039 | 0.535 |
| `consumption.into` | 1369 | 1369 | 0.940 | 0.964 | 0.000 | 0.940 | 0.025 | 0.000 |
| `early_exit` | 1369 | 1369 | 0.735 | 0.989 | 0.481 | 0.684 | 0.000 | 0.257 |
| `mutation` | 1369 | 1369 | 0.744 | 0.985 | 0.562 | 0.712 | 0.012 | 0.257 |
| `execution` | 1369 | 1369 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `escapes` | 1369 | 1369 | 0.000 | n/a | 0.000 | -0.341 | 0.000 | 1.000 |
| `escape_kinds` | 1369 | 1369 | 0.983 | 0.983 | 0.000 | 0.983 | 0.000 | 0.000 |
| `idiom` | 1369 | 1369 | 0.749 | 1.000 | 0.058 | 0.739 | 0.000 | 0.251 |
| `nest_depth` | 1369 | 1369 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `joint` | 1369 | 1369 | 0.999 | 0.999 | 0.000 | 0.999 | 0.000 | 0.000 |
| `retraversal_group` | 1369 | 1369 | 0.864 | 0.864 | 0.000 | 0.844 | 0.000 | 0.000 |
| `needed_class` | 1369 | 1369 | 0.617 | 0.827 | 0.284 | 0.561 | 0.002 | 0.257 |
| `sources.count` | 1369 | 1369 | 0.866 | 0.866 | 0.000 | 0.860 | 0.000 | 0.000 |
| `context.code_role` | 1369 | 1369 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `context.macro` | 1369 | 1369 | 0.990 | 0.990 | 0.908 | 0.988 | 0.000 | 0.000 |
| `context.vendored` | 1369 | 1369 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generated` | 1369 | 1369 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.header` | 1369 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.text_op` | 1369 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 1369 | 1369 | 0.999 | 0.999 | 0.000 | 0.999 | 0.000 | 0.000 |
| `context.generic.dynamic` | 1369 | 1369 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.role` | 1572 | 1369 | 0.742 | 0.990 | 0.532 | 0.688 | 0.000 | 0.218 |
| `sources.structure.class` | 1572 | 1369 | 0.145 | n/a | 0.000 | 0.077 | 0.127 | 0.871 |
| `sources.structure.element_unit` | 1572 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 1572 | 0 | n/a | n/a | n/a | n/a | 0.002 | 0.000 |
| `sources.provided.passes` | 1572 | 1369 | 0.145 | n/a | 0.000 | -0.674 | 0.127 | 0.871 |
| `sources.provided.direction` | 1572 | 1369 | 0.145 | n/a | 0.000 | -0.045 | 0.127 | 0.871 |
| `sources.provided.access` | 1572 | 1369 | 0.145 | n/a | 0.000 | -0.045 | 0.127 | 0.871 |
| `sources.provided.size` | 1572 | 1369 | 0.145 | n/a | 0.000 | -0.039 | 0.127 | 0.871 |
| `sources.provided.position` | 1572 | 1369 | 0.145 | n/a | 0.000 | -0.147 | 0.127 | 0.871 |
| `sources.provided.stability` | 1572 | 1369 | 0.145 | n/a | 0.000 | -0.674 | 0.127 | 0.871 |
| `sources.provided.mutation` | 1572 | 1369 | 0.145 | n/a | 0.000 | 0.052 | 0.127 | 0.871 |
| `sources.provided.element` | 1572 | 1369 | 0.145 | n/a | 0.000 | -0.164 | 0.127 | 0.871 |
| `sources.provided.order` | 1572 | 1369 | 0.145 | n/a | 0.000 | -0.030 | 0.127 | 0.871 |
| `sources.required.passes` | 1572 | 1369 | 0.645 | 0.868 | 0.027 | 0.600 | 0.000 | 0.224 |
| `sources.required.direction` | 1572 | 1369 | 0.741 | 0.998 | 0.105 | 0.717 | 0.000 | 0.224 |
| `sources.required.access` | 1572 | 1369 | 0.711 | 0.954 | 0.319 | 0.641 | 0.002 | 0.224 |
| `sources.required.size` | 1572 | 1369 | 0.693 | 0.973 | 0.484 | 0.621 | 0.027 | 0.224 |
| `sources.required.position` | 1572 | 1369 | 0.743 | 1.000 | 0.006 | 0.710 | 0.000 | 0.224 |
| `sources.required.stability` | 1572 | 1369 | 0.743 | 1.000 | 0.000 | 0.669 | 0.000 | 0.224 |
| `sources.required.mutation` | 1572 | 1369 | 0.748 | 0.991 | 0.547 | 0.718 | 0.011 | 0.224 |
| `sources.required.element` | 1572 | 1369 | 0.736 | 0.990 | 0.019 | 0.700 | 0.000 | 0.224 |
| `sources.required.order` | 1572 | 1369 | 0.719 | 0.969 | 0.519 | 0.611 | 0.000 | 0.225 |
| `sources.used.passes` | 1572 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.direction` | 1572 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.access` | 1572 | 0 | n/a | n/a | n/a | n/a | 0.002 | 0.000 |
| `sources.used.size` | 1572 | 0 | n/a | n/a | n/a | n/a | 0.012 | 0.000 |
| `sources.used.position` | 1572 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 1572 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.mutation` | 1572 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.element` | 1572 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.order` | 1572 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.passes` | 1572 | 1369 | 0.742 | 0.999 | 0.047 | 0.707 | 0.000 | 0.224 |
| `sources.required_min.direction` | 1572 | 1369 | 0.743 | 1.000 | 0.000 | 0.669 | 0.000 | 0.224 |
| `sources.required_min.access` | 1572 | 1369 | 0.745 | 1.000 | 0.013 | 0.671 | 0.002 | 0.224 |
| `sources.required_min.size` | 1572 | 1369 | 0.702 | 0.986 | 0.476 | 0.589 | 0.027 | 0.224 |
| `sources.required_min.position` | 1572 | 1369 | 0.743 | 1.000 | 0.006 | 0.710 | 0.000 | 0.224 |
| `sources.required_min.stability` | 1572 | 1369 | 0.743 | 1.000 | 0.000 | 0.669 | 0.000 | 0.224 |
| `sources.required_min.mutation` | 1572 | 1369 | 0.748 | 0.991 | 0.547 | 0.718 | 0.011 | 0.224 |
| `sources.required_min.element` | 1572 | 1369 | 0.736 | 0.990 | 0.019 | 0.700 | 0.000 | 0.224 |
| `sources.required_min.order` | 1572 | 1369 | 0.719 | 0.969 | 0.519 | 0.611 | 0.000 | 0.225 |
| `sources.inner_required.passes` | 1572 | 50 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.direction` | 1572 | 50 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.access` | 1572 | 50 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.size` | 1572 | 50 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `sources.inner_required.position` | 1572 | 50 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.stability` | 1572 | 50 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.mutation` | 1572 | 50 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.element` | 1572 | 50 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.order` | 1572 | 50 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.passes` | 1572 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.direction` | 1572 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.access` | 1572 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.size` | 1572 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.position` | 1572 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.stability` | 1572 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.mutation` | 1572 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.element` | 1572 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.declared.order` | 1572 | 0 | n/a | n/a | n/a | n/a | 0.001 | 0.000 |
| `sources.satisfied.passes` | 1572 | 1369 | 0.145 | 0.145 | 0.000 | -0.674 | 0.000 | 0.000 |
| `sources.satisfied.direction` | 1572 | 1369 | 0.145 | 0.145 | 0.000 | -0.674 | 0.000 | 0.000 |
| `sources.satisfied.access` | 1572 | 1369 | 0.147 | 0.147 | 0.000 | -0.670 | 0.000 | 0.000 |
| `sources.satisfied.size` | 1572 | 1369 | 0.167 | 0.167 | 0.000 | -0.102 | 0.000 | 0.000 |
| `sources.satisfied.position` | 1572 | 1369 | 0.145 | 0.145 | 0.000 | -0.674 | 0.000 | 0.000 |
| `sources.satisfied.stability` | 1572 | 1369 | 0.145 | 0.145 | 0.000 | -0.674 | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 1572 | 1369 | 0.156 | 0.156 | 0.000 | -0.647 | 0.000 | 0.000 |
| `sources.satisfied.element` | 1572 | 1369 | 0.145 | 0.145 | 0.000 | -0.132 | 0.000 | 0.000 |
| `sources.satisfied.order` | 1572 | 1369 | 0.145 | 0.145 | 0.000 | -0.132 | 0.000 | 0.000 |

### Confusion matrices (rows: reference, columns: test)

**`needed_class`**

| ref \ test | bidirectional | multipass | random | single | unknown |
|---|---|---|---|---|---|
| bidirectional | 22 | 0 | 0 | 0 | 3 |
| multipass | 0 | 8 | 3 | 127 | 42 |
| random | 0 | 0 | 119 | 0 | 8 |
| single | 2 | 0 | 44 | 692 | 296 |
| unknown | 0 | 0 | 0 | 0 | 3 |

**`sources.provided.passes`**

| ref \ test | (no source) | multi | unknown |
|---|---|---|---|
| multi | 202 | 0 | 1170 |
| unknown | 1 | 0 | 199 |

**`sources.provided.direction`**

| ref \ test | (no source) | double_ended | forward | reverse_step | unknown |
|---|---|---|---|---|---|
| double_ended | 73 | 0 | 0 | 0 | 207 |
| forward | 11 | 0 | 0 | 0 | 16 |
| reverse_step | 118 | 0 | 0 | 0 | 947 |
| unknown | 1 | 0 | 0 | 0 | 199 |

**`sources.provided.access`**

| ref \ test | (no source) | contiguous | random | sequential | unknown |
|---|---|---|---|---|---|
| contiguous | 118 | 0 | 0 | 0 | 947 |
| random | 0 | 0 | 0 | 0 | 2 |
| sequential | 84 | 0 | 0 | 0 | 221 |
| unknown | 1 | 0 | 0 | 0 | 199 |

**`sources.provided.size`**

| ref \ test | (no source) | exact | finite | infinite | unknown |
|---|---|---|---|---|---|
| exact | 138 | 0 | 0 | 0 | 1015 |
| finite | 64 | 0 | 0 | 0 | 154 |
| infinite | 0 | 0 | 0 | 0 | 1 |
| unknown | 1 | 0 | 0 | 0 | 199 |

**`sources.provided.position`**

| ref \ test | (no source) | none | ordered | unknown |
|---|---|---|---|---|
| none | 20 | 0 | 0 | 70 |
| ordered | 182 | 0 | 0 | 1100 |
| unknown | 1 | 0 | 0 | 199 |

**`sources.provided.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| none | 202 | 0 | 1170 |
| unknown | 1 | 0 | 199 |

**`sources.provided.mutation`**

| ref \ test | (no source) | [] | [append,structural] | [assign,structural] | [structural] | [swap,assign,append,structural] | [swap,assign] | unknown |
|---|---|---|---|---|---|---|---|---|
| [] | 35 | 0 | 0 | 0 | 0 | 0 | 0 | 273 |
| [append,structural] | 46 | 0 | 0 | 0 | 0 | 0 | 0 | 71 |
| [assign,structural] | 16 | 0 | 0 | 0 | 0 | 0 | 0 | 62 |
| [structural] | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 6 |
| [swap,assign,append,structural] | 99 | 0 | 0 | 0 | 0 | 0 | 0 | 738 |
| [swap,assign] | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 20 |
| unknown | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 199 |

**`sources.provided.element`**

| ref \ test | (no source) | reference | unknown | value |
|---|---|---|---|---|
| reference | 138 | 0 | 1015 | 0 |
| unknown | 1 | 0 | 199 | 0 |
| value | 64 | 0 | 155 | 0 |

**`sources.provided.order`**

| ref \ test | (no source) | none | sequenced | sorted | unknown |
|---|---|---|---|---|---|
| none | 11 | 0 | 0 | 0 | 15 |
| sequenced | 182 | 0 | 0 | 0 | 1100 |
| sorted | 9 | 0 | 0 | 0 | 55 |
| unknown | 1 | 0 | 0 | 0 | 199 |

**`sources.required.passes`**

| ref \ test | (no source) | multi | restartable | single | unknown |
|---|---|---|---|---|---|
| multi | 5 | 9 | 0 | 1 | 6 |
| restartable | 9 | 0 | 0 | 133 | 39 |
| single | 189 | 0 | 0 | 874 | 307 |

**`sources.required.direction`**

| ref \ test | (no source) | forward | reverse_only | reverse_step | unknown |
|---|---|---|---|---|---|
| forward | 203 | 992 | 2 | 0 | 349 |
| reverse_only | 0 | 0 | 22 | 0 | 3 |
| reverse_step | 0 | 0 | 0 | 1 | 0 |

**`sources.required.access`**

| ref \ test | (no source) | random | sequential | unknown |
|---|---|---|---|---|
| random | 3 | 119 | 0 | 5 |
| sequential | 200 | 47 | 851 | 344 |
| unknown | 0 | 0 | 0 | 3 |

**`sources.required.size`**

| ref \ test | (no source) | exact | finite | none | unknown |
|---|---|---|---|---|---|
| exact | 0 | 89 | 0 | 0 | 0 |
| finite | 56 | 12 | 127 | 7 | 210 |
| none | 147 | 2 | 5 | 733 | 142 |
| unknown | 0 | 0 | 1 | 41 | 0 |

**`sources.required.position`**

| ref \ test | (no source) | equality | none | unknown |
|---|---|---|---|---|
| equality | 0 | 0 | 0 | 3 |
| none | 203 | 0 | 1017 | 349 |

**`sources.required.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| none | 203 | 1017 | 352 |

**`sources.required.mutation`**

| ref \ test | (no source) | [] | [append] | [assign] | [structural] | [swap] | unknown |
|---|---|---|---|---|---|---|---|
| [] | 96 | 728 | 0 | 0 | 0 | 0 | 312 |
| [append] | 84 | 5 | 233 | 0 | 0 | 0 | 5 |
| [assign] | 0 | 4 | 0 | 8 | 0 | 0 | 14 |
| [structural] | 22 | 0 | 0 | 0 | 38 | 0 | 5 |
| [swap] | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| unknown | 1 | 0 | 0 | 0 | 0 | 0 | 16 |

**`sources.required.element`**

| ref \ test | (no source) | reference | unknown | value |
|---|---|---|---|---|
| reference | 20 | 0 | 13 | 10 |
| value | 183 | 0 | 339 | 1007 |

**`sources.required.order`**

| ref \ test | (no source) | none | sequenced | unknown |
|---|---|---|---|---|
| none | 127 | 778 | 12 | 37 |
| sequenced | 76 | 19 | 206 | 317 |

**`sources.satisfied.passes`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 202 | 0 | 1170 |
| undecidable | 1 | 0 | 199 |

**`sources.satisfied.direction`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 202 | 0 | 1170 |
| undecidable | 1 | 0 | 199 |

**`sources.satisfied.access`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 202 | 0 | 1168 |
| undecidable | 1 | 0 | 201 |

**`sources.satisfied.size`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| False | 0 | 0 | 0 | 2 |
| True | 202 | 0 | 0 | 1139 |
| undecidable | 1 | 0 | 0 | 228 |

**`sources.satisfied.position`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 202 | 0 | 1170 |
| undecidable | 1 | 0 | 199 |

**`sources.satisfied.stability`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 202 | 0 | 1170 |
| undecidable | 1 | 0 | 199 |

**`sources.satisfied.mutation`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 201 | 0 | 1155 |
| undecidable | 2 | 0 | 214 |

**`sources.satisfied.element`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| False | 0 | 0 | 0 | 1 |
| True | 202 | 0 | 0 | 1169 |
| undecidable | 1 | 0 | 0 | 199 |

**`sources.satisfied.order`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| False | 0 | 0 | 0 | 2 |
| True | 202 | 0 | 0 | 1168 |
| undecidable | 1 | 0 | 0 | 199 |

