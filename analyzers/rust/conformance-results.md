# Conformance results, Rust (spec/conformance/rust/)

Produced by `analyzers/rust/run_conformance.sh` (every level through `analyze`, then
`analyzers/common/compare.py conformance --lang rust`; records also checked with
`validate.py`: 0 errors at every level). **Re-run against the spec-version-1 engine** after the
coordinator froze spec v1 (decision D-013; the engine team's oracle facts pass 201/201 across
C++ and Rust), with the front end's spec-v1 encodings (ir.md §15 boxes and adopted fields).
The pass counts are unchanged from the last pre-v1 run (P2, P3, F 95/96 each); the summary
and appendix below are from the v1 run. Earlier engine versions gave other numbers (80/96 at F
with the engine of 02:21), which is why D-014 runs the engine centrally.

## Summary per level

Detection recall = expected records found on their SITE line / expected records; detection
precision = found / (found + extra records on SITE lines + records on NOSITE lines). Records
on unmarked lines (size queries that the engine keeps as their own `access` sites, e.g.
`let rows = a.len() / cols`) are not counted against precision (A5 in
`analyzers/common/docs/validation.md`).

| Level | idioms passed | expected records found | missing | extra on SITE lines | records on NOSITE lines | detection recall | detection precision |
|---|---|---|---|---|---|---|---|
| P0 | 0/96 (0.0%) | 102/106 | 4 | 15 | 2 | 96.2% | 85.7% |
| P1 | 1/96 (1.0%) | 105/106 | 1 | 1 | 2 | 99.1% | 97.2% |
| P2 | 95/96 (99.0%) | 105/106 | 1 | 0 | 0 | 99.1% | 100.0% |
| P3 | 95/96 (99.0%) | 105/106 | 1 | 0 | 0 | 99.1% | 100.0% |
| F | 95/96 (99.0%) | 106/106 | 0 | 1 | 0 | 100.0% | 99.1% |


P0 is the shared lexical front end (`analyzers/common/p0`), run through the Rust wrapper.

## Per-field agreement and share of `unknown` (over matched records)

"agree" = agreement over present values (`unknown` counts against); "unknown" = share of
matched records whose value is `unknown`. Full per-field tables, including `required_min`
axes and `agreement (known)`, are in the appendix.

| Field | P0: agree / unknown | P1: agree / unknown | P2: agree / unknown | P3: agree / unknown | F: agree / unknown |
|---|---|---|---|---|---|
| `kind` | 56.8% / 29.5% | 96.9% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `stages.ops` | 79.4% / 2.9% | 92.4% / 3.8% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `stages.forms` | 82.4% / 2.0% | 94.3% / 1.9% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `sources.class` | 2.0% / 86.2% | 1.7% / 95.0% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `sources.role` | 67.6% / 25.9% | 99.1% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `sources.required` | 40.2% / 30.2% | 69.6% / 5.9% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `sources.required.passes` | 58.8% / 33.3% | 94.8% / 4.3% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `sources.required.direction` | 64.7% / 33.3% | 94.8% / 4.3% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `sources.required.access` | 61.8% / 33.3% | 93.9% / 4.3% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `sources.required.size` | 56.9% / 33.3% | 93.9% / 4.3% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `sources.required.position` | 61.8% / 33.3% | 95.7% / 4.3% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `sources.required.mutation` | 63.7% / 33.3% | 94.8% / 4.3% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `sources.required.element` | 65.7% / 33.3% | 94.8% / 4.3% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `sources.required.order` | 55.9% / 34.3% | 73.0% / 6.1% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `sources.required_min` | 43.1% / 30.2% | 70.4% / 5.9% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `consumption.mode` | 39.2% / 58.8% | 97.1% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `early_exit` | 63.7% / 33.3% | 95.2% / 3.8% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `mutation` | 61.8% / 33.3% | 94.3% / 4.8% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `escapes` | 1.0% / 99.0% | 99.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `idiom` | 68.6% / 28.4% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `context.code_role` | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `context.macro` | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `context.vendored` | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `context.generated` | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |
| `context.generic` | 0.0% / 0.0% | 0.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% | 100.0% / 0.0% |

## Every failure and its cause

Categories: **missing fact** (the front end does not supply a fact the level could supply),
**level limit** (the fact needs information reserved for a higher level, by contract),
**IR gap**, **table gap**, **engine issue**, **expected record** (suspected error in the
expected record, the corpus or the comparator).

### F — 95/96

| Idiom | Failing fields | Cause |
|---|---|---|
| I44 | extra `instantiation` record on line 221 | **Expected record / comparator** (`engine-issues.md` E4): the F front end correctly reports the instantiation of the helper `project_helper<I>` at its call on I44's SITE line; the expected records do not list it and the comparator maps instantiation records to lines by `instantiated_at`, without ignoring those of `HELPER-SITE` definitions. |

### P3 — 95/96

| Idiom | Failing fields | Cause |
|---|---|---|
| I94 | I94.i: no instantiation record | **Level limit**: instantiation records are F-only (R-CTX-GENERIC 4); P3 has no build in which to observe the call's concrete type arguments as the build sees them. |

### P2 — 95/96

| Idiom | Failing fields | Cause |
|---|---|---|
| I94 | I94.i: no instantiation record | **Level limit** (as P3). |

### P1 — 1/96

95 idioms fail; for every one the cause is a **level limit**: P1 has no type information
(`analyzers/README.md`: name or type resolution is not allowed), so every source's
`structure.class` (and provided vector) is `unknown`, which fails the expected multiset of
sources. Breakdown of the failing fields:

| Failing fields beyond `sources.class` | Idioms | What the missing type changes |
|---|---|---|
| none (class only) | 52: I02, I03, I04, I05, I06, I07, I08, I10, I11, I12, I14, I15, I16, I17, I19, I21, I22, I24, I26, I28, I29, I31, I36, I37, I41, I42, I43, I44, I47, I49, I51, I52, I53, I54, I55, I59, I60, I62, I66, I68, I69, I73, I79, I92, I101, I102, I103, I104, I105, I106, I107, I110 | — |
| `required.*` / `consumption.into` | 29: I01, I09, I18, I32, I33, I34, I35, I38, I39, I45, I46, I48, I50, I56, I57, I58, I63, I64, I67, I70, I77, I80, I88, I89, I90, I97, I98, I99, I109 | element kind (integer vs float, R-ORDER-2) and materialisation targets need types |
| other | 14: I13, I25, I27, I30, I72, I74, I78, I81, I84, I85, I86, I87, I91, I94 | traps I85 (`Option::map`) and I86 (`HashMap::get`) are excluded only with the receiver's type (R-EXCL-1/2); `max` on a scalar (I78, R-EXCL-7), array `map` (I84), `BTreeSet` intersection (I74), `str::find` (I72), `1..` ranges (I27, I30), `clone` of a typed local (I13), `extend_from_slice` (I25), `BufRead::lines` (I91), generic receiver (I94) all need the declared or inferred type |

