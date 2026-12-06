# Julia: sequence and collection protocols

Workstream A, deep tier. Template: `CONVENTIONS.md`.

## Sources and pins

| Short name | Source | Pin |
|---|---|---|
| `J:` | `github.com/JuliaLang/julia`, Base source and the manual (`doc/src/...`) | tag `v1.12.7`, commit `6d172b025e4befc4d274d9fbc9339917a8a86b65` |
| `TX:` | `github.com/JuliaFolds2/Transducers.jl` (maintained fork; version 0.4.85) | `d1d9747025389956a325e33541dc21b19a8a7df6` |
| `SB:` | `github.com/JuliaFolds2/SplittablesBase.jl` | `540eb0eece44532d0353622a7dbb0635ae68d789` |
| `DS:` | `github.com/JuliaCollections/DataStructures.jl` | `5bdf98b2310381792ce030b7729746eb17a8a4f9` |
| `OC:` | `github.com/JuliaCollections/OrderedCollections.jl` | `3e99c4b5ebd46a26153a477b21ee370c97e91daa` |
| `DI:` | `github.com/andyferris/Dictionaries.jl` | `13189ecc245dfb40aa61d5a6b4cfd275b704b815` |
| `TB:` | `github.com/JuliaData/Tables.jl` | `f08744e32b934ce8751c30c3d78858e06799d07d` |

Citations are `prefix path:line` in shallow clones at these commits (clones live in
`/home/user/research-work/survey-julia/`, not in the repository). The manual pages under
`J: doc/src/` are the sources of docs.julialang.org for that release. Unless marked
otherwise, every claim below is **verified** against these files in this session. No
Julia toolchain was installed, so nothing was executed; behaviour claims come from
reading source, not from running it.

## Preliminary: Julia interfaces are informal

The manual opens the Interfaces chapter with "A lot of the power and extensibility in
Julia comes from a collection of informal interfaces" (`J: doc/src/manual/interfaces.md:3`).
There is no `Iterable` or `Indexable` abstract type and no conformance check. A type
"is iterable" when a method `iterate(::T)` exists; `Base.isiterable(T)` is literally
`hasmethod(iterate, Tuple{T})` (`J: base/essentials.jl:1196-1204`). The only nominal
types in this area are `AbstractArray`, `AbstractString`, `AbstractDict`, `AbstractSet`
and the trait singletons (`IteratorSize`, `IteratorEltype`, `IndexStyle`,
`BroadcastStyle`).

Consequences for measuring "which protocol level a type provides":

1. **Provided capability is a set of methods, not a declaration.** Whether
   `Iterators.reverse(x)` works is decided by whether `iterate(::Iterators.Reverse{T})`
   (or the `getindex` + `reverse(eachindex(x))` fallback) is applicable at run time
   (`J: base/iterators.jl:93-99, 124-139`). An analyzer must resolve method tables, and
   the answer can change when a package is loaded (method extension is open).
2. **Traits have defaults that can be wrong.** `IteratorSize(::Type) = HasLength()` is
   the default for every type (`J: base/generator.jl:80, 95`), so a type that defines only
   `iterate` claims a length it does not have; the manual warns about exactly this
   (`J: doc/src/manual/interfaces.md:18`). A trait value is therefore weak evidence.
3. **Semantic requirements are unstated.** Nothing in the manual says whether iterating
   an object twice yields the same sequence (see family 1, field 4). Multipass cannot be
   read off any trait; Base code uses `isa AbstractArray` as a stand-in.
4. **Complexity is a recommendation.** `getindex` on an `AbstractArray` is "recommended"
   to be "nearly constant time" (`J: doc/src/manual/arrays.md:1124`); a package type can
   define `getindex(::MutableLinkedList, ::Int)` as an O(n) walk
   (`DS: src/mutable_list.jl:118-125`). Syntax `x[i]` therefore does not imply random
   access.
5. **Dynamic typing.** Which method a call site reaches is known only after inference or
   at run time. PLAN.md D4 already lists the unresolved share as a metric; these points
   say it will be large for generic code.

---

## Family 1: the iteration protocol (`iterate`, traits, `Base.Iterators`)

1. **Names and hierarchy.**
   Generic function `iterate`; traits `IteratorSize` with values `HasLength`,
   `HasShape{N}`, `SizeUnknown`, `IsInfinite` and `IteratorEltype` with values
   `HasEltype`, `EltypeUnknown` (`J: base/generator.jl:62-66, 105-107`); hint function
   `isdone` (`J: base/essentials.jl:1167-1185`); opt-in reverse iteration through the
   wrapper type `Iterators.Reverse{T}` (`J: base/iterators.jl:111-121`); wrapper
   `Iterators.Stateful` (`J: base/iterators.jl:1397-1519`). There is no refinement graph:
   the only "levels" are (a) has `iterate`, (b) additionally has reverse `iterate`,
   (c) is an `AbstractArray` (family 2). Size and eltype are orthogonal traits.

2. **Required operations.**
   `iterate(iter) -> Union{Nothing, Tuple{T,S}}` and `iterate(iter, state)` (the manual's
   table, `J: doc/src/manual/interfaces.md:10-15`; docstring "Advance the iterator to obtain
   the next element", `J: base/essentials.jl:1188-1194`). Conditional: `IteratorSize`,
   `length`, `size`, `IteratorEltype`, `eltype`, and `isdone`, which "**Must** be defined
   if iterator is stateful" (`J: doc/src/manual/interfaces.md:20-27`). A `for` loop lowers
   to repeated `iterate` calls (`interfaces.md:37-54`). Derived: everything listed under
   "Iteration" in the collections reference (`in`, `sum`, `collect`, `foldl`, `first`,
   ...), plus `Iterators.rest(itr, state)` (resume from a saved state,
   `J: base/iterators.jl:631-688`) and `Iterators.peel`.

3. **Positions.**
   No public position concept. The state "is generally considered an implementation
   detail private to the iterable object" (`J: doc/src/manual/interfaces.md:33-34`), and
   "may be anything" (`J: doc/src/base/collections.md:25`). In practice it is often a
   position: an `Int` index for `Array` (`J: base/array.jl:901`), a byte index for
   `String` (`J: base/strings/string.jl:430`), a slot index for `Dict`
   (`J: base/dict.jl:700-703`), a tuple holding the state of the `eachindex` iterator for
   a generic `AbstractArray` (`J: base/abstractarray.jl:1232-1236`), a list node for
   `MutableLinkedList` (`DS: src/mutable_list.jl:40-41`), and `nothing` for `EachLine`
   (`J: base/io.jl:1242-1245`). No equality or order is required, there is no end state,
   and nothing says when a state becomes invalid. The one explicit invalidation statement
   I found is on `pairs`: "Mutation of the bounds of the underlying array will invalidate
   this iterator" (`J: base/iterators.jl:240`).

4. **Traversal model.**
   Pull, with read and advance fused into one call that returns `(element, newstate)`.
   **Single pass versus multipass has no protocol expression.** The manual says nothing
   about iterating an object twice (searched `J: doc/src` for "more than once", "twice",
   "again", "multiple times"; no hit in this sense). Multipass is nevertheless assumed in
   several places, each time by calling `iterate(itr)` again from the start:
   `Iterators.cycle` (`J: base/iterators.jl:993-1000`), `Iterators.product`, which restarts
   inner iterators (`J: base/iterators.jl:1161-1173`), and the `Stateful` docstring, which
   contrasts itself with "an immutable iterator [that] would restart from the beginning"
   (`J: base/iterators.jl:1408-1412`). Base uses the type `AbstractArray` as the proxy for
   "can be iterated twice": the comment "Allocating result upfront is faster (possible only
   when collection can be iterated twice)" heads a method restricted to
   `AbstractArray{Bool}` (`J: base/array.jl:2755-2767`). Another route to multipass is
   reusing a saved state: for iterators whose state is a value (all the Base containers
   above), `iterate(itr, s)` can be called with the same `s` twice. That is the Julia
   analogue of copying a forward iterator, and it is not documented as allowed or
   forbidden.
   Single-pass objects exist: `Stateful`, `Channel` (`IteratorSize` `SizeUnknown`,
   `J: base/channels.jl:731`), `EachLine`. Because emptiness tests may consume, the manual
   requires `isdone` for them; otherwise "functions that check for done-ness, like
   `isempty()` and `zip()`, may mutate the iterator and cause buggy behaviour!"
   (`J: doc/src/manual/interfaces.md:27`; also `J: base/essentials.jl:1056-1061`). `zip`
   orders its calls so stateful iterators "will not advance when another iterator
   finishes" (`J: base/iterators.jl:334-336`).
   **Mutating while iterating** is not addressed in the Interfaces chapter. The code
   shows what happens: `Array`'s `iterate` re-checks `i` against the *current* length on
   every step (`J: base/array.jl:901`), so elements appended during the loop are visited
   and shrinking ends the loop early; the generic `AbstractArray` method captures
   `eachindex(A)` once and then calls the bounds-checked `A[i]`
   (`J: base/abstractarray.jl:1232-1236`), so shrinking raises `BoundsError`. `filter!` on
   dictionaries collects keys first because "dictionary types may not support mutation
   during iteration" (`J: base/abstractdict.jl:443-446`). Concurrent iteration of a `Dict`
   is safe "provided that there are no tasks mutating" it (`J: HISTORY.md:551-554`).

