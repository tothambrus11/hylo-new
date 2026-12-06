# Gaps and judgement notes, batch julia/s001 (L-s-julia-s001)

Format: task, anchor, field, readings considered, reading chosen, rules looked at.

1. S2b99e25c7b1 (GraphHierarchy.jl 40) and S0e87af8dc9b (boxmap_sampled.jl 140): `p[1]`, `p[2]`, `i[k]` on a `CartesianIndex` element.
   Field: site status. Readings: (a) integer subscript of a homogeneous tuple-like, an access site; (b) component access of a position object, not a sequence. Chose (b): no record. Rules: R-EXCL-4, R-STATUS-1, R-UNIT-4.

2. S037a8ef18e6 (RHS.jl 15, col of `(u, v)`): destructuring in a parameter list, `function advection((u, v), f, ..)`.
   Field: site and anchor. R-UNIT-11 covers `a, b = v` only. Recorded as an `undetermined` access site (`tuple_homogeneity`, the callers pass the tuple literal `(un, vn)`), anchored on the `(` of the pattern, confidence low. Rules: R-UNIT-11, R-ANCHOR-9, R-EXCL-4.

3. S1f453c2da42 (Unsat.jl 460) and the sibling line 450: destructuring of a tuple returned by a repository function.
   Readings: record as an access site, or follow R-EXCL-4. Chose: line 450 (`data, row_index, col_index = LHS_matrix(..)`, element types Float64/Int64/Int64 visibly different) is `not_site`; line 460 (`quants, errors = WriteOutput(..)`, second element comes from `quantile`, type not visible) is `undetermined` with `tuple_homogeneity`, confidence low. Rules: R-UNIT-11, R-EXCL-4.

4. Sb607d2fd9fd (impute extrap.jl 37) and S1d7cbf36160 (resolvers.jl 47): element accesses inside the closure of a library `foreach`/`map` call (`data[k] = ..`, `companies[x.company_id]`).
   Readings: (a) absorbed into the library call as accesses through the element variable (R-UNIT-3e style); (b) separate access sites (R-UNIT-4: closures are separate). Chose (b). Rules: R-UNIT-3, R-UNIT-4, R-EXCL-8.

5. Sc092253e83c (loopvectorization special.jl 3, 49, 108, 266, 272, 410): loops inside `:( .. )` quotations given to `LoopVectorization.loopset`, and `for T in (Float32, Float64)`.
   Readings: quoted loops as sites (a syntax tree sees a `for`), or code as data. Chose data: no record; the tuple of two different types is `not_site` by R-EXCL-4. The codebook only treats `quote` templates inside macro definitions. Rules: R-CTX-MACRO, R-EXCL-4.

6. S3064e43817e (user.jl 391): tuple literal with a splatted vararg, `(u0, u...)`. R-CANON-19 gives `collect`, but R-ANCHOR-7 extension has no anchor for a tuple literal. Anchored on `(`, confidence low.

7. S1590d90ebce (pylon_acquired_image.jl 21): `unsafe_wrap(Array, Ptr{UInt8}(buffer), size)`. R-ACC-3 lists `unsafe_wrap` as a contiguous-view operation, but it turns a pointer into an array, the reverse of the `raw_view` row. Recorded as `raw_view` with the pointer as a `raw_buffer` source, escapes `passed_unknown` and `stored`, confidence low.

8. Sbef831264ed (generate_ordering_file.jl 80) and S246247c7761 (chow_liu_trees.jl 247): `sortperm` is a standard-library sort variant that is not in the operation table. Recorded as `sort` (eager, `Δ{finite}`) in the first, and as the first stage of the header pipeline in the second.

9. Sbef831264ed (lines 79, 112): `subseps[d_]` with a vector `d_` is a gather (R-CANON-17) in two sites over the same `subseps`, so they form a retraversal group; the validator then requires every source of the grouped site to be `restartable`, including the fresh local `d_`. Followed the validator. Deliberately ungrouped (RETRAV-MISSED warnings kept): inner loops over `dofs[l]` and the gather source `dofs[l][s]` (a different row at every outer iteration), `expand(p)` in S3e593728d1d (a call, fresh value each time), `f.(Xp_all) - Yp_all` in S166ffd69113 (an expression in two exclusive branches, fresh value).

10. S8f7127d01f0 (loadsave.jl 51, 58, 61) and S3064e43817e (user.jl 349): `push!(sink, expr)` whose appended value comes from `@capture` bindings or from a local assigned in both branches of the loop body. R-UNIT-3 absorbs an append only if the value reads a loop variable or element; read literally these are separate append access sites. Chose separate sites.

11. S8f7127d01f0 (loadsave.jl 46): `for var in vars` over macro varargs. R-STATUS-1.2a (iterated by a for-each) says sequence, R-EXCL-4 says varargs are `undetermined` (`tuple_homogeneity`). Followed the more specific rule (R-EXCL-4).

12. S3b11829f754 (parser.jl 14, 28): `m[1]` on a `RegexMatch`. A standard-library type, neither a table sequence class nor a listed non-sequence. Treated as not a sequence: no record for `m[1]`. `lowercase(m[1])` is recorded as `flat_map` with `m[1]` as a string source.

13. Sbce7113dbf5 (database_sqlite.jl 281..298): `OrderedDict` is a `hash_map` row in `julia.json` (provided order `none`), although schema 5.3 lists `OrderedDict` as `insertion_ordered_map`. Followed the table (R-PROV-CLASS a).

14. S022fd9da032 (LBM_2D_simple.jl 152): `1 .- BOUND'`. The lazy adjoint is kept as a `view` stage (R-CANON-0), read in cross order, required `restartable, random`, confidence low.

15. External libraries or macros that the tables do not list, behind `undetermined` records: GeoStats (Se76d8fdec24: `sample`, `mean(𝒮, :Au, b)`), RecipesBase `@recipe` (S74997d6f3d8, Sc8286d4e495), MuladdMacro `@muladd` (S0e87af8dc9b), Distributions `MvNormal` through the `VoterCohort` alias (S4ec678d070f), CUDA `CuArray`, `CUDA.zeros`, `CUDA.@sync` (S415c00bf728), MacroTools `@capture` (S8f7127d01f0), GLAbstraction `GLArray` (S22ae79ebec8), SciMLBase fields `f.mass_matrix` and `callback.discrete_callbacks` (S651091f8d0a), the Pylon `Wrapper` module (S1590d90ebce), Polynomials `fit` result `f` (S166ffd69113), ImageCore, Arrow. Rows for these would settle the status of the candidates.
