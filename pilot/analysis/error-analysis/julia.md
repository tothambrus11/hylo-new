# Julia: root causes of analyzer–label disagreement (pilot, engine 1.1.0+2026-12-06.4726eeb08697)

Diagnosis only: nothing in analyzers, spec, labels or analysis code was changed. Every case is in
`error-analysis/julia/cases.jsonl` (task id, anchor, label and analyzer values, cause, defect id, blame, one-line
explanation). Helper scripts: `/home/user/research-work/error-analysis/julia/` (`build_cases.py`, `causes.py`,
`assemble.py`, `add_supp.py`, `finalize.py`, `const_index.py`, `const_sample.py` with
`const_sample_classified.json`, `inst.py`).

## Method

Only cases on which the two labellers agree are used. Matching and loading reuse `pilot_data.py` and
`run_analysis.py`.

| set | definition | level | population | analysed |
|---|---|---|---|---|
| false detections | sample-A task, both labellers "no site", level reports the task anchor | P2 | 28 | 28 (of 127 sample-A tasks P2 reports) |
| misses | site both labellers wrote at the same anchor in a sample-B region, not reported at that anchor | P2 | 46 | 46 (of 324 sites both labellers wrote) |
| field errors | exact label from both labellers at the task anchor, level record there, and the level differs on a field the labellers agree on (needed class, core required axes, structure class, operation sequence, kind) | P2 / P3 / F | 62 / 62 / 21 | all (of 90 / 90 / 29 matched sites) |
| supplementary | both labellers wrote a site at another anchor (same line or relocated), level reports the task anchor | P2 | 7 | 7 |

No set exceeded 80 cases, so nothing was sampled (the seed in `build_cases.py` was not needed). The source was
opened for every case, and in most cases the facts file too. P3 records equal P2 records on 60 of the 62 matched
field cases (P3 typed two values), so P3 shares P2's causes, except that type causes become "P3 has no types"
(INFO). Cause codes and blame mapping are as in `swift.md`: FE, ENG and TAB are analyzer faults; CB is the codebook;
LAB the labels; ANCH/CMP the comparison; INFO is the information ceiling of the level, reported separately.

## Cause shares per case set

| set (n) | FE | ENG | TAB | CB | LAB | ANCH/CMP | INFO |
|---|---|---|---|---|---|---|---|
| P2 false detections (28) | 4 | 11 | 4 | 1 | 0 | 0 | 8 |
| P2 misses (46; 17 regions) | 4 | 1 | 23 | 18 | 0 | 0 | 0 |
| P2 field errors (62) | 19 | 19 | 11 | 1 | 0 | 0 | 12 |
| P3 field errors (62) | 12 | 15 | 3 | 1 | 0 | 0 | 31 |
| F field errors (21) | 9 | 4 | 1 | 0 | 0 | 0 | 7 |
| supplementary anchor-differs (7) | 4 | 3 | 0 | 0 | 0 | 0 | 0 |

At P2, 31 of the 62 field errors have only the structure class wrong. The other 31 have a headline field wrong
(needed class, core axes, operations or kind); of those 31, 28 are analyzer defects, 2 are information and 1 is
codebook.

### Blame split (P2, all three sets, n = 136)

| analyzers | codebook | labels | comparison | information ceiling |
|---|---|---|---|---|
| 96 (71 %, 95 % CI 62–78) | 20 (15 %, 10–22) | 0 (upper bound 2.7 %) | 0 (upper bound 2.7 %) | 20 (15 %, 10–22) |

Per set: false detections are analyzers 68 % (49–82), information 29 %, codebook 4 %. Misses are analyzers 61 %
(46–74), codebook 39 % (26–54). Field errors are analyzers 79 % (67–87), information 19 %, codebook 2 %. At P3 the
split is information 50 %, analyzers 48 %. At F it is analyzers 67 %, information 33 %.