5. **Direction.**
   Double-ended consumption is not offered; backward traversal is a separate iterator
   obtained with `Iterators.reverse(itr)`, which returns `Reverse{T}` and needs
   `iterate(::Reverse{T})` methods (`J: base/iterators.jl:82-121`;
   `doc/src/manual/interfaces.md:133-149`). If none exists, a fallback uses
   `reverse(eachindex(itr))` plus `getindex` (`J: base/iterators.jl:124-139`), so the default
   route to reversal is indexing. **Reversal without multipass exists**: `EachLine`
   iterates a stream single-pass (state `nothing`) but supports `Iterators.reverse` on
   seekable streams by reading 4 KiB chunks from the end (`J: base/io.jl:1242-1300`). This
   is the same split Flux 1.0 proposes (`reverse_iterable` independent of `collection`).
   `foldr` on any iterator goes through `Iterators.reverse` (`J: base/reduce.jl:192-198`).
   Support in Base and packages is listed in field 15.

6. **Jumps and distance.** Not part of the protocol. `Iterators.drop(itr, n)` advances by
   n calls of `iterate` (`J: base/iterators.jl:839-846`). No distance operation.

7. **Complexity requirements.**
   None for `iterate`. `Iterators.filter` is "guaranteed to return in Θ(1) time and use
   Θ(1) additional space ... These calls are not cached and repeated calls will be made
   when reiterating" (`J: base/iterators.jl:504-507`). No Base adaptor caches anything:
   `filter`, `dropwhile`, `flatten` and `Iterators.reverse(filter)` recompute on every
   pass. `HasLength` does not promise O(1) `length`: `String` has the default `HasLength`,
   while `length(::AbstractString)` is documented as "linear in general"
   (`J: base/strings/basic.jl:390-394`). The `last` docstring says "if it can be computed in
   O(1) time" (`J: base/abstractarray.jl:512`), yet `last(::Filter) = first(reverse(f))`
   is linear (`J: base/iterators.jl:561`).

8. **Size and finiteness.**
   `IteratorSize`: `SizeUnknown`, `HasLength` ("a fixed, finite length"), `HasShape{N}`
   (length plus `axes`), `IsInfinite` (`J: base/generator.jl:73-78`). The trait "is
   generally used to select between algorithms that pre-allocate space for their result,
   and algorithms that resize their result incrementally" (`generator.jl:83-84`). There
   are no lower or upper bound hints (contrast Rust `size_hint`). Infinite iterators are
   first class: `countfrom`, `repeated`, `cycle` (`J: base/iterators.jl:730, 1044, 991`).
   Trait propagation through the adaptors (all `J: base/iterators.jl`):

   | Adaptor | `IteratorSize` result | `IteratorEltype` | Reverse | Lines |
   |---|---|---|---|---|
   | `map` / `Generator` | inner's | `EltypeUnknown` | iff inner reversible | `generator.jl:101,133`; `iterators.jl:145` |
   | `filter` | `SizeUnknown` | inner's | iff inner | 556-560 |
   | `enumerate` | inner's | inner's | needs `length` + inner reverse | 209-221 |
   | `zip` | min-combination (finite wins over infinite; unknown poisons) | and-combination | only for equal finite lengths, else `ArgumentError` | 466-475, 483-488 |
   | `take` | `HasLength` unless inner `SizeUnknown` | inner's | no method | 776-778 |
   | `drop` | inner's (`HasShape` becomes `HasLength`) | inner's | no method | 833-836 |
   | `takewhile`, `dropwhile` | `SizeUnknown` | inner's | no method | 893, 944 |
   | `accumulate` | inner's | `EltypeUnknown` | no method | 626-627 |
   | `rest` | `SizeUnknown`, `IsInfinite` kept | inner's | no method | 693-695 |
   | `cycle` | `IsInfinite` (even when inner empty) | inner's | yes | 989-1002 |
   | `product` | `HasShape{n}` from finite parts; infinite if any infinite | per-part | yes | 1077-1093, 1182 |
   | `flatten` | `SizeUnknown` unless element type is a number or empty tuple | from inner eltype | yes | 1228-1243, 1271 |
   | `partition` | inner's (`HasShape` becomes `HasLength`) | depends on source type | no method | 1341-1356 |
   | `Stateful` | `SizeUnknown` (or `IsInfinite`) | inner's | no method | 1517-1519 |
   | `Iterators.reverse` | inner's | inner's | involution | 116-121, 146 |

9. **Mutation axes.** Not applicable: the protocol is read-only. Output goes through
   container functions (`push!`, `append!`, `setindex!`, `copyto!`, `collect`). There is no
   output-iterator or sink protocol in Base.

10. **Element access.** Values are returned. Mutable objects have reference semantics, so
    a returned element aliases the stored one; there are no proxy references and no
    lending (the garbage collector keeps elements alive). `partition` over an `Array`
    yields `view`s into the source, over other iterables freshly allocated `Vector`s
    (`J: base/iterators.jl:1368-1392`).

11. **Slices and subsequences.** No slice concept in the protocol. Suffixes come from
    `Iterators.rest(itr, state)`; prefixes from `take`/`takewhile`.

12. **Laziness and ownership.** All `Base.Iterators` adaptors and generator expressions
    are lazy and store the wrapped object in an immutable struct field (by reference for
    mutable containers). `Base.map`/`Base.filter` on arrays are eager. `filter`'s warning
    says that a non-pure predicate composed with later lazy transformations "may result
    in surprising behavior" (`J: base/iterators.jl:510-517`). Thread safety: see field 4.

13. **Safety.** `Array` iteration checks bounds itself, so mutation during iteration
    cannot read out of bounds (`J: base/array.jl:901`). Many `iterate` methods are marked
    `@propagate_inbounds` (e.g. `zip`, `Dict`; `J: base/iterators.jl:421-422`,
    `base/dict.jl:700-703`), so an `@inbounds` at the caller can remove checks inside them.
    Passing a state that the iterator did not produce is unspecified.

14. **Other axes.** Parallel splitting is not in the protocol (family 6). Async: `Channel`
    is iterable; there is no async variant of `iterate`. Contiguity and segmentation are
    not expressed; nested structure is flattened with `Iterators.flatten`.