### P0 — 0/96 (shared lexical front end)

All 96 fail: **missing facts at P0** in the shared front end (no receivers, bindings or
results: `escapes` unknown on 99 % of records, `consumption.mode` unknown on 59 %, `kind`
unknown on 30 %), and 4 sites missed, 15 extra records on SITE lines and 2 records on
NOSITE lines (the traps). These belong to `analyzers/common/p0`, not to this directory.

## Earlier failures fixed during this work (for the record)

With the engine of 02:21 the F front end passed 80/96; 13 failures were shared with the oracle
facts (expected-record generator bug B1, codebook conflict B2 between R-OP and R-REQ-MIN,
R-CANON-13 B3, R-ORDER-1 B5, R-PASS-2 B6, R-LOOP-4 B7 in `analyzers/common/codebook-issues.md`,
plus then-current engine regressions), and three were front-end-specific engine issues E1–E3
(`engine-issues.md`), all fixed in the engine of 02:30. Front-end defects found and fixed
through the corpus: `Some(i)` bindings (position arguments, absence tests), the second
induction variable of `lo < hi`, midpoint variables, `match` arm bindings, size queries already
encoded in a subscript's range (`v[1..v.len() - 1]`), closure parameters of `chunks`/`windows`,
element types of `flatten` over options, target kinds of the synthetic manifest, extraction
before analysis so that crates with errors still yield compiler facts.

## Appendix: comparator output per level

## rust-analyzer-ladder 1, level P0: language `rust`

- Generated by `analyzers/common/compare.py conformance` against `spec/conformance/expected.jsonl` (schema.md section 8).
- Idioms passed: **0 / 96** (0.0%).
- Expected records: 106 (105 site, 1 instantiation); traps: 2.
- Found on their SITE line: 102; missing: 4; extra records on SITE lines: 15; records on NOSITE lines: 2; HELPER-SITE records ignored: 2; records on unmarked lines: 23.

### Per-field agreement (over matched records)

Agreement (present) = agree / records where the field is present (`unknown` counts as a category of its own, so it lowers this figure). Agreement (known) excludes `unknown` values. Unknown and absent shares are over all matched records where the expected record defines the field.

