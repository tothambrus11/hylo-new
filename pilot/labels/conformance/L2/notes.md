# Labeller L2: notes on C++ and Julia conformance labelling

I read only `spec/schema.md` and `spec/codebook.md`. I ran no compiler or analyzer and did not look at other labels or at git history. Every value comes from reading the code. A small script turned my decisions into JSON and computed byte columns from the anchor tokens. It decided no field values.

## Counts

| Language | Candidate lines | Records | Sites | Non-sites | Low confidence |
|---|---|---|---|---|---|
| C++ (`cpp/`) | 116 | 117 | 113 | 4 | 5 |
| Julia (`julia/`) | 105 | 106 | 103 | 3 | 6 |

- C++ line 438 (I72) holds two sites, the two `s.find` calls. Julia line 98 (I32) holds two sites: the comprehension and the `sum(c)` in its body.
- Non-sites:
  - C++: I83 (R-EXCL-4), I85 (R-EXCL-2), I86 (R-EXCL-1), I94 line 549.
  - Julia: I83, I86, I94 line 433.
  - The I94 call lines just pass the container to a project function (R-SCOPE).

## Effort

| Language | Candidates per pass | Note |
|---|---|---|
| C++ | about 25–30 | One full pass, then a second check of anchors and sources |
| Julia | about 40 | Faster, because many decisions carried over from C++ |

Rough time split:
- About 40% went to reading the two spec files.
- About 35% went to C++.
- About 25% went to Julia.

Hardest fields, in order:
1. `required.order`: R-ORDER-1 and R-ORDER-3 against W14, and R-ORDER-2 when the type is unknown.
2. `required_min`: the R-OP column against the R-REQ-MIN derivation.
3. `early_exit` for bounded or non-scanning operations.
4. Anchor and kind for collected pipelines and generators.
5. `role`: sink versus inout.

## Cases where the codebook did not determine the answer, or rules conflicted

1. **R-OP `required_min` column vs R-REQ-MIN derivation** (C++ I12, Julia I11, I12, I96; also I14, I54, I69).
   - Buffered sort: the R-OP column gives `required_min` = Δ{multi, finite, swap}.
   - R-REQ-MIN says mutation and order are unchanged. Deriving from `required` therefore keeps `assign`, and keeps `sequenced` when a key is given.
   - `binary_search`: the R-OP min is Δ{sorted}, but deriving gives Δ{finite, sorted}, since exact becomes finite.
   - `raw_view`: the R-OP min keeps `exact`, but deriving gives `finite`.
   - In every case I used the R-OP column, as the more specific rule. The two should be reconciled.
2. **R-ORDER-3 / R-ORDER-1 vs W14** (C++ I49, I105; Julia I49, I105).
   - R-ORDER-3 says positional writes `out[i] = f(a[i])` do not depend on order.
   - W14 gives the same loop `a: Δ{finite, sequenced}`.
   - I followed the rule (order `none`). Medium confidence.
   - A related case: binary `transform` written back in place (C++ I79, Julia I79 broadcast). `zip` is listed as `sequenced` in R-ORDER-1, but the positional-write carve-out also applies. I used `none`.
   - For an eager broadcast `v .+ 1` (Julia I80), the R-OP "eager → sequenced" row and the carve-out disagree. I used `sequenced`.
3. **R-LOOP-2 vs R-LOOP-4 for a flat row-major nest with bounds `rows = a.size()/cols`** (C++ I57, I58; low confidence).
   - R-LOOP-4 says a bound other than the size makes the loop a prefix (`early_exit: count`, so no finite under R-SIZE-1).
   - R-LOOP-2 gives "+finite" for storage-order nests.
   - Read literally, R-SIZE-3 gives no `exact`, because the size is "used as a loop bound". Yet the loop cannot run without knowing the size before it starts.
   - I recorded `count` + `finite`. The codebook should say whether a bound derived from the size by arithmetic counts as the size.
4. **R-OP eager row vs R-SIZE-1** (C++ I30, Julia I30).
   - "Any of the above with form eager: Δ{finite, sequenced}" would give `finite` to `take(10)` over an infinite range.
   - I followed R-SIZE-1 (no finite, `early_exit: count`).
5. **Insertion sort (I68, both languages; low).**
   - R-UNIT-3 splits the outer and inner loops into two sites. They share no joint subscript.
   - `a[j] = key` after the inner loop does not go through either loop's induction variable. It is therefore a third, unmarked access site.
   - The outer site then only reads `a`, which is a strange decomposition.
   - For the inner loop's `required_min`, R-REQ-MIN (b) says passes "stays multi", but `required` is `restartable` (R-RW-11). I kept `restartable`. The rule only describes `multi`.
