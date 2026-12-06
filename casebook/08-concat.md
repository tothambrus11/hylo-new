# 08. Concatenation of heterogeneous sources

Demonstration: [demos/08-concat/](demos/08-concat/), [output.txt](demos/08-concat/output.txt).

## 1. The problem

`concat(a, b, c)` with sources of different types gives a position that must say which source
it is in (a variant or tagged union), a capability that is the weakest of the parts, a size that
is the sum of the parts' sizes and can overflow the size type, and random access that has to
find the right part.

```rust
let c = vec.iter().chain(list.iter()).chain(deque.iter());   // three iterator types, one Item
```

## 2. Why it strains a protocol

- **Position type**: a sum type over the parts' positions; comparing positions in different
  parts needs the part index first (ordered positions, Flux 1.0).
- **Size overflow**: `size(a) + size(b)` can exceed the size type even if each part fits; a
  protocol that promises an exact size in a machine integer must either refuse, check, or wrap
  [rust disagreement 4].
- **Capability of the result**: random access with O(1) jumps only if every part is random
  access, and even then a jump costs O(number of parts) unless prefix sums are kept (D's
  documentation says so explicitly).
- **Element type**: heterogeneous parts must agree on an element or reference type.

## 3. How each design handles it

| Design | Position | Size | Capability | Source |
|---|---|---|---|---|
| C++ std (`views::concat`, C++26) | iterator holds a variant of the parts' iterators; element is the common reference | `sized` if all are | weakest part (random access if all are and the last is common) | [cpp F2.7(b): no cache]; not in libstdc++ 13, not run |
| range-v3 `views::concat` | variant; iterator 24 bytes for two vectors, 48 with a deque | **widened size type** (16 bytes here), so two `INT64_MAX`-sized parts give the exact 2^64 − 2 | weakest part | demo |
| Flux as released (`chain`) | cursor holds a variant (16 bytes for two vectors, 40 for vector/list/deque) | `size` is a plain `+` fold (`include/flux/op/chain.hpp:289-294`), **unchecked**, despite Flux's checked-overflow policy | weakest part | primary, demo |
| Flux 1.0 as proposed | ordered positions would need the part index as the major key | not described | — | [seed] |
| Rust std (`chain`) | two `Option` fields (80 bytes for three nested chains here) | **not `ExactSizeIterator`** "because of overflow"; `size_hint` saturates to `(usize::MAX, None)`; rayon's indexed chain panics on overflow instead | double-ended if both parts are; `nth` skips through a part with the part's own `advance_by` | [rust §1.8, disagreement 4] |
| Swift (swift-algorithms `chain`) | `Chain2Sequence.Index` is an enum (9 bytes) | `count` uses `Int` arithmetic, which traps on overflow | collection, bidirectional, random access when both parts are | [swift F], demo |
| Julia Base | `Iterators.flatten((a, b, c))` (no positions) or eager `vcat` | flatten: `SizeUnknown`, `length` refuses; `vcat` allocates | iteration only; `eltype` widens (`Real` for `Int` and `Float64` parts); `vcat` promotes | demo |
| D ranges (`chain`) | no positions; a `Chain` holds all source ranges | `length` sums `size_t` (`std/range/package.d:1319-1327`), no overflow check (code reading) | random access if all parts are; docs warn that "lengths of the ranges in the chain have to be added up for each random access operation" (`:958-961`) | primary |
| EoP | not applicable (no adaptors) | — | — | — |
| Shallow tier | Scala `LazyList` documents that `++` is strict in its parameter (not tested by the survey) | — | — | [shallow §15 item 5] |

## 4. Demonstration

From `output.txt`:

- range-v3: `concat(vector, vector)` and `concat(vector, deque, vector, deque)` are random
  access and sized; `concat(vector, list)` is bidirectional. Iterator sizes 24 and 48 bytes
  against 8 for a vector iterator.
- Flux v0.4: `chain(vector, vector)` random access and sized; `chain(vector, list, deque)`
  bidirectional. **`flux::chain(iota(0, INT64_MAX), iota(0, INT64_MAX)).size()` returns −2**
  (signed overflow, undefined behaviour in C++; built without `NDEBUG`, so Flux's own overflow
  policy was "error" and was not consulted).
- range-v3 returns 18446744073709551614 for the same sizes.
- Rust: `size_hint` of `(0..usize::MAX).chain(0..10)` is `(18446744073709551615, None)`;
  `.nth(usize::MAX)` returns `Some(0)` immediately. Compile check: `chain(..).len()` is
  rejected.
- Swift: `chain(0..<Int.max, 0..<10).count` **traps** (exit status 132).
- Julia: `length` of a flatten of two ranges throws `ArgumentError`; summing the two lengths by
  hand wraps silently to −9223372036854775799.

Confirmed: [rust §1.8] (std refuses an exact size for `Chain`). New: Flux v0.4 `chain::size`
overflows silently; range-v3 avoids overflow by a wider size type; Swift traps; Julia refuses.
Not run: C++26 `views::concat` (missing from libstdc++ 13), D.

## 5. Design positions

| Position on size overflow | Designs |
|---|---|
| Refuse an exact size for concatenation | Rust std, Julia `flatten` |
| Exact size in a wider integer | range-v3 |
| Exact size, checked at run time (trap or panic) | Swift (swift-algorithms), rayon |
| Exact size, unchecked | Flux v0.4, D (by code reading) |

| Position on jumps | Designs |
|---|---|
| Random access when all parts are, O(parts) per jump | range-v3, Flux, D (documented), swift-algorithms |
| No jumps (iteration only) | Rust (except `nth` delegation), Julia |

## 6. What usage data could tell us

The deciding frequencies are **how often concatenations mix source types** (vector with list,
array with generator) versus concatenating values of one type, **how often a concatenation is
then indexed or measured** (`size`, `count`, random access) rather than iterated, and how many
parts concatenations have. Overflow itself is almost certainly rare in practice; what usage data
can show is whether exact size on concatenations is relied on at all (`len()` after `chain`
does not compile in Rust, so the proxy there is `collect` followed by `len`).
