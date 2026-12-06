## Pairwise comparison: test `p0-lexical` (P0) against reference `oracle-rust` (F)

Repositories compared: 1; only in reference: 0; only in test: 0; commit conflicts: 0.

### Detection (schema.md 2.3, v2)

`not_site` records are dropped on both sides. View `site only`: undetermined candidates of either side removed (item 9a); view `undetermined as site`: kept on both sides (item 9b, upper bound). `primary` drops records whose own context is not `src`, or is vendored or generated. `outside reach` = reference sites in files the test level did not analyse (item 10): reported apart, not counted as misses.

| View | Scope | Family | ref | test | exact | near | outside reach | precision | recall |
|---|---|---|---|---|---|---|---|---|---|
| site only | all | (all) | 138 | 3 | 2 | 0 | 0 | 0.667 | 0.014 |
| site only | all | population: access | 21 | 0 | 0 | | | n/a | 0.000 |
| site only | all | population: traversal | 117 | 3 | 2 | | | 0.667 | 0.017 |
| site only | all | access | 21 | 0 | 0 | 0 | 0 | n/a | 0.000 |
| site only | all | library | 58 | 0 | 0 | 0 | 0 | n/a | 0.000 |
| site only | all | loop | 57 | 0 | 0 | 0 | 0 | n/a | 0.000 |
| site only | all | recursion | 2 | 3 | 2 | 0 | 0 | 0.667 | 1.000 |
| site only | all | access: computed_index | 4 | 0 | 0 | | | n/a | 0.000 |
| site only | all | access: const_index | 4 | 0 | 0 | | | n/a | 0.000 |
| site only | all | access: raw_view | 1 | 0 | 0 | | | n/a | 0.000 |
| site only | all | access: size_query | 5 | 0 | 0 | | | n/a | 0.000 |
| site only | all | access: slice | 2 | 0 | 0 | | | n/a | 0.000 |
| site only | all | access: structural | 5 | 0 | 0 | | | n/a | 0.000 |
| site only | primary | (all) | 135 | 3 | 2 | 0 | 0 | 0.667 | 0.015 |
| site only | primary | population: access | 21 | 0 | 0 | | | n/a | 0.000 |
| site only | primary | population: traversal | 114 | 3 | 2 | | | 0.667 | 0.018 |
| site only | primary | access | 21 | 0 | 0 | 0 | 0 | n/a | 0.000 |
| site only | primary | library | 58 | 0 | 0 | 0 | 0 | n/a | 0.000 |
| site only | primary | loop | 54 | 0 | 0 | 0 | 0 | n/a | 0.000 |
| site only | primary | recursion | 2 | 3 | 2 | 0 | 0 | 0.667 | 1.000 |
| site only | primary | access: computed_index | 4 | 0 | 0 | | | n/a | 0.000 |
| site only | primary | access: const_index | 4 | 0 | 0 | | | n/a | 0.000 |
| site only | primary | access: raw_view | 1 | 0 | 0 | | | n/a | 0.000 |
| site only | primary | access: size_query | 5 | 0 | 0 | | | n/a | 0.000 |
| site only | primary | access: slice | 2 | 0 | 0 | | | n/a | 0.000 |
| site only | primary | access: structural | 5 | 0 | 0 | | | n/a | 0.000 |
| undetermined as site | all | (all) | 138 | 236 | 127 | 6 | 0 | 0.538 | 0.920 |
| undetermined as site | all | population: access | 21 | 80 | 19 | | | 0.250 | 0.905 |
| undetermined as site | all | population: traversal | 117 | 156 | 108 | | | 0.686 | 0.923 |
| undetermined as site | all | access | 21 | 80 | 19 | 1 | 0 | 0.250 | 0.905 |
| undetermined as site | all | library | 58 | 83 | 49 | 5 | 0 | 0.578 | 0.845 |
| undetermined as site | all | loop | 57 | 70 | 57 | 0 | 0 | 0.814 | 1.000 |
| undetermined as site | all | recursion | 2 | 3 | 2 | 0 | 0 | 0.667 | 1.000 |
| undetermined as site | all | access: computed_index | 4 | 36 | 3 | | | 0.222 | 0.750 |
| undetermined as site | all | access: const_index | 4 | 1 | 3 | | | 0.000 | 0.750 |
| undetermined as site | all | access: raw_view | 1 | 1 | 1 | | | 1.000 | 1.000 |
| undetermined as site | all | access: size_query | 5 | 25 | 5 | | | 0.200 | 1.000 |
| undetermined as site | all | access: slice | 2 | 0 | 2 | | | n/a | 1.000 |
| undetermined as site | all | access: structural | 5 | 17 | 5 | | | 0.353 | 1.000 |
| undetermined as site | primary | (all) | 135 | 231 | 124 | 6 | 0 | 0.537 | 0.919 |
| undetermined as site | primary | population: access | 21 | 79 | 19 | | | 0.253 | 0.905 |
| undetermined as site | primary | population: traversal | 114 | 152 | 105 | | | 0.684 | 0.921 |
| undetermined as site | primary | access | 21 | 79 | 19 | 1 | 0 | 0.253 | 0.905 |
| undetermined as site | primary | library | 58 | 83 | 49 | 5 | 0 | 0.578 | 0.845 |
| undetermined as site | primary | loop | 54 | 66 | 54 | 0 | 0 | 0.818 | 1.000 |
| undetermined as site | primary | recursion | 2 | 3 | 2 | 0 | 0 | 0.667 | 1.000 |
| undetermined as site | primary | access: computed_index | 4 | 35 | 3 | | | 0.229 | 0.750 |
| undetermined as site | primary | access: const_index | 4 | 1 | 3 | | | 0.000 | 0.750 |
| undetermined as site | primary | access: raw_view | 1 | 1 | 1 | | | 1.000 | 1.000 |
| undetermined as site | primary | access: size_query | 5 | 25 | 5 | | | 0.200 | 1.000 |
| undetermined as site | primary | access: slice | 2 | 0 | 2 | | | n/a | 1.000 |
| undetermined as site | primary | access: structural | 5 | 17 | 5 | | | 0.353 | 1.000 |