| Field | n | agree | disagree | unknown | absent | agreement (present) | agreement (known) | unknown share | absent share |
|---|---|---|---|---|---|---|---|---|---|
| `record_type` | 102 | 102 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `kind_family` | 98 | 88 | 10 | 0 | 0 | 89.8% | 89.8% | 0.0% | 0.0% |
| `kind` | 95 | 54 | 13 | 28 | 0 | 56.8% | 80.6% | 29.5% | 0.0% |
| `stages.ops` | 102 | 81 | 18 | 3 | 0 | 79.4% | 81.8% | 2.9% | 0.0% |
| `stages.forms` | 102 | 84 | 16 | 2 | 0 | 82.4% | 84.0% | 2.0% | 0.0% |
| `uses` | 102 | 101 | 1 | 0 | 0 | 99.0% | 99.0% | 0.0% | 0.0% |
| `sources` | 102 | 0 | 102 | 0 | 0 | 0.0% | 0.0% | 0.0% | 0.0% |
| `sources.count` | 102 | 89 | 13 | 0 | 0 | 87.3% | 87.3% | 0.0% | 0.0% |
| `sources.role` | 116 | 69 | 3 | 30 | 14 | 67.6% | 95.8% | 25.9% | 12.1% |
| `sources.class` | 116 | 2 | 0 | 100 | 14 | 2.0% | 100.0% | 86.2% | 12.1% |
| `sources.required` | 116 | 41 | 26 | 35 | 14 | 40.2% | 61.2% | 30.2% | 12.1% |
| `sources.required.passes` | 102 | 60 | 8 | 34 | 0 | 58.8% | 88.2% | 33.3% | 0.0% |
| `sources.required.direction` | 102 | 66 | 2 | 34 | 0 | 64.7% | 97.1% | 33.3% | 0.0% |
| `sources.required.access` | 102 | 63 | 5 | 34 | 0 | 61.8% | 92.6% | 33.3% | 0.0% |
| `sources.required.size` | 102 | 58 | 10 | 34 | 0 | 56.9% | 85.3% | 33.3% | 0.0% |
| `sources.required.position` | 102 | 63 | 5 | 34 | 0 | 61.8% | 92.6% | 33.3% | 0.0% |
| `sources.required.stability` | 102 | 68 | 0 | 34 | 0 | 66.7% | 100.0% | 33.3% | 0.0% |
| `sources.required.mutation` | 102 | 65 | 3 | 34 | 0 | 63.7% | 95.6% | 33.3% | 0.0% |
| `sources.required.element` | 102 | 67 | 1 | 34 | 0 | 65.7% | 98.5% | 33.3% | 0.0% |
| `sources.required.order` | 102 | 57 | 10 | 35 | 0 | 55.9% | 85.1% | 34.3% | 0.0% |
| `sources.required_min` | 116 | 44 | 23 | 35 | 14 | 43.1% | 65.7% | 30.2% | 12.1% |
| `sources.required_min.passes` | 102 | 61 | 7 | 34 | 0 | 59.8% | 89.7% | 33.3% | 0.0% |
| `sources.required_min.direction` | 102 | 68 | 0 | 34 | 0 | 66.7% | 100.0% | 33.3% | 0.0% |
| `sources.required_min.access` | 102 | 68 | 0 | 34 | 0 | 66.7% | 100.0% | 33.3% | 0.0% |
| `sources.required_min.size` | 102 | 60 | 8 | 34 | 0 | 58.8% | 88.2% | 33.3% | 0.0% |
| `sources.required_min.position` | 102 | 63 | 5 | 34 | 0 | 61.8% | 92.6% | 33.3% | 0.0% |
| `sources.required_min.stability` | 102 | 68 | 0 | 34 | 0 | 66.7% | 100.0% | 33.3% | 0.0% |
| `sources.required_min.mutation` | 102 | 65 | 3 | 34 | 0 | 63.7% | 95.6% | 33.3% | 0.0% |
| `sources.required_min.element` | 102 | 67 | 1 | 34 | 0 | 65.7% | 98.5% | 33.3% | 0.0% |
| `sources.required_min.order` | 102 | 57 | 10 | 35 | 0 | 55.9% | 85.1% | 34.3% | 0.0% |
| `consumption.mode` | 102 | 40 | 2 | 60 | 0 | 39.2% | 95.2% | 58.8% | 0.0% |
| `consumption.into` | 102 | 88 | 14 | 0 | 0 | 86.3% | 86.3% | 0.0% | 0.0% |
| `early_exit` | 102 | 65 | 3 | 34 | 0 | 63.7% | 95.6% | 33.3% | 0.0% |
| `mutation` | 102 | 63 | 5 | 34 | 0 | 61.8% | 92.6% | 33.3% | 0.0% |
| `execution` | 102 | 102 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `escapes` | 102 | 1 | 0 | 101 | 0 | 1.0% | 100.0% | 99.0% | 0.0% |
| `escape_kinds` | 102 | 98 | 4 | 0 | 0 | 96.1% | 96.1% | 0.0% | 0.0% |
| `idiom` | 102 | 70 | 3 | 29 | 0 | 68.6% | 95.9% | 28.4% | 0.0% |
| `nest_depth` | 102 | 100 | 2 | 0 | 0 | 98.0% | 98.0% | 0.0% | 0.0% |
| `joint` | 102 | 101 | 1 | 0 | 0 | 99.0% | 99.0% | 0.0% | 0.0% |
| `retraversal_group` | 102 | 94 | 8 | 0 | 0 | 92.2% | 92.2% | 0.0% | 0.0% |
| `context.code_role` | 102 | 102 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.macro` | 102 | 102 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.vendored` | 102 | 102 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.generated` | 102 | 102 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.inner_required` | 2 | 1 | 1 | 0 | 0 | 50.0% | 50.0% | 0.0% | 0.0% |
| `context.text_op` | 2 | 0 | 0 | 0 | 2 | n/a | n/a | 0.0% | 100.0% |
| `sources.declared` | 1 | 0 | 1 | 0 | 0 | 0.0% | 0.0% | 0.0% | 0.0% |
| `context.generic` | 1 | 0 | 1 | 0 | 0 | 0.0% | 0.0% | 0.0% | 0.0% |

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
| I08 | FAIL | I08.a: consumption.mode, escapes, sources, sources.class |
| I09 | FAIL | I09.a: consumption.mode, escapes, sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I10 | FAIL | I10.a: consumption.mode, escapes, sources, sources.class |
| I11 | FAIL | I11.a: escapes, sources, sources.class |
| I12 | FAIL | I12.a: escapes, sources, sources.class |
| I13 | FAIL | I13.a: consumption.into, consumption.mode, escapes, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.mutation, sources.required.passes, sources.required.size, sources.required_min, sources.required_min.mutation, sources.required_min.passes, sources.role, stages.forms |
| I14 | FAIL | I14.a: consumption.mode, escapes, sources, sources.class |
| I15 | FAIL | I15.a: consumption.mode, escapes, sources, sources.class, sources.required, sources.required.position, sources.required_min, sources.required_min.passes, sources.required_min.position; I15.b: escapes, sources, sources.class, sources.required, sources.required.passes, sources.required.position, sources.required_min, sources.required_min.passes, sources.required_min.position |
| I16 | FAIL | I16.a: escapes, sources, sources.class |
| I17 | FAIL | I17.a: consumption.mode, escapes, kind, kind_family, sources, sources.class, stages.forms, stages.ops; extra site record at idioms.rs:90 |
| I18 | FAIL | I18.a: consumption.into, consumption.mode, escapes, sources, sources.class |
| I19 | FAIL | I19.a: escapes, sources, sources.class |
| I21 | FAIL | I21.a: escapes, sources, sources.class |
| I22 | FAIL | I22.a: escapes, sources, sources.class |
| I24 | FAIL | I24.a: escapes, sources, sources.class |
| I25 | FAIL | I25.a: escapes, kind, kind_family, sources, sources.class, sources.count, sources.required, sources.required_min, sources.role |
| I26 | FAIL | I26.a: consumption.mode, escapes, sources, sources.class, sources.count, sources.required, sources.required_min, sources.role |
| I27 | FAIL | I27.a: consumption.into, consumption.mode, early_exit, escapes, sources, sources.class, sources.count, sources.required, sources.required_min, sources.role |
| I28 | FAIL | I28.a: consumption.mode, escapes, kind, kind_family, sources, sources.class, sources.count, sources.required, sources.required.size, sources.required_min, sources.role, stages.forms, stages.ops; extra site record at idioms.rs:130 |
| I29 | FAIL | I29.a: consumption.mode, escapes, kind, kind_family, sources, sources.class, sources.required, sources.required.size, sources.required_min, sources.required_min.size, stages.forms, stages.ops; extra site record at idioms.rs:138 |
| I30 | FAIL | I30.a: consumption.into, consumption.mode, escapes, sources, sources.class, sources.required, sources.required.size, sources.required_min, sources.required_min.size |
| I31 | FAIL | I31.a: consumption.mode, escapes, sources, sources.class |
| I32 | FAIL | I32.a: consumption.into, consumption.mode, escapes, sources, sources.class; I32.b: no record at idioms.rs:154 |
| I33 | FAIL | I33.a: consumption.into, consumption.mode, escapes, sources, sources.class; extra site record at idioms.rs:159; extra site record at idioms.rs:159 |
| I34 | FAIL | I34.a: consumption.into, consumption.mode, escapes, sources, sources.class, sources.required, sources.required.passes; I34.b: no record at idioms.rs:164 |
| I35 | FAIL | I35.a: consumption.into, consumption.mode, escapes, sources, sources.class |
| I36 | FAIL | I36.a: consumption.mode, escapes, sources, sources.class |
| I37 | FAIL | I37.a: consumption.mode, escapes, kind, kind_family, sources, sources.class, sources.count, sources.required, sources.required.size, sources.required_min, sources.required_min.size, sources.role, stages.forms, stages.ops; extra site record at idioms.rs:178 |
| I38 | FAIL | I38.a: consumption.into, consumption.mode, escapes, sources, sources.class |
| I39 | FAIL | I39.a: consumption.mode, escapes, kind, sources, sources.class, sources.required, sources.required.passes, sources.required.size, sources.required_min, sources.required_min.size, uses |
| I41 | FAIL | I41.a: consumption.mode, escapes, kind, kind_family, sources, sources.class, stages.forms, stages.ops; extra site record at idioms.rs:197 |
| I42 | FAIL | I42.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role, stages.forms, stages.ops |
| I43 | FAIL | I43.a: consumption.mode, escape_kinds, escapes, sources, sources.class |
| I44 | FAIL | I44.a: consumption.mode, escape_kinds, escapes, sources, sources.class |
| I45 | FAIL | I45.a: consumption.mode, escapes, sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I46 | FAIL | I46.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I47 | FAIL | I47.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I48 | FAIL | I48.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I49 | FAIL | I49.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.count, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I50 | FAIL | I50.a: consumption.mode, escapes, idiom, kind, kind_family, sources, sources.class, sources.required, sources.required.order, sources.required.size, sources.required_min, sources.required_min.order, sources.required_min.size, stages.forms, stages.ops; extra site record at idioms.rs:263 |
| I51 | FAIL | I51.a: consumption.mode, escapes, idiom, kind, kind_family, mutation, sources, sources.class, sources.count, sources.required, sources.required_min, sources.role, stages.forms, stages.ops; extra site record at idioms.rs:270 |
| I52 | FAIL | I52.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I53 | FAIL | I53.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.count, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I54 | FAIL | I54.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I55 | FAIL | I55.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I56 | FAIL | I56.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role; I56.b: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I57 | FAIL | I57.a: early_exit, escapes, idiom, kind, mutation, nest_depth, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I58 | FAIL | I58.a: early_exit, escapes, idiom, kind, mutation, nest_depth, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I59 | FAIL | I59.a: early_exit, escapes, idiom, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I60 | FAIL | I60.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I62 | FAIL | I62.a: consumption.mode, escapes, sources, sources.class; I62.b: early_exit, escapes, idiom, kind, mutation, retraversal_group, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role; I62.c: early_exit, escapes, idiom, kind, mutation, retraversal_group, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I63 | FAIL | I63.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I64 | FAIL | I64.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I66 | FAIL | I66.a: consumption.mode, escapes, sources, sources.class, sources.required, sources.required.access, sources.required.order, sources.required.size, sources.required_min, sources.required_min.order, sources.required_min.size, stages.forms, stages.ops |
| I67 | FAIL | I67.a: consumption.mode, escapes, sources, sources.class, sources.required, sources.required.access |
| I68 | FAIL | I68.a: early_exit, escapes, idiom, kind, mutation, retraversal_group, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role; I68.b: consumption.mode, early_exit, escapes, kind, kind_family, mutation, retraversal_group, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.mutation, sources.required.order, sources.required.passes, sources.required_min, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.role, stages.ops; extra site record at idioms.rs:420 |
| I69 | FAIL | I69.a: consumption.mode, escape_kinds, escapes, sources, sources.class; extra site record at idioms.rs:435 |
| I70 | FAIL | I70.a: consumption.into, consumption.mode, escapes, sources, sources.class, sources.required, sources.required.element, sources.required_min, sources.required_min.element |
| I72 | FAIL | I72.a: consumption.mode, context.text_op, early_exit, escapes, mutation, retraversal_group, sources, sources.class, sources.count, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role, stages.forms, stages.ops; I72.b: consumption.mode, context.text_op, early_exit, escapes, mutation, retraversal_group, sources, sources.class, sources.count, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role, stages.forms, stages.ops |
| I73 | FAIL | I73.a: consumption.mode, escapes, sources, sources.class |
| I74 | FAIL | I74.a: consumption.into, consumption.mode, early_exit, escapes, joint, kind, mutation, sources, sources.class, sources.count, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role, stages.forms, stages.ops |
| I77 | FAIL | I77.a: consumption.mode, escapes, idiom, kind, kind_family, sources, sources.class, sources.required, sources.required.access, sources.required.size, sources.required_min, sources.required_min.size, stages.ops; extra site record at idioms.rs:458; extra site record at idioms.rs:458 |
| I78 | FAIL | I78.a: consumption.mode, early_exit, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I79 | FAIL | I79.a: consumption.mode, escapes, mutation, sources, sources.class, sources.count, sources.required, sources.required.order, sources.required.size, sources.required_min, sources.required_min.order, sources.required_min.size, sources.role, stages.forms, stages.ops; extra site record at idioms.rs:471 |
| I80 | FAIL | I80.a: consumption.into, consumption.mode, escapes, sources, sources.class |
| I81 | FAIL | I81.a: consumption.mode, escapes, sources, sources.class, sources.inner_required, sources.required, sources.required.order, sources.required_min, sources.required_min.order, stages.ops |
| I84 | FAIL | I84.a: consumption.into, consumption.mode, early_exit, escapes, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, stages.ops |
| I85 | FAIL | record on NOSITE line idioms.rs:489 |
| I86 | FAIL | record on NOSITE line idioms.rs:493 |
| I87 | FAIL | I87.a: consumption.mode, escapes, kind, sources, sources.class, stages.forms, stages.ops |
| I88 | FAIL | I88.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I89 | FAIL | I89.a: consumption.into, consumption.mode, escapes, sources, sources.class |
| I90 | FAIL | I90.a: consumption.mode, escapes, sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I91 | FAIL | I91.a: consumption.mode, escapes, sources, sources.class, stages.forms, stages.ops |
| I92 | FAIL | I92.a: consumption.mode, escapes, sources, sources.class |
| I93 | FAIL | I93.a: early_exit, escapes, idiom, kind, mutation, sources, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I94 | FAIL | I94.a: context.generic, early_exit, escapes, idiom, kind, mutation, sources, sources.declared, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role; I94.i: no record at idioms.rs:548 |
| I97 | FAIL | I97.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I98 | FAIL | I98.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I99 | FAIL | I99.a: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I101 | FAIL | I101.a: consumption.mode, escapes, mutation, sources, sources.class, sources.required, sources.required.mutation, sources.required_min, sources.required_min.mutation, sources.role, stages.forms, stages.ops |
| I102 | FAIL | I102.a: no record at idioms.rs:556 |
| I103 | FAIL | I103.a: consumption.mode, early_exit, escapes, sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order, stages.forms, stages.ops |
| I104 | FAIL | I104.a: consumption.mode, escapes, sources, sources.class |
| I105 | FAIL | I105.a: consumption.mode, escapes, sources, sources.class; extra site record at idioms.rs:568; I105.b: early_exit, escapes, idiom, kind, mutation, sources, sources.class, sources.count, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I106 | FAIL | I106.a: consumption.mode, escapes, sources, sources.class |
| I107 | FAIL | I107.a: escapes, sources, sources.class |
| I109 | FAIL | I109.a: early_exit, escapes, idiom, kind, mutation, retraversal_group, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role; I109.b: early_exit, escapes, idiom, kind, mutation, retraversal_group, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role |
| I110 | FAIL | I110.a: consumption.mode, escapes, sources, sources.class |

