## Pairwise comparison: test `p0-lexical` (P0) against reference `oracle-cpp` (F)

Repositories compared: 1; only in reference: 0; only in test: 0; commit conflicts: 0.

### Detection (schema.md 2.3, v2)

`not_site` records are dropped on both sides. View `site only`: undetermined candidates of either side removed (item 9a); view `undetermined as site`: kept on both sides (item 9b, upper bound). `primary` drops records whose own context is not `src`, or is vendored or generated. `outside reach` = reference sites in files the test level did not analyse (item 10): reported apart, not counted as misses.

| View | Scope | Family | ref | test | exact | near | outside reach | precision | recall |
|---|---|---|---|---|---|---|---|---|---|
| site only | all | (all) | 176 | 15 | 15 | 0 | 0 | 1.000 | 0.085 |
| site only | all | population: access | 32 | 0 | 0 | | | n/a | 0.000 |
| site only | all | population: traversal | 144 | 15 | 15 | | | 1.000 | 0.104 |
| site only | all | access | 32 | 0 | 0 | 0 | 0 | n/a | 0.000 |
| site only | all | library | 71 | 12 | 12 | 0 | 0 | 1.000 | 0.169 |
| site only | all | loop | 70 | 0 | 0 | 0 | 0 | n/a | 0.000 |
| site only | all | recursion | 3 | 3 | 3 | 0 | 0 | 1.000 | 1.000 |
| site only | all | access: computed_index | 6 | 0 | 0 | | | n/a | 0.000 |
| site only | all | access: const_index | 11 | 0 | 0 | | | n/a | 0.000 |
| site only | all | access: raw_view | 2 | 0 | 0 | | | n/a | 0.000 |
| site only | all | access: size_query | 5 | 0 | 0 | | | n/a | 0.000 |
| site only | all | access: slice | 3 | 0 | 0 | | | n/a | 0.000 |
| site only | all | access: structural | 5 | 0 | 0 | | | n/a | 0.000 |
| site only | primary | (all) | 170 | 15 | 15 | 0 | 0 | 1.000 | 0.088 |
| site only | primary | population: access | 32 | 0 | 0 | | | n/a | 0.000 |
| site only | primary | population: traversal | 138 | 15 | 15 | | | 1.000 | 0.109 |
| site only | primary | access | 32 | 0 | 0 | 0 | 0 | n/a | 0.000 |
| site only | primary | library | 71 | 12 | 12 | 0 | 0 | 1.000 | 0.169 |
| site only | primary | loop | 64 | 0 | 0 | 0 | 0 | n/a | 0.000 |
| site only | primary | recursion | 3 | 3 | 3 | 0 | 0 | 1.000 | 1.000 |
| site only | primary | access: computed_index | 6 | 0 | 0 | | | n/a | 0.000 |
| site only | primary | access: const_index | 11 | 0 | 0 | | | n/a | 0.000 |
| site only | primary | access: raw_view | 2 | 0 | 0 | | | n/a | 0.000 |
| site only | primary | access: size_query | 5 | 0 | 0 | | | n/a | 0.000 |
| site only | primary | access: slice | 3 | 0 | 0 | | | n/a | 0.000 |
| site only | primary | access: structural | 5 | 0 | 0 | | | n/a | 0.000 |
| undetermined as site | all | (all) | 177 | 241 | 156 | 2 | 0 | 0.647 | 0.881 |
| undetermined as site | all | population: access | 33 | 83 | 27 | | | 0.373 | 0.818 |
| undetermined as site | all | population: traversal | 144 | 158 | 129 | | | 0.791 | 0.896 |
| undetermined as site | all | access | 33 | 83 | 27 | 2 | 0 | 0.373 | 0.818 |
| undetermined as site | all | library | 71 | 78 | 56 | 0 | 0 | 0.667 | 0.789 |
| undetermined as site | all | loop | 70 | 77 | 70 | 0 | 0 | 0.909 | 1.000 |
| undetermined as site | all | recursion | 3 | 3 | 3 | 0 | 0 | 1.000 | 1.000 |
| undetermined as site | all | access: computed_index | 6 | 26 | 5 | | | 0.462 | 0.833 |
| undetermined as site | all | access: const_index | 11 | 4 | 7 | | | 0.250 | 0.636 |
| undetermined as site | all | access: raw_view | 2 | 1 | 1 | | | 1.000 | 0.500 |
| undetermined as site | all | access: size_query | 5 | 25 | 5 | | | 0.200 | 1.000 |
| undetermined as site | all | access: slice | 3 | 6 | 3 | | | 0.500 | 1.000 |
| undetermined as site | all | access: structural | 6 | 21 | 6 | | | 0.429 | 1.000 |
| undetermined as site | primary | (all) | 171 | 235 | 150 | 2 | 0 | 0.638 | 0.877 |
| undetermined as site | primary | population: access | 33 | 83 | 27 | | | 0.373 | 0.818 |
| undetermined as site | primary | population: traversal | 138 | 152 | 123 | | | 0.783 | 0.891 |
| undetermined as site | primary | access | 33 | 83 | 27 | 2 | 0 | 0.373 | 0.818 |
| undetermined as site | primary | library | 71 | 78 | 56 | 0 | 0 | 0.667 | 0.789 |
| undetermined as site | primary | loop | 64 | 71 | 64 | 0 | 0 | 0.901 | 1.000 |
| undetermined as site | primary | recursion | 3 | 3 | 3 | 0 | 0 | 1.000 | 1.000 |
| undetermined as site | primary | access: computed_index | 6 | 26 | 5 | | | 0.462 | 0.833 |
| undetermined as site | primary | access: const_index | 11 | 4 | 7 | | | 0.250 | 0.636 |
| undetermined as site | primary | access: raw_view | 2 | 1 | 1 | | | 1.000 | 0.500 |
| undetermined as site | primary | access: size_query | 5 | 25 | 5 | | | 0.200 | 1.000 |
| undetermined as site | primary | access: slice | 3 | 6 | 3 | | | 0.500 | 1.000 |
| undetermined as site | primary | access: structural | 6 | 21 | 6 | | | 0.429 | 1.000 |