6. **Order when element types are unknown** (Julia I94 `AbstractVector`, both I93 macro bodies; low).
   - R-ORDER-2 limits "order none" to built-in integer/boolean types. In a generic or macro definition the type is unknown, so I recorded `sequenced`.
   - The C++ I94 body converts to `int`, so its order is `none`. The same idiom thus differs by language only because of the rule.
   - The codebook should say whether the expansions or instantiations visible in the file may be used.
7. **Escapes for element addresses** (C++ I70).
   - `out` holds `&x` pointers into `v` and is returned.
   - R-SCOPE lists returned "positions". R-ELEM handles element addresses as `reference`.
   - I recorded `escapes: false`. It is unclear whether an element pointer counts as a position escape.
8. **Raw view passed to a project function** (C++ I69, Julia I69).
   - `escapes = passed_unknown` is clear. But `consumption` must be `lazy_escape` or `position`, and neither fits a pointer+length pair well. I used `position`.
9. **Anchor under R-CANON-4** (C++ I18, I27, I30, I32, I33, I34, I35, I38, I80, I89).
   - After canonicalisation the `collect` stage is dropped. But the anchor is "as spelled before canonicalisation, last stage in data-flow order", so I anchored on `vector` in `std::vector<T>(b, e)`.
   - R-CANON-5 says explicitly where its anchor goes; R-CANON-4 does not.
10. **Generator as a non-sole argument** (Julia I30, `collect(Iterators.take((… for …), 10))`; low).
    - Schema 5.1 says "comprehension if a generator drives it". The anchor rule only covers a sole argument without parentheses.
    - I chose `pipeline`, anchored on `collect`.
11. **Kind with `uses`** (I39). Schema 5.1 implies `pipeline` when there are uses, even with a single stage. I followed that.
12. **`early_exit` for binary search and access sites** (I14, I15, I54, single accesses).
    - R-EXIT has no case for bisection. I used `data` for bisection, and `none` for single positional accesses.
13. **`role` for written-only targets.**
    - `fill`, `v[k] = x` and `push_back` are recorded as `sink` (written only).
    - `erase`, `insert` and `pop` are recorded as `inout`.
    - The schema defines `sink` only by example (output arrays, push targets).
14. **Stage `form` for `transform` into a separate existing output** (C++ I75). Not defined. I used `in_place`, since it modifies a source.
15. **Stage op for recursion** (I77, I78). Not specified. I used a single `for_each`/`terminal` stage.
    - The `idiom` field is "for loops and recursion", but the R-IDIOM signatures are loop-shaped ("matches exactly"), so I set it to null.
16. **R-PAR scope** (I75). It says "inputs". I applied it to the input only, not to the written sink, though the sink must also be split.
17. **I06/I15 erase/insert at a returned position.**
    - R-UNIT-6 puts the "position stays meaningful" requirement on the producing site.
    - The R-OP insert/erase row also adds multi+equality at a held position.
    - Both carry it here, which arguably double-counts.
18. **I61 list insert with kept iterator.** W9 gives no `equality`, although R-POS-1 lists "an insertion/erasure at a held position". I followed W9.
19. **Julia I67 `s[nextind(s, 0, k)]`** (low).
    - R-UNIT-6 could split the position producer (`nextind`) from the subscript. I recorded one access site with `required` Δ{}, following R-ACC-1 and codebook §8.3.
20. **Julia I71 `count(v)` on a BitVector.**
    - R-CANON-14 ("count without a predicate → size") would wrongly make this a size query. Julia's `count(itr)` counts `true` elements, so it is a traversal.
    - The rule needs an exception.
21. **Julia I31 `sum(v[1:2:end])`.**
    - Without `@view` the stride is eager (R-CANON-9). R-PROP stops at eager stages, so `v` gets Δ{finite, sequenced}, while C++'s lazy `stride` gives Δ{finite}.
    - This is a semantic difference that codebook §8 does not list.
22. **I72 substring search.**
    - The R-OP row names "haystack and pattern", so I recorded the literal pattern as a second `string` source.
    - Other labellers may omit it, which would change the source multiset.
23. **I32 C++ inner folds in generic lambdas** (`auto c`, `auto w`).
    - R-CTX-GENERIC makes them generic definitions, so the class is `unknown`.
    - The Julia `sum(c)` inside a comprehension body is concrete (`slice_view`).
    - It is also unclear whether a comprehension body counts as a "closure" for R-UNIT-4. I said yes.
24. **I34 `views::slide(k)`.** "Window passed on as a slice: +contiguous" is not defined for a window passed to a generic lambda that only folds it. I did not add `contiguous`.
25. **W15 / R-ZIP-REV notation.** These write Δ{reverse_only, exact, finite, …}, which puts two values on the size axis. I recorded `exact`.

Fields the compact format cannot hold are described in each record's `note`. These include:
- `uses`
- `retraversal_group` (I62, I68, I72, I109)
- `context.macro` (I92, I93, Julia I66, I69, I75)
- `header`
- `text_op`
- `joint`
- `inner_required`