Confidence: field errors (62 tasks, 31 repositories) are good to about ±11 points, and false detections (28 tasks,
21 repositories) to about ±17. The miss set is strongly clustered: 46 sites from 17 regions in 14 repositories, and
22 of the 46 come from one 50-line block of `xlsx-colors.jl`. All 11 `prefix * "rgb"` concatenations (CB) and 4 of
the `strip`/`uppercase` misses (TAB) sit there. Counted by region, the codebook accounts for 6 of 17 regions and the
analyzers for 15 (regions can have both), so the 39 % codebook share of misses is an upper estimate. No label error
was found in any firm case. One case (`for S in read_types`, test/runtests.jl:30) is a partial label error: both
labellers omit the `push!` sink that R-UNIT-3 requires; the needed-class error there is still the analyzer's.

## The ten most frequent concrete defects

Recovery estimates are unweighted, on the firm subset of P2: needed class 0.822, core axes 0.756, operation sequence
0.867 and structure class 0.433 on 90 sites; recall 0.858 on 324 sites; firm precision ≈ 0.78 on 127 tasks. One case
is about 1.1 points of field accuracy, 0.3 points of recall and 0.8 points of precision.

| # | defect (cause) | cases (P2 / P3 / F) | example | estimated recovery |
|---|---|---|---|---|
| 1 | **TAB-julia-missing-ops** (TAB): `julia.json` has no rows for `size`, `join`, `keys`/`values` (map projection), `split`, `strip`, `uppercase`, `replace`, `findall`, `only`, `Statistics.mean`, or `ccall` with `Ptr` arguments (R-ACC-3 raw view). `size(x, d)` is therefore never a site, although R-CANON-14 makes it one. | 19 miss + 2 field / 2 / 0 | `c = mod1(idx, size(v,2))` (makierecipes pipeline_integration.jl:69); `split(img_name, ".")[end]` | recall **+6 points** (19/324); kind and operation sequence +2 |
| 2 | **CB-string-star-concat** (CB): R-CANON-10 names literal lists, `vcat`, `[a; b]` and Swift array `+`, but not Julia string `*`. Both labellers read `prefix * "rgb"` as concat; table and engine follow the codebook. | 11 miss (1 region) | xlsx-colors.jl:309 | recall +3, once the codebook decides (all in one block) |
| 3 | **TAB-julia-returns** (TAB): Base globals, fields and returns missing from the table: `Expr.args`, `IOBuffer.data`, `LOAD_PATH`, `ENV`, `zeros(T, n)`, `falses`, `range`/`LinRange`, `task_local_storage()`, `TOML.parsefile` | 2 FD + 7 field | `ast.args[end]` with `ast::Expr`: class unknown | structure class +8, precision +1.6 |
| 4 | **ENG-excl1-literal-key** (ENG; the front end also drops the literal): a Symbol- or String-literal subscript key (`d[:x]`, `d["k"]`) is keyed (R-EXCL-1); Julia arrays cannot be indexed by either. The Julia front end reduces the key to `{"var": true}`, and the engine has no rule for literal keys. | 8 FD | `CS[:v_limit]`, `result.posteriors[:x1]`, `conf["params"]["backend"] = …` | precision **+6 points** |
| 5 | **FE-typed-empty-literal** (FE): `CircuitGate[]` / `CartesianIndex[]` (typed empty array literal) is reported as a zero-argument subscript whenever the type name is not a Base or same-file name | 2 FD + 2 field | `teardown = CircuitGate[]` | precision +1.6, structure class +2 |
| 6 | **ENG-site-result-type** (ENG): a binding from another site's result (`x = dat[:, 1]`, `inputs = …`) gets no class | 4 field | `x[end]` with `x = dat[:, 1]` | structure class +4 |
| 7 | **TAB-julia-container-ctors** (TAB): `Tuple(...)`, `Dict(gen)`, `|> Tuple` are not collect rows, so the site stops early and is anchored on the wrong token | 4 miss | `types = unique(map(typeof, vals)) |> Tuple` | recall +1.2 |
| 8 | **FE-interpolation-missing** (FE): no candidates inside `$( … )` in strings (as in Swift) | 3 miss | `"…$(length(INDEXED_PALETTE)-1)…"` | recall +1 |
| 9 | **FE-derived-induction / FE-sink-derivation** (FE): accesses through an index derived from or destructured out of the induction variable (`i = n + 2 - it`, `mm, nn = k.I`), and `push!` of a value built from the element over several statements, are not attached to the loop; they become separate access sites | 4 supplementary + 1 field | `ka[nn]` in `@distributed for k in rr; mm, nn = k.I` | precision +3 on these tasks (they count as misses of the exact anchor) |
| 10 | **ENG-zero-arity-subscript / FE-user-def-shadow / FE-julia-pattern-arg / FE-loopvar-element-type** (each 2): `r[]` (Ref dereference) mapped to `index_read`; `accumulate` defined in the same file or explicitly imported from the project still mapped to Base's `scan`; the literal pattern of `endswith`/`startswith` not made a second source (Swift's front end does this); loop variables not given the element type of a declared container | 2 + 2 + 2 + 2 | `err[]` with `err = Ref{UErrorCode}(0)`; `endswith(filename, ".json")` | precision +3, structure class +4, core axes +1 |