### Records on unmarked lines (23)

Not counted against an idiom unless `--strict-unmarked` is given; `attributed_idiom` is the nearest preceding `idiom_<ID>_` definition.

- `idioms.rs:334` col 9 kind unknown (idiom I57)
- `idioms.rs:345` col 9 kind unknown (idiom I58)
- `idioms.rs:190` col 23 kind access (idiom I39)
- `idioms.rs:191` col 20 kind call (idiom I39)
- `idioms.rs:204` col 26 kind call (idiom I42)
- `idioms.rs:271` col 13 kind access (idiom I51)
- `idioms.rs:276` col 32 kind access (idiom I52)
- `idioms.rs:289` col 13 kind access (idiom I53)
- `idioms.rs:294` col 34 kind access (idiom I54)
- `idioms.rs:297` col 13 kind access (idiom I54)
- `idioms.rs:300` col 13 kind access (idiom I54)
- `idioms.rs:313` col 14 kind access (idiom I55)
- `idioms.rs:331` col 18 kind access (idiom I57)
- `idioms.rs:342` col 18 kind access (idiom I58)
- `idioms.rs:356` col 15 kind access (idiom I59)
- `idioms.rs:368` col 15 kind access (idiom I60)
- `idioms.rs:391` col 15 kind access (idiom I63)
- `idioms.rs:424` col 10 kind access (idiom I68)
- `idioms.rs:455` col 10 kind access (idiom I77)
- `idioms.rs:463` col 10 kind access (idiom I78)
- `idioms.rs:464` col 17 kind access (idiom I78)
- `idioms.rs:466` col 20 kind pipeline (idiom I78)
- `idioms.rs:615` col 50 kind access (idiom I97)