### Site status (item 9c; rows reference, columns test)

| ref \ test | site | undetermined | absent |
|---|---|---|---|
| site | 15 | 140 | 21 |
| undetermined | 0 | 1 | 0 |
| absent | 0 | 85 | 0 |

Generic sites among the site/site matches: 1; with instantiation records: 0; source classes filled from instantiations: 0; polymorphic sources: 0.

### Field agreement over 15 site/site exact matches (scope `all`; 141 matches with an undetermined side are reported in the JSON output)

`raw (known)` excludes pairs with `unknown` on either side (for `sources.structure.class` this is the agreement without unknown, K-5).

| Field | n | both present | raw | raw (known) | kappa | AC1 | ref unknown | test unknown |
|---|---|---|---|---|---|---|---|---|
| `site_status` | 15 | 15 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `kind` | 15 | 15 | 0.800 | 0.800 | 0.583 | 0.740 | 0.000 | 0.000 |
| `kind_family` | 15 | 15 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `access_class` | 15 | 15 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `stages.ops` | 15 | 15 | 0.800 | 0.800 | 0.755 | 0.774 | 0.000 | 0.000 |
| `stages.forms` | 15 | 15 | 0.600 | 0.600 | 0.353 | 0.532 | 0.000 | 0.000 |
| `stages.args.k` | 15 | 15 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `terminal_op` | 15 | 15 | 1.000 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 |
| `uses` | 15 | 15 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `consumption.mode` | 15 | 15 | 0.200 | 0.750 | 0.122 | -0.036 | 0.000 | 0.733 |
| `consumption.into` | 15 | 15 | 0.933 | 0.933 | 0.000 | 0.929 | 0.000 | 0.000 |
| `early_exit` | 15 | 15 | 0.667 | 0.833 | 0.074 | 0.623 | 0.000 | 0.200 |
| `mutation` | 15 | 15 | 0.600 | 0.750 | 0.323 | 0.533 | 0.000 | 0.200 |
| `execution` | 15 | 15 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `escapes` | 15 | 15 | 0.200 | 1.000 | 0.000 | -0.538 | 0.000 | 0.800 |
| `escape_kinds` | 15 | 15 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `idiom` | 15 | 15 | 0.867 | 0.867 | 0.000 | 0.858 | 0.000 | 0.000 |
| `nest_depth` | 15 | 15 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `joint` | 15 | 15 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `retraversal_group` | 15 | 15 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `rerun` | 15 | 15 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `needed_class` | 15 | 15 | 0.667 | 0.833 | 0.432 | 0.588 | 0.000 | 0.200 |
| `sources.count` | 15 | 15 | 0.800 | 0.800 | 0.000 | 0.756 | 0.000 | 0.000 |
| `context.code_role` | 15 | 15 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.macro` | 15 | 15 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.vendored` | 15 | 15 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generated` | 15 | 15 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.header` | 15 | 15 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.text_op` | 15 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `context.conditional` | 15 | 15 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `context.generic.in_generic_definition` | 15 | 15 | 0.933 | 0.933 | 0.000 | 0.929 | 0.000 | 0.000 |
| `context.generic.dynamic` | 15 | 15 | 1.000 | 1.000 | n/a | n/a | 0.000 | 0.000 |
| `sources.role` | 18 | 15 | 0.733 | 0.917 | 0.487 | 0.647 | 0.000 | 0.167 |
| `sources.structure.class` | 18 | 15 | 0.067 | n/a | 0.000 | -0.163 | 0.056 | 0.833 |
| `sources.structure.element_unit` | 18 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.access_pattern` | 18 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.provided.passes` | 18 | 15 | 0.067 | n/a | 0.000 | -0.858 | 0.056 | 0.833 |
| `sources.provided.direction` | 18 | 15 | 0.067 | n/a | 0.000 | -0.858 | 0.056 | 0.833 |
| `sources.provided.access` | 18 | 15 | 0.067 | n/a | 0.000 | -0.267 | 0.056 | 0.833 |
| `sources.provided.size` | 18 | 15 | 0.067 | n/a | 0.000 | -0.858 | 0.056 | 0.833 |
| `sources.provided.position` | 18 | 15 | 0.067 | n/a | 0.000 | -0.267 | 0.056 | 0.833 |
| `sources.provided.stability` | 18 | 15 | 0.067 | n/a | 0.000 | -0.267 | 0.056 | 0.833 |
| `sources.provided.mutation` | 18 | 15 | 0.067 | n/a | 0.000 | -0.306 | 0.056 | 0.833 |
| `sources.provided.element` | 18 | 15 | 0.067 | n/a | 0.000 | -0.858 | 0.056 | 0.833 |
| `sources.provided.order` | 18 | 15 | 0.067 | n/a | 0.000 | -0.858 | 0.056 | 0.833 |
| `sources.required.passes` | 18 | 15 | 0.733 | 0.917 | 0.444 | 0.654 | 0.000 | 0.167 |
| `sources.required.direction` | 18 | 15 | 0.733 | 0.917 | 0.508 | 0.678 | 0.000 | 0.167 |
| `sources.required.access` | 18 | 15 | 0.667 | 0.833 | 0.342 | 0.558 | 0.000 | 0.167 |
| `sources.required.size` | 18 | 15 | 0.600 | 0.750 | 0.333 | 0.504 | 0.000 | 0.167 |
| `sources.required.position` | 18 | 15 | 0.800 | 1.000 | 0.000 | 0.756 | 0.000 | 0.167 |
| `sources.required.stability` | 18 | 15 | 0.800 | 1.000 | 0.000 | 0.756 | 0.000 | 0.167 |
| `sources.required.mutation` | 18 | 15 | 0.733 | 0.917 | 0.487 | 0.647 | 0.000 | 0.167 |
| `sources.required.element` | 18 | 15 | 0.800 | 1.000 | 0.000 | 0.756 | 0.000 | 0.167 |
| `sources.required.order` | 18 | 15 | 0.667 | 0.833 | 0.432 | 0.538 | 0.000 | 0.167 |
| `sources.used.passes` | 18 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.direction` | 18 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.access` | 18 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.size` | 18 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.position` | 18 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.stability` | 18 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.mutation` | 18 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.element` | 18 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.used.order` | 18 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.required_min.passes` | 18 | 15 | 0.733 | 0.917 | 0.487 | 0.647 | 0.000 | 0.167 |
| `sources.required_min.direction` | 18 | 15 | 0.800 | 1.000 | 0.000 | 0.756 | 0.000 | 0.167 |
| `sources.required_min.access` | 18 | 15 | 0.800 | 1.000 | 0.000 | 0.756 | 0.000 | 0.167 |
| `sources.required_min.size` | 18 | 15 | 0.667 | 0.833 | 0.074 | 0.598 | 0.000 | 0.167 |
| `sources.required_min.position` | 18 | 15 | 0.800 | 1.000 | 0.000 | 0.756 | 0.000 | 0.167 |
| `sources.required_min.stability` | 18 | 15 | 0.800 | 1.000 | 0.000 | 0.756 | 0.000 | 0.167 |
| `sources.required_min.mutation` | 18 | 15 | 0.733 | 0.917 | 0.487 | 0.647 | 0.000 | 0.167 |
| `sources.required_min.element` | 18 | 15 | 0.800 | 1.000 | 0.000 | 0.756 | 0.000 | 0.167 |
| `sources.required_min.order` | 18 | 15 | 0.667 | 0.833 | 0.432 | 0.538 | 0.000 | 0.167 |
| `sources.inner_required.passes` | 18 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.direction` | 18 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.access` | 18 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.size` | 18 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.position` | 18 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.stability` | 18 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.mutation` | 18 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.element` | 18 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.inner_required.order` | 18 | 0 | n/a | n/a | n/a | n/a | 0.000 | 0.000 |
| `sources.declared.passes` | 18 | 0 | n/a | n/a | n/a | n/a | 0.056 | 0.000 |
| `sources.declared.direction` | 18 | 0 | n/a | n/a | n/a | n/a | 0.056 | 0.000 |
| `sources.declared.access` | 18 | 0 | n/a | n/a | n/a | n/a | 0.056 | 0.000 |
| `sources.declared.size` | 18 | 0 | n/a | n/a | n/a | n/a | 0.056 | 0.000 |
| `sources.declared.position` | 18 | 0 | n/a | n/a | n/a | n/a | 0.056 | 0.000 |
| `sources.declared.stability` | 18 | 0 | n/a | n/a | n/a | n/a | 0.056 | 0.000 |
| `sources.declared.mutation` | 18 | 0 | n/a | n/a | n/a | n/a | 0.056 | 0.000 |
| `sources.declared.element` | 18 | 0 | n/a | n/a | n/a | n/a | 0.056 | 0.000 |
| `sources.declared.order` | 18 | 0 | n/a | n/a | n/a | n/a | 0.056 | 0.000 |
| `sources.satisfied.passes` | 18 | 15 | 0.067 | 0.067 | 0.000 | -0.858 | 0.000 | 0.000 |
| `sources.satisfied.direction` | 18 | 15 | 0.067 | 0.067 | 0.000 | -0.858 | 0.000 | 0.000 |
| `sources.satisfied.access` | 18 | 15 | 0.067 | 0.067 | 0.000 | -0.858 | 0.000 | 0.000 |
| `sources.satisfied.size` | 18 | 15 | 0.067 | 0.067 | 0.000 | -0.858 | 0.000 | 0.000 |
| `sources.satisfied.position` | 18 | 15 | 0.067 | 0.067 | 0.000 | -0.858 | 0.000 | 0.000 |
| `sources.satisfied.stability` | 18 | 15 | 0.067 | 0.067 | 0.000 | -0.858 | 0.000 | 0.000 |
| `sources.satisfied.mutation` | 18 | 15 | 0.067 | 0.067 | 0.000 | -0.858 | 0.000 | 0.000 |
| `sources.satisfied.element` | 18 | 15 | 0.067 | 0.067 | 0.000 | -0.858 | 0.000 | 0.000 |
| `sources.satisfied.order` | 18 | 15 | 0.067 | 0.067 | 0.000 | -0.858 | 0.000 | 0.000 |
| `sources.structure.class.site_record` | 15 | 15 | 0.067 | n/a | 0.000 | -0.163 | 0.067 | 1.000 |
| `sources.provided.passes.site_record` | 15 | 15 | 0.067 | n/a | 0.000 | -0.858 | 0.067 | 1.000 |
| `sources.provided.direction.site_record` | 15 | 15 | 0.067 | n/a | 0.000 | -0.858 | 0.067 | 1.000 |
| `sources.provided.access.site_record` | 15 | 15 | 0.067 | n/a | 0.000 | -0.267 | 0.067 | 1.000 |
| `sources.provided.size.site_record` | 15 | 15 | 0.067 | n/a | 0.000 | -0.858 | 0.067 | 1.000 |
| `sources.provided.position.site_record` | 15 | 15 | 0.067 | n/a | 0.000 | -0.267 | 0.067 | 1.000 |
| `sources.provided.stability.site_record` | 15 | 15 | 0.067 | n/a | 0.000 | -0.267 | 0.067 | 1.000 |
| `sources.provided.mutation.site_record` | 15 | 15 | 0.067 | n/a | 0.000 | -0.306 | 0.067 | 1.000 |
| `sources.provided.element.site_record` | 15 | 15 | 0.067 | n/a | 0.000 | -0.858 | 0.067 | 1.000 |
| `sources.provided.order.site_record` | 15 | 15 | 0.067 | n/a | 0.000 | -0.858 | 0.067 | 1.000 |