### Site status (item 9c; rows reference, columns test)

| ref \ test | site | undetermined | absent |
|---|---|---|---|
| site | 2 | 125 | 11 |
| undetermined | 0 | 0 | 0 |
| absent | 1 | 108 | 0 |

Generic sites among the site/site matches: 0; with instantiation records: 0; source classes filled from instantiations: 0; polymorphic sources: 0.

### Field agreement over 2 site/site exact matches (scope `all`; 125 matches with an undetermined side are reported in the JSON output)

`raw (known)` excludes pairs with `unknown` on either side (for `sources.structure.class` this is the agreement without unknown, K-5).

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `site_status` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `kind` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `kind_family` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `access_class` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `stages.ops` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `stages.forms` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `stages.args.k` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `terminal_op` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `uses` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `consumption.mode` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `consumption.into` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `early_exit` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `mutation` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `execution` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `escapes` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `escape_kinds` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `idiom` | 2 | 2 | 0.500 | 0.500 | 0.000 | 0.200 | 0.000 | 0.000 |
| `nest_depth` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `joint` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `retraversal_group` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `rerun` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `needed_class` | 2 | 2 | 0.000 | n/a | 0.000 | -0.455 | 0.000 | 1.000 |
| `sources.count` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.code_role` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.macro` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.vendored` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generated` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.header` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.text_op` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.conditional` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generic.dynamic` | 2 | 2 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.role` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.structure.class` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.structure.element_unit` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.provided.passes` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.provided.direction` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.provided.access` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.provided.size` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.provided.position` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.provided.stability` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.provided.mutation` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.provided.element` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.provided.order` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.required.passes` | 2 | 2 | 0.000 | n/a | 0.000 | -0.455 | 0.000 | 1.000 |
| `sources.required.direction` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.required.access` | 2 | 2 | 0.000 | n/a | 0.000 | -0.455 | 0.000 | 1.000 |
| `sources.required.size` | 2 | 2 | 0.000 | n/a | 0.000 | -0.455 | 0.000 | 1.000 |
| `sources.required.position` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.required.stability` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.required.mutation` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.required.element` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.required.order` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.used.passes` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.direction` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.access` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.size` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.position` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.mutation` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.element` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.order` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.passes` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.required_min.direction` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.required_min.access` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.required_min.size` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.required_min.position` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.required_min.stability` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.required_min.mutation` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.required_min.element` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.required_min.order` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.inner_required.passes` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.direction` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.access` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.size` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.position` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.stability` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.mutation` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.element` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.order` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.passes` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.direction` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.access` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.size` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.position` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.stability` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.mutation` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.element` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.order` | 2 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.satisfied.passes` | 2 | 2 | 0.000 | 0.000 | 0.000 | -1.000 | 0.000 | 0.000 |
| `sources.satisfied.direction` | 2 | 2 | 0.000 | 0.000 | 0.000 | -1.000 | 0.000 | 0.000 |
| `sources.satisfied.access` | 2 | 2 | 0.000 | 0.000 | 0.000 | -1.000 | 0.000 | 0.000 |
| `sources.satisfied.size` | 2 | 2 | 0.000 | 0.000 | 0.000 | -1.000 | 0.000 | 0.000 |
| `sources.satisfied.position` | 2 | 2 | 0.000 | 0.000 | 0.000 | -1.000 | 0.000 | 0.000 |
| `sources.satisfied.stability` | 2 | 2 | 0.000 | 0.000 | 0.000 | -1.000 | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 2 | 2 | 0.000 | 0.000 | 0.000 | -1.000 | 0.000 | 0.000 |
| `sources.satisfied.element` | 2 | 2 | 0.000 | 0.000 | 0.000 | -1.000 | 0.000 | 0.000 |
| `sources.satisfied.order` | 2 | 2 | 0.000 | 0.000 | 0.000 | -1.000 | 0.000 | 0.000 |
| `sources.structure.class.site_record` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.provided.passes.site_record` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.provided.direction.site_record` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.provided.access.site_record` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.provided.size.site_record` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.provided.position.site_record` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.provided.stability.site_record` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.provided.mutation.site_record` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.provided.element.site_record` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |
| `sources.provided.order.site_record` | 2 | 2 | 0.000 | n/a | 0.000 | -1.000 | 0.000 | 1.000 |