15. **Conformance table.** "Multipass" means only that the code re-runs `iterate` from
    scratch without visible consumption; it is not promised by any document.

    | Type | `IteratorSize` | Multipass (by code) | `Iterators.reverse` | Indexable |
    |---|---|---|---|---|
    | `Array`, `AbstractArray` | `HasShape{N}` | yes | yes (via `eachindex`) | yes |
    | `AbstractRange` | `HasShape{1}` | yes | yes (eager `reverse`, `iterators.jl:144`) | yes |
    | `Tuple`, `NamedTuple` | `HasLength` | yes | yes (`iterators.jl:150`) | yes |
    | `String` | `HasLength` (O(n) length) | yes | yes (`strings/basic.jl:783`) | by byte index |
    | `Dict`, `Set` | `HasLength` | yes | no specialised method (fallback path not exercised; outcome unverified) | `Dict` by key |
    | `OrderedDict`/`OrderedSet` | `HasLength` | yes | yes (`OC: src/ordered_dict.jl:488`) | by key |
    | `DS.Deque` | `HasLength` | yes | yes (`DS: src/deque.jl:156`) | no |
    | `DS.MutableLinkedList` | `HasLength` | yes | not found | `getindex` O(n) |
    | `Generator`, `filter`, `zip`, ... | see field 8 | iff inner | see field 8 | no |
    | `Stateful`, `Channel` | `SizeUnknown` | no | no | no |
    | `EachLine` | `SizeUnknown` | no (consumes stream) | yes on seekable streams | no |

16. **Pain points and debates.**
    - The default `HasLength` makes an unannotated iterable lie about having a length
      (`J: doc/src/manual/interfaces.md:18`).
    - Stateful iterators silently break `isempty`/`zip` unless they define `isdone`
      (field 4).
    - Multipass is an unstated assumption (field 4); `cycle`'s `IsInfinite` trait carries
      the comment "XXX: this is false if iterator ever becomes empty"
      (`J: base/iterators.jl:991`).
    - Eltype: `Generator` is `EltypeUnknown` (`J: base/generator.jl:133`), so `collect`
      must infer or widen element types as it goes.
    - History: Julia before 0.7 used a three-function `start`/`next`/`done` protocol, which
      `iterate` replaced. **Unverified** as to the exact PR; `HISTORY.md` at this tag still
      mentions `start` for `Reverse{T}` in the 0.7 notes (`J: HISTORY.md:3343-3344`) but my
      grep found no entry announcing the switch.

17. **Terminology.**

    | Julia term | Neutral term | False friends |
    |---|---|---|
    | iterator / iterable (any object with `iterate`) | sequence, single-pass source | C++ "iterator" is a position; Julia's is the whole sequence |
    | state | cursor/position (private) | Flux/C++ "position", which is public, comparable and checkable |
    | `Stateful` | input iterator, single-pass source | "stateful" in Julia means the *object* mutates, not that the iterator has a state |
    | `IteratorSize` | size/finiteness trait | Rust `size_hint` (bounds); Swift `underestimatedCount` |
    | `Iterators.reverse` | reverse-iterable | C++ `reverse_view` needs bidirectional positions; Julia's does not |
    | `isdone` | non-consuming emptiness test | Java `hasNext` (required there; optional hint here) |

---

## Family 2: indexing and `AbstractArray`

1. **Names and hierarchy.** Generic functions `getindex`, `setindex!`, `firstindex`,
   `lastindex`, `axes`, `eachindex`, `keys`, `pairs`, `checkbounds`; abstract types
   `AbstractArray{T,N}` with aliases `AbstractVector`/`AbstractMatrix`, `DenseArray`,
   and the informal "strided array" interface (`J: doc/src/manual/interfaces.md:398-424`);
   trait `IndexStyle` with values `IndexLinear`, `IndexCartesian`
   (`J: base/indices.jl:15-101`); index types `CartesianIndex`, `CartesianIndices`,
   `LinearIndices`, `OneTo`. "Indexing" (family 2a: `getindex`/`setindex!`/`firstindex`/
   `lastindex`, `interfaces.md:151-158`) applies to non-arrays too (strings, dicts,
   tuples); `AbstractArray` is the multidimensional, shape-carrying refinement.

2. **Required operations.** The manual's `AbstractArray` table
   (`J: doc/src/manual/interfaces.md:213-233`): required `size(A)` and either
   `getindex(A, i::Int)` (if `IndexLinear`) or `getindex(A, I::Vararg{Int,N})` (if
   `IndexCartesian`). Optional: `IndexStyle`, `setindex!` in the matching form,
   multi-index and non-scalar `getindex`/`setindex!` (derived), `iterate` (derived from
   scalar `getindex`), `length` (`prod(size(A))`), four forms of `similar`. For
   non-traditional indices: `axes(A)` returning `AbstractUnitRange`s that are "their own
   axes", and `similar` taking index ranges. Subtyping `AbstractArray` then provides
   iteration, broadcasting, reductions, printing and so on
   (`interfaces.md:235-237, 274-303`).

3. **Positions.** Indices are first-class values: `Int`, `CartesianIndex{N}`, or any key
   type for non-arrays. `eachindex(A)` returns the efficient index set: `OneTo(length)`
   or `axes1(A)` for `IndexLinear` arrays, `CartesianIndices` otherwise
   (`J: base/abstractarray.jl:330-389`). `keys(A)` and `pairs(A)` expose them. Integer
   indices are totally ordered; `CartesianIndex` defines `isless` by reversed tuples
   (`J: base/multidimensional.jl:136`), which matches column-major iteration order.
   `CartesianIndices` and `LinearIndices` are themselves `AbstractArray`s
   (`J: base/multidimensional.jl:270`, `base/indices.jl:526`) and convert between the two
   styles by indexing (`multidimensional.jl:231-250`). An index is meaningful without its
   array as a number, but valid only against `axes(A)`; validity is checkable with
   `checkbounds(Bool, A, I...)` (`J: base/abstractarray.jl:653-699`). Invalidation:
   structural mutation (`push!`, `deleteat!`, `resize!`) shifts or removes indices; views
   become undefined if the parent's shape changes (field 13).
   **Offset axes and "do not assume 1:n".** `axes` may start anywhere; `OneTo` marks 1-based
   indices in the type (`J: doc/src/devdocs/offset-arrays.md:57-69`). The guidance is to
   "replace many uses of `size` with `axes`", "replace `1:length(A)` with `eachindex(A)`, or in
   some cases `LinearIndices(A)`" (`offset-arrays.md:24-31`). Code that ignores this can
   segfault under `@inbounds` (`offset-arrays.md:34-55`), and the `@inbounds` docstring
   uses `1:length(A)` as its example of an unsafe loop (`J: base/essentials.jl:876-884`).
   Linear indices always run `1:length(A)`, except that for an `AbstractVector` linear
   indexing *is* Cartesian indexing with native indices (`offset-arrays.md:72-79`).
   Library code that opts out calls `Base.require_one_based_indexing`
   (`offset-arrays.md:14-20`).

4. **Traversal model.** Traversal is by iterating an index set (`eachindex`, `axes`,
   `CartesianIndices`) and indexing, or by iterating values. Iterating the array itself
   delegates to `eachindex` (`J: base/abstractarray.jl:1232-1236`). Multipass is
   automatic: indices are values and the array is not consumed.
   **Why `IndexStyle` exists.** "Converting a linear index to multiple indexing subscripts
   is typically very expensive" (`J: doc/src/manual/interfaces.md:239-246`); "It is
   significantly more expensive to compute Cartesian indices from a linear index than it is
   to go the other way. The former operation requires division" (`J: base/indices.jl:58-62`).
   The trait tells generic code which index form is native, so that `eachindex` returns
   the cheap one and the fallbacks translate the other form into it
   (`base/indices.jl:69-93`). `IndexStyle(A, B)` is `IndexLinear` only if all arguments are
   (`indices.jl:98-101`), so co-iteration chooses a common fast form.