Single-case engine defects that touch the headline fields at P2 (and P3, unchanged):
- `A[idx] .= 1` is not `fill`, and `xg .= x2` is not `copy`.
- `haskey.(Ref(d), t)` makes `Ref` a zip source.
- `isnothing(j) ? nothing : v[j]` gets a position requirement, although R-RESULT exempts "compared only with the end
  and immediately dereferenced".
- `T[1, 2]` is canonicalised to `front` from the first index only.
- `Array(t)[1]` is not canonicalised to `front`.
- `pop!` reached through a loop's body calls loses the table's `at_back`.
- `map(...) |> collect` has its collect dropped (R-CANON-4) although `map` is eager.
- `params[2:end]` (an eager slice) gets no `finite`.
- `k[:, r]'` (an eager slice copy) gets kind `access`.
- `push!(LOAD_PATH, x)` makes `x` an input sequence.
- `i.u[3:4] = rhs` is not a copy into the slice.
- A loop nest against storage order on untyped arrays gets access `unknown` instead of R-ACC-CONV `random`.
- `view(y, l:r)` makes the range a second source.

## Constant-index accesses on tuples, sizes and small fixed arrays

Measured on the P2 records of every eligible unit (59,181 primary-scope sites; weighted 1/π_i in brackets) and on
the 419 sites both labellers wrote (`const_index.py`). "Constant index" means an integer-literal or `end`-relative
constant subscript (`sp[1]`, `size(x)[2]`, `T[1,1]`, `x[end]`).

| population | sites | constant-index access sites | of which tuples / size() / fixed / multi-index literal, identified from records | random class | constant-index sites in the random class |
|---|---|---|---|---|---|
| P2 records | 59,181 | 10,835 (18.3 %) [21.8 %] | 2,108 (3.6 %) [4.1 %] | 19,497 (32.9 %) [37.2 %] | 114 (0.6 % of the class) [2.5 %] |
| labels (both) | 419 | 76 (18.1 %) | 21 (5.0 %) | 45 (10.7 %) | 0 |

At P2 most receivers are untyped, so the record cannot say whether `x[1]` is a tuple. A seeded sample of 80 of the
10,835 constant-index sites (`const_sample_classified.json`, seed `julia-const-index-2026-12-06`; 41 of the 80 are
from Makie) was classified by reading the source:

| receiver | n of 80 |
|---|---|
| small fixed vector / point / quaternion / interval used as a record (`q[4]`, `dp[1]`, `zlims[2]`) | 19 |
| tuple, `Pair` or tuple-returning call (`p[2]`, `convert_arguments(...)[1]`) | 10 |
| `size()`/`axes()` result | 1 |
| other record-like (regex captures, a one-element singleton slot) | 2 |
| Makie figure grid position `fig[1, 2]` (layout API, not a sequence access at all) | 6 |
| XLSX workbook/worksheet by position | 10 |
| general array (data vector, matrix entry, list of objects) | 32 |

So about **40 % (32 of 80; 95 % CI 30–51 %)** of constant-index sites are tuples, sizes or small fixed records. That
is about **7 % of all Julia P2 sites** (18.3 % × 0.40), and a further 1.4 % (6 of 80) are not sequence accesses at all.
In the labels the "records" are mostly 2×2 matrices `T[1,1]` and two-element coefficient vectors `s1[1]`. Twenty-five
of them come from one repository (kabume__topo_1d_phc), which explains the labeller's impression that they
"dominate site counts".

