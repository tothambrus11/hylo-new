# Labeller L1: notes

Material: `corpus/cpp` (116 candidate lines, giving 117 records: 113 sites and 4 non-sites) and
`corpus/julia` (105 candidate lines, giving 107 records: 104 sites and 3 non-sites). Low-confidence records:
4 for C++ (I68 x2, I69, I93) and 8 for Julia (I67 x2, I68 x2, I69, I87, I93, I94).
I read only `spec/schema.md` and `spec/codebook.md`, plus the corpus files. I ran no compiler or analyser.
A small script turned my decisions into JSON and computed byte columns from the
token I named. It did not take any decisions.

Conventions I chose where the brief was unclear:
- `file` follows the example in the brief (`cpp/idioms.cpp`, `julia/test/test_idioms.jl`), even though the
  brief also says paths are relative to the language directory. The code_role, vendored and generated values
  come from the path segments below that directory.
- Several fields that matter to particular idioms have no slot in the compact format: `inner_required` (I35),
  `joint.finiteness` (I74), `uses` (I39), `context.text_op` (I72, I73), `context.macro`/`macro_name` (I69 Julia, I75 Julia,
  I92, I93), `context.header` (I100), `element_unit` (I65, I67, I72) and `args` (k literal/variable, key, dims).
  I put their values in `note` only.
- `escape_kinds` is written as `[]` when `escapes` is false.

## Time and passes

I made three passes per language: read every candidate, decide every field, then encode and check the anchors.
- C++: 116 candidate lines, about 40% of the effort. Most time went on I06/I15 (where the position requirement
  belongs), I68, I69, I70 and I72.
- Julia: 105 candidate lines, about 30% of the effort. Many decisions carried over from C++. The new problems were
  I67, I71, I31, I26/I30 (kind), I87 and the mutating functions that return the container.
- The remaining ~30% went on re-reading rules for conflicts (below).
Hardest fields, from most to least time: `required.order` (positional writes, zip, unknown element types);
`required_min` (table vs. R-REQ-MIN); `consumption`/`escapes`; site boundaries (one or two sites); `idiom`; `forms`.

## Problems, by importance