## rust-analyzer-ladder 0.1.0, level P1: language `rust`

- Generated by `analyzers/common/compare.py conformance` against `spec/conformance/expected.jsonl` (schema.md section 8).
- Idioms passed: **1 / 96** (1.0%).
- Expected records: 106 (105 site, 1 instantiation); traps: 2.
- Found on their SITE line: 105; missing: 1; extra records on SITE lines: 1; records on NOSITE lines: 2; HELPER-SITE records ignored: 2; records on unmarked lines: 2.

### Per-field agreement (over matched records)

Agreement (present) = agree / records where the field is present (`unknown` counts as a category of its own, so it lowers this figure). Agreement (known) excludes `unknown` values. Unknown and absent shares are over all matched records where the expected record defines the field.

| Field | n | agree | disagree | unknown | absent | agreement (present) | agreement (known) | unknown share | absent share |
|---|---|---|---|---|---|---|---|---|---|
| `record_type` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `kind_family` | 101 | 100 | 1 | 0 | 0 | 99.0% | 99.0% | 0.0% | 0.0% |
| `kind` | 98 | 95 | 3 | 0 | 0 | 96.9% | 96.9% | 0.0% | 0.0% |
| `stages.ops` | 105 | 97 | 4 | 4 | 0 | 92.4% | 96.0% | 3.8% | 0.0% |
| `stages.forms` | 105 | 99 | 4 | 2 | 0 | 94.3% | 96.1% | 1.9% | 0.0% |
| `uses` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources` | 105 | 1 | 104 | 0 | 0 | 1.0% | 1.0% | 0.0% | 0.0% |
| `sources.count` | 105 | 101 | 4 | 0 | 0 | 96.2% | 96.2% | 0.0% | 0.0% |
| `sources.role` | 119 | 114 | 1 | 0 | 4 | 99.1% | 99.1% | 0.0% | 3.4% |
| `sources.class` | 119 | 2 | 0 | 113 | 4 | 1.7% | 100.0% | 95.0% | 3.4% |
| `sources.required` | 119 | 80 | 28 | 7 | 4 | 69.6% | 74.1% | 5.9% | 3.4% |
| `sources.required.passes` | 115 | 109 | 1 | 5 | 0 | 94.8% | 99.1% | 4.3% | 0.0% |
| `sources.required.direction` | 115 | 109 | 1 | 5 | 0 | 94.8% | 99.1% | 4.3% | 0.0% |
| `sources.required.access` | 115 | 108 | 2 | 5 | 0 | 93.9% | 98.2% | 4.3% | 0.0% |
| `sources.required.size` | 115 | 108 | 2 | 5 | 0 | 93.9% | 98.2% | 4.3% | 0.0% |
| `sources.required.position` | 115 | 110 | 0 | 5 | 0 | 95.7% | 100.0% | 4.3% | 0.0% |
| `sources.required.stability` | 115 | 110 | 0 | 5 | 0 | 95.7% | 100.0% | 4.3% | 0.0% |
| `sources.required.mutation` | 115 | 109 | 1 | 5 | 0 | 94.8% | 99.1% | 4.3% | 0.0% |
| `sources.required.element` | 115 | 109 | 1 | 5 | 0 | 94.8% | 99.1% | 4.3% | 0.0% |
| `sources.required.order` | 115 | 84 | 24 | 7 | 0 | 73.0% | 77.8% | 6.1% | 0.0% |
| `sources.required_min` | 119 | 81 | 27 | 7 | 4 | 70.4% | 75.0% | 5.9% | 3.4% |
| `sources.required_min.passes` | 115 | 109 | 1 | 5 | 0 | 94.8% | 99.1% | 4.3% | 0.0% |
| `sources.required_min.direction` | 115 | 110 | 0 | 5 | 0 | 95.7% | 100.0% | 4.3% | 0.0% |
| `sources.required_min.access` | 115 | 110 | 0 | 5 | 0 | 95.7% | 100.0% | 4.3% | 0.0% |
| `sources.required_min.size` | 115 | 109 | 1 | 5 | 0 | 94.8% | 99.1% | 4.3% | 0.0% |
| `sources.required_min.position` | 115 | 110 | 0 | 5 | 0 | 95.7% | 100.0% | 4.3% | 0.0% |
| `sources.required_min.stability` | 115 | 110 | 0 | 5 | 0 | 95.7% | 100.0% | 4.3% | 0.0% |
| `sources.required_min.mutation` | 115 | 109 | 1 | 5 | 0 | 94.8% | 99.1% | 4.3% | 0.0% |
| `sources.required_min.element` | 115 | 109 | 1 | 5 | 0 | 94.8% | 99.1% | 4.3% | 0.0% |
| `sources.required_min.order` | 115 | 84 | 24 | 7 | 0 | 73.0% | 77.8% | 6.1% | 0.0% |
| `consumption.mode` | 105 | 102 | 3 | 0 | 0 | 97.1% | 97.1% | 0.0% | 0.0% |
| `consumption.into` | 105 | 91 | 2 | 12 | 0 | 86.7% | 97.8% | 11.4% | 0.0% |
| `early_exit` | 105 | 100 | 1 | 4 | 0 | 95.2% | 99.0% | 3.8% | 0.0% |
| `mutation` | 105 | 99 | 1 | 5 | 0 | 94.3% | 99.0% | 4.8% | 0.0% |
| `execution` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `escapes` | 105 | 104 | 1 | 0 | 0 | 99.0% | 99.0% | 0.0% | 0.0% |
| `escape_kinds` | 105 | 104 | 1 | 0 | 0 | 99.0% | 99.0% | 0.0% | 0.0% |
| `idiom` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `nest_depth` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `joint` | 105 | 104 | 1 | 0 | 0 | 99.0% | 99.0% | 0.0% | 0.0% |
| `retraversal_group` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.code_role` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.macro` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.vendored` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.generated` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.inner_required` | 2 | 1 | 1 | 0 | 0 | 50.0% | 50.0% | 0.0% | 0.0% |
| `context.text_op` | 2 | 0 | 0 | 0 | 2 | n/a | n/a | 0.0% | 100.0% |
| `sources.declared` | 1 | 0 | 1 | 0 | 0 | 0.0% | 0.0% | 0.0% | 0.0% |
| `context.generic` | 1 | 0 | 1 | 0 | 0 | 0.0% | 0.0% | 0.0% | 0.0% |