### By the reference label's confidence

| confidence | ref | recall | needed class raw |
|---|---|---|---|
| (none) | 177 | 0.881 | 0.667 |

### Confusion matrices (rows: reference, columns: test)

**`site_status`**

| ref \ test | site |
|---|---|
| site | 15 |

**`access_class`**

| ref \ test | - |
|---|---|
| - | 15 |

**`needed_class`**

| ref \ test | bidirectional | random | single | unknown |
|---|---|---|---|---|
| bidirectional | 1 | 0 | 0 | 0 |
| random | 0 | 2 | 1 | 1 |
| single | 0 | 1 | 7 | 2 |

**`sources.provided.passes`**

| ref \ test | (no source) | multi | single | unknown |
|---|---|---|---|---|
| multi | 2 | 0 | 0 | 14 |
| single | 1 | 0 | 0 | 0 |
| unknown | 0 | 0 | 0 | 1 |

**`sources.provided.direction`**

| ref \ test | (no source) | forward | reverse_step | unknown |
|---|---|---|---|---|
| forward | 1 | 0 | 0 | 0 |
| reverse_step | 2 | 0 | 0 | 14 |
| unknown | 0 | 0 | 0 | 1 |

**`sources.provided.access`**

| ref \ test | (no source) | contiguous | sequential | unknown |
|---|---|---|---|---|
| contiguous | 2 | 0 | 0 | 13 |
| sequential | 1 | 0 | 0 | 1 |
| unknown | 0 | 0 | 0 | 1 |