1. **W14 contradicts R-ORDER-1/R-ORDER-3 on positional writes.** W14 gives `a: Δ{finite, sequenced}` for
   `for i in eachindex(a) out[i] = f(a[i])`. R-ORDER-1 ("writing an output at the position just read ... does
   not depend on the visiting order") and R-ORDER-3 (positional writes are order-insensitive) say `none`. I
   followed the two rules for C++/Julia I105, I49 and I79, Julia I79, and I75. A related case: for lockstep
   positional writes from two inputs (I49 `c[i] = a[i] + b[i]`, I79 binary transform, Julia broadcast I79),
   "zip -> sequenced" (R-ORDER-1) and the positional-write exemption conflict. I took the exemption, although
   permuting one input alone does change the result. Julia I80 (`v .+ 1`, eager map) gets `sequenced` from the
   R-OP eager row, while `out[i] = f(a[i])` in a loop gets `none`. The same computation gets different labels
   depending on its form.

2. **The R-OP `required_min` column disagrees with R-REQ-MIN.** R-REQ-MIN says "start from required ... position,
   stability, mutation, element and order are unchanged" and "size exact -> finite". The table often says otherwise:
   - sort with buffer (I12, Julia I11/I12/I96): the table says `Δ{multi, finite, swap}` while required has
     `assign` (and `sequenced` with a key). I used the table's mutation and kept `sequenced` from the key
     qualifier, which mixes the two rules.
   - reverse in place (I16): the table min adds `multi`, which required does not have. R-REQ-MIN only ever
     lowers values.
   - raw_view (I69): the table keeps `exact`, while R-REQ-MIN lowers it to `finite`. I kept the table value.
   - binary_search (I14, I15, I54): the table says `Δ{sorted}`, while derivation gives `Δ{finite, sorted}`. I kept the table value.
   - index_read with an absorbed size (I95): the table min is `Δ{}`, while derivation gives `Δ{finite}`. I used the derivation.
   Rule wanted: say which one wins.

3. **Escapes when the container itself is returned.** Many Julia mutating functions return their argument
   (`sort!`, `insert!`, `push!`, `deleteat!`, `return v/c/y/out`). Schema §3 defines `escapes` as "the traversed
   sequence ... leaves the enclosing function (returned ...)", which would make all of these true. R-SCOPE speaks
   of "a value created by the site that still gives access to the source", and it says passing the container
   itself does not count. I labelled all of these `false` (Julia I06, I11, I12, I15, I49, I79, I107 and
   others). C++ I70 has the same problem from the other direction: pointers to elements are collected and returned.
   They are not the sequence or a pipeline over it, so I chose `escapes: false` and recorded `element: reference`.

4. **Where the position requirement goes (R-UNIT-6 vs R-OP insert/erase).** R-UNIT-6 says the requirement that a
   position stays meaningful "is recorded on the producing site". The R-OP insert/erase row ("at a held position:
   +multi, equality"), R-PASS-3 ("or receives one") and R-POS-1 ("receives a position") also put it on the
   consuming site. I applied both, so it is counted twice (I06, I15 in both languages; Julia I67).

5. **One site or two for Julia `s[nextind(s, 0, k)]` (I67).** By R-UNIT-1 a position is not a sequence, so
   nextind does not extend a chain. R-UNIT-6 then gives two sites: a position-producing `nth` and an `index_read`
   at a received position (`Δ{multi, equality}` each). §8.3 and the R-ACC-1 example ("Julia nextind counting")
   suggest the authors pictured a single site with `required` sequential, comparable to C++ I67 (`Δ{random}`).
   No operation id fits "advance k characters, give a position" (I used `nth`). Low confidence.

6. **R-PASS-2 on nested loops over the same source (I68, I109).** Read literally, every traversal site in the
   function that has the same source value gets `restartable`, so the outer loop gets it as well as the inner
   one. W7/W10 do not cover a nest. I applied the literal reading (outer `Δ{restartable, finite...}`). For the
   insertion-sort inner loop (I68), I combined R-DIR-3 (`reverse_step`) with R-RW-11 (`restartable`). The codebook
   does not say whether a loop that steps backward from a position it reached by restarting still only needs
   `restartable`, because backward stepping already implies positions. R-REQ-MIN(b) then keeps `restartable` in
   required_min because the loop writes `a[j]` after reading `a[j-1]`. Low confidence.

7. **The R-OP eager row vs R-SIZE-1 for take on an infinite source (I30 in both languages).** "Any of the above
   with form eager: Δ{finite, sequenced}" would give `finite` to `iota(1)`/`countfrom(1)`, which is
   provided `infinite`, although only 10 elements are taken (early_exit count). I followed R-SIZE-1 (no
   finite). The row should say "on the stage's input only if exhaustive".

8. **R-ORDER-3 with an unknown element type.** Julia I94 (`xs::AbstractVector`, `s = 0; s += x`) and the macro
   bodies I93 (both languages) cannot be shown to update an integer accumulator. The default "loops are
   sequenced unless ..." therefore gives `sequenced`, whereas W17 (C++, `int x`) gives `none`. The same idiom gets
   different records across languages, and the gap comes from typing, not from semantics. The codebook could say
   whether `unknown` is allowed on the order axis in that case.

9. **R-CANON-14 trap (Julia I71).** `count(v::BitVector)` has no predicate, so R-CANON-14 read mechanically
   would make it a `size` access. It actually counts `true` elements, so I labelled it `count` with
   `Δ{finite}`. The rule needs an exception for Julia `count(itr)` over Bool collections. C++ `std::count(..., true)`
   (I71) is fine because it has a value argument.

10. **Anchors on constructor-collect stages.** C++ `std::vector<T>(r.begin(), r.end())` is the spelled last stage
    in I18, I27, I30, I32, I33, I34, I35, I38, I80 and I89. §2.2 does not name the token for a constructor. I used
    the type name `vector` (the first `vector` on the line). Analysers may choose `(` or `begin` instead.

11. **R-LOOP-4 with bounds computed from the size (I57, I58).** `rows = a.size()/cols` with bounds `rows`,
    `cols` is not literally "the source's size". R-LOOP-4 would then make the traversal a prefix (early_exit
    count, no finite). I treated the size use as a bound only (R-RW-3) and recorded `finite` with early_exit `none`.

12. **Kind of Julia generator pipelines.** §5.1 says "comprehension if a ... generator expression drives it", but
    it never defines "drives". For I26 the anchor rule settles it (a generator as sole argument is a stage, so
    kind `pipeline`). For I30 (a parenthesised generator inside `Iterators.take` inside `collect`) I also chose
    `pipeline`.

13. **Small gaps in the vocabularies.**
    - Stage `form` for writing into existing sink storage (I75 `transform(par, ..., out.begin())`) is neither
      eager nor "in_place (modifies an input)". I chose eager.
    - Consumption for a back_inserter sink (I74): I chose materialize.
    - Role `sink` vs `inout` for write-only targets: I24 fill (inout, because it is the traversed range) vs
      I101 index_write (sink).
    - Recursion has no prescribed stage op, idiom signature or order rule (I77, I78). I used `for_each`, null, and
      R-ORDER-2 by analogy.
    - `early_exit` is not defined for binary_search (I14, I15; I chose data) or for single accesses
      (I chose none, I40).
    - Raw pointer passed to a callee (I69): `lazy_escape` vs `position`.
    - Julia `reverse(eachindex(a))` (I51): a reverse stage over an index range, or just the shape of the index
      sequence? I chose shape.

14. **Smaller rule conflicts and judgement calls.**
    - I61: W9 gives `Δ{finite, stable, structural, sequenced}`, while R-POS-1 ("an insertion ... at a held
      position") would add `equality`. I followed W9.
    - I26: zip forces `sequenced` (R-ORDER-1) although the fold is int `+`/`*`.
    - Julia I31 `sum(v[1:2:end])`: R-UNIT-1 keeps one site, while R-PROP says that after an eager stage
      "the downstream ... is a separate site". I kept one site with an eager `step` (`Δ{finite, sequenced}`).
    - Julia I87: J19 (a key is a scalar) conflicts with R-RESULT/R-SCOPE, which treat a returned `findfirst`
      result as an escaping position. I followed J19. Low confidence.
    - C++ I32/I34 inner folds are inside generic lambdas (`auto c`), so R-CTX-GENERIC makes them generic
      definitions with class unknown, although the type is fully determined by the library.
    - I34 `slide(k)`: whether the window counts as "passed on as a slice" (+contiguous). I said no.
    - I36: groups that are only counted. I used the chunk/group row with `Δ{sequenced}` and count adds `finite`.
    - R-IDIOM: I matched `fold` for non-associative updates `s = s*0.5 + x` (I17, I28, I41, I42, I37) and
      `s += i*x` over enumerate (I29), and `map` for `push(out, a[i])` (I51, Julia I82). For I65 (unconditional
      `++n`) I matched `count`, although the signature says "under a condition". For I53 (push of a[i]-a[i-1]) I
      chose null.

15. **Non-sites (7).** I83 (heterogeneous tuple, R-EXCL-4, both languages), I85 (optional, R-EXCL-2), I86 (keyed
    lookup, R-EXCL-1, both languages), and I94 call lines (`gsum(v)`: passing the container, R-SCOPE; the
    instantiation is F-level only). No other candidate trap rejected a site completely. The other traps changed
    the record instead: I08/I73 (R-CANON-1), I04 (dereferenced find, not contains), I71 Julia (count not size),
    I87/I88 (traversals of maps are sites) and Julia I84 (an NTuple is a site).