5. **Direction.** Indices can be traversed in any order; `reverse(eachindex(A))` and
   `Iterators.reverse(A)` work for every array (`J: base/iterators.jl:124-129`).

6. **Jumps and distance.** Integer arithmetic on indices; `CartesianIndex` supports `+`/`-`
   and broadcasting arithmetic over `CartesianIndices`
   (`J: base/multidimensional.jl:252-262`). Complexity: see field 7.

7. **Complexity requirements.** Only a recommendation: "It is recommended that these
   operations have nearly constant time complexity, as otherwise some array functions may
   be unexpectedly slow" (`J: doc/src/manual/arrays.md:1124-1125`). Outside
   `AbstractArray`, `getindex(::MutableLinkedList, ::Int)` walks the list
   (`DS: src/mutable_list.jl:118-125`), and string indexing is O(1) per access but not
   dense (family 4). No caches.

8. **Size and finiteness.** Always finite and sized: `size`, `length`, `axes`.
   `IteratorSize` is `HasShape{N}` (`J: base/generator.jl:100`).

9. **Mutation axes.** In-place: `setindex!` (optional; range.jl defines none, and the
   generic fallback throws `CanonicalIndexError` for an array that lacks the scalar method,
   `J: base/abstractarray.jl:1440-1455`; immutability is thus discovered at run time). There is no separate swap-only or permutable level; algorithms such as
   `sort!` and `reverse!` require `setindex!`. Structural change exists only for
   one-dimensional resizable arrays (`push!`, `pop!`, `insert!`, `deleteat!`, `resize!`,
   `splice!` on `Vector`). Output allocation is abstracted by `similar`.

