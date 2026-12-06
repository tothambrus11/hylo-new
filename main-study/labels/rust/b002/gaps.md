# Gaps, batch rust/b002 (labeller L-m-rust-b002)

## 1. `str::split_once` is in neither the tables nor the R-OP rows
- Task T8ce0580a397d, anchors `crates/ferrimock/src/type_detector/types.rs` 198:41 and 227:14 (`split_once`).
- Fields: `stages.op`, `stages.form`, `consumption.mode`, `early_exit`.
- Readings considered: (a) `split` (eager pair of views; the table's `split` row covers `splitn`),
  (b) `find` with a position result followed by two slices.
- Chosen: (a), `split` eager, `consumption: view` (the pieces are bound to locals), `early_exit: data`
  (it stops at the first delimiter), haystack `Δ{sequenced}` (O5) plus `restartable` from R-PASS-2.
- Rules looked at: R-OP `split`, R-SCOPE-TEXT, R-UNIT-9, R-ORDER O5. Confidence low on those fields.

## 2. Slice handed to `try_into()` (slice-to-array conversion)
- Tasks T8cc83a02ab66 (`src/lib.rs` 133 `digits[0..9].try_into()`) and T26eb79d395e7
  (`src/store.rs` 82, 84, 85, 86 `x[a..b].try_into()`).
- Fields: `kind`, `stages.op`, `consumption.mode`.
- Readings: (a) the slice is standalone (R-UNIT-9) and `try_into` is a whole copy that R-EXCL-3
  excludes, as it does `to_vec()`; (b) `try_into` is a conversion of a stage of the same
  expression, i.e. a `collect` (R-CANON-4), giving a `take`/`drop` pipeline.
- Chosen: (a), an `access` site with op `slice`, `args.lo`/`hi` literal, `consumption: view`. `try_into`
  is not in the tables. Confidence medium.

## 3. Lazy pipeline returned by a `flat_map` closure
- Task Tb9c990b82835, anchor `src/decoder.rs` 25:40 (`(0..8).rev().map(..)` inside
  `data[2..].iter().flat_map(|&byte| ...)`).
- Field: `consumption.mode`.
- Readings: `lazy_escape` (but the pipeline does not leave the function, and the validator requires
  `escapes: true`); `materialize`/`scalar` (wrong); fold it into the outer site's `inner_required`
  only (but R-UNIT-4 makes closure traversals separate sites).
- Chosen: a separate site with `consumption.mode: unknown`, confidence low. Rules: R-UNIT-4, R-SCOPE,
  R-OP `flat_map`.

## 4. Secondary cursor started from another loop's bound
- Task Tb9c990b82835, anchor `src/decoder.rs` 49:9 (`for _ in 0..expected` with `bit_pos` initialised to
  `precision_bits`, the bound of the earlier loop at 39:9 over the same `bitstream`).
- Fields: `sources.required.access`, `continues`, `nest_depth`, `kind`.
- Readings: (a) `bit_pos` is a fresh offset (R-UNIT-6 v2 (1), R-POS-0) and its start at a let-bound,
  non-`const` position is a jump (R-LOOP-2, R-ACC-1): `random`, plus a retraversal group with the first
  loop; (b) the second traversal continues the first one's cursor (R-PASS-3a), with no `random` and
  no group.
- Chosen: (a), because R-PASS-3a asks for "the same iterator, index or iteration state" and `bit_pos` is
  a different variable. Because `bit_pos` is a secondary cursor of both the outer `for` and the inner
  `loop`, the access was given to the outermost loop with `nest_depth: 2` (R-UNIT-3 nest rule).
  Confidence low.

## 5. `str::is_char_boundary(i)`
- Task T067a8919b5e1, anchor `native/x11/src/lib.rs` 461:61.
- Field: `stages.op`.
- Readings: an `index_read` of the byte at a parameter offset (schema 7.4b lists it as selecting the
  byte view), or not a candidate.
- Chosen: `index_read`, `args.k: variable`, `computed_index`, with the guarding `text.len()` comparison
  on the same index absorbed (R-UNIT-5 v2, third case). Confidence medium.

## 6. A for-each loop as its own evidence for R-STATUS-1.2(a)
- Tasks Tcdb45156f53d (`objdiff-core/src/diff/data.rs` 89, `for op in ops` with `ops` returned by
  `similar::capture_diff_slices`) and Td5c43baaa0a3 (`jqdata-model/src/models.rs` 66,
  `for r in reader.deserialize()` on a csv reader).
- Field: `site_status`.
- Readings: `site` (the value is iterated by a for-each loop and its type is not known: R-STATUS-1.2)
  or `undetermined` with `external_value` (the value comes from an unlisted third-party function).
- Chosen: `site` with class `unknown`, confidence medium. The codebook does not say whether the
  candidate loop itself counts as the R-STATUS-1.2 use.

## 7. Unlisted third-party libraries met (candidates recorded as `undetermined`)
For the tables: glifparser (`Layer`, `ContourOperation`; Ta81ea0e51f87), gettextrs `gettext`
(T4d4fe7392c8e), serde `de::SeqAccess` (Te4aad5f0dd81), proc_macro2 `TokenStream` (T28ccce24a231),
tempfile `TempDir::path` (T329ed5154436), curl `easy::List` (Tfb6e90d79909), winnow
`stream::TokenSlice` (T8c1af2ddad99), similar (`capture_diff_slices`, `DiffOp::as_tag_tuple`;
Tcdb45156f53d), digest `Output` (Td94c48589940), reqwest `Client` (`get` has slice::get's name and arity;
T3c65e60df3c1), csv `Reader` (Td5c43baaa0a3), xswag_base `FileMap` (T3ce807770388).

## 8. Attribute procedural macros on an impl (`#[near_bindgen]`, `#[async_trait]`, `#[instrument]`)
- Tasks T78d3c68294c7, T14a039150794.
- Field: `context.macro`.
- Readings: `none` (ordinary code written in the item) or `argument` (the item is the macro's input).
- Chosen: `none`. R-CTX-MACRO says nothing about attribute macros.