**`sources.provided.size`**

| ref \ test | (no source) | exact | none | unknown |
|---|---|---|---|---|
| exact | 2 | 0 | 0 | 14 |
| none | 1 | 0 | 0 | 0 |
| unknown | 0 | 0 | 0 | 1 |

**`sources.provided.position`**

| ref \ test | (no source) | equality | none | ordered | unknown |
|---|---|---|---|---|---|
| equality | 0 | 0 | 0 | 0 | 1 |
| none | 1 | 0 | 0 | 0 | 0 |
| ordered | 2 | 0 | 0 | 0 | 13 |
| unknown | 0 | 0 | 0 | 0 | 1 |

**`sources.provided.stability`**

| ref \ test | (no source) | none | stable | unknown |
|---|---|---|---|---|
| none | 3 | 0 | 0 | 13 |
| stable | 0 | 0 | 0 | 1 |
| unknown | 0 | 0 | 0 | 1 |

**`sources.provided.mutation`**

| ref \ test | (no source) | [] | [swap,assign,append,structural] | unknown |
|---|---|---|---|---|
| [] | 2 | 0 | 0 | 3 |
| [swap,assign,append,structural] | 1 | 0 | 0 | 11 |
| unknown | 0 | 0 | 0 | 1 |

**`sources.provided.element`**

