# Conformance results, C++ (spec/conformance/cpp)

Run: 2026-12-06 02:16 UTC, `analyzers/cpp/conformance/run_conformance.sh`; comparator
`analyzers/common/compare.py conformance` (schema.md section 8); records validated with
`analyzers/common/validate.py` (0 errors at every level; 4-12 `RES-PARTLY-UNKNOWN` warnings).
Engine, comparator and `expected.jsonl` were all being edited by colleagues during the day; these
figures are a snapshot. F used the corpus's documented check command (`catalogue.md`, Checks:
`clang++ -std=c++23 -Wall -Wextra -fsyntax-only` per `.cpp`) as its compile database, because the
corpus has no build system; all 6 translation units parsed without error.

## Summary

Detection: recall = expected records found on their SITE line / 114 expected; precision = found /
all records except the 2 on `HELPER-SITE` lines (extra records on SITE lines, on `NOSITE` lines and
on unmarked lines count against precision).

| Level | Idioms passed | Pass rate | Records | Found / missing | Extra on SITE lines / NOSITE / unmarked | Precision | Recall |
|---|---|---|---|---|---|---|---|
| P0 (shared lexical front end) | 1 / 105 | 1.0% | 153 | 102 / 12 | 13 / 2 / 34 | 0.675 | 0.895 |
| P1 | 2 / 105 | 1.9% | 119 | 113 / 1 | 0 / 2 / 2 | 0.966 | 0.991 |
| P2 | 86 / 105 | 81.9% | 117 | 113 / 1 | 0 / 0 / 2 | 0.983 | 0.991 |
| P3 | 86 / 105 | 81.9% | 117 | 113 / 1 | 0 / 0 / 2 | 0.983 | 0.991 |
| F | 86 / 105 | 81.9% | 119 | 114 / 0 | 1 / 0 / 2 | 0.974 | 1.000 |

The one record missing below F is the instantiation record I94.i (F only by design). The two
records on unmarked lines are separate size sites at `idioms.cpp:327` and `:335`
(`rows = a.size() / cols`, I57/I58; see E-engine below) at P1-F, plus `has_value` inside a lambda
at P1 (a collision the engine can only reject with types). P1 fails almost everything because the
comparator requires `structure.class`, which needs types (P1 records `unknown`; 98 of the 103
P1 failures list `sources.class`; of the other five, two are the traps I85/I86, whose
`optional::transform` and `map::find` the engine can reject only with receiver types, and three
are the generic-definition idioms I94-I96, whose `generic_param` type facts are P2).

**Baseline with complete facts.** Running the same engine on the colleague's hand-checked facts
(`analyzers/common/tests/oracle/cpp.facts.jsonl`) gives 90/105 at F and 78/105 at P2. Every idiom
the oracle facts pass at P2 is passed by the P2 front end (it passes 8 more: the
`consumption.into` of constructor collects, which the front end supplies at P2 from the spelled
constructor type). At F the front end fails 4 idioms that the oracle facts pass (I32, I34, I81:
missing facts; I44: see below).

## Failures at F and their causes

Cause key: **FE** missing fact in the front end; **IR** IR gap; **TAB** table gap; **ENG** engine
issue (the engine produces the same disagreement from the complete oracle facts); **EXP** suspected
error in the expected record.

| Idiom | Disagreeing fields (expected → actual) | Cause |
|---|---|---|
| I12.a | `required_min.order` sequenced → none (stable sort with a key) | ENG: R-REQ-MIN keeps order from `required` |
| I14.a, I15.a | `early_exit` data → none (library binary search) | ENG (same with oracle facts) |
| I31.a | `required.order` sequenced → none (`fold_left` with `std::plus<>` on int over `views::stride(2)`) | EXP suspected: R-ORDER-2 gives none for `+` on integers and R-ORDER-1 does not list `step`; the engine agrees with the codebook as I read it |
| I32.b, I34.b | `sources.class` slice_view → unknown, `order` unknown (fold over the chunk/window parameter of a generic lambda) | FE: the libclang bindings do not expose the instantiated parameter type of `[](auto c)`; the oracle facts give `std::ranges::subrange<...>` |
| I44 | extra instantiation record at `idioms.cpp:244` | EXP/comparator: the call `project_helper(v \| views::filter(...))` instantiates the project template `project_helper` (a HELPER-SITE), and the codebook asks for one instantiation record per (generic site, type arguments) (R-CTX-GENERIC 4); the comparator places instantiation records by `instantiated_at`, which is I44's SITE line, and `expected.jsonl` has no such record |
| I56.a, I109.a | `required.order` none → sequenced (outer loop whose body is the inner loop with an integer `+=`) | ENG (same with oracle facts) |
| I57.a, I58.a | `required.size` finite → none, `early_exit` none → count (bound `rows` computed from `a.size()`) | ENG: the front end reports `bound: {kind: var, name: rows, from_size_of: a}`; the engine does not use `from_size_of` and also emits a separate size site on line 327/335 |
| I65.a | `idiom` count → null (`while (*p) { ++n; ++p; }`) | ENG (same with oracle facts) |
| I68.b | `required_min.passes` restartable → single | ENG (same with oracle facts) |
| I72.a, I72.b | 2 sources expected (haystack and pattern), 1 produced; `consumption.mode` | ENG (same with oracle facts; the pattern is a string literal argument) |
| I74.a | `consumption` materialize/contiguous_growable → in_place, `early_exit` data → none (`set_intersection` into `back_inserter`) | ENG (same with oracle facts) |
| I75.a | `required_min.size` none → finite (parallel `transform` sink) | ENG (same with oracle facts) |
| I79.a | `stages.ops` zip,map → map (binary `ranges::transform`) | ENG: R-CANON-6 not applied (same with oracle facts) |
| I81.a | `required.order` none → unknown (fold over `filter \| transform` of optionals) | FE: the element type of the view-typed local is not available from the bindings (oracle facts: `int`) |
| I103.a | `required.order` sequenced → none (`accumulate` over `v.begin()+i .. v.begin()+j`) | ENG (same with oracle facts) |

At P2 and P3 the same list applies, minus I44 (no instantiations below F) and plus I94 (the
instantiation record is F only, expected) and I32/I34/I81 for the same reason as at F. No failure
is attributed to an IR gap; the one table gap found on real code (one-argument `std::move`
counted as the move algorithm) does not occur in the corpus and is fixed in
`spec/tables/cpp.additions.json`.

## Per-level comparator output

The sections below are `compare.py --md` output, unedited (per-field agreement, share of unknown
and absent per field, and the per-idiom verdicts).

## Level P0 p0-lexical 1, level P0: language `cpp`

- Generated by `analyzers/common/compare.py conformance` against `spec/conformance/expected.jsonl` (schema.md section 8).
- Idioms passed: **1 / 105** (1.0%).
- Expected records: 114 (113 site, 1 instantiation); traps: 3.
- Found on their SITE line: 102; missing: 12; extra records on SITE lines: 13; records on NOSITE lines: 2; HELPER-SITE records ignored: 2; records on unmarked lines: 34.

### Per-field agreement (over matched records)

Agreement (present) = agree / records where the field is present (`unknown` counts as a category of its own, so it lowers this figure). Agreement (known) excludes `unknown` values. Unknown and absent shares are over all matched records where the expected record defines the field.