### Idioms

| Idiom | Result | Failing fields / reasons |
|---|---|---|
| I01 | FAIL | I01.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I02 | FAIL | I02.a: sources, sources.class |
| I03 | FAIL | I03.a: sources, sources.class |
| I04 | FAIL | I04.a: sources, sources.class |
| I05 | FAIL | I05.a: sources, sources.class |
| I06 | FAIL | I06.a: sources, sources.class; I06.b: sources, sources.class |
| I07 | FAIL | I07.a: sources, sources.class |
| I08 | FAIL | I08.a: sources, sources.class |
| I09 | FAIL | I09.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I10 | FAIL | I10.a: sources, sources.class |
| I11 | FAIL | I11.a: sources, sources.class |
| I12 | FAIL | I12.a: sources, sources.class |
| I13 | FAIL | I13.a: consumption.into, consumption.mode, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.mutation, sources.required.passes, sources.required.size, sources.required_min, sources.required_min.mutation, sources.required_min.passes, sources.role, stages.forms |
| I14 | FAIL | I14.a: sources, sources.class |
| I15 | FAIL | I15.a: sources, sources.class; I15.b: sources, sources.class |
| I16 | FAIL | I16.a: sources, sources.class |
| I17 | FAIL | I17.a: sources, sources.class |
| I18 | FAIL | I18.a: consumption.into, sources, sources.class |
| I19 | FAIL | I19.a: sources, sources.class |
| I21 | FAIL | I21.a: sources, sources.class |
| I22 | FAIL | I22.a: sources, sources.class |
| I24 | FAIL | I24.a: sources, sources.class |
| I25 | FAIL | I25.a: kind, kind_family, sources, sources.class, sources.count, sources.required, sources.required_min, sources.role |
| I26 | FAIL | I26.a: sources, sources.class |
| I27 | FAIL | I27.a: consumption.into, early_exit, sources, sources.class, sources.required, sources.required.size, sources.required_min, sources.required_min.size |
| I28 | FAIL | I28.a: sources, sources.class |
| I29 | FAIL | I29.a: sources, sources.class |
| I30 | FAIL | I30.a: consumption.into, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, stages.ops |
| I31 | FAIL | I31.a: sources, sources.class |
| I32 | FAIL | I32.a: consumption.into, sources, sources.class; I32.b: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I33 | FAIL | I33.a: consumption.into, sources, sources.class |
| I34 | FAIL | I34.a: consumption.into, sources, sources.class; I34.b: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I35 | FAIL | I35.a: consumption.into, sources, sources.class |
| I36 | FAIL | I36.a: sources, sources.class |
| I37 | FAIL | I37.a: sources, sources.class |
| I38 | FAIL | I38.a: consumption.into, sources, sources.class |
| I39 | FAIL | I39.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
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
| I57 | FAIL | I57.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I58 | FAIL | I58.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I59 | FAIL | I59.a: sources, sources.class |
| I60 | FAIL | I60.a: sources, sources.class |
| I62 | FAIL | I62.a: sources, sources.class; I62.b: sources, sources.class; I62.c: sources, sources.class |
| I63 | FAIL | I63.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I64 | FAIL | I64.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I66 | FAIL | I66.a: sources, sources.class |
| I67 | FAIL | I67.a: sources, sources.class, sources.required, sources.required.access |
| I68 | FAIL | I68.a: sources, sources.class; I68.b: sources, sources.class |
| I69 | FAIL | I69.a: sources, sources.class |
| I70 | FAIL | I70.a: consumption.into, sources, sources.class, sources.required, sources.required.element, sources.required_min, sources.required_min.element |
| I72 | FAIL | I72.a: context.text_op, early_exit, mutation, sources, sources.class, sources.count, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role, stages.forms, stages.ops; I72.b: context.text_op, early_exit, mutation, sources, sources.class, sources.count, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role, stages.forms, stages.ops |
| I73 | FAIL | I73.a: sources, sources.class |
| I74 | FAIL | I74.a: consumption.into, early_exit, joint, kind, mutation, sources, sources.class, sources.count, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, sources.role, stages.forms, stages.ops |
| I77 | FAIL | I77.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I78 | FAIL | I78.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order; extra site record at idioms.rs:467 |
| I79 | FAIL | I79.a: sources, sources.class |
| I80 | FAIL | I80.a: consumption.into, sources, sources.class |
| I81 | FAIL | I81.a: sources, sources.class, sources.inner_required, sources.required, sources.required.order, sources.required_min, sources.required_min.order, stages.ops |
| I84 | FAIL | I84.a: consumption.into, consumption.mode, early_exit, mutation, sources, sources.class, sources.required, sources.required.access, sources.required.direction, sources.required.element, sources.required.mutation, sources.required.order, sources.required.passes, sources.required.position, sources.required.size, sources.required.stability, sources.required_min, sources.required_min.access, sources.required_min.direction, sources.required_min.element, sources.required_min.mutation, sources.required_min.order, sources.required_min.passes, sources.required_min.position, sources.required_min.size, sources.required_min.stability, stages.ops |
| I85 | FAIL | record on NOSITE line idioms.rs:489 |
| I86 | FAIL | record on NOSITE line idioms.rs:493 |
| I87 | FAIL | I87.a: consumption.mode, escape_kinds, escapes, kind, sources, sources.class, stages.forms, stages.ops |
| I88 | FAIL | I88.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I89 | FAIL | I89.a: consumption.into, sources, sources.class |
| I90 | FAIL | I90.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I91 | FAIL | I91.a: sources, sources.class, stages.forms, stages.ops |
| I92 | FAIL | I92.a: sources, sources.class |
| I93 | pass |  |
| I94 | FAIL | I94.a: context.generic, sources, sources.declared, sources.required, sources.required.order, sources.required_min, sources.required_min.order; I94.i: no record at idioms.rs:548 |
| I97 | FAIL | I97.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I98 | FAIL | I98.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I99 | FAIL | I99.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I101 | FAIL | I101.a: sources, sources.class |
| I102 | FAIL | I102.a: sources, sources.class |
| I103 | FAIL | I103.a: sources, sources.class |
| I104 | FAIL | I104.a: sources, sources.class |
| I105 | FAIL | I105.a: sources, sources.class; I105.b: sources, sources.class |
| I106 | FAIL | I106.a: sources, sources.class |
| I107 | FAIL | I107.a: sources, sources.class |
| I109 | FAIL | I109.a: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order; I109.b: sources, sources.class, sources.required, sources.required.order, sources.required_min, sources.required_min.order |
| I110 | FAIL | I110.a: sources, sources.class |