| ref \ test | (no source) | reference | unknown | value |
|---|---|---|---|---|
| reference | 2 | 0 | 14 | 0 |
| unknown | 0 | 0 | 1 | 0 |
| value | 1 | 0 | 0 | 0 |

**`sources.provided.order`**

| ref \ test | (no source) | sequenced | unknown |
|---|---|---|---|
| sequenced | 3 | 0 | 14 |
| unknown | 0 | 0 | 1 |

**`sources.required.passes`**

| ref \ test | (no source) | multi | single | unknown |
|---|---|---|---|---|
| multi | 0 | 2 | 0 | 1 |
| single | 3 | 1 | 9 | 2 |

**`sources.required.direction`**

| ref \ test | (no source) | double_ended | forward | reverse_step | unknown |
|---|---|---|---|---|---|
| double_ended | 0 | 1 | 0 | 0 | 0 |
| forward | 3 | 0 | 8 | 1 | 3 |
| reverse_step | 0 | 0 | 0 | 2 | 0 |

**`sources.required.access`**

| ref \ test | (no source) | random | sequential | unknown |
|---|---|---|---|---|
| random | 0 | 2 | 1 | 1 |
| sequential | 3 | 1 | 8 | 2 |

**`sources.required.size`**

| ref \ test | (no source) | exact | finite | none | unknown |
|---|---|---|---|---|---|
| exact | 0 | 2 | 0 | 0 | 1 |
| finite | 0 | 1 | 7 | 0 | 1 |
| none | 3 | 0 | 2 | 0 | 1 |