| Field | n | agree | disagree | unknown | absent | agreement (present) | agreement (known) | unknown share | absent share |
|---|---|---|---|---|---|---|---|---|---|
| `record_type` | 102 | 102 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `kind_family` | 97 | 87 | 10 | 0 | 0 | 89.7% | 89.7% | 0.0% | 0.0% |
| `kind` | 94 | 48 | 14 | 32 | 0 | 51.1% | 77.4% | 34.0% | 0.0% |
| `stages.ops` | 102 | 78 | 24 | 0 | 0 | 76.5% | 76.5% | 0.0% | 0.0% |
| `stages.forms` | 102 | 86 | 16 | 0 | 0 | 84.3% | 84.3% | 0.0% | 0.0% |
| `uses` | 102 | 101 | 1 | 0 | 0 | 99.0% | 99.0% | 0.0% | 0.0% |
| `sources` | 102 | 0 | 102 | 0 | 0 | 0.0% | 0.0% | 0.0% | 0.0% |
| `sources.count` | 102 | 89 | 13 | 0 | 0 | 87.3% | 87.3% | 0.0% | 0.0% |
| `sources.role` | 117 | 61 | 6 | 35 | 15 | 59.8% | 91.0% | 29.9% | 12.8% |
| `sources.class` | 117 | 4 | 0 | 98 | 15 | 3.9% | 100.0% | 83.8% | 12.8% |
| `sources.required` | 117 | 32 | 27 | 43 | 15 | 31.4% | 54.2% | 36.8% | 12.8% |
| `sources.required.passes` | 102 | 55 | 12 | 35 | 0 | 53.9% | 82.1% | 34.3% | 0.0% |
| `sources.required.direction` | 102 | 63 | 4 | 35 | 0 | 61.8% | 94.0% | 34.3% | 0.0% |
| `sources.required.access` | 102 | 62 | 5 | 35 | 0 | 60.8% | 92.5% | 34.3% | 0.0% |
| `sources.required.size` | 102 | 55 | 12 | 35 | 0 | 53.9% | 82.1% | 34.3% | 0.0% |
| `sources.required.position` | 102 | 62 | 5 | 35 | 0 | 60.8% | 92.5% | 34.3% | 0.0% |
| `sources.required.stability` | 102 | 67 | 0 | 35 | 0 | 65.7% | 100.0% | 34.3% | 0.0% |
| `sources.required.mutation` | 102 | 62 | 5 | 35 | 0 | 60.8% | 92.5% | 34.3% | 0.0% |
| `sources.required.element` | 102 | 67 | 0 | 35 | 0 | 65.7% | 100.0% | 34.3% | 0.0% |
| `sources.required.order` | 102 | 52 | 6 | 44 | 0 | 51.0% | 89.7% | 43.1% | 0.0% |
| `sources.required_min` | 117 | 35 | 24 | 43 | 15 | 34.3% | 59.3% | 36.8% | 12.8% |
| `sources.required_min.passes` | 102 | 59 | 8 | 35 | 0 | 57.8% | 88.1% | 34.3% | 0.0% |
| `sources.required_min.direction` | 102 | 67 | 0 | 35 | 0 | 65.7% | 100.0% | 34.3% | 0.0% |
| `sources.required_min.access` | 102 | 67 | 0 | 35 | 0 | 65.7% | 100.0% | 34.3% | 0.0% |
| `sources.required_min.size` | 102 | 56 | 11 | 35 | 0 | 54.9% | 83.6% | 34.3% | 0.0% |
| `sources.required_min.position` | 102 | 62 | 5 | 35 | 0 | 60.8% | 92.5% | 34.3% | 0.0% |
| `sources.required_min.stability` | 102 | 67 | 0 | 35 | 0 | 65.7% | 100.0% | 34.3% | 0.0% |
| `sources.required_min.mutation` | 102 | 62 | 5 | 35 | 0 | 60.8% | 92.5% | 34.3% | 0.0% |
| `sources.required_min.element` | 102 | 67 | 0 | 35 | 0 | 65.7% | 100.0% | 34.3% | 0.0% |
| `sources.required_min.order` | 102 | 52 | 6 | 44 | 0 | 51.0% | 89.7% | 43.1% | 0.0% |
| `consumption.mode` | 102 | 52 | 3 | 47 | 0 | 51.0% | 94.5% | 46.1% | 0.0% |
| `consumption.into` | 102 | 100 | 2 | 0 | 0 | 98.0% | 98.0% | 0.0% | 0.0% |
| `early_exit` | 102 | 62 | 5 | 35 | 0 | 60.8% | 92.5% | 34.3% | 0.0% |
| `mutation` | 102 | 61 | 6 | 35 | 0 | 59.8% | 91.0% | 34.3% | 0.0% |
| `execution` | 102 | 101 | 1 | 0 | 0 | 99.0% | 99.0% | 0.0% | 0.0% |
| `escapes` | 102 | 0 | 0 | 102 | 0 | 0.0% | n/a | 100.0% | 0.0% |
| `escape_kinds` | 102 | 98 | 4 | 0 | 0 | 96.1% | 96.1% | 0.0% | 0.0% |
| `idiom` | 102 | 65 | 2 | 35 | 0 | 63.7% | 97.0% | 34.3% | 0.0% |
| `nest_depth` | 102 | 100 | 2 | 0 | 0 | 98.0% | 98.0% | 0.0% | 0.0% |
| `joint` | 102 | 102 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `retraversal_group` | 102 | 94 | 8 | 0 | 0 | 92.2% | 92.2% | 0.0% | 0.0% |
| `context.code_role` | 102 | 102 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.macro` | 102 | 102 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.vendored` | 102 | 102 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.generated` | 102 | 102 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.text_op` | 2 | 2 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.declared` | 3 | 0 | 3 | 0 | 0 | 0.0% | 0.0% | 0.0% | 0.0% |
| `context.generic` | 3 | 0 | 3 | 0 | 0 | 0.0% | 0.0% | 0.0% | 0.0% |
| `context.header` | 1 | 1 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |

### Idioms

| Idiom | Result | Failing fields / reasons |
|---|---|---|
| I01 | FAIL | I01.a: consumption.mode, escapes, sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I02 | FAIL | I02.a: consumption.mode, escapes, sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I03 | FAIL | I03.a: consumption.mode, escapes, sources, sources.class |
| I04 | FAIL | I04.a: consumption.mode, escapes, sources, sources.class |
| I05 | FAIL | I05.a: consumption.mode, escape_kinds, escapes, sources, sources.class, sources.required, sources.required.passes, sources.required.position, sources.required_min, sources.required_min.passes, sources.required_min.position |
| I06 | FAIL | I06.a: consumption.mode, escapes, sources, sources.class, sources.required, sources.required.passes, sources.required.position, sources.required_min, sources.required_min.passes, sources.required_min.position; I06.b: escapes, sources, sources.class, sources.required, sources.required.passes, sources.required.position, sources.required_min, sources.required_min.passes, sources.required_min.position |
| I07 | FAIL | I07.a: consumption.mode, escapes, sources, sources.class |
| I08 | FAIL | I08.a: consumption.mode, escapes, sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order, stages.ops |
| I09 | FAIL | I09.a: no record at idioms.cpp:69 |
| I10 | FAIL | I10.a: consumption.mode, escapes, sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I11 | FAIL | I11.a: escapes, sources, sources.class |
| I12 | FAIL | I12.a: escapes, sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I13 | FAIL | I13.a: consumption.into, consumption.mode, escapes, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.mutation, sources.required.passes, sources.required.size, sources.required_min, sources.required_min.mutation, sources.required_min.passes, sources.role, stages.forms |
| I14 | FAIL | I14.a: consumption.mode, early_exit, escapes, sources, sources.class |
| I15 | FAIL | I15.a: consumption.mode, early_exit, escapes, sources, sources.class, sources.required, sources.required.position, sources.required_min, sources.required_min.passes, sources.required_min.position; I15.b: escapes, sources, sources.class, sources.required, sources.required.passes, sources.required.position, sources.required_min, sources.required_min.passes, sources.required_min.position |
| I16 | FAIL | I16.a: escapes, sources, sources.class |
| I17 | FAIL | I17.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role, stages.forms, stages.ops |
| I18 | FAIL | I18.a: no record at idioms.cpp:110 |
| I19 | FAIL | I19.a: escapes, sources, sources.class |
| I20 | FAIL | I20.a: escapes, sources, sources.class |
| I21 | FAIL | I21.a: escapes, sources, sources.class |
| I22 | FAIL | I22.a: escapes, sources, sources.class |
| I23 | FAIL | I23.a: escapes, sources, sources.class |
| I24 | FAIL | I24.a: escapes, sources, sources.class |
| I25 | FAIL | I25.a: escapes, kind, kind_family, mutation, sources, sources.class, sources.count, sources.required, sources.required.mutation, sources.required_min, sources.required_min.mutation, sources.role, stages.ops |
| I26 | FAIL | I26.a: consumption.mode, escapes, sources, sources.class, sources.count, sources.required, sources.required_min, sources.role |
| I27 | FAIL | I27.a: no record at idioms.cpp:147 |
| I28 | FAIL | I28.a: consumption.mode, escapes, kind, kind_family, sources, sources.class, sources.count, sources.required, sources.required.direction, sources.required.size, sources.required_min, sources.required_min.size, sources.role, stages.forms, stages.ops; extra site record at idioms.cpp:152 |
| I29 | FAIL | I29.a: consumption.mode, escapes, kind, kind_family, sources, sources.class, sources.required, sources.required.size, sources.required_min, sources.required_min.size, stages.forms, stages.ops; extra site record at idioms.cpp:158 |
| I30 | FAIL | I30.a: no record at idioms.cpp:165 |
| I31 | FAIL | I31.a: consumption.mode, escapes, sources, sources.class, sources.required, sources.required.order, sources.required.size, sources.required_min, sources.required_min.order, sources.required_min.size |
| I32 | FAIL | I32.a: no record at idioms.cpp:176; I32.b: consumption.mode, escapes, sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I33 | FAIL | I33.a: no record at idioms.cpp:181 |
| I34 | FAIL | I34.a: no record at idioms.cpp:188; I34.b: consumption.mode, escapes, sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I35 | FAIL | I35.a: no record at idioms.cpp:193 |
| I36 | FAIL | I36.a: consumption.mode, escapes, sources, sources.class, sources.required, sources.required.size, sources.required_min, sources.required_min.size, stages.ops |
| I38 | FAIL | I38.a: no record at idioms.cpp:204 |
| I39 | FAIL | I39.a: consumption.mode, escapes, kind, sources, sources.class, sources.required, sources.required.passes, sources.required.size, sources.required_min, sources.required_min.size, uses |
| I40 | FAIL | I40.a: consumption.mode, escapes, kind, kind_family, sources, sources.class, stages.forms, stages.ops |
| I41 | FAIL | I41.a: consumption.mode, escapes, kind, kind_family, sources, sources.class, sources.required, sources.required.direction, sources.required.order, sources.required.size, sources.required_min, sources.required_min.order, sources.required_min.size, stages.forms, stages.ops; extra site record at idioms.cpp:221 |
| I42 | FAIL | I42.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role, stages.forms, stages.ops |
| I43 | FAIL | I43.a: consumption.mode, escape_kinds, escapes, sources, sources.class |
| I44 | FAIL | I44.a: consumption.mode, escape_kinds, escapes, sources, sources.class |
| I45 | FAIL | I45.a: consumption.mode, escapes, sources, sources.class, sources.required, sources.required.size, sources.required_min, sources.required_min.size |
| I46 | FAIL | I46.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I47 | FAIL | I47.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I48 | FAIL | I48.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I49 | FAIL | I49.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.count, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I50 | FAIL | I50.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I51 | FAIL | I51.a: consumption.mode, escapes, idiom, kind, kind_family, sources, sources.class, sources.count, sources.required, sources.required_min, sources.role, stages.forms, stages.ops; extra site record at idioms.cpp:285 |
| I52 | FAIL | I52.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I53 | FAIL | I53.a: consumption.mode, escapes, kind, kind_family, sources, sources.class, sources.count, sources.required, sources.required_min, sources.role, stages.forms, stages.ops; extra site record at idioms.cpp:295 |
| I54 | FAIL | I54.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I55 | FAIL | I55.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I56 | FAIL | I56.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role; I56.b: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I57 | FAIL | I57.a: early_exit, escapes, idiom, kind, mutation, nest_depth, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I58 | FAIL | I58.a: early_exit, escapes, idiom, kind, mutation, nest_depth, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I59 | FAIL | I59.a: early_exit, escapes, idiom, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I60 | FAIL | I60.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I61 | FAIL | I61.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I62 | FAIL | I62.a: consumption.mode, escapes, sources, sources.class; I62.b: early_exit, escapes, idiom, kind, mutation, retraversal_group, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role; I62.c: early_exit, escapes, idiom, kind, mutation, retraversal_group, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I63 | FAIL | I63.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I64 | FAIL | I64.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I65 | FAIL | I65.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I66 | FAIL | I66.a: consumption.mode, escapes, kind, sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order, stages.forms, stages.ops |
| I67 | FAIL | I67.a: consumption.mode, escapes, sources, sources.class |
| I68 | FAIL | I68.a: early_exit, escapes, idiom, kind, mutation, retraversal_group, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role; I68.b: consumption.mode, early_exit, escapes, kind, kind_family, mutation, retraversal_group, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.mutation, sources.required.order, sources.required.passes, sources.required_min, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.role, stages.ops; extra site record at idioms.cpp:409 |
| I69 | FAIL | I69.a: consumption.mode, escape_kinds, escapes, sources, sources.class; extra site record at idioms.cpp:424 |
| I70 | FAIL | I70.a: early_exit, escapes, idiom, mutation, sources, sources.class, sources.count, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I71 | FAIL | I71.a: consumption.mode, escapes, sources, sources.class |
| I72 | FAIL | I72.a: consumption.mode, escapes, retraversal_group, sources, sources.class, sources.count, sources.required, sources.required.passes, sources.required_min, sources.role, stages.ops; I72.b: consumption.mode, escapes, retraversal_group, sources, sources.class, sources.count, sources.required, sources.required.passes, sources.required_min, sources.role, stages.ops |
| I73 | FAIL | I73.a: consumption.mode, escapes, sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order, stages.ops |
| I74 | FAIL | I74.a: consumption.into, consumption.mode, early_exit, escapes, mutation, sources, sources.class, sources.count, sources.required, sources.required_min, sources.role |
| I75 | FAIL | I75.a: escapes, execution, sources, sources.class, sources.count, sources.required, sources.required.access, sources.required.passes, sources.required.size, sources.required_min, sources.required_min.size, sources.role |
| I77 | FAIL | I77.a: consumption.mode, escapes, idiom, kind, kind_family, sources, sources.class, sources.required, sources.required.size, sources.required_min, sources.required_min.size, stages.ops; extra site record at idioms.cpp:459; extra site record at idioms.cpp:459; extra site record at idioms.cpp:459 |
| I78 | FAIL | I78.a: consumption.mode, escapes, kind, kind_family, sources, sources.class, sources.required, sources.required.passes, sources.required.size, sources.required_min, sources.required_min.size, stages.forms, stages.ops; extra site record at idioms.cpp:465 |
| I79 | FAIL | I79.a: escapes, sources, sources.class, sources.count, sources.required, sources.required_min, sources.role, stages.forms, stages.ops |
| I80 | FAIL | I80.a: no record at idioms.cpp:475 |
| I81 | FAIL | I81.a: consumption.mode, escapes, kind, sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order, stages.forms, stages.ops |
| I83 | pass |  |
| I85 | FAIL | record on NOSITE line idioms.cpp:493 |
| I86 | FAIL | record on NOSITE line idioms.cpp:497 |
| I87 | FAIL | I87.a: consumption.mode, escapes, sources, sources.class |
| I88 | FAIL | I88.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I89 | FAIL | I89.a: no record at idioms.cpp:514 |
| I90 | FAIL | I90.a: consumption.mode, escapes, sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I91 | FAIL | I91.a: early_exit, escapes, idiom, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I92 | FAIL | I92.a: consumption.mode, escapes, sources, sources.class |
| I93 | FAIL | I93.a: early_exit, escapes, idiom, kind, mutation, sources, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I94 | FAIL | I94.a: context.generic, early_exit, escapes, idiom, kind, mutation, sources, sources.declared, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role; I94.i: no record at idioms.cpp:550 |
| I95 | FAIL | I95.a: consumption.mode, context.generic, escapes, sources, sources.declared, sources.required, sources.required.access, stages.ops; extra site record at idioms.cpp:555 |
| I96 | FAIL | I96.a: context.generic, escapes, sources, sources.declared |
| I97 | FAIL | I97.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I98 | FAIL | I98.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I99 | FAIL | I99.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I100 | FAIL | I100.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I101 | FAIL | I101.a: consumption.mode, escapes, mutation, sources, sources.class, sources.required, sources.required.mutation, sources.required_min, sources.required_min.mutation, sources.role, stages.forms, stages.ops |
| I102 | FAIL | I102.a: consumption.mode, escapes, mutation, sources, sources.class, sources.required, sources.required.mutation, sources.required.passes, sources.required_min, sources.required_min.mutation, sources.required_min.passes, sources.role, stages.forms, stages.ops; extra site record at idioms.cpp:568 |
| I103 | FAIL | I103.a: consumption.mode, early_exit, escapes, kind, sources, sources.class, sources.required, sources.required.access, sources.required.order, sources.required.size, sources.required_min, sources.required_min.order, sources.required_min.size, stages.forms, stages.ops |
| I104 | FAIL | I104.a: consumption.mode, escapes, sources, sources.class |
| I105 | FAIL | I105.a: consumption.mode, escapes, sources, sources.class; I105.b: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.count, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I106 | FAIL | I106.a: escapes, sources, sources.class |
| I107 | FAIL | I107.a: escapes, sources, sources.class |
| I109 | FAIL | I109.a: early_exit, escapes, idiom, kind, mutation, retraversal_group, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role; I109.b: early_exit, escapes, idiom, kind, mutation, retraversal_group, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I110 | FAIL | I110.a: consumption.mode, escapes, sources, sources.class |

### Records on unmarked lines (34)

Not counted against an idiom unless `--strict-unmarked` is given; `attributed_idiom` is the nearest preceding `idiom_<ID>_` definition.

- `idioms.cpp:330` col 5 kind unknown (idiom I57)
- `idioms.cpp:338` col 5 kind unknown (idiom I58)
- `idioms.cpp:146` col 24 kind call (idiom I27)
- `idioms.cpp:163` col 47 kind call (idiom I30)
- `idioms.cpp:163` col 101 kind call (idiom I30)
- `idioms.cpp:173` col 31 kind call (idiom I32)
- `idioms.cpp:173` col 54 kind call (idiom I32)
- `idioms.cpp:180` col 28 kind pipeline (idiom I33)
- `idioms.cpp:185` col 31 kind call (idiom I34)
- `idioms.cpp:185` col 54 kind call (idiom I34)
- `idioms.cpp:203` col 28 kind call (idiom I38)
- `idioms.cpp:203` col 83 kind call (idiom I38)
- `idioms.cpp:209` col 25 kind access (idiom I39)
- `idioms.cpp:210` col 24 kind call (idiom I39)
- `idioms.cpp:215` col 28 kind call (idiom I40)
- `idioms.cpp:226` col 32 kind call (idiom I42)
- `idioms.cpp:299` col 30 kind access (idiom I54)
- `idioms.cpp:302` col 10 kind access (idiom I54)
- `idioms.cpp:303` col 10 kind access (idiom I54)
- `idioms.cpp:314` col 21 kind access (idiom I55)
- `idioms.cpp:327` col 24 kind access (idiom I57)
- `idioms.cpp:335` col 24 kind access (idiom I58)
- `idioms.cpp:345` col 14 kind access (idiom I59)
- `idioms.cpp:354` col 9 kind access (idiom I60)
- `idioms.cpp:362` col 20 kind access (idiom I61)
- `idioms.cpp:376` col 21 kind access (idiom I63)
- `idioms.cpp:413` col 6 kind access (idiom I68)
- `idioms.cpp:430` col 20 kind access (idiom I70)
- `idioms.cpp:463` col 9 kind access (idiom I78)
- `idioms.cpp:463` col 30 kind access (idiom I78)
- `idioms.cpp:464` col 23 kind access (idiom I78)
- `idioms.cpp:474` col 28 kind call (idiom I80)
- `idioms.cpp:479` col 28 kind call (idiom I81)
- `idioms.cpp:480` col 24 kind call (idiom I81)

## Level P1 cpp-frontend-p1 0.1.0, level P1: language `cpp`

- Generated by `analyzers/common/compare.py conformance` against `spec/conformance/expected.jsonl` (schema.md section 8).
- Idioms passed: **2 / 105** (1.9%).
- Expected records: 114 (113 site, 1 instantiation); traps: 3.
- Found on their SITE line: 113; missing: 1; extra records on SITE lines: 0; records on NOSITE lines: 2; HELPER-SITE records ignored: 2; records on unmarked lines: 2.

### Per-field agreement (over matched records)

Agreement (present) = agree / records where the field is present (`unknown` counts as a category of its own, so it lowers this figure). Agreement (known) excludes `unknown` values. Unknown and absent shares are over all matched records where the expected record defines the field.

| Field | n | agree | disagree | unknown | absent | agreement (present) | agreement (known) | unknown share | absent share |
|---|---|---|---|---|---|---|---|---|---|
| `record_type` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `kind_family` | 108 | 108 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `kind` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `stages.ops` | 113 | 112 | 1 | 0 | 0 | 99.1% | 99.1% | 0.0% | 0.0% |
| `stages.forms` | 113 | 112 | 1 | 0 | 0 | 99.1% | 99.1% | 0.0% | 0.0% |
| `uses` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources` | 113 | 1 | 112 | 0 | 0 | 0.9% | 0.9% | 0.0% | 0.0% |
| `sources.count` | 113 | 107 | 6 | 0 | 0 | 94.7% | 94.7% | 0.0% | 0.0% |
| `sources.role` | 129 | 127 | 0 | 0 | 2 | 100.0% | 100.0% | 0.0% | 1.6% |
| `sources.class` | 129 | 4 | 0 | 123 | 2 | 3.1% | 100.0% | 95.3% | 1.6% |
| `sources.required` | 129 | 95 | 20 | 12 | 2 | 74.8% | 82.6% | 9.3% | 1.6% |
| `sources.required.passes` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.direction` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.access` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.size` | 127 | 124 | 3 | 0 | 0 | 97.6% | 97.6% | 0.0% | 0.0% |
| `sources.required.position` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.stability` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.mutation` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.element` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.order` | 127 | 96 | 19 | 12 | 0 | 75.6% | 83.5% | 9.4% | 0.0% |
| `sources.required_min` | 129 | 92 | 23 | 12 | 2 | 72.4% | 80.0% | 9.3% | 1.6% |
| `sources.required_min.passes` | 127 | 126 | 1 | 0 | 0 | 99.2% | 99.2% | 0.0% | 0.0% |
| `sources.required_min.direction` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.access` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.size` | 127 | 123 | 4 | 0 | 0 | 96.9% | 96.9% | 0.0% | 0.0% |
| `sources.required_min.position` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.stability` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.mutation` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.element` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.order` | 127 | 95 | 20 | 12 | 0 | 74.8% | 82.6% | 9.4% | 0.0% |
| `consumption.mode` | 113 | 110 | 3 | 0 | 0 | 97.3% | 97.3% | 0.0% | 0.0% |
| `consumption.into` | 113 | 101 | 1 | 11 | 0 | 89.4% | 99.0% | 9.7% | 0.0% |
| `early_exit` | 113 | 107 | 6 | 0 | 0 | 94.7% | 94.7% | 0.0% | 0.0% |
| `mutation` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `execution` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `escapes` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `escape_kinds` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `idiom` | 113 | 112 | 1 | 0 | 0 | 99.1% | 99.1% | 0.0% | 0.0% |
| `nest_depth` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `joint` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `retraversal_group` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.code_role` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.macro` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.vendored` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.generated` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.inner_required` | 1 | 1 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.text_op` | 2 | 2 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.declared` | 3 | 0 | 3 | 0 | 0 | 0.0% | 0.0% | 0.0% | 0.0% |
| `context.generic` | 3 | 0 | 3 | 0 | 0 | 0.0% | 0.0% | 0.0% | 0.0% |
| `context.header` | 1 | 1 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |

### Idioms

| Idiom | Result | Failing fields / reasons |
|---|---|---|
| I01 | FAIL | I01.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I02 | FAIL | I02.a: sources, sources.class |
| I03 | FAIL | I03.a: sources, sources.class |
| I04 | FAIL | I04.a: sources, sources.class |
| I05 | FAIL | I05.a: sources, sources.class |
| I06 | FAIL | I06.a: sources, sources.class, sources.count; I06.b: sources, sources.class |
| I07 | FAIL | I07.a: sources, sources.class |
| I08 | FAIL | I08.a: sources, sources.class, sources.count |
| I09 | FAIL | I09.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I10 | FAIL | I10.a: sources, sources.class |
| I11 | FAIL | I11.a: sources, sources.class |
| I12 | FAIL | I12.a: sources, sources.class, sources.required_min, sources.required_min.order |
| I13 | FAIL | I13.a: consumption.into, sources, sources.class |
| I14 | FAIL | I14.a: early_exit, sources, sources.class, sources.count |
| I15 | FAIL | I15.a: early_exit, sources, sources.class, sources.count; I15.b: sources, sources.class |
| I16 | FAIL | I16.a: sources, sources.class |
| I17 | FAIL | I17.a: sources, sources.class |
| I18 | FAIL | I18.a: consumption.into, sources, sources.class |
| I19 | FAIL | I19.a: sources, sources.class |
| I20 | FAIL | I20.a: sources, sources.class |
| I21 | FAIL | I21.a: sources, sources.class |
| I22 | FAIL | I22.a: sources, sources.class |
| I23 | FAIL | I23.a: sources, sources.class |
| I24 | FAIL | I24.a: sources, sources.class |
| I25 | FAIL | I25.a: sources, sources.class |
| I26 | FAIL | I26.a: sources, sources.class |
| I27 | FAIL | I27.a: consumption.into, early_exit, sources, sources.class, sources.required, sources.required.size, sources.required_min, sources.required_min.size |
| I28 | FAIL | I28.a: sources, sources.class |
| I29 | FAIL | I29.a: sources, sources.class |
| I30 | FAIL | I30.a: consumption.into, sources, sources.class |
| I31 | FAIL | I31.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I32 | FAIL | I32.a: consumption.into, sources, sources.class; I32.b: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I33 | FAIL | I33.a: consumption.into, sources, sources.class |
| I34 | FAIL | I34.a: consumption.into, sources, sources.class; I34.b: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I35 | FAIL | I35.a: consumption.into, sources, sources.class |
| I36 | FAIL | I36.a: sources, sources.class |
| I38 | FAIL | I38.a: consumption.into, sources, sources.class |
| I39 | FAIL | I39.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I40 | FAIL | I40.a: sources, sources.class |
| I41 | FAIL | I41.a: sources, sources.class |
| I42 | FAIL | I42.a: sources, sources.class |
| I43 | FAIL | I43.a: sources, sources.class |
| I44 | FAIL | I44.a: sources, sources.class |
| I45 | FAIL | I45.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I46 | FAIL | I46.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I47 | FAIL | I47.a: sources, sources.class |
| I48 | FAIL | I48.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I49 | FAIL | I49.a: sources, sources.class |
| I50 | FAIL | I50.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I51 | FAIL | I51.a: sources, sources.class |
| I52 | FAIL | I52.a: sources, sources.class |
| I53 | FAIL | I53.a: sources, sources.class |
| I54 | FAIL | I54.a: sources, sources.class |
| I55 | FAIL | I55.a: sources, sources.class |
| I56 | FAIL | I56.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order; I56.b: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I57 | FAIL | I57.a: early_exit, sources, sources.class, sources.required, sources.required.order, sources.required.size, sources.required_min, sources.required_min.order, sources.required_min.size |
| I58 | FAIL | I58.a: early_exit, sources, sources.class, sources.required, sources.required.order, sources.required.size, sources.required_min, sources.required_min.order, sources.required_min.size |
| I59 | FAIL | I59.a: sources, sources.class |
| I60 | FAIL | I60.a: sources, sources.class |
| I61 | FAIL | I61.a: sources, sources.class |
| I62 | FAIL | I62.a: sources, sources.class; I62.b: sources, sources.class; I62.c: sources, sources.class |
| I63 | FAIL | I63.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I64 | FAIL | I64.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I65 | FAIL | I65.a: idiom, sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I66 | FAIL | I66.a: sources, sources.class |
| I67 | FAIL | I67.a: sources, sources.class |
| I68 | FAIL | I68.a: sources, sources.class; I68.b: sources, sources.class, sources.required_min, sources.required_min.passes |
| I69 | FAIL | I69.a: sources, sources.class |
| I70 | FAIL | I70.a: sources, sources.class |
| I71 | FAIL | I71.a: sources, sources.class |
| I72 | FAIL | I72.a: consumption.mode, sources, sources.class, sources.count, sources.required, sources.required_min, sources.role; I72.b: consumption.mode, sources, sources.class, sources.count, sources.required, sources.required_min, sources.role |
| I73 | FAIL | I73.a: sources, sources.class |
| I74 | FAIL | I74.a: consumption.into, consumption.mode, early_exit, sources, sources.class |
| I75 | FAIL | I75.a: sources, sources.class, sources.required_min, sources.required_min.size |
| I77 | FAIL | I77.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I78 | FAIL | I78.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I79 | FAIL | I79.a: sources, sources.class, stages.forms, stages.ops |
| I80 | FAIL | I80.a: consumption.into, sources, sources.class |
| I81 | FAIL | I81.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I83 | pass |  |
| I85 | FAIL | record on NOSITE line idioms.cpp:493 |
| I86 | FAIL | record on NOSITE line idioms.cpp:497 |
| I87 | FAIL | I87.a: sources, sources.class |
| I88 | FAIL | I88.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I89 | FAIL | I89.a: consumption.into, sources, sources.class |
| I90 | FAIL | I90.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I91 | FAIL | I91.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I92 | FAIL | I92.a: sources, sources.class |
| I93 | pass |  |
| I94 | FAIL | I94.a: context.generic, sources, sources.declared, sources.required, sources.required.order, sources.required_min, sources.required_min.order; I94.i: no record at idioms.cpp:550 |
| I95 | FAIL | I95.a: context.generic, sources, sources.declared |
| I96 | FAIL | I96.a: context.generic, sources, sources.declared |
| I97 | FAIL | I97.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I98 | FAIL | I98.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I99 | FAIL | I99.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I100 | FAIL | I100.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I101 | FAIL | I101.a: sources, sources.class |
| I102 | FAIL | I102.a: sources, sources.class |
| I103 | FAIL | I103.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I104 | FAIL | I104.a: sources, sources.class |
| I105 | FAIL | I105.a: sources, sources.class; I105.b: sources, sources.class |
| I106 | FAIL | I106.a: sources, sources.class |
| I107 | FAIL | I107.a: sources, sources.class |
| I109 | FAIL | I109.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order; I109.b: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I110 | FAIL | I110.a: sources, sources.class |