### Records on unmarked lines (2)

Not counted against an idiom unless `--strict-unmarked` is given; `attributed_idiom` is the nearest preceding `idiom_<ID>_` definition.

- `idioms.rs:331` col 18 kind access (idiom I57)
- `idioms.rs:342` col 18 kind access (idiom I58)

## rust-analyzer-ladder 0.1.0, level P2: language `rust`

- Generated by `analyzers/common/compare.py conformance` against `spec/conformance/expected.jsonl` (schema.md section 8).
- Idioms passed: **95 / 96** (99.0%).
- Expected records: 106 (105 site, 1 instantiation); traps: 2.
- Found on their SITE line: 105; missing: 1; extra records on SITE lines: 0; records on NOSITE lines: 0; HELPER-SITE records ignored: 2; records on unmarked lines: 2.

### Per-field agreement (over matched records)

Agreement (present) = agree / records where the field is present (`unknown` counts as a category of its own, so it lowers this figure). Agreement (known) excludes `unknown` values. Unknown and absent shares are over all matched records where the expected record defines the field.

| Field | n | agree | disagree | unknown | absent | agreement (present) | agreement (known) | unknown share | absent share |
|---|---|---|---|---|---|---|---|---|---|
| `record_type` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `kind_family` | 101 | 101 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `kind` | 98 | 98 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `stages.ops` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `stages.forms` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `uses` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.count` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.role` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.class` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.passes` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.direction` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.access` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.size` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.position` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.stability` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.mutation` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.element` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.order` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.passes` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.direction` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.access` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.size` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.position` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.stability` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.mutation` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.element` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.order` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `consumption.mode` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `consumption.into` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `early_exit` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `mutation` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `execution` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `escapes` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `escape_kinds` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `idiom` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `nest_depth` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `joint` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `retraversal_group` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.code_role` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.macro` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.vendored` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.generated` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.inner_required` | 1 | 1 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.text_op` | 2 | 2 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.declared` | 1 | 1 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.generic` | 1 | 1 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |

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
| I12 | pass |  |
| I13 | pass |  |
| I14 | pass |  |
| I15 | pass |  |
| I16 | pass |  |
| I17 | pass |  |
| I18 | pass |  |
| I19 | pass |  |
| I21 | pass |  |
| I22 | pass |  |
| I24 | pass |  |
| I25 | pass |  |
| I26 | pass |  |
| I27 | pass |  |
| I28 | pass |  |
| I29 | pass |  |
| I30 | pass |  |
| I31 | pass |  |
| I32 | pass |  |
| I33 | pass |  |
| I34 | pass |  |
| I35 | pass |  |
| I36 | pass |  |
| I37 | pass |  |
| I38 | pass |  |
| I39 | pass |  |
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
| I56 | pass |  |
| I57 | pass |  |
| I58 | pass |  |
| I59 | pass |  |
| I60 | pass |  |
| I62 | pass |  |
| I63 | pass |  |
| I64 | pass |  |
| I66 | pass |  |
| I67 | pass |  |
| I68 | pass |  |
| I69 | pass |  |
| I70 | pass |  |
| I72 | pass |  |
| I73 | pass |  |
| I74 | pass |  |
| I77 | pass |  |
| I78 | pass |  |
| I79 | pass |  |
| I80 | pass |  |
| I81 | pass |  |
| I84 | pass |  |
| I85 | pass |  |
| I86 | pass |  |
| I87 | pass |  |
| I88 | pass |  |
| I89 | pass |  |
| I90 | pass |  |
| I91 | pass |  |
| I92 | pass |  |
| I93 | pass |  |
| I94 | FAIL | I94.i: no record at idioms.rs:548 |
| I97 | pass |  |
| I98 | pass |  |
| I99 | pass |  |
| I101 | pass |  |
| I102 | pass |  |
| I103 | pass |  |
| I104 | pass |  |
| I105 | pass |  |
| I106 | pass |  |
| I107 | pass |  |
| I109 | pass |  |
| I110 | pass |  |

### Records on unmarked lines (2)

Not counted against an idiom unless `--strict-unmarked` is given; `attributed_idiom` is the nearest preceding `idiom_<ID>_` definition.

- `idioms.rs:331` col 18 kind access (idiom I57)
- `idioms.rs:342` col 18 kind access (idiom I58)

## rust-analyzer-ladder 0.1.0, level P3: language `rust`

- Generated by `analyzers/common/compare.py conformance` against `spec/conformance/expected.jsonl` (schema.md section 8).
- Idioms passed: **95 / 96** (99.0%).
- Expected records: 106 (105 site, 1 instantiation); traps: 2.
- Found on their SITE line: 105; missing: 1; extra records on SITE lines: 0; records on NOSITE lines: 0; HELPER-SITE records ignored: 2; records on unmarked lines: 2.

### Per-field agreement (over matched records)

Agreement (present) = agree / records where the field is present (`unknown` counts as a category of its own, so it lowers this figure). Agreement (known) excludes `unknown` values. Unknown and absent shares are over all matched records where the expected record defines the field.

| Field | n | agree | disagree | unknown | absent | agreement (present) | agreement (known) | unknown share | absent share |
|---|---|---|---|---|---|---|---|---|---|
| `record_type` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `kind_family` | 101 | 101 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `kind` | 98 | 98 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `stages.ops` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `stages.forms` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `uses` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.count` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.role` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.class` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.passes` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.direction` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.access` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.size` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.position` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.stability` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.mutation` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.element` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.order` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.passes` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.direction` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.access` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.size` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.position` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.stability` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.mutation` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.element` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.order` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `consumption.mode` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `consumption.into` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `early_exit` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `mutation` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `execution` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `escapes` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `escape_kinds` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `idiom` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `nest_depth` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `joint` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `retraversal_group` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.code_role` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.macro` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.vendored` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.generated` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.inner_required` | 1 | 1 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.text_op` | 2 | 2 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.declared` | 1 | 1 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.generic` | 1 | 1 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |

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
| I12 | pass |  |
| I13 | pass |  |
| I14 | pass |  |
| I15 | pass |  |
| I16 | pass |  |
| I17 | pass |  |
| I18 | pass |  |
| I19 | pass |  |
| I21 | pass |  |
| I22 | pass |  |
| I24 | pass |  |
| I25 | pass |  |
| I26 | pass |  |
| I27 | pass |  |
| I28 | pass |  |
| I29 | pass |  |
| I30 | pass |  |
| I31 | pass |  |
| I32 | pass |  |
| I33 | pass |  |
| I34 | pass |  |
| I35 | pass |  |
| I36 | pass |  |
| I37 | pass |  |
| I38 | pass |  |
| I39 | pass |  |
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
| I56 | pass |  |
| I57 | pass |  |
| I58 | pass |  |
| I59 | pass |  |
| I60 | pass |  |
| I62 | pass |  |
| I63 | pass |  |
| I64 | pass |  |
| I66 | pass |  |
| I67 | pass |  |
| I68 | pass |  |
| I69 | pass |  |
| I70 | pass |  |
| I72 | pass |  |
| I73 | pass |  |
| I74 | pass |  |
| I77 | pass |  |
| I78 | pass |  |
| I79 | pass |  |
| I80 | pass |  |
| I81 | pass |  |
| I84 | pass |  |
| I85 | pass |  |
| I86 | pass |  |
| I87 | pass |  |
| I88 | pass |  |
| I89 | pass |  |
| I90 | pass |  |
| I91 | pass |  |
| I92 | pass |  |
| I93 | pass |  |
| I94 | FAIL | I94.i: no record at idioms.rs:548 |
| I97 | pass |  |
| I98 | pass |  |
| I99 | pass |  |
| I101 | pass |  |
| I102 | pass |  |
| I103 | pass |  |
| I104 | pass |  |
| I105 | pass |  |
| I106 | pass |  |
| I107 | pass |  |
| I109 | pass |  |
| I110 | pass |  |

