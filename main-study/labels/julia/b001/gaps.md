# Gaps, batch julia/b001 (labeller L-m-julia-b001, codebook v2)

1. **T5e2dc03d2224**, `src/pylon_acquired_image.jl:21` `unsafe_wrap(Array, Ptr{UInt8}(buffer), size)`. Field: site status.
   Readings: (a) `collect` from a `raw_buffer` (another class, R-EXCL-3 contrast); (b) a conversion without
   traversal that wraps existing memory (R-EXCL-3 main clause). Chose (b), no record: nothing is traversed or
   copied. Rules looked at: R-EXCL-3, R-ACC-3 (lists `unsafe_wrap` only as a way to get a raw view of an array).
2. **T6a6bdbc9356a**, `src/io.jl:243` `join(reverse(size(data)), " ")`. Field: unit / sources. Readings: (a) one
   pipeline `size, reverse, flatten` over `data`; (b) a `size` site on `data` plus a `reverse, flatten` pipeline
   whose source is the size tuple. Chose (b): R-CANON-14 folds only constant indexing and reductions of a size tuple
   into the size site. Rules: R-CANON-14, R-UNIT-1, R-CANON-15.
3. **T6a6bdbc9356a**, `src/io.jl:257` `strip(text_data, ['[', ']'])`. Field: sources. Readings: the character set
   is (a) a constant operand, (b) a set source as in R-OP "find with a set argument". Chose (b) (`Δ{restartable}`,
   min `Δ{}`); R-SCOPE-TEXT names the set of a set search as a source, and trim's row says nothing. Confidence medium.
4. **Tc1c3b617585a**, `src/imputors/extrap.jl:37` `foreach(k -> data[k] = ..., idx)` with `idx` an index range of
   `data`. Field: unit (whether `data[k] = ...` belongs to the foreach site). Readings: (a) absorbed like an index
   loop's write (R-EXCL-8 treats `foreach` over an integer range like a loop); (b) a separate access site in the
   closure (R-UNIT-4). Chose (a), with `data` as sink; the range ends at a held position (R-POS-3 v2).
5. **T6c8204b24363**, `OrderedDict` (OrderedCollections). Field: `structure.class`. The julia table row for
   `OrderedDict{$K, $V}` gives class `hash_map` with order `none`; schema §5.3 lists `OrderedDict` under
   `insertion_ordered_map`. Chose the table row (R-PROV-6a). The table row is attributed to DataStructures; the
   repository imports OrderedDict from OrderedCollections.
6. **T4048b5a669f1**, `test/runtests.jl:15-16`. (i) `eachindex(y, x)` as a default argument value: recorded as an
   axes-like `size` query of `y` (the check against `x` is a safety check), confidence low; eachindex has no op row.
   (ii) `@batch` (the repository's own threading macro) is not in `parallel_markers`; recorded
   `execution: parallel` and R-PAR from its definition (src/closure.jl:603).
7. **T9af6dba0c845**, `julia/test/model_tests.jl:614, 623`: `seeds = rand(UInt32, nt)` read as a creation with
   length operand `nt` for R-LOOP-4.2 (the list there gives examples; `rand(T, E)` is not among them).
8. **T04b37261e629**, `test/SplicedStrings.jl:83` `firstindex(ss)`, `lastindex(ss)` on a repository
   `AbstractString`. Field: `stages.op`. R-CANON-14 makes a size query whose source provides `finite` size a
   `count`; these return byte indices, not counts. Chose `size` (access) with confidence low; the index is a position
   passed to a repository method (escape, R-RESULT).
9. **T19c400989969**, `src/DataLoading.jl:311-312`: the literal `"cc"` appears in two grouped sites. P2 lists no
   literals as "the same value", but the validator (RETRAV-PASSES) requires grouped sources with equal expressions to
   be restartable, so the pattern on line 311 is recorded `restartable`. (Similarly the tuple literal `(un, vn)` in
   T40bf9c5a0cf2 was treated as the same value as the unreassigned arguments it holds.) The unrelated literal tuples
   `(3,5)` / `(3, 5)` in T321ad2f89a8c were left ungrouped (validator warning only).
10. **T151544cad28d**, `test/special.jl` (lines 2-6, 48-52, 107-111, 265-275): quoted loops `:(for i ∈ ... end)`
    outside a macro definition are `Expr` data passed to a repository function, not executed code. No record. The
    codebook covers quoted templates only inside macro definitions (R-CTX-MACRO).
11. **T06414ad7a01b**, `test/test_refined_slippage.jl:614-620` `prices[asset][Int(t)]`: the index uses the outer
    loop variable `t`, the source (a keyed lookup) the inner loop variable `asset`. Followed R-UNIT-3b literally
    (absorbed by the outer loop as a data-dependent jump); confidence low.
12. **Tb03a453619cc**, `src/Model.jl:313-351`: secondary cursors `linpos`/`quadpos` are set before the outer loop
    and incremented only inside the inner loops; by R-UNIT-3a/b their subscripts go to the outermost loop, though
    the inner loops drive them. Followed the rule; confidence low.
13. **T603036d01e97**, `src/MeltRate/quadratic_melt_rate.jl:92-107`: logical (mask) indexing `v[mask]` and masked
    assignment `v[mask] .= ...` have no canonical form; recorded as `map` (mask), `zip`, `filter` (and `copy`/`fill`
    into the sink for masked destinations), by analogy with R-CANON-17.

Third-party libraries met that the tables do not list (candidates `undetermined` or calls excluded by R-EXCL-11):
CxxWrap-wrapped functions (pyloncameras.jl), ImageCore (`colorview`, `normedview`), LightXML/HDF5 (xdmf.jl),
DataFrames (`DataFrame`, columns, `nrow`), JuMP/MathOptInterface/StructJuMP, Distributions (`MvNormal` mean/cov),
PDMats, MacroTools (`@capture`), TestItems (`@testitem`), RecipesBase (`@recipe`), XMLParser (`getAttribute`),
StatsBase (`uweights`), Meshes (`centroid`, `nelements`), StructUtils, Unitful, AbstractAlgebra/Nemo
(certifiedhomotopytracking.jl), and Statistics `quantile`/`cov` and SparseArrays `sparse` (their modules are
listed as third-party modules without rows for these functions).