### Records on unmarked lines (2)

Not counted against an idiom unless `--strict-unmarked` is given; `attributed_idiom` is the nearest preceding `idiom_<ID>_` definition.

- `idioms.cpp:327` col 24 kind access (idiom I57)
- `idioms.cpp:335` col 24 kind access (idiom I58)

## Level P2 cpp-frontend-p2 0.1.0, level P2: language `cpp`

- Generated by `analyzers/common/compare.py conformance` against `spec/conformance/expected.jsonl` (schema.md section 8).
- Idioms passed: **86 / 105** (81.9%).
- Expected records: 114 (113 site, 1 instantiation); traps: 3.
- Found on their SITE line: 113; missing: 1; extra records on SITE lines: 0; records on NOSITE lines: 0; HELPER-SITE records ignored: 2; records on unmarked lines: 2.

### Per-field agreement (over matched records)

Agreement (present) = agree / records where the field is present (`unknown` counts as a category of its own, so it lowers this figure). Agreement (known) excludes `unknown` values. Unknown and absent shares are over all matched records where the expected record defines the field.

| Field | n | agree | disagree | unknown | absent | agreement (present) | agreement (known) | unknown share | absent share |
|---|---|---|---|---|---|---|---|---|---|
| `record_type` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `kind_family` | 108 | 108 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `kind` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `stages.ops` | 113 | 112 | 1 | 0 | 0 | 99.1% | 99.1% | 0.0% | 0.0% |
| `stages.forms` | 113 | 112 | 1 | 0 | 0 | 99.1% | 99.1% | 0.0% | 0.0% |
| `uses` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources` | 113 | 99 | 14 | 0 | 0 | 87.6% | 87.6% | 0.0% | 0.0% |
| `sources.count` | 113 | 111 | 2 | 0 | 0 | 98.2% | 98.2% | 0.0% | 0.0% |
| `sources.role` | 129 | 127 | 0 | 0 | 2 | 100.0% | 100.0% | 0.0% | 1.6% |
| `sources.class` | 129 | 125 | 0 | 2 | 2 | 98.4% | 100.0% | 1.6% | 1.6% |
| `sources.required` | 129 | 118 | 6 | 3 | 2 | 92.9% | 95.2% | 2.3% | 1.6% |
| `sources.required.passes` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.direction` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.access` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.size` | 127 | 125 | 2 | 0 | 0 | 98.4% | 98.4% | 0.0% | 0.0% |
| `sources.required.position` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.stability` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.mutation` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.element` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.order` | 127 | 120 | 4 | 3 | 0 | 94.5% | 96.8% | 2.4% | 0.0% |
| `sources.required_min` | 129 | 115 | 9 | 3 | 2 | 90.6% | 92.7% | 2.3% | 1.6% |
| `sources.required_min.passes` | 127 | 126 | 1 | 0 | 0 | 99.2% | 99.2% | 0.0% | 0.0% |
| `sources.required_min.direction` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.access` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.size` | 127 | 124 | 3 | 0 | 0 | 97.6% | 97.6% | 0.0% | 0.0% |
| `sources.required_min.position` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.stability` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.mutation` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.element` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.order` | 127 | 119 | 5 | 3 | 0 | 93.7% | 96.0% | 2.4% | 0.0% |
| `consumption.mode` | 113 | 110 | 3 | 0 | 0 | 97.3% | 97.3% | 0.0% | 0.0% |
| `consumption.into` | 113 | 112 | 1 | 0 | 0 | 99.1% | 99.1% | 0.0% | 0.0% |
| `early_exit` | 113 | 108 | 5 | 0 | 0 | 95.6% | 95.6% | 0.0% | 0.0% |
| `mutation` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `execution` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `escapes` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `escape_kinds` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `idiom` | 113 | 112 | 1 | 0 | 0 | 99.1% | 99.1% | 0.0% | 0.0% |
| `nest_depth` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `joint` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `retraversal_group` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.code_role` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.macro` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.vendored` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.generated` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.inner_required` | 1 | 1 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.text_op` | 2 | 2 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.declared` | 3 | 3 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.generic` | 3 | 3 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.header` | 1 | 1 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |

### Idioms

| Idiom | Result | Failing fields / reasons |
|---|---|---|
| I01 | pass |  |
| I02 | pass |  |
| I03 | pass |  |
| I04 | pass |  |
| I05 | pass |  |
| I06 | pass |  |
| I07 | pass |  |
| I08 | pass |  |
| I09 | pass |  |
| I10 | pass |  |
| I11 | pass |  |
| I12 | FAIL | I12.a: sources, sources.required_min, sources.required_min.order |
| I13 | pass |  |
| I14 | FAIL | I14.a: early_exit |
| I15 | FAIL | I15.a: early_exit |
| I16 | pass |  |
| I17 | pass |  |
| I18 | pass |  |
| I19 | pass |  |
| I20 | pass |  |
| I21 | pass |  |
| I22 | pass |  |
| I23 | pass |  |
| I24 | pass |  |
| I25 | pass |  |
| I26 | pass |  |
| I27 | pass |  |
| I28 | pass |  |
| I29 | pass |  |
| I30 | pass |  |
| I31 | FAIL | I31.a: sources, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I32 | FAIL | I32.b: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I33 | pass |  |
| I34 | FAIL | I34.b: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I35 | pass |  |
| I36 | pass |  |
| I38 | pass |  |
| I39 | pass |  |
| I40 | pass |  |
| I41 | pass |  |
| I42 | pass |  |
| I43 | pass |  |
| I44 | pass |  |
| I45 | pass |  |
| I46 | pass |  |
| I47 | pass |  |
| I48 | pass |  |
| I49 | pass |  |
| I50 | pass |  |
| I51 | pass |  |
| I52 | pass |  |
| I53 | pass |  |
| I54 | pass |  |
| I55 | pass |  |
| I56 | FAIL | I56.a: sources, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I57 | FAIL | I57.a: early_exit, sources, sources.required, sources.required.size, sources.required_min, sources.required_min.size |
| I58 | FAIL | I58.a: early_exit, sources, sources.required, sources.required.size, sources.required_min, sources.required_min.size |
| I59 | pass |  |
| I60 | pass |  |
| I61 | pass |  |
| I62 | pass |  |
| I63 | pass |  |
| I64 | pass |  |
| I65 | FAIL | I65.a: idiom |
| I66 | pass |  |
| I67 | pass |  |
| I68 | FAIL | I68.b: sources, sources.required_min, sources.required_min.passes |
| I69 | pass |  |
| I70 | pass |  |
| I71 | pass |  |
| I72 | FAIL | I72.a: consumption.mode, sources, sources.class, sources.count, sources.required, sources.required_min, sources.role; I72.b: consumption.mode, sources, sources.class, sources.count, sources.required, sources.required_min, sources.role |
| I73 | pass |  |
| I74 | FAIL | I74.a: consumption.into, consumption.mode, early_exit |
| I75 | FAIL | I75.a: sources, sources.required_min, sources.required_min.size |
| I77 | pass |  |
| I78 | pass |  |
| I79 | FAIL | I79.a: stages.forms, stages.ops |
| I80 | pass |  |
| I81 | FAIL | I81.a: sources, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I83 | pass |  |
| I85 | pass |  |
| I86 | pass |  |
| I87 | pass |  |
| I88 | pass |  |
| I89 | pass |  |
| I90 | pass |  |
| I91 | pass |  |
| I92 | pass |  |
| I93 | pass |  |
| I94 | FAIL | I94.i: no record at idioms.cpp:550 |
| I95 | pass |  |
| I96 | pass |  |
| I97 | pass |  |
| I98 | pass |  |
| I99 | pass |  |
| I100 | pass |  |
| I101 | pass |  |
| I102 | pass |  |
| I103 | FAIL | I103.a: sources, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I104 | pass |  |
| I105 | pass |  |
| I106 | pass |  |
| I107 | pass |  |
| I109 | FAIL | I109.a: sources, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I110 | pass |  |

### Records on unmarked lines (2)

Not counted against an idiom unless `--strict-unmarked` is given; `attributed_idiom` is the nearest preceding `idiom_<ID>_` definition.

- `idioms.cpp:327` col 24 kind access (idiom I57)
- `idioms.cpp:335` col 24 kind access (idiom I58)

## Level P3 cpp-frontend-p3 0.1.0, level P3: language `cpp`

- Generated by `analyzers/common/compare.py conformance` against `spec/conformance/expected.jsonl` (schema.md section 8).
- Idioms passed: **86 / 105** (81.9%).
- Expected records: 114 (113 site, 1 instantiation); traps: 3.
- Found on their SITE line: 113; missing: 1; extra records on SITE lines: 0; records on NOSITE lines: 0; HELPER-SITE records ignored: 2; records on unmarked lines: 2.

### Per-field agreement (over matched records)

Agreement (present) = agree / records where the field is present (`unknown` counts as a category of its own, so it lowers this figure). Agreement (known) excludes `unknown` values. Unknown and absent shares are over all matched records where the expected record defines the field.

| Field | n | agree | disagree | unknown | absent | agreement (present) | agreement (known) | unknown share | absent share |
|---|---|---|---|---|---|---|---|---|---|
| `record_type` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `kind_family` | 108 | 108 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `kind` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `stages.ops` | 113 | 112 | 1 | 0 | 0 | 99.1% | 99.1% | 0.0% | 0.0% |
| `stages.forms` | 113 | 112 | 1 | 0 | 0 | 99.1% | 99.1% | 0.0% | 0.0% |
| `uses` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources` | 113 | 99 | 14 | 0 | 0 | 87.6% | 87.6% | 0.0% | 0.0% |
| `sources.count` | 113 | 111 | 2 | 0 | 0 | 98.2% | 98.2% | 0.0% | 0.0% |
| `sources.role` | 129 | 127 | 0 | 0 | 2 | 100.0% | 100.0% | 0.0% | 1.6% |
| `sources.class` | 129 | 125 | 0 | 2 | 2 | 98.4% | 100.0% | 1.6% | 1.6% |
| `sources.required` | 129 | 118 | 6 | 3 | 2 | 92.9% | 95.2% | 2.3% | 1.6% |
| `sources.required.passes` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.direction` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.access` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.size` | 127 | 125 | 2 | 0 | 0 | 98.4% | 98.4% | 0.0% | 0.0% |
| `sources.required.position` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.stability` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.mutation` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.element` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.order` | 127 | 120 | 4 | 3 | 0 | 94.5% | 96.8% | 2.4% | 0.0% |
| `sources.required_min` | 129 | 115 | 9 | 3 | 2 | 90.6% | 92.7% | 2.3% | 1.6% |
| `sources.required_min.passes` | 127 | 126 | 1 | 0 | 0 | 99.2% | 99.2% | 0.0% | 0.0% |
| `sources.required_min.direction` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.access` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.size` | 127 | 124 | 3 | 0 | 0 | 97.6% | 97.6% | 0.0% | 0.0% |
| `sources.required_min.position` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.stability` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.mutation` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.element` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.order` | 127 | 119 | 5 | 3 | 0 | 93.7% | 96.0% | 2.4% | 0.0% |
| `consumption.mode` | 113 | 110 | 3 | 0 | 0 | 97.3% | 97.3% | 0.0% | 0.0% |
| `consumption.into` | 113 | 112 | 1 | 0 | 0 | 99.1% | 99.1% | 0.0% | 0.0% |
| `early_exit` | 113 | 108 | 5 | 0 | 0 | 95.6% | 95.6% | 0.0% | 0.0% |
| `mutation` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `execution` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `escapes` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `escape_kinds` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `idiom` | 113 | 112 | 1 | 0 | 0 | 99.1% | 99.1% | 0.0% | 0.0% |
| `nest_depth` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `joint` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `retraversal_group` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.code_role` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.macro` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.vendored` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.generated` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.inner_required` | 1 | 1 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.text_op` | 2 | 2 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.declared` | 3 | 3 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.generic` | 3 | 3 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.header` | 1 | 1 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |

### Idioms

| Idiom | Result | Failing fields / reasons |
|---|---|---|
| I01 | pass |  |
| I02 | pass |  |
| I03 | pass |  |
| I04 | pass |  |
| I05 | pass |  |
| I06 | pass |  |
| I07 | pass |  |
| I08 | pass |  |
| I09 | pass |  |
| I10 | pass |  |
| I11 | pass |  |
| I12 | FAIL | I12.a: sources, sources.required_min, sources.required_min.order |
| I13 | pass |  |
| I14 | FAIL | I14.a: early_exit |
| I15 | FAIL | I15.a: early_exit |
| I16 | pass |  |
| I17 | pass |  |
| I18 | pass |  |
| I19 | pass |  |
| I20 | pass |  |
| I21 | pass |  |
| I22 | pass |  |
| I23 | pass |  |
| I24 | pass |  |
| I25 | pass |  |
| I26 | pass |  |
| I27 | pass |  |
| I28 | pass |  |
| I29 | pass |  |
| I30 | pass |  |
| I31 | FAIL | I31.a: sources, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I32 | FAIL | I32.b: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I33 | pass |  |
| I34 | FAIL | I34.b: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I35 | pass |  |
| I36 | pass |  |
| I38 | pass |  |
| I39 | pass |  |
| I40 | pass |  |
| I41 | pass |  |
| I42 | pass |  |
| I43 | pass |  |
| I44 | pass |  |
| I45 | pass |  |
| I46 | pass |  |
| I47 | pass |  |
| I48 | pass |  |
| I49 | pass |  |
| I50 | pass |  |
| I51 | pass |  |
| I52 | pass |  |
| I53 | pass |  |
| I54 | pass |  |
| I55 | pass |  |
| I56 | FAIL | I56.a: sources, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I57 | FAIL | I57.a: early_exit, sources, sources.required, sources.required.size, sources.required_min, sources.required_min.size |
| I58 | FAIL | I58.a: early_exit, sources, sources.required, sources.required.size, sources.required_min, sources.required_min.size |
| I59 | pass |  |
| I60 | pass |  |
| I61 | pass |  |
| I62 | pass |  |
| I63 | pass |  |
| I64 | pass |  |
| I65 | FAIL | I65.a: idiom |
| I66 | pass |  |
| I67 | pass |  |
| I68 | FAIL | I68.b: sources, sources.required_min, sources.required_min.passes |
| I69 | pass |  |
| I70 | pass |  |
| I71 | pass |  |
| I72 | FAIL | I72.a: consumption.mode, sources, sources.class, sources.count, sources.required, sources.required_min, sources.role; I72.b: consumption.mode, sources, sources.class, sources.count, sources.required, sources.required_min, sources.role |
| I73 | pass |  |
| I74 | FAIL | I74.a: consumption.into, consumption.mode, early_exit |
| I75 | FAIL | I75.a: sources, sources.required_min, sources.required_min.size |
| I77 | pass |  |
| I78 | pass |  |
| I79 | FAIL | I79.a: stages.forms, stages.ops |
| I80 | pass |  |
| I81 | FAIL | I81.a: sources, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I83 | pass |  |
| I85 | pass |  |
| I86 | pass |  |
| I87 | pass |  |
| I88 | pass |  |
| I89 | pass |  |
| I90 | pass |  |
| I91 | pass |  |
| I92 | pass |  |
| I93 | pass |  |
| I94 | FAIL | I94.i: no record at idioms.cpp:550 |
| I95 | pass |  |
| I96 | pass |  |
| I97 | pass |  |
| I98 | pass |  |
| I99 | pass |  |
| I100 | pass |  |
| I101 | pass |  |
| I102 | pass |  |
| I103 | FAIL | I103.a: sources, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I104 | pass |  |
| I105 | pass |  |
| I106 | pass |  |
| I107 | pass |  |
| I109 | FAIL | I109.a: sources, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I110 | pass |  |