They do **not** inflate the random class. Under the codebook a constant index is Δ{} (R-OP `index_read (constant k)`),
and the Julia front end emits constant indices in the normal form, so the engine records them as `single`. The Swift
front end does not, and there the same idiom fills 39–46 % of the random class (see `swift.md`). What they do inflate
are `single`, and above all `bidirectional`: `x[end]` becomes `back` with `reverse_only`.

| class shares (P2 records, unweighted [weighted]) | single | multipass | bidirectional | random | unknown |
|---|---|---|---|---|---|
| all sites | 0.571 [0.484] | 0.075 [0.079] | 0.021 [0.058] | 0.329 [0.372] | 0.003 [0.007] |
| excluding constant-index sites identified as tuple / size / fixed / multi-index literal | 0.557 [0.472] | 0.078 [0.082] | 0.022 [0.060] | 0.340 [0.378] | 0.003 [0.007] |
| excluding all constant-index access sites | 0.491 [0.421] | 0.092 [0.101] | 0.012 [0.006] | 0.401 [0.463] | 0.004 [0.009] |
| labels: all / excluding all constant-index sites | 0.623 / 0.589 | 0.131 / 0.160 | 0.067 / 0.032 | 0.107 / 0.131 | (labellers differ 0.072 / 0.087) |

Reading: about 90 % of the weighted bidirectional class is constant `x[end]`-style access. If the 40 % record-like
share of the sample holds for all constant-index sites, excluding records moves single from 0.571 to about 0.54 and
random from 0.329 to about 0.35 (unweighted). The random class itself is 95 % single variable-index accesses outside
loops (`a[i]`, "access, other index": 18,591 of 19,497). That, not constant indices, is what to examine if random
access looks too common.

## What the full level's instantiation records add

F was available for 11 units: 17,774 site records and 972 instantiation records.
- F site records are barely typed. 14,689 of 17,737 site records (83 %) have a source of class `unknown`. The typer
  reports 14 % of sites resolved, 17 % abstract and 69 % unreached over the 11 units. Top-level script and test code
  (`@testset` blocks outside functions) is run by F but never typed, because F reads types only from compiled method
  instances.
- Instantiation records exist for 417 of the 1,467 site records in generic definitions (28 %); all 1,467 have class
  `unknown` in the site record. Per instantiation they give concrete type arguments with structure class and
  provided vector: 387 contiguous_growable, 249 user_defined, 182 unknown, 158 string, 108 hash_map, 67
  multidim_array, 29 fixed_array, 19 integer_range, 16 slice_view, 12 hash_set. 46 sites are used with more than one
  class (polymorphic generic code).
- What they add: the provided side for generic code, per concrete use, which is what a gap analysis
  (provided versus required) needs. They also show that generic sites are polymorphic in practice. What they do not
  add: required capability, needed class, kind, operations or detection; those come from the site record, which keeps
  `unknown` class. The comparison reads site records only, so instantiations reach none of the accuracy figures.
  Among the 43 sample-A sites F reports, 6 are in generic definitions and **1** has instantiation records, so even a
  comparison that used them would change at most one case.

Hence "F no better than the syntax levels" for Julia. The F site records carry almost no types beyond P2: 7 of the 21
F field errors are unreached methods (INFO) and 5 are untyped top-level/test code (FE-f-toplevel-untyped). The
remaining F errors are the same rule and table defects as at P2.

## What more information would fix, and what it would not