### By the reference label's confidence

| confidence | ref | recall | needed class raw |
|---|---|---|---|
| (none) | 138 | 0.920 | 0.000 |

### Confusion matrices (rows: reference, columns: test)

**`site_status`**

| ref \ test | site |
|---|---|
| site | 2 |

**`access_class`**

| ref \ test | - |
|---|---|
| - | 2 |

**`needed_class`**

| ref \ test | random | single | unknown |
|---|---|---|---|
| random | 0 | 0 | 1 |
| single | 0 | 0 | 1 |

**`sources.provided.passes`**

| ref \ test | multi | unknown |
|---|---|---|
| multi | 0 | 2 |

**`sources.provided.direction`**

| ref \ test | reverse_step | unknown |
|---|---|---|
| reverse_step | 0 | 2 |

**`sources.provided.access`**

| ref \ test | contiguous | unknown |
|---|---|---|
| contiguous | 0 | 2 |

**`sources.provided.size`**

| ref \ test | exact | unknown |
|---|---|---|
| exact | 0 | 2 |

**`sources.provided.position`**

| ref \ test | ordered | unknown |
|---|---|---|
| ordered | 0 | 2 |

**`sources.provided.stability`**

| ref \ test | none | unknown |
|---|---|---|
| none | 0 | 2 |

**`sources.provided.mutation`**

| ref \ test | [] | unknown |
|---|---|---|
| [] | 0 | 2 |

**`sources.provided.element`**

| ref \ test | reference | unknown |
|---|---|---|
| reference | 0 | 2 |

**`sources.provided.order`**

| ref \ test | sequenced | unknown |
|---|---|---|
| sequenced | 0 | 2 |

**`sources.required.passes`**

| ref \ test | multi | single | unknown |
|---|---|---|---|
| multi | 0 | 0 | 1 |
| single | 0 | 0 | 1 |

**`sources.required.direction`**

| ref \ test | forward | unknown |
|---|---|---|
| forward | 0 | 2 |

**`sources.required.access`**

| ref \ test | random | sequential | unknown |
|---|---|---|---|
| random | 0 | 0 | 1 |
| sequential | 0 | 0 | 1 |

**`sources.required.size`**

| ref \ test | exact | finite | unknown |
|---|---|---|---|
| exact | 0 | 0 | 1 |
| finite | 0 | 0 | 1 |

**`sources.required.position`**

| ref \ test | none | unknown |
|---|---|---|
| none | 0 | 2 |

**`sources.required.stability`**

| ref \ test | none | unknown |
|---|---|---|
| none | 0 | 2 |

**`sources.required.mutation`**

| ref \ test | [] | unknown |
|---|---|---|
| [] | 0 | 2 |

**`sources.required.element`**

| ref \ test | unknown | value |
|---|---|---|
| value | 2 | 0 |

**`sources.required.order`**

| ref \ test | none | unknown |
|---|---|---|
| none | 0 | 2 |

**`sources.satisfied.passes`**

| ref \ test | True | undecidable |
|---|---|---|
| True | 0 | 2 |

**`sources.satisfied.direction`**

| ref \ test | True | undecidable |
|---|---|---|
| True | 0 | 2 |

**`sources.satisfied.access`**

| ref \ test | True | undecidable |
|---|---|---|
| True | 0 | 2 |

**`sources.satisfied.size`**

| ref \ test | True | undecidable |
|---|---|---|
| True | 0 | 2 |

**`sources.satisfied.position`**

| ref \ test | True | undecidable |
|---|---|---|
| True | 0 | 2 |

**`sources.satisfied.stability`**

| ref \ test | True | undecidable |
|---|---|---|
| True | 0 | 2 |

**`sources.satisfied.mutation`**

| ref \ test | True | undecidable |
|---|---|---|
| True | 0 | 2 |

**`sources.satisfied.element`**

| ref \ test | True | undecidable |
|---|---|---|
| True | 0 | 2 |

**`sources.satisfied.order`**

| ref \ test | True | undecidable |
|---|---|---|
| True | 0 | 2 |