10. **Element access.** `getindex` returns a value (aliasing for mutable element types).
    There are no proxy references; `BitArray` returns `Bool` values and implements
    `setindex!` separately. Non-scalar indexing copies ("non-scalar `i` should allocate a
    copy", `J: doc/src/manual/interfaces.md:155`); `view`/`@views` avoid the copy.

11. **Slices and subsequences.** `view(A, inds...)` returns a lazy `SubArray`
    (`J: base/subarray.jl:166-179`). Its axes are the axes of the index arguments
    (`J: base/subarray.jl:517-522`), so **a view generally does not share positions with its
    parent**: `view(v, 2:3)` is indexed `1:2`. A `Colon` becomes a `Slice` whose axes are
    the parent's (`J: base/indices.jl:383-391`), so `view(A, :, j)` keeps the parent's row
    indices, and an `IdentityUnitRange` index keeps any parent indices. `parentindices(V)`
    maps back (`subarray.jl:81-103`). Views of views are handled by `reindex`, which can
    "punt" to a nested `SubArray` (`J: doc/src/devdocs/subarrays.md:78-119, 237-243`).
    Views of `IndexLinear` arrays should be `IndexLinear` "to the extent that it is
    possible" (`subarrays.md:6-8`; `FastSubArray`, `subarray.jl:430`).
    `skipmissing(A)` is a filtered view that **does** share indices with its parent:
    `keys` and `eachindex` are lazily filtered parent indices, `getindex` forwards to the
    parent and throws `MissingException` at a filtered-out index, and nothing is cached
    (`J: base/missing.jl:252-261`). It is the closest Base analogue to Flux's proposed
    `filter_collection`.

12. **Laziness and ownership.** Views, `reshape`, `PermutedDimsArray`, `reinterpret`,
    `CartesianIndices` and ranges are lazy and refer to their parent. Ranges compute their
    elements on demand.

13. **Safety.** Bounds-checked by default (`BoundsError`). `@inbounds` removes checks when
    the `@boundscheck` block is inlined into the annotated region
    (`J: doc/src/devdocs/boundscheck.md:11-40`); then out-of-bounds access "may return
    incorrect results/crashes/corruption" (`J: base/essentials.jl:878-881`). `--check-bounds=yes`
    forces checks (`J: doc/src/devdocs/offset-arrays.md:54-55`). For views, "The behavior is undefined if the
    shape of the parent array is changed after `view` is called because there is no bound
    check for the parent array; e.g., it may cause a segmentation fault"
    (`J: base/subarray.jl:173-175`).

14. **Other axes.** Contiguity: `DenseArray` (contiguous, column-major,
    `J: doc/src/manual/arrays.md:1132-1135`) and the strided interface (`strides`,
    `unsafe_convert` to a pointer; "do not implement these methods if the underlying storage
    is not actually strided", `interfaces.md:413-414`). Dimensionality is part of the type.
    No segmentation trait; segmented containers (`DS.Deque` is block-linked,
    `DS: src/deque.jl:1-20`) are not `AbstractArray`s.

15. **Conformance table.**

    | Type | `IndexStyle` | `setindex!` | Resizable | Axes | Source |
    |---|---|---|---|---|---|
    | `Array`, `Memory` | Linear | yes | `Vector` | `OneTo` | `J: base/indices.jl:96`, `base/genericmemory.jl:71` |
    | `AbstractRange` | Linear | no | no | `OneTo` | `indices.jl:97` |
    | `BitArray` | Linear | yes | `BitVector` | `OneTo` | `base/bitarray.jl:114` |
    | `SubArray` | Linear if "fast", else Cartesian | if parent | no | from indices | `base/subarray.jl:430, 517` |
    | `ReshapedArray` | Linear if parent fast-linear | if parent | no | `OneTo` | `base/reshapedarray.jl:253` |
    | `ReinterpretArray` | parent's (some cases) | if parent | no | | `base/reinterpretarray.jl:250` |
    | `CartesianIndices`, `LinearIndices` | | no | no | from ranges | `multidimensional.jl:270`, `indices.jl:526` |
    | `SparseMatrixCSC` (stdlib) | Cartesian (2-d only) | yes | no | `OneTo` | `interfaces.md:253-255` |
    | OffsetArrays.jl `OffsetArray` | parent's | if parent | no | arbitrary | **unverified** in this session (repo cloned, not read) |
    | `skipmissing(A)` | parent's | no | no | filtered parent keys | `base/missing.jl:252` |
    | `DS.CircularBuffer` | (not checked) | yes | push/pop | `OneTo` | `DS: src/circular_buffer.jl:11, 76` |

16. **Pain points and debates.**
    - 1-based assumptions against offset axes, with `@inbounds` turning a logic error into
      memory corruption (field 3, 13).
    - Ambiguity of `v[i]` for vectors with offset axes (linear or native?), resolved by
      fiat (field 3).
    - The Tables.jl column interface requires columns to be "a 1-based indexable collection
      with known length ... `col[i]` for any `i = 1:length(col)`"
      (`TB: src/Tables.jl:16-21`), which contradicts Base's "do not assume 1:n" guidance.
    - Views have undefined behaviour under parent reshaping (field 13).

17. **Terminology.**

    | Julia term | Neutral term | False friends |
    |---|---|---|
    | index (`Int`, `CartesianIndex`) | position (random access, ordered) | Swift `Index` (shared with slices); Julia view indices are rebased |
    | `keys(A)` | position set | dictionary keys; for arrays these are indices |
    | `eachindex` | efficient position set | Python `enumerate` (always counts from 0/1) |
    | `IndexLinear`/`IndexCartesian` | native addressing form | not a capability level: both offer O(1) access |
    | `view`/`SubArray` | slice | Rust slice (always 0-based, contiguous) |
    | `axes` | index ranges per dimension | NumPy `axis` (a dimension number) |

---

## Family 3: broadcasting, comprehensions and generators as traversal constructs

1. **Names and hierarchy.** `broadcast`, `broadcast!`, dot syntax `f.(x)`, `x .+ y`,
   `x .= ...`, `@.`; lazy `Broadcast.Broadcasted{Style}`; `Broadcast.broadcasted`,
   `instantiate`, `materialize`; style hierarchy `BroadcastStyle` ⊃ `AbstractArrayStyle{N}`
   ⊃ `DefaultArrayStyle{N}`, plus `Style{T}`, `ArrayStyle{T}`
   (`J: doc/src/manual/interfaces.md:430-511`). Comprehensions `[f(x) for x in itr if p(x)]`
   and generator expressions `(f(x) for x in itr)` (`J: doc/src/manual/arrays.md:353-463`).

2. **Required operations.** Participants need `axes` and indexing; `Base.broadcastable(x)`
   converts other objects (`interfaces.md:447-460`). Custom behaviour:
   `BroadcastStyle(::Type)`, `similar(::Broadcasted{S}, ::Type)`, optionally binary style
   rules, `copy`/`copyto!` overrides, `broadcasted` overrides (`interfaces.md:432-445`).
   Generators require only `iterate` on their sources.

3. **Positions.** Broadcast computes over the `CartesianIndices` of the combined axes
   (`interfaces.md:670-674`); size-1 dimensions are extended. Arguments must share axes
   (or be singleton along a dimension), so offset arrays broadcast only with matching
   offsets. Generators have no positions.

4. **Traversal model.** Broadcast is index-driven internal iteration: the machinery owns
   the loop and pulls `getindex` from every argument at each output index. Non-array
   iterables are **collected first**: the fallback is `broadcastable(x) = collect(x)`
   (`J: base/broadcast.jl:733`), so a single-pass source becomes an array before
   broadcasting. Dictionaries and `NamedTuple`s are rejected ("reserved",
   `broadcast.jl:734`); strings, functions, types, `nothing`, `missing` act as scalars via
   `Ref` (`broadcast.jl:729-730`; `interfaces.md:462-474`).
   **Fusion.** Nested dot calls "are *fused* into a single `broadcast` loop ... loop fusion
   is not a compiler optimization that may or may not occur, it is a *syntactic
   guarantee*" (`J: doc/src/manual/functions.md:1103-1110`). Lowering produces nested
   `broadcasted` calls that build a `Broadcasted` tree (`interfaces.md:597-623`).
   Fusion stops at any non-dot call. Every fused function runs once per output element
   ("All functions in the fused broadcast are always called for every element of the
   result", `J: doc/src/manual/functions.md:1157`), which matters for `randn.()`.
   Comprehensions and generators: pull iteration over any iterable, with nested `for` and
   `if` clauses (`arrays.md:440-463`). Multi-`for` and filtered comprehensions are 1-d.
   A filtered generator is lowered onto `Iterators.filter` (the docstring example
   "collects a generator over Iterators.filter", `J: base/iterators.jl:529-531`).

5. **Direction.** Not applicable to broadcast (order unspecified to the user but
   implemented as Cartesian order). Generators are reversible iff their source is
   (`J: base/iterators.jl:145`).

6. **Jumps and distance.** Not applicable.

7. **Complexity requirements.** Not specified. `AbstractRange` overrides `broadcasted` to
   compute results such as `-r` in O(1) (`interfaces.md:625-636`).

8. **Size and finiteness.** Broadcast needs finite axes (it collects iterables). Generators
   inherit `IteratorSize` from their source (`J: base/generator.jl:101`); a
   comprehension over a `HasShape` source produces an array of that shape
   (`arrays.md:359-366`).

9. **Mutation axes.** `broadcast!`/`.=` write in place into a destination, through
   `copyto!(dest, ::Broadcasted)` (`interfaces.md:638-662`). No structural change.

10. **Element access.** Values; `getindex` of each argument.

11. **Slices and subsequences.** `@views` turns slices inside a broadcast expression into
    views. Not otherwise applicable.

12. **Laziness and ownership.** `Broadcasted` is lazy until `materialize`/`copy`; it is
    itself indexable and has an `IndexStyle` (`J: base/broadcast.jl:260-261`), so
    reductions can consume an unmaterialized broadcast (Transducers does:
    `TX: src/processes.jl:179`). Generators are lazy, capture variables from the enclosing
    scope, and carry the performance caveats of closures (`J: doc/src/manual/arrays.md:431-436`).

13. **Safety.** Shape mismatch raises `DimensionMismatch`. Aliasing between destination
    and sources is handled by the implementation (not studied in detail here).

14. **Other axes.** Broadcast styles let GPU arrays and sparse arrays take over the loop
    (the `SparseVecStyle` example, `interfaces.md:713-738`). No parallel splitting in
    Base broadcast.

15. **Conformance table.**

    | Argument kind | Treated as | Source |
    |---|---|---|
    | `AbstractArray`, `Number`, `Tuple`, `Ref`, `Broadcasted` | itself | `broadcast.jl:731` |
    | `AbstractString`, `Function`, `Type`, `Nothing`, `Missing`, `Pair`, `IO`, `CartesianIndex`, ... | scalar via `Ref` | `broadcast.jl:729-730` |
    | `AbstractDict`, `NamedTuple` | error | `broadcast.jl:734` |
    | any other iterable (generator, `Set`, `filter`, ...) | `collect(x)` | `broadcast.jl:733` |

16. **Pain points and debates.** Strings break the convention that
    `collect(broadcastable(x)) == collect(x)` (`interfaces.md:470-474`). Fusion is
    all-or-nothing per expression. `randn.()` against `randn()` (field 4).

17. **Terminology.**

    | Julia term | Neutral term | False friends |
    |---|---|---|
    | broadcast / dot call | elementwise map with shape extension (internal iteration) | NumPy broadcasting (same shape rules, no syntactic fusion) |
    | fusion | loop fusion, guaranteed at syntax level | stream fusion in Haskell (a compiler rewrite) |
    | generator | lazy map/filter expression | Python generator (coroutine with `yield`); Julia's has no suspended frame |
    | comprehension | eager map/filter into an array | |

---

## Family 4: strings

1. **Names and hierarchy.** `AbstractString` with concrete `String` (UTF-8), `SubString`,
   `AnnotatedString`, package encodings; functions `ncodeunits`, `codeunit`, `isvalid`,
   `thisind`, `nextind`, `prevind`, `firstindex`, `lastindex`, `eachindex`, `length`,
   `codeunits` (`J: base/strings/basic.jl`).

2. **Required operations.** The `AbstractString` docstring lists the assumptions: code
   units extracted with `codeunit(s, i)`; first index 1, last `ncodeunits(s)`; characters
   via `s[i]` at valid indices; "Only the index of the first code unit of an
   `AbstractChar` is a valid index"; encodings are self-synchronizing, "i.e.
   `isvalid(s, i)` is O(1)" (`J: base/strings/basic.jl:5-21`). `iterate` yields `Char`s.

3. **Positions.** Integer code-unit (byte) indices. Not every in-range integer is valid:
   `s[2]` inside a 3-byte character throws
   `StringIndexError: invalid index [2], valid nearby indices [1]=>'∀', [4]=>' '`
   (`J: doc/src/manual/strings.md:284-305`). `isvalid(s, i)` is the validity predicate
   (`basic.jl:110-120`); for `String` it is `checkbounds(Bool, s, i) && thisind(s, i) == i`
   (`J: base/strings/string.jl:554`). Indices are ordered integers, so a substring range
   `s[i:j]` is easy to bounds-check; the range ends must be valid indices
   (`strings.md:332-345`). `end-1` is generally invalid; use `prevind(s, end, n)`
   (`strings.md:311-330`). **`SubString` indices are rebased** to start at 1
   (`getindex(s::SubString, i) = getindex(s.string, s.offset + i)`,
   `J: base/strings/substring.jl:99-102`), so substring positions are not parent positions.

4. **Traversal model.** Iteration yields characters with the next byte index as state
   (`J: base/strings/string.jl:430-436`). Index traversal uses `nextind`/`prevind` or
   `eachindex(s)` (the valid indices, `strings.md:388-402`). Multipass: yes.

5. **Direction.** `prevind` and `Iterators.reverse(s)` (`J: base/strings/basic.jl:783-784`).

6. **Jumps and distance.** `nextind(s, i, n)`/`prevind(s, i, n)` step n characters in O(n);
   `length(s, i, j)` counts characters between indices in linear time
   (`basic.jl:376-417, 466-523, 526-569`). Byte offsets give O(1) jumps when a valid byte
   index is already known (from search functions, for example).

7. **Complexity requirements.** `isvalid` O(1) by the self-synchronization assumption
   (`basic.jl:117-119`). `length` "linear in general ... in contrast to the method for
   arrays, which is a constant-time operation" (`basic.jl:390-394`). No cached length.

8. **Size and finiteness.** `ncodeunits` O(1), `length` O(n). `IteratorSize` is the default
   `HasLength`.

9. **Mutation axes.** `String` is immutable. Mutation goes through `IOBuffer` or
   `Vector{UInt8}`.

10. **Element access.** `Char` values. Malformed UTF-8 is representable: invalid sequences
    decode as single malformed `Char`s by a longest-prefix rule (`strings.md:408-455`).

11. **Slices and subsequences.** `s[i:j]` copies; `SubString`/`view`/`@views` share storage
    (`J: base/strings/substring.jl:3-29`), with rebased indices (field 3). Nested
    `SubString`s of a `SubString` collapse onto the original string
    (`substring.jl:56`: `SubString(s.string, s.offset+i, s.offset+j)`).

12. **Laziness and ownership.** `SubString` borrows (holds a reference to) its parent.
    `eachindex`, `split` iterators (`SplitIterator`, `SizeUnknown`,
    `J: base/strings/util.jl:725`) are lazy.

13. **Safety.** Retrieval functions (`s[i]`, `codeunit`) throw `BoundsError` out of range
    and `StringIndexError` at a non-start byte. **Index arithmetic is relaxed**: `thisind`,
    `nextind` and `prevind` "behave as if there were an infinite number of characters
    padding each side of the string", so out-of-range intermediate values are allowed "so
    long as one never uses them to retrieve a character" (`basic.jl:23-36`). `nextind(s, 0)`
    is 1; `prevind(s, 1)` is 0; `prevind(s, 2, 3)` returns −1 (`basic.jl:466-509`).

14. **Other axes.** Contiguity: `codeunits(s)` is an `AbstractVector{UInt8}` view
    (`strings.md:404-406`). SplittablesBase halves strings at a byte midpoint snapped with
    `thisind` (`SB: src/implementations.jl:191-197`), which works only because of
    self-synchronization.

15. **Conformance table.**

    | Type | Index unit | `isvalid` cost | Shares parent indices | Source |
    |---|---|---|---|---|
    | `String` | byte | O(1) | n/a | `string.jl:554` |
    | `SubString{String}` | byte, rebased | O(1) | no | `substring.jl:99-110` |
    | `codeunits(s)` | byte, dense | always valid | yes (same byte numbering) | `strings.md:404-406` |

16. **Pain points and debates.** `s[end-1]` and `for i in 1:length(s)` are wrong for
    non-ASCII text (`strings.md:311-370`); "the above awkward idiom is unnecessary"
    (`strings.md:371-373`). Usage data could show how often index loops over strings occur.

17. **Terminology.** Julia's string "index" is a byte offset that must be a character
    boundary, close to Rust `str` byte indices (which panic) and unlike Swift
    `String.Index` (opaque) or Python (code point indices, O(1) because of the internal
    representation). `length` means characters; `ncodeunits` means bytes; `sizeof` means
    bytes.

**Comparison with other position models (field 3 across languages).** Julia strings have
integer, totally ordered, cheaply validated positions that may be invalid. Flux's proposal
requires positions to be totally ordered for bounds checking (`survey/seed-flux-242.md`);
Julia meets that with plain integers but needs a separate validity predicate, because not
every integer in range is a position. In EoP terms the byte index is an `Iterator` whose
`successor` (`nextind`) is O(1) amortized but whose `+ n` is O(n) (an `IndexedIterator`
over bytes, a `BidirectionalIterator` over characters).

---

## Family 5: dictionaries, sets and other non-array collections

1. **Names and hierarchy.** `AbstractDict{K,V}` (`Dict`, `IdDict`, `WeakKeyDict`,
   `ImmutableDict`, `PersistentDict`), `AbstractSet` (`Set`, `BitSet`, `KeySet`);
   packages: OrderedCollections (`OrderedDict`, `OrderedSet`, `LittleDict`), DataStructures
   (`SortedDict`, `SortedSet`, `SortedMultiDict`, `Deque`, `CircularBuffer`, linked lists,
   heaps, tries, ...), Dictionaries.jl (`AbstractDictionary`, `Dictionary`, `Indices`).

2. **Required operations.** Dicts: `getindex(d, k)`, `setindex!`, `get`, `haskey`,
   `delete!`, `keys`, `values`, `pairs`, `iterate` over `Pair`s. Sets: `in`, `push!`,
   `delete!`, `iterate`. Dictionaries.jl iterates values, not pairs
   (`DI: README.md:18, 113`).

3. **Positions.** Base: none public. The `Dict` iteration state is a slot index
   (`J: base/dict.jl:699-703`), and `Dict` keeps an `age` counter used to detect
   concurrent writes (`dict.jl:72, 160-183`). Keys act as stable, unordered handles.
   **Token APIs** exist in packages:
   - DataStructures sorted containers: a token is `(container, semitoken)`, "the address of
     a single data item ... dereferenced in time O(1)", "similar to the concept of
     iterators used by C++", with before-start and past-end values
     (`DS: docs/src/sorted_containers.md:35-63`). `advance`/`regress` are **O(log n)**,
     `status` reports invalid/valid/before-start/past-end in O(1), `compare` orders two
     semitokens "from the tree topology without any key comparisons" in O(log n),
     `t + j` is O(j + log n) (`DS: src/sorted_container_iteration.jl:130-203, 1150-1159`).
     So a validity check and a total order exist, and both cost more than O(1).
   - Dictionaries.jl: `gettoken`, `gettokenvalue`, `settokenvalue!`, `gettoken!`,
     `deletetoken!`, `iteratetoken`; dictionaries with identical `keys` share tokens, which
     allows lookup-free co-iteration (`DI: README.md:475-523`).

4. **Traversal model.** Pull via `iterate`. Order: for `Dict` "the order in which they are
   returned may vary. But `keys(a)`, `values(a)` and `pairs(a)` all iterate `a` and return the
   elements in the same order" (`J: base/abstractdict.jl:82-91, 136-144`).
   `OrderedDict`/`OrderedSet` iterate in insertion order and skip tombstones
   (`OC: src/ordered_dict.jl:478-485`; `OC: docs/src/index.md:3-13, 54`). Sorted containers
   iterate in key order. Multipass: yes for all of these.

5. **Direction.** `OrderedDict`/`OrderedSet` support `Iterators.reverse`
   (`OC: src/ordered_dict.jl:487-495`, `src/ordered_set.jl:66`); sorted containers have
   `regress`; `Deque` has reverse iteration (`DS: src/deque.jl:156`). `Dict`/`Set`: no
   specialised reverse method found. **Verified by the coordinator** on Julia 1.13.4:
   `collect(Iterators.reverse(Dict(1=>2, 3=>4)))` throws a `MethodError` (no method
   matching `keys(::Base.KeySet{...})`), so the lazy wrapper is constructed but fails
   when iterated. The same run confirms `Base.IteratorSize` returns `HasLength()` for a
   bare user-defined struct.

6. **Jumps and distance.** Sorted-container tokens only (O(j + log n)).

7. **Complexity requirements.** Sorted containers document per-operation costs
   (`DS: docs/src/sorted_containers.md:76-83` and each docstring). Base `Dict` documents
   none in its docstring. `OrderedDict` iteration cost is proportional to live plus deleted
   entries until a rehash compacts them (`OC: src/ordered_dict.jl:123-170, 478-485`).

8. **Size and finiteness.** Finite, `length` O(1) for the containers read
   (`J: base/dict.jl:706`).

9. **Mutation axes.** Insert/delete by key; value update by key; token-based update and
   delete in DataStructures and Dictionaries.jl. Keys must not be mutated
   ("the hash table may become internally inconsistent", `J: base/dict.jl:59-62`).

10. **Element access.** `Pair{K,V}` values for `Dict` iteration (`dict.jl:699`).

11. **Slices and subsequences.** Sorted containers: token ranges `t1:t2`
    (`DS: src/sorted_container_iteration.jl:1140-1146`). Base: `keys(d)`/`values(d)` views.

12. **Laziness and ownership.** `keys`/`values`/`pairs` are lazy views. Iteration of a
    shared `Dict` by several tasks is safe without concurrent mutation
    (`J: HISTORY.md:551-554`).

13. **Safety.** Missing key: `KeyError`. Sorted-container tokens: `BoundsError` for advancing
    past-end; with `@inbounds`, "undefined behavior if the token is invalid"
    (`DS: src/sorted_container_iteration.jl:130-143`).

14. **Other axes.** SplittablesBase halves a `Dict` by **slot range**, reading the private
    fields `idxfloor` and `slots`, and `amount` is the number of slots, not entries
    (`SB: src/implementations.jl:165-184`). This is a de facto slot API built on Base
    internals. Segmentation: `DS.Deque` is a linked list of blocks
    (`DS: src/deque.jl:1-20`) but exposes no segment interface.

15. **Conformance table.**

    | Type | Order | Position/token | Reverse | Splittable (SB) |
    |---|---|---|---|---|
    | `Dict`, `Set` | unspecified | none public (slot state) | not found | yes (slots) |
    | `OrderedDict`, `OrderedSet` | insertion | none (index state) | yes | not in SB's list |
    | `DS.SortedDict` etc. | key | token, O(log n) step, ordered, checkable | yes | not checked |
    | `DI.Dictionary` | insertion | token, shared between similar dicts | not checked | not checked |
    | `DS.Deque` | sequence | none | yes | not checked |

16. **Pain points and debates.** No ordered `Dict` in Base; three packages fill the gap
    with different iteration semantics (pairs versus values). Token APIs are
    package-specific and mutually incompatible.

17. **Terminology.** "Token" (DataStructures, Dictionaries.jl) is the nearest Julia term to
    a C++ iterator or a Flux position. "Semitoken" is a position without its container
    (meaningful only together with one). "Index" in Dictionaries.jl means *key*.

---

## Family 6: Transducers.jl, SplittablesBase.jl, Base parallel reductions, Tables.jl

1. **Names and hierarchy.** Transducers: transducer `xf`, reducing function `rf`,
   **reducible** ("Any object that can be passed to `foldl` and alike ... Iterators are
   automatically reducible as this is the canonical fallback implementation",
   `TX: docs/src/explanation/glossary.md:130-136`), transducible process (`foldl`,
   `foldxt`, ...), executor (`SequentialEx`, `ThreadedEx`, `DistributedEx`,
   `glossary.md:144-160`). SplittablesBase: `halve`, `amount`. Base: `reduce`/`mapreduce`
   (associativity unspecified), `foldl`/`foldr`, `Threads.@threads` with schedules,
   Distributed `pmap`/`@distributed` (not read). Tables.jl: `Tables.rows`,
   `Tables.columns`, `AbstractRow`, `AbstractColumns`.

2. **Required operations.** A reducible overloads
   `__foldl__(rf, init, reducible)`; the docstring calls it the hook for when the container
   "can provide a better reduction mechanism than the default iterator-based one"
   (`TX: src/processes.jl:103-128`). The default calls `iterate` (`processes.jl:153-174`);
   arrays and `Broadcasted` go through index loops (`processes.jl:179-225`). Transducers
   implement `start`, `next`, `complete`, `combine` (`TX: docs/src/reference/interface.md`).
   `halve(collection) -> (left, right)` must preserve order (concatenation equals the
   original) or multiset contents for unordered collections, and must eventually shorten
   (`SB: src/halve.md`). `amount` is an O(1) "approximation" of `length` that is 0 for
   empty collections and grows with `length` (`SB: src/amount.md`).

3. **Positions.** Not applicable to `foldl`. `halve` implementations use positions
   internally (index midpoints, string byte midpoints snapped with `thisind`, Dict slots;
   `SB: src/implementations.jl:92-119, 165-197`).

4. **Traversal model.** **Push / internal iteration**: the reducible owns the loop. The
   Transducers documentation argues that iterator pipelines put the source in the
   innermost loop ("Iterators are described as _pull-based_; an outer iterator ... has to
   'pull' an item from the inner iterator"), whereas with transducers the input loop is
   outermost and "An outer transducer ... 'pushes' _arbitrary_ number of items to the inner
   transducer", so "the transducers and transducible processes _own_ the loop"
   (`TX: docs/src/explanation/comparison_to_iterators.md`, sections after the two lowered
   examples). The flattening example: an iterator like `Cat` "has to track the state of the
   inner ... and outer ... iterators and conditionally invoke the outer iterator once the
   inner iterator terminates. This generates a complicated code and the compiler would have
   hard time optimizing it", while the transducer lowers to nested `for` loops (same file,
   final section). This is the same argument as the Flux post's point 6 and Rust's
   internal `fold`/`try_fold` specialisations.
   Base `reduce`/`mapreduce`: "The associativity of the reduction is implementation
   dependent" (`J: base/reduce.jl:462-465`; also 295-298); on `IndexLinear` arrays it uses
   pairwise recursion with block size 1024 (`reduce.jl:246-271, 305, 418-437`); `foldl`/
   `foldr` guarantee associativity (`reduce.jl:163, 172, 212, 222`).

5. **Direction.** `foldr` requires `Iterators.reverse` (family 1). Transducers: not studied.

6. **Jumps and distance.** `halve` needs a cheap midpoint: `SB` implements it for
   `AbstractArray`, `AbstractString`, `Dict`, tuples, `zip`, `pairs`, `Generator`,
   `filter`, `flatten`, `partition`, `product`, `enumerate`, `reverse`, `skipmissing`
   (`SB: README.md:27-48`). Adaptors are halved by halving their source
   (`SB: src/implementations.jl:227-251`); `filter` therefore halves into unequal
   parts.

7. **Complexity requirements.** `halve` "whenever implementable with cheap operations,
   `length(left)` should be close to `length(collection) ÷ 2`"; `amount` "Ideally ... O(1)"
   (`SB: src/halve.md`, `src/amount.md`). `amount` on strings counts bytes because
   character `length` "cannot be computed in O(1) time" (`SB: src/amount.md`).

8. **Size and finiteness.** `amount` is an estimate, not a bound. `Threads.@threads`
   default schedules call `length(r)` (`J: base/threadingconstructs.jl:247-248`).

9. **Mutation axes.** Not applicable (reductions). `@threads` bodies must write "only to
   locations not shared across iterations" (`threadingconstructs.jl:322-323`).

10. **Element access.** Values passed to `rf`.

11. **Slices and subsequences.** `halve` returns sub-collections (views, `SubString`s,
    `DictView`s over slot ranges).

12. **Laziness and ownership.** Eductions (`xf(itr)`) are lazy iterator transformations
    (`TX: docs/src/explanation/glossary.md:52-75`).

13. **Safety.** `@threads` loop bodies with unsynchronized shared writes "may result in
    undefined behavior" (`threadingconstructs.jl:310-316`).

14. **Other axes (parallel splitting).** Base `Threads.@threads` with `:dynamic` (default)
    or `:static` computes per-task ranges `f:l` from `firstindex(r)` and `length(r)` and
    reads `@inbounds r[i]` (`J: base/threadingconstructs.jl:243-282`): it needs an
    indexable collection with **consecutive integer indices**. `:greedy` "spawns up to
    `Threads.threadpoolsize()` tasks, each greedily working on the given iterated values as
    they are produced ... only the iterator interface is required (no indexing)"
    (`threadingconstructs.jl:354-360`). So Base offers two parallel protocols: random
    access with contiguous chunks, or a shared single-pass iterator. SplittablesBase adds
    recursive halving, which works for non-indexable but splittable structures (Dict
    slots, `flatten`, `product`), the same niche as Java's `Spliterator`, which its README
    cites (`SB: README.md:55-57`).
   **Tables.jl as an iteration protocol.** A table declares row access (`Tables.rows`
   returns an iterator of `AbstractRow`) or column access (`Tables.columns` returns an
   `AbstractColumns` whose columns are 1-based indexable with known length)
   (`TB: docs/src/implementing-the-interface.md:8-25`; `TB: src/Tables.jl:16-21`). The
   row path needs only single-pass iteration; the column path needs random access. Sinks
   choose the path, so the same data meets two capability levels depending on consumer.

15. **Conformance table.**

    | Construct | Source capability needed | Source |
    |---|---|---|
    | `foldl`, `mapfoldl`, Transducers `foldl` | `iterate` (single pass) | `J: base/reduce.jl:34-59`; `TX: src/processes.jl:153` |
    | `foldr` | `Iterators.reverse` | `reduce.jl:192-198` |
    | `reduce` on `IndexLinear` arrays | random access (pairwise) | `reduce.jl:418-437` |
    | `@threads :dynamic/:static` | `length`, `firstindex`, integer `getindex` | `threadingconstructs.jl:243-282` |
    | `@threads :greedy` | `iterate` only | `threadingconstructs.jl:354-360` |
    | Transducers `foldxt` (threaded) | `halve` + `amount` | `SB: README.md:9-14` |
    | Tables row sink / column sink | iterate rows / index columns | `TB: src/Tables.jl:16-21` |

16. **Pain points and debates.** The Transducers argument against pull iteration (field 4).
    The SplittablesBase `Dict` implementation depends on Base internals (field 14 of
    family 5). `reduce` does not promise associativity, so users must pick `foldl` for
    non-associative operators (`reduce.jl:462-465`).

17. **Terminology.**

    | Julia term | Neutral term | False friends |
    |---|---|---|
    | reducible / foldable | internally iterable source | Haskell `Foldable` (close) |
    | transducer (`xf`) | reducing-function transformer, also an iterator transformer | Clojure transducer = only the `xf'` half (`TX: glossary.md:92-99`) |
    | `halve` | split in two (spliterator `trySplit`) | `partition` (fixed-size chunks) |
    | `amount` | size estimate | Rust `size_hint` (a pair of bounds) |
    | executor | scheduler / execution policy | C++ execution policies (similar role) |

---

## Surprises

1. **Single pass and multipass are not distinguished anywhere in the protocol**, yet Base
   relies on multipass silently (`cycle`, `product`, the `Stateful` docstring) and uses
   `isa AbstractArray` as the multipass test (family 1, field 4).
2. **Reversal is independent of multipass in practice:** `EachLine` is single-pass yet
   reversible on seekable streams (family 1, field 5). This is real-world precedent for
   Flux's `reverse_iterable`.
3. **`skipmissing` is a Base filter-view that shares positions with its parent and caches
   nothing** (family 2, field 11): a working example of Flux's `filter_collection`.
4. Views generally **rebase** indices (`view(v, 2:3)` is indexed `1:2`) while colon slices
   keep parent indices; `SubString` always rebases. Julia sits between Swift (slices share
   indices) and rs-stl (slices always refer to the whole).
5. DataStructures sorted-container tokens are C++-style positions with O(1) validity checks
   and a total order, but **O(log n) `advance`**, which violates the usual "successor is
   O(1)" assumption in EoP and C++.
6. `Threads.@threads` (default schedule) requires consecutive integer indices, not just
   "random access".

## Disagreements between sources

1. `cycle` docstring: "When `iter` is empty, so are `cycle(iter)`" (`J: base/iterators.jl:960`)
   against `IteratorSize(::Type{Cycle{I}}) = IsInfinite() # XXX: this is false if iterator
   ever becomes empty` (`iterators.jl:991`).
2. `last` docstring "if it can be computed in O(1) time" (`J: base/abstractarray.jl:512`)
   against `last(::Filter)` being linear (`iterators.jl:561`).
3. `IteratorSize` `HasLength` is the default for `String`, while `length(::AbstractString)`
   is documented as linear (`J: base/generator.jl:95`; `base/strings/basic.jl:390-394`).
4. The `Stateful` docstring implies immutable iterators restart from the beginning
   (`iterators.jl:1408-1412`); `EachLine` is an immutable struct over a stream and does
   not (`J: base/io.jl:1192-1198, 1242-1245`).
5. Tables.jl requires 1-based columns (`TB: src/Tables.jl:16-21`); Base asks generic code
   not to assume 1-based indexing (`J: doc/src/devdocs/offset-arrays.md:24-31`).
6. The collections reference lists `EachLine` among types that "fully implement"
   iteration (`J: doc/src/base/collections.md:35-50`) without noting that it is single-pass.

## Questions that usage data could answer

1. Among `for x in X` loops in registered packages, what share of `X` are `AbstractArray`s,
   ranges, `Dict`/`Set`, strings, generators/`Iterators.*` adaptors, `eachline`/`Channel`
   (single-pass) and unresolved? (Needs type inference; report the unresolved share.)
2. Share of index loops `for i in 1:length(A)` versus `eachindex(A)` versus `axes(A, d)`,
   and how many of the `1:length` loops sit under `@inbounds` (the unsafe pattern of
   `J: base/essentials.jl:876-885`). Split by package age, since `eachindex` and offset axes
   arrived later.
3. Of index loops, what fraction only read `A[i]` with monotone `i` (need: single pass)
   versus access `A[i±k]`, `A[j]` with computed `j`, or write (need: random access or
   mutation)? This is PLAN.md D1's provided-versus-needed gap, measured directly.
4. How often is a non-`AbstractArray` iterable traversed twice in one function (two
   loops, or `length` followed by a loop)? This measures the reliance on undocumented
   multipass.
5. How often do custom iterable types define `IteratorSize`, `eltype`, `isdone`,
   `iterate(::Reverse{T})`? How many single-pass types (holding an `IO`, `Channel` or a
   mutable cursor) lack `isdone`?
6. Frequency of `Iterators.reverse` and `foldr` on non-array sources, and on which source
   types: is reversal of single-pass sources ever used beyond `eachline`?
7. Frequency of `view`/`@views` and `SubString`, and how often code indexes a view with the
   parent's indices (a bug class enabled by rebasing).
8. Share of dot-broadcast expressions versus comprehensions versus `map` versus explicit
   loops, by domain (numerical versus general). Broadcast sites need random access over
   shared axes by construction.
9. How often are `Iterators.filter` results traversed more than once or reversed (the
   no-cache cost, Flux question 4)?
10. Use of `@threads :greedy` versus default schedules, and of SplittablesBase/
    Transducers/Folds.jl, to see whether non-indexable parallel traversal matters.
11. Use of token APIs (DataStructures `SortedDict`, Dictionaries.jl) versus key lookup:
    do position-based dictionary APIs see use when available?

## Reproduction notes

Clone commands: `GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1 [--branch v1.12.7] https://github.com/<owner>/<repo>`
for each repository in the pin table; the commits above are what `HEAD` resolved to on
2026-12-06. Searches were plain `grep` over `doc/src` and `base/`. No code was executed.