### Records on unmarked lines (2)

Not counted against an idiom unless `--strict-unmarked` is given; `attributed_idiom` is the nearest preceding `idiom_<ID>_` definition.

- `idioms.rs:331` col 18 kind access (idiom I57)
- `idioms.rs:342` col 18 kind access (idiom I58)

## rust-analyzer-ladder 0.1.0, level F: language `rust`

- Generated by `analyzers/common/compare.py conformance` against `spec/conformance/expected.jsonl` (schema.md section 8).
- Idioms passed: **95 / 96** (99.0%).
- Expected records: 106 (105 site, 1 instantiation); traps: 2.
- Found on their SITE line: 106; missing: 0; extra records on SITE lines: 1; records on NOSITE lines: 0; HELPER-SITE records ignored: 2; records on unmarked lines: 2.

### Per-field agreement (over matched records)

Agreement (present) = agree / records where the field is present (`unknown` counts as a category of its own, so it lowers this figure). Agreement (known) excludes `unknown` values. Unknown and absent shares are over all matched records where the expected record defines the field.

| Field | n | agree | disagree | unknown | absent | agreement (present) | agreement (known) | unknown share | absent share |
|---|---|---|---|---|---|---|---|---|---|
| `record_type` | 106 | 106 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `kind_family` | 101 | 101 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `kind` | 98 | 98 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `stages.ops` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `stages.forms` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `uses` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources` | 106 | 106 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.count` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.role` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.class` | 120 | 120 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.passes` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.direction` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.access` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.size` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.position` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.stability` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.mutation` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.element` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required.order` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.passes` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.direction` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.access` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.size` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.position` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.stability` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.mutation` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.element` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.required_min.order` | 119 | 119 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `consumption.mode` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `consumption.into` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `early_exit` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `mutation` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `execution` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `escapes` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `escape_kinds` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `idiom` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `nest_depth` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `joint` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `retraversal_group` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.code_role` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.macro` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.vendored` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.generated` | 105 | 105 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.inner_required` | 1 | 1 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.text_op` | 2 | 2 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `sources.declared` | 1 | 1 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |
| `context.generic` | 1 | 1 | 0 | 0 | 0 | 100.0% | 100.0% | 0.0% | 0.0% |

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
| I12 | pass |  |
| I13 | pass |  |
| I14 | pass |  |
| I15 | pass |  |
| I16 | pass |  |
| I17 | pass |  |
| I18 | pass |  |
| I19 | pass |  |
| I21 | pass |  |
| I22 | pass |  |
| I24 | pass |  |
| I25 | pass |  |
| I26 | pass |  |
| I27 | pass |  |
| I28 | pass |  |
| I29 | pass |  |
| I30 | pass |  |
| I31 | pass |  |
| I32 | pass |  |
| I33 | pass |  |
| I34 | pass |  |
| I35 | pass |  |
| I36 | pass |  |
| I37 | pass |  |
| I38 | pass |  |
| I39 | pass |  |
| I41 | pass |  |
| I42 | pass |  |
| I43 | pass |  |
| I44 | FAIL | extra instantiation record at idioms.rs:221 |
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
| I56 | pass |  |
| I57 | pass |  |
| I58 | pass |  |
| I59 | pass |  |
| I60 | pass |  |
| I62 | pass |  |
| I63 | pass |  |
| I64 | pass |  |
| I66 | pass |  |
| I67 | pass |  |
| I68 | pass |  |
| I69 | pass |  |
| I70 | pass |  |
| I72 | pass |  |
| I73 | pass |  |
| I74 | pass |  |
| I77 | pass |  |
| I78 | pass |  |
| I79 | pass |  |
| I80 | pass |  |
| I81 | pass |  |
| I84 | pass |  |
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
| I97 | pass |  |
| I98 | pass |  |
| I99 | pass |  |
| I101 | pass |  |
| I102 | pass |  |
| I103 | pass |  |
| I104 | pass |  |
| I105 | pass |  |
| I106 | pass |  |
| I107 | pass |  |
| I109 | pass |  |
| I110 | pass |  |

### Records on unmarked lines (2)

Not counted against an idiom unless `--strict-unmarked` is given; `attributed_idiom` is the nearest preceding `idiom_<ID>_` definition.

- `idioms.rs:331` col 18 kind access (idiom I57)
- `idioms.rs:342` col 18 kind access (idiom I58)

