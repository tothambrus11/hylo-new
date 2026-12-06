# Gaps, batch julia/b002 (labeller L-m-julia-b002)

Each entry: task, anchor, field, readings considered, choice and reason, rules consulted.

1. **Tc5e96685a79f** `src/pylon_acquired_image.jl:21` `unsafe_wrap` — field `stages.op` / `kind_family`.
   Readings: (a) `raw_view` access site over the `Ptr{UInt8}` (R-ACC-3 lists `unsafe_wrap` among raw memory
   views); (b) no site (an array built over a raw pointer is no R-OP operation). Chose (a) because R-ACC-3
   names it; confidence low. Rules: R-ACC-3, R-OP raw_view, R-EXCL-3.

2. **T58fa7b3965b4** `test/test_ordered_dict.jl:492` `map!` — field `sources.structure.class`.
   `spec/tables/julia.json` puts `OrderedDict{$K, $V}` in class `hash_map`; schema §5.3 lists `OrderedDict`
   under `insertion_ordered_map`. R-PROV-CLASS (a) gives the table row first, so I chose `hash_map`. I also had
   to choose whether `values(d)` is a `map` stage (julia.json operations) or the source (R-PROV-7
   `lazy_adaptor`). I chose the stage reading. Rules: R-PROV-CLASS, R-PROV-7, schema §5.3.

3. **Anchor of n-ary `*` string concatenation** (T27cfe72fc8bb `src/google_routing.jl:76`, T994cc7051945
   `src/logging.jl:8`, Tb93689e9d996 `src/loop.jl:283`) — field `anchor`. Julia parses `a*b*c` as one call
   with several `*` tokens, and R-ANCHOR-1 says only "the operator token". Readings: the first `*`, or the
   last `*` (the outermost operation of the left-associated binary reading). Chose the last `*`. Rules:
   R-ANCHOR-1, R-CANON-20.

4. **T7b829700029d** `test/imputors/substitute.jl:153` `vcat(repeat(1:5, 5), ..)` — field `stages`.
   `repeat(v, n)` is not in the tables or in the R-OP table. Readings: an eager `cycle` (the range is traversed
   n times: restartable); not a site (construction). Chose eager `cycle`, confidence low. Rules: R-OP cycle,
   R-EXCL-3, R-CANON-10.

5. **Logical-mask indexing** (T59af48d88a41 `view(betas, nonmissings)`, T7b829700029d `a[mask]`,
   `wv[mask]`) — field `stages`. R-CANON-17 covers gathers by an index vector; a Bool mask is not named.
   Readings: a gather (`map` over the mask, base read at jumps); a standalone slice (R-UNIT-9). Chose the
   gather. Rules: R-CANON-17, R-UNIT-9, R-CANON-9.

6. **Core.SimpleVector and RegexMatch have no class row** (T4b530d0694fd `Size.parameters`,
   Tf61c03a57934 `eltype(c2).parameters[1]`, Tb6df9fd52b24 `m[1]`) — field `sources.structure.class`.
   Both are Base/Core types that iterate and take integer subscripts. Recorded `site` with class `unknown`.
   Rules: R-STATUS-1, R-PROV-CLASS, schema §7.4.

7. **Tdf02b05d3132** `src/meshes/Exodus.jl:90` `sortperm`, and :79/:100 `convert(Vector{Int}, x)`.
   `sortperm` is not in the tables. I read it as an eager `sort` whose output is positions (R-RESULT;
   position results are `sequenced` by O6). For `convert` of a value returned by unlisted Exodus.jl, the
   R-EXCL-3 boundary (same class) cannot be decided, so I recorded `undetermined` (external_value). Rules: R-OP sort,
   R-RESULT, R-EXCL-3.

8. **Tb6df9fd52b24** `parser.jl:14` `lowercase(m[1])` — field `stages` / `kind_family`. Readings: (a) one
   pipeline `index_read, flat_map` (R-UNIT-1: the capture is a sequence produced by the subscript); (b) an
   access site plus a separate `flat_map` site over `m[1]`. Chose (a), with the capture traversal in
   `inner_required`; confidence low. Rules: R-UNIT-1, R-CANON-21.

9. **T17b79e12deb1** `simple/LBM_2D_simple.jl:152` `1 .- BOUND'` — field `sources.required`. R-CANON-0
   says a transposing view is not removed, but only spells out `A .+ A'`. I read a lone `A'` in a broadcast
   as cross-order reads (restartable, random, R-LOOP-2); confidence low.

10. **Tdd4a809c41e0** `src/hist.jl:336` `broadcast(f, template, nbins)` — field `sources`. `nbins` is an
    untyped keyword argument that may be a scalar or a tuple. R-STATUS gives no rule for whether a broadcast
    partner is a source. I left it out of the sources and noted it.

11. **T4e51958a1af2** `src/GraphHierarchy.jl:136/138` `sparse(transpose((!iszero).(..)))` — fields
    `stages` / `sources.structure.class`. `transpose` (LinearAlgebra, R-EXCL-9) sits between the broadcast
    and `sparse`. I split it into a broadcast site (undetermined, external) and a `collect` site whose source
    is the Transpose view (`lazy_adaptor`). Order for a positional conversion to sparse: followed the R-OP
    `collect` row (`sequenced`); confidence low.

12. **Tc1574a075557** `benchmark/locality.jl:139` `shuffle(rng, copy(leaves))` — field `sources.required`.
    The R-OP `shuffle` row is for the in-place form. For the non-mutating form I used R-RW-10
    (copy-then-reorder): `Δ{finite}`.

13. **T9a0936683bc8** `plotting.jl` `A[:, ns+1]` (variable column) — field `stages`. R-CANON-12 decides
    `A[:, 1]` (front) and `A[:, end]` (back) only. I recorded a standalone eager slice with `lo`/`hi` variable
    (R-UNIT-9, R-ACC-1).

14. **Unlisted third-party libraries** (candidates recorded `undetermined` or calls excluded by R-EXCL-11;
    listed so the tables can be extended): Exodus.jl (`read_ids`, `read_sets`, `read_names`, set fields),
    Missings/DataFrames (`allowmissing`, DataFrame columns), StatsBase (`eweights`), Distributions
    (`MvNormal`, aliased as `VoterCohort`), JuMP/MathOptInterface (model containers, `MOI` status constants),
    LightGraphs/SimpleWeightedGraphs (`adjacency_matrix`, `weights`), CommonDataModel (`CFVariable`
    returned by `ds[name]`), CxxWrap-wrapped pylon module (`Wrapper.get_width`, ...), ImageCore (`colorview`,
    `normedview`), PyCall/PyPlot, DataStructures `IntDisjointSets` (the table lists other DataStructures types
    only), TranscodingStreams.