**`sources.required.position`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| none | 3 | 12 | 3 |

**`sources.required.stability`**

| ref \ test | (no source) | none | unknown |
|---|---|---|---|
| none | 3 | 12 | 3 |

**`sources.required.mutation`**

| ref \ test | (no source) | [] | [append] | [assign] | [swap] | unknown |
|---|---|---|---|---|---|---|
| [] | 1 | 8 | 0 | 0 | 1 | 3 |
| [append] | 1 | 0 | 0 | 0 | 0 | 0 |
| [assign] | 1 | 0 | 0 | 0 | 0 | 0 |
| [swap] | 0 | 0 | 0 | 0 | 3 | 0 |

**`sources.required.element`**

| ref \ test | (no source) | unknown | value |
|---|---|---|---|
| value | 3 | 3 | 12 |

**`sources.required.order`**

| ref \ test | (no source) | none | sequenced | unknown |
|---|---|---|---|---|
| none | 2 | 3 | 2 | 2 |
| sequenced | 1 | 0 | 7 | 1 |

**`sources.satisfied.passes`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 3 | 0 | 14 |
| undecidable | 0 | 0 | 1 |

**`sources.satisfied.direction`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 3 | 0 | 14 |
| undecidable | 0 | 0 | 1 |

**`sources.satisfied.access`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 3 | 0 | 14 |
| undecidable | 0 | 0 | 1 |

**`sources.satisfied.size`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 3 | 0 | 14 |
| undecidable | 0 | 0 | 1 |

**`sources.satisfied.position`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 3 | 0 | 14 |
| undecidable | 0 | 0 | 1 |

**`sources.satisfied.stability`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 3 | 0 | 14 |
| undecidable | 0 | 0 | 1 |

**`sources.satisfied.mutation`**

| ref \ test | (no source) | False | True | undecidable |
|---|---|---|---|---|
| False | 1 | 0 | 0 | 0 |
| True | 2 | 0 | 0 | 14 |
| undecidable | 0 | 0 | 0 | 1 |

**`sources.satisfied.element`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 3 | 0 | 14 |
| undecidable | 0 | 0 | 1 |

**`sources.satisfied.order`**

| ref \ test | (no source) | True | undecidable |
|---|---|---|---|
| True | 3 | 0 | 14 |
| undecidable | 0 | 0 | 1 |

