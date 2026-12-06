# Adjudication notes, Julia (61 items)

Decided from codebook v1, schema v1 and the source at the pinned commits only. No analyzer output, manifest or run table was opened. No repository code was run and git was not used. Decisions are in `decisions.jsonl`. Each line's `notes` holds `cause=...; rules=...; reason=...`. `apply_adjudication.py julia` reports 132 agreed, 61 decided, 0 unresolved and 0 invalid.

## Causes (one primary cause per item)

| Cause | Items |
|---|---|
| codebook-gap | 17 |
| labeller-error (L1) | 16 |
| labeller-error (L2) | 15 |
| labeller-error (both, on different fields) | 2 |
| judgement | 9 |
| anchor-or-format | 2 |
| codebook-contradiction | 0 as primary cause, 4 as a secondary cause (below) |

## Who was right

| Reference | Items |
|---|---|
| L1's label | 18 |
| L2's label | 32 |
| neither (custom label built from both) | 11 (items 5, 7, 12, 13, 20, 26, 40, 50, 56, 59, 61) |

The errors follow a pattern for each labeller:
- **L2 skips R-PASS-2 retraversal.** This happened on 10 items (1, 6, 8, 11, 17, 28, 33, 53, plus 7 and 56 in part). The causes were another map in a sibling branch, a second slice of the same array, and loops that share sources.
- **L1 makes two kinds of mistake.**
  - It leaves `structure.class` unknown even when a declaration in the repository settles it: items 3, 15, 23, 24, 26 and 37 (L2's side).
  - It also misses retraversal: items 21, 22, 31, 47 and 60.
- **L1 anchors the second subscript of a line on the wrong bracket.** This happened on items 44, 47, 50 and 58.

## Contradictions (secondary in items 13, 20, 26, 40)

| Rules in conflict | Items | Decision taken | Smallest change |
|---|---|---|---|
| R-EXIT ("access sites always `early_exit: none`") vs R-OP `slice` row ("`early_exit: count` when the upper bound is variable") | 26, 40 (and 11) | the slice row, as the more specific rule (guide §7.5) | add to R-EXIT: "except `slice`, which follows its R-OP row" |
| R-CANON-6 (`mapreduce` → `map, fold`) vs R-CANON-15 (`reduce(vcat, vv)` → `flatten`) | 13 | R-CANON-15 for `mapreduce(f, vcat, xs)` → `flat_map` | add to R-CANON-6: "`mapreduce(f, vcat, xs)` / `reduce(vcat, map(f, xs))` → `flat_map` (R-CANON-15)" |
| R-OP `copy` row (input `sequenced`) vs R-ORDER O2 (a dotted broadcast copy is positional, so `none`) | 20 | O2, because the R-OP preamble defers order entries to R-ORDER | change the copy row's input to "`Δ{finite}` + `sequenced` unless O2" |
| R-DISJ tie-break (the lower direction wins a tie) vs R-OP `back` row (`reverse_only, finite` chosen over `random, exact`, a 2–2 tie) | noticed in 5, 14, 16 (not disputed) | the back row | say that `finite` counts as weaker than `exact` in the R-DISJ axis count, or drop "(R-DISJ)" from the back row |

## Gaps (codebook-gap items, with the reading chosen, which is mine where marked)

| Gap | Rules involved | Items | Reading chosen | Smallest change |
|---|---|---|---|---|
| No structure class for non-integer ranges (`a:step:b` with floats, `range(...; length=)`, scalar × range) | schema §5.3 | 16, 35, 44, 45, 46, 48, 61 | `integer_range` as nearest class (mine) | rename the class `range` ("integer or floating arithmetic range") |
| No structure class for sparse matrices (`sparse`, `spzeros`, `sprand`) | schema §5.3, §6 | 51, 52, 59 (55 in part) | `unknown` (mine): `multidim_array` would claim contiguous storage | add `sparse_array` (random ≈ O(log n) per lookup, not contiguous) |
| Slabs and columns of a multidimensional array (`A[:, end] = B[:, end]`, `A[:, :, t]`) | R-CANON-7, R-CANON-12, R-OP back | 5 | `back` over the outer dimension (`reverse_only, finite`) (mine) | add to R-CANON-12: "`A[.., end]` selects the last slab: `back` over that dimension" |
| Assignment into a constant-bounds sub-range (`v[3:4] = x`) | R-CANON-7, R-OP copy | 4 | one `copy` stage into the sink (mine) | add to R-CANON-7: "`v[r] = x` and `v[r] .= x` are `copy`/`fill` into the sink, with no slice stage" |
| Gather by an index vector (`y[idx]`, `A[p, p]`) | R-OP, R-FALLBACK | 52, 61 | `map` over the index vector (1-D) and `product, map` (2-D), with data-dependent reads of the gathered source (`random`, order `none`) (mine) | add an R-OP row `gather`: index source `Δ{finite, sequenced}`, gathered source R-ACC-1, order `none` |
| Trim (`strip`, `lstrip`, `rstrip`) has no op id or R-OP row | R-OP, R-FALLBACK | 17 | R-FALLBACK (`required = used`), as the codebook prescribes | add a `trim` row: `drop_while` from the front plus R-RW-13 for the back, i.e. `Δ{sequenced}` (+`multi, equality` if a view is returned) |
| `merge!` of dictionaries | R-OP set_algebra, R-EXCL-1 | 29 | `set_algebra`, with the target only keyed-inserted and so no size requirement (mine) | add: "`merge!(d, d2)` traverses `d2` (`Δ{finite}`); the target is keyed (R-EXCL-1)" |
| Shape and size spellings missing from R-CANON-14 (`axes`, `ncodeunits`, `lastindex`) | R-CANON-14, R-UNIT-5 | 43 (and 40) | size sites (mine) | add `axes`, `ncodeunits`, `lastindex`, `size(A, d)` to the R-CANON-14 list |
| Comprehension bodies indexed through the comprehension variable | R-UNIT-3, R-UNIT-4 | 12 | the comprehension's source is its range, the body site is separate and restartable when it re-traverses the same source per iteration (R-RW-11) (mine) | add to R-UNIT-3: "comprehension and generator variables are induction variables; body sites that re-traverse a source per iteration are `restartable`" |
| A broadcast of a column against a row (outer broadcast) | R-CANON-6, R-OP product | 35 | `product, map` (mine) | add to R-CANON-6: "a broadcast whose operands have different non-singleton dimensions is `product, map`" |
| A broadcast of a matrix with its own adjoint (`A .+ A'`) | R-PASS-1, R-ACC-1 | 55 | one source, `multi`, `random` (mine) | add: "a lazy view of a source (adjoint, transpose) in the same expression is the same source" |
| A tuple type with a repository-defined `iterate` | R-EXCL-4 | 49 | a user-defined sequence (site) (mine) | add to R-EXCL-4: "unless the repository defines `iterate` for that tuple type" |

## Judgement items (rule applies but needs a reading)

- Items 2 and 14: whether a `Tuple` is homogeneous (macro varargs; shape tuples).
- Item 9: a library field documented as an array.
- Item 18: positional `getindex` of a repository type.
- Item 19: a size held in a local that feeds two subscripts (J21).
- Item 30: a non-site token inside a site's source expression.
- Item 32: write-behind against R-RW-7 (J4).
- Item 38: third-party return types (§6 P2 table).
- Item 50: restart against revisit (J20).

## Validator note

In item 26 the loop at `src/api.jl:1736` escapes, because its index is passed with the column's owner to project functions. R-SCOPE asks for `consumption.mode` `position`, but `validate.py --profile compact` rejects any loop whose mode is not `loop` (LOOP-CONSUMPTION). I therefore kept `loop`, which leaves one ESCAPE-MODE warning. R-SCOPE should say which takes precedence for loops.