### Records on unmarked lines (2)

Not counted against an idiom unless `--strict-unmarked` is given; `attributed_idiom` is the nearest preceding `idiom_<ID>_` definition.

- `idioms.cpp:327` col 24 kind access (idiom I57)
- `idioms.cpp:335` col 24 kind access (idiom I58)

## Level F cpp-frontend-f 0.1.0, level F: language `cpp`

- Generated by `analyzers/common/compare.py conformance` against `spec/conformance/expected.jsonl` (schema.md section 8).
- Idioms passed: **86 / 105** (81.9%).
- Expected records: 114 (113 site, 1 instantiation); traps: 3.
- Found on their SITE line: 114; missing: 0; extra records on SITE lines: 1; records on NOSITE lines: 0; HELPER-SITE records ignored: 2; records on unmarked lines: 2.

### Per-field agreement (over matched records)

Agreement (present) = agree / records where the field is present (`unknown` counts as a category of its own, so it lowers this figure). Agreement (known) excludes `unknown` values. Unknown and absent shares are over all matched records where the expected record defines the field.

| Field | n | agree | disagree | unknown | absent | agreement (present) | agreement (known) | unknown share | absent share |
|---|---|---|---|---|---|---|---|---|---|
| `record_type` | 114 | 114 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `kind_family` | 108 | 108 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `kind` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `stages.ops` | 113 | 112 | 1 | 0 | 0 | 99.1% | 99.1% | 0.0% | 0.0% |
| `stages.forms` | 113 | 112 | 1 | 0 | 0 | 99.1% | 99.1% | 0.0% | 0.0% |
| `uses` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources` | 114 | 100 | 14 | 0 | 0 | 87.7% | 87.7% | 0.0% | 0.0% |
| `sources.count` | 113 | 111 | 2 | 0 | 0 | 98.2% | 98.2% | 0.0% | 0.0% |
| `sources.role` | 129 | 127 | 0 | 0 | 2 | 100.0% | 100.0% | 0.0% | 1.6% |
| `sources.class` | 130 | 126 | 0 | 2 | 2 | 98.4% | 100.0% | 1.5% | 1.5% |
| `sources.required` | 129 | 118 | 6 | 3 | 2 | 92.9% | 95.2% | 2.3% | 1.6% |
| `sources.required.passes` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.direction` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.access` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.size` | 127 | 125 | 2 | 0 | 0 | 98.4% | 98.4% | 0.0% | 0.0% |
| `sources.required.position` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.stability` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.mutation` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.element` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.order` | 127 | 120 | 4 | 3 | 0 | 94.5% | 96.8% | 2.4% | 0.0% |
| `sources.required_min` | 129 | 115 | 9 | 3 | 2 | 90.6% | 92.7% | 2.3% | 1.6% |
| `sources.required_min.passes` | 127 | 126 | 1 | 0 | 0 | 99.2% | 99.2% | 0.0% | 0.0% |
| `sources.required_min.direction` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.access` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.size` | 127 | 124 | 3 | 0 | 0 | 97.6% | 97.6% | 0.0% | 0.0% |
| `sources.required_min.position` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.stability` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.mutation` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.element` | 127 | 127 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.order` | 127 | 119 | 5 | 3 | 0 | 93.7% | 96.0% | 2.4% | 0.0% |
| `consumption.mode` | 113 | 110 | 3 | 0 | 0 | 97.3% | 97.3% | 0.0% | 0.0% |
| `consumption.into` | 113 | 112 | 1 | 0 | 0 | 99.1% | 99.1% | 0.0% | 0.0% |
| `early_exit` | 113 | 108 | 5 | 0 | 0 | 95.6% | 95.6% | 0.0% | 0.0% |
| `mutation` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `execution` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `escapes` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `escape_kinds` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `idiom` | 113 | 112 | 1 | 0 | 0 | 99.1% | 99.1% | 0.0% | 0.0% |
| `nest_depth` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `joint` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `retraversal_group` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.code_role` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.macro` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.vendored` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.generated` | 113 | 113 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.inner_required` | 1 | 1 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.text_op` | 2 | 2 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.declared` | 3 | 3 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.generic` | 3 | 3 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.header` | 1 | 1 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |

### Idioms

| Idiom | Result | Failing fields / reasons |
|---|---|---|
| I01 | pass |  |
| I02 | pass |  |
| I03 | pass |  |
| I04 | pass |  |
| I05 | pass |  |
| I06 | pass |  |
| I07 | pass |  |
| I08 | pass |  |
| I09 | pass |  |
| I10 | pass |  |
| I11 | pass |  |
| I12 | FAIL | I12.a: sources, sources.required_min, sources.required_min.order |
| I13 | pass |  |
| I14 | FAIL | I14.a: early_exit |
| I15 | FAIL | I15.a: early_exit |
| I16 | pass |  |
| I17 | pass |  |
| I18 | pass |  |
| I19 | pass |  |
| I20 | pass |  |
| I21 | pass |  |
| I22 | pass |  |
| I23 | pass |  |
| I24 | pass |  |
| I25 | pass |  |
| I26 | pass |  |
| I27 | pass |  |
| I28 | pass |  |
| I29 | pass |  |
| I30 | pass |  |
| I31 | FAIL | I31.a: sources, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I32 | FAIL | I32.b: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I33 | pass |  |
| I34 | FAIL | I34.b: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I35 | pass |  |
| I36 | pass |  |
| I38 | pass |  |
| I39 | pass |  |
| I40 | pass |  |
| I41 | pass |  |
| I42 | pass |  |
| I43 | pass |  |
| I44 | FAIL | extra instantiation record at idioms.cpp:244 |
| I45 | pass |  |
| I46 | pass |  |
| I47 | pass |  |
| I48 | pass |  |
| I49 | pass |  |
| I50 | pass |  |
| I51 | pass |  |
| I52 | pass |  |
| I53 | pass |  |
| I54 | pass |  |
| I55 | pass |  |
| I56 | FAIL | I56.a: sources, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I57 | FAIL | I57.a: early_exit, sources, sources.required, sources.required.size, sources.required_min, sources.required_min.size |
| I58 | FAIL | I58.a: early_exit, sources, sources.required, sources.required.size, sources.required_min, sources.required_min.size |
| I59 | pass |  |
| I60 | pass |  |
| I61 | pass |  |
| I62 | pass |  |
| I63 | pass |  |
| I64 | pass |  |
| I65 | FAIL | I65.a: idiom |
| I66 | pass |  |
| I67 | pass |  |
| I68 | FAIL | I68.b: sources, sources.required_min, sources.required_min.passes |
| I69 | pass |  |
| I70 | pass |  |
| I71 | pass |  |
| I72 | FAIL | I72.a: consumption.mode, sources, sources.class, sources.count, sources.required, sources.required_min, sources.role; I72.b: consumption.mode, sources, sources.class, sources.count, sources.required, sources.required_min, sources.role |
| I73 | pass |  |
| I74 | FAIL | I74.a: consumption.into, consumption.mode, early_exit |
| I75 | FAIL | I75.a: sources, sources.required_min, sources.required_min.size |
| I77 | pass |  |
| I78 | pass |  |
| I79 | FAIL | I79.a: stages.forms, stages.ops |
| I80 | pass |  |
| I81 | FAIL | I81.a: sources, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I83 | pass |  |
| I85 | pass |  |
| I86 | pass |  |
| I87 | pass |  |
| I88 | pass |  |
| I89 | pass |  |
| I90 | pass |  |
| I91 | pass |  |
| I92 | pass |  |
| I93 | pass |  |
| I94 | pass |  |
| I95 | pass |  |
| I96 | pass |  |
| I97 | pass |  |
| I98 | pass |  |
| I99 | pass |  |
| I100 | pass |  |
| I101 | pass |  |
| I102 | pass |  |
| I103 | FAIL | I103.a: sources, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I104 | pass |  |
| I105 | pass |  |
| I106 | pass |  |
| I107 | pass |  |
| I109 | FAIL | I109.a: sources, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I110 | pass |  |

### Records on unmarked lines (2)

Not counted against an idiom unless `--strict-unmarked` is given; `attributed_idiom` is the nearest preceding `idiom_<ID>_` definition.

- `idioms.cpp:327` col 24 kind access (idiom I57)
- `idioms.cpp:335` col 24 kind access (idiom I58)