- **Fixed by types:** the 8 INFO false detections (tuple homogeneity, receiver types from other files) and the 12
  INFO structure classes at P2, if F typed them. At F, 7 remain unreached. Type-dependent table gaps (#3) are fixed
  by inference wherever a method is reached.
- **Fixed by a test run / tracing:** only by extending F typing to top-level test code (5 F cases) and raising
  coverage. The typer's 69 % unreached share is the binding limit.
- **Not fixed by more information:** every missed candidate (#1, #2, #7, #8: missing rows, string `*`, container
  constructors, interpolation), literal keys (#4: the key is syntax), typed empty literals, zero-arity subscripts, the
  loop and broadcast rule defects listed above, the `endswith` pattern source, and every codebook case. Of the 31
  headline-field errors at P2, 28 remain at P3 and the same defects recur at F.

## Prioritised fix list

**Tables (`julia.json`)**: this gives the largest recall gain, at the lowest cost.
1. Add rows for `size`/`axes` (R-CANON-14), `join` (fold), `keys`/`values` (map projection), `split`, `strip`/
   `lstrip`/`rstrip`, `uppercase`/`lowercase`, `replace`, `findall` (filter), `only` (front), `Statistics.mean`
   (map/fold), `lastindex` once the codebook decides, and `Tuple`/`Dict`/`Set`/`NamedTuple` constructors as collect
   (#1, #7).
2. Add returns and globals: `Expr.args`, `IOBuffer.data`, `LOAD_PATH`, `ENV` (hash_map), `zeros(T, …)`,
   `falses`/`trues` (bit_array), `range`/`LinRange`, `task_local_storage`, `TOML.parsefile`, `readdir`; bare `Dict`
   (no parameters) → hash_map; `Tuple{Vararg{T}}` → fixed_array; `SparseMatrixCSC` → multidim_array (#3).
3. `Array{T}(undef, …)` → sized construction (R-EXCL-3). The `view(y, r)` row: the index argument is not a source.

**Engine**
1. R-EXCL-1 from literal keys (Symbol or String) (#4). Exclude zero-arity subscripts (`r[]`), and loops over a value
   marked `is_scalar`.
2. Broadcast assignment: `dest .= src` → copy, `dest .= scalar` → fill; `Ref(x)` in a broadcast is a scalar;
   `a[r] = rhs` → copy into a slice.
3. R-RESULT exception for `isnothing(j) ? … : v[j]`; R-CANON-12 on all indices and after a stage; R-CANON-4 only
   for lazy stages; eager slices `v[r]` are exhaustive (+finite) and kind `call`; table arguments (`at_back`) on
   loop-body calls; R-ACC-CONV in loop nests on untyped multi-index arrays; `push!` arguments are elements.
4. Carry a producing site's result class to bindings (#6, as in Swift).

**Front end (jfront, typer)**
1. Keep literal subscript keys (`:x`, `"k"`) as literals (#4). Recognise `Name[]` with an uppercase name as a typed
   empty literal (#5).
2. Emit candidates inside `$( … )` interpolation and `[a; b]` literals. Report literal `endswith`/`startswith`
   patterns as values. Give loop variables the element type of declared containers; type tuple literals of Symbols
   and types; handle 2-D comprehensions and numeric juxtaposition (`6D` is a scalar).
3. Attach accesses through derived or destructured induction variables, and `push!` sinks built from the element
   (#9). Report indices from destructured reads as held positions. Flag stage names defined in the same file or
   explicitly imported from the project (`accumulate`).
4. F: type top-level and test-script code (run it inside a function, or join the coverage trace to it), and report
   the typed share per unit. Use the 972 instantiation records in the comparison, or at least report them beside
   it.

**Codebook**
1. Decide string `*` concatenation (Julia) and `String + String` (Swift) together (R-CANON-10).
2. Add rows or decisions for `merge!` on dictionaries, `lastindex` as a size query, splatting into constructors
   (`Dict(a..., b...)`, `Core.svec(x...)`), zero-argument `v[]`, code inside DSL macros (`@sym`), and the outer loop
   whose index appears only in inner loop headers (`for k …; for x in conn[k, :]`).
3. Unit definition: decide whether constant-index access to records (tuples, `size(x)[k]`, 2×2 matrices, `Point`
   coordinates) and layout/workbook APIs (`fig[1, 2]`, `xf[1]`) are traversal sites. Today they are about 7 % (records)
   plus 1–2 % (layout and similar) of Julia sites, and they shape the bidirectional class.

**Comparison**
1. No anchor mismatch or comparison artefact was found among firm cases. The 7 supplementary "anchor differs" tasks
   are real decomposition errors (accesses that belong to a loop or a fused broadcast emitted as their own sites).
2. Report structure-class accuracy with `unknown` separate from wrong classes, and the F typed share beside every F
   figure. F "available" (ok/partial) says nothing about how much of the code F typed: 69 % of sites are unreached.
3. Use cluster-aware intervals for miss shares. One 50-line block supplies 22 of the 46 firm misses.
