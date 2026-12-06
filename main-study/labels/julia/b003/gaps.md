# Gaps, batch julia/b003 (labeller L-m-julia-b003)

Entries follow guide section 7: task, anchor, field, readings considered, choice, rules consulted.

## Codebook gaps

1. **hcat literal and adjoint.** T549ea0b5bc92 `src/post.jl:223` and `:242` (`reshape([X[:] Y[:] Z[:]]', :)`), T63f74dca3395 `src/loading.jl:170` (`hcat(a, b)`). Field: `stages`/`kind`. R-CANON-10 lists `vcat`/`[a; b]` but not horizontal concatenation. Readings: concat; no site. Chose `concat` (eager), one source per operand. The adjoint `'` of the new matrix has no op in the vocabulary (R-CANON-0 keeps transposing views but gives them no op), so it is not recorded as a stage. Anchor kept on the spelled last stage `reshape`. Confidence low. Rules: R-CANON-0, R-CANON-10, R-ANCHOR-7.
2. **Adjoint inside a broadcast.** T3af37ac67713 `simple/LBM_2D_simple.jl:152` (`1 .- BOUND'`). Field: `stages`, `required.access/passes/order`. No op exists for the adjoint. Chose a single `map` (broadcast) stage, with BOUND read against storage order (`restartable`, `random`, R-LOOP-2) and order `none` (a positional permutation). Confidence low. Rules: R-CANON-0, R-LOOP-2, R-ORDER.
3. **Logical (Bool-mask) indexing.** T754eb33e752a `src/initialize.jl:75` (`tmp[algebraic_eqs]`), T63f74dca3395 `src/loading.jl:156`, `:168`, `:169` (`x[mask]`). Field: `stages`, `required.access`. R-CANON-17 covers index vectors, not Bool masks. Readings: (a) R-CANON-17 gather with `random` on the base; (b) zip+filter over base and mask. Chose (b): mask positions only increase, so a lockstep forward scan costs the same (R-REQ-0). Confidence low. Rules: R-CANON-17, R-ACC-1, R-ZIP-FIN.
4. **OrderedDict class.** T09e85fc46d18 (test_ordered_dict.jl:68, 75, 90, 93, 118, 122, 126). Field: `structure.class`, `required.order`. The julia table row lists `OrderedDict{K, V}` as `hash_map`, but schema §5.3 lists OrderedDict under `insertion_ordered_map`. Followed the table (R-PROV-6a): class `hash_map`. Kept `order: sequenced` for collect into or out of it, because its iteration order is insertion order (the R-OP collect row says "into hash container: no sequenced"). Rules: R-PROV-6, R-OP collect, R-ORDER O4.
5. **Basis for values of type Any that are not parameters.** Td17756fc7cce `_pubbot/src/util.jl:81-82` (values of the `Dict{String,Any}` returned by `TOML.parsefile`), T855642d09f36 `src/FunctionCall.jl:76` (`f.methods` through a repository `getproperty` that returns a `Dict{Symbol,Any}` slot), Te7da0147d898 `src/user.jl:403` (`typeof(dim).parameters[1]`). Field: `status_basis`. None of the five labeller bases fits a stdlib or repository value whose type is `Any`. Chose `generic_unconstrained` as the closest. Rules: R-STATUS-3.
6. **Parallel assignment of a tuple literal.** T2b4bc1220a9e `src/adapt.jl:164` (`s1, s2 = s[1], s[end]`) and `:174` (`let (s0,si) = inf1 ? (s2,s1) : (s1,s2)`), Te7da0147d898 `src/user.jl:402` (`unit, dim = units[i], dims[i]`). Field: `site_status`. Readings: (a) not a candidate (assignment syntax, no sequence value); (b) R-UNIT-11 destructuring of a tuple whose element types are not visible, which is `undetermined` with basis `tuple_homogeneity` by R-EXCL-4. Chose (b), as the literal reading of R-UNIT-11/R-EXCL-4. Confidence low. Rules: R-UNIT-11, R-EXCL-4, R-STATUS-3.
7. **Pair treated as a non-sequence.** Td17756fc7cce `_pubbot/src/util.jl:78` (`first(s)` with `s::Pair{String,String}`). Field: `site_status` of `first`. Base's Pair is iterable, but no table row lists it. Treated `first(s)` as field access (not recorded). The enclosing `length(first(s))` is recorded as `count` over a String. Rules: R-STATUS-1.1, R-EXCL-4.
8. **unsafe_store! on a Ptr.** Td9053f4e0b5c `src/aiffplay-audioqueue.jl:205`, `:210`. Field: `sources` (sink). `unsafe_store!(p, x, i)` is not in the operation table. Treated it as an index write on the `raw_buffer` sink at the loop index. Rules: R-PROV-6d, R-UNIT-3.
9. **split with a one-character string separator.** T549ea0b5bc92 `src/post.jl:146`, `:147`. Field: `required.passes` of the haystack. The R-OP split row gives the pattern `Δ{multi, sequenced}` but says nothing about the haystack (the replace and search_subseq rows give it `multi`). Chose the row as written: haystack `Δ{finite, sequenced}`. Rules: R-OP split, R-SCOPE-TEXT.

## Third-party libraries not in the tables (candidates recorded as undetermined, or sites decided by uses)

- Glob.jl `glob` (T549ea0b5bc92)
- JLD2 `@load` (T549ea0b5bc92; variables it defines)
- IterTools `iterated` (T5059c4f63ebe)
- TestItems `@testitem` (T08737e414e3c; all candidates are `external_macro`)
- PromptingTools / RAGTools `AbstractChunkIndex`, `get_chunks`, `get_embeddings` (T63f74dca3395)
- DiffEqBase `CallbackSet` (T754eb33e752a)
- MLJModels `models` (T4703570a73c3)
- PyCall `PyDict`, PyObject indexing and calls (Tcfddf599c5ba)
- DimensionalData `dims` (T97c25c0cce1e)
- LinearSolve `solve(...).u` (T7caa64db5257)
- Polynomials `fit` (T965744c12547)
