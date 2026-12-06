# 02. Mutation through `filter` that changes the predicate result

Demonstration: [demos/02-mutation-through-filter/](demos/02-mutation-through-filter/),
[output.txt](demos/02-mutation-through-filter/output.txt).

## 1. The problem

If an element reached through a filter is modified so that it no longer satisfies the
predicate, the filtered sequence has in effect lost an element. A single traversal that never
looks at that element again is unaffected; a second traversal, a backward step, or a cached
position can disagree with the first traversal.

```cpp
std::vector<int> v{2, 4, 6, 8};
auto f = v | std::views::filter(is_even);
for (int& x : f) x += 1;      // every visited element now fails the predicate
for (int x : f) print(x);     // what does the same view contain now?
```

## 2. Why it strains a protocol

- **Multipass** means that repeated traversals see the same elements [cpp F2.7(d), citing
  Song P3613R0 §2]. Mutation that flips the predicate is an insertion or removal performed
  through an element reference, so a mutable, lazy, multipass filter cannot keep that
  guarantee [cpp surprise 6; seed, open question 5].
- **Position validity.** A cached first position (case 01) or a position held by the user can
  name an element that is no longer in the filtered sequence.
- **Bidirectional stepping** re-evaluates the predicate on the way back, so the backward walk
  sees a different sequence from the forward walk.

## 3. How each design handles it

| Design | Rule | Source |
|---|---|---|
| C++20/23 | normative: modification is permitted but "results in undefined behavior if the resulting value does not satisfy the filter predicate" | [cpp F2.7(d)] |
| C++ working draft (P3725R3) | now a note: UB only if the base is forward and the predicate is evaluated again for that element; recommended idiom `views::as_input | views::filter` | [cpp F2.7(d)] |
| range-v3 | same structure as the standard (cached begin, mutable references) | [cpp F3] |
| Flux as released | mutable references through `filter`; no cache, so a second traversal re-evaluates every element | `include/flux/op/filter.hpp:50-97` |
| Flux 1.0 as proposed | `filter` single-pass (mutation is then harmless); `filter_collection` yields const elements as a deterrent ("not a hard guarantee, since `const_cast` exists") | [cpp F4.10], [seed], secondary |
| Rust std | `iter_mut().filter(p)` lets the loop body mutate; each element is tested once per traversal; the iterator cannot be cloned (`&mut` items) and the predicate receives `&&mut T`, so the hazard cannot recur within one traversal | [rust §1.4, disagreement 9] |
| Swift stdlib | not expressible: no lazy adaptor is a `MutableCollection`; the filter stores a copy of its base, so writing to the array through filter positions leaves the filter unchanged | [swift D.9] |
| Julia Base | filter yields values; mutation goes through indices of the parent; every traversal re-evaluates (no cache) | [julia F1] |
| D ranges | the Flux post says the hazard exists in D [seed]; `FilterResult.front` returns `ref` to the base element (`iteration.d:1585-1590`) and `save` copies the primed state, so a saved range can hold a non-matching front (analysis, not run) | primary + analysis |
| EoP | not applicable (no adaptors); its stance on mutating algorithms is that a `Mutable` iterator gives a true reference and the algorithm's preconditions govern validity [eop F4] | [eop F4] |
| Hylo | the design writing replaces references with projections under mutable value semantics; no filter exists in either library | [hylo surprises 1-2] |

## 4. Demonstration

| Measurement (`output.txt`) | C++ std | range-v3 | Flux v0.4 | Rust | Swift | Julia |
|---|---|---|---|---|---|---|
| A: one traversal flipping each visited element: elements visited | 4 of 4 | 4 of 4 | 4 of 4 | 4 of 4 | 4 of 4 (via indices) | 4 of 4 |
| B: second traversal of the **same** filter object | `[3]` | `[3]` | `[]` | not expressible (iterator consumed; a new one gives `[]`) | `[2, 4, 6, 8]` (its own copy) | `[]` |
| C: forward pass, flip one element, walk back | 4 forward, 3 backward | — | — | double-ended: no element is seen twice | — | 4 forward, 3 reversed |

Section B is the visible consequence of the cache: the std and range-v3 views return the
element `3`, which fails the predicate, because the cached first position still points at it.
This is the undefined case of C++20/23 and of the draft's note, made observable. Compile checks
in the output: Rust rejects `clone()` on `iter_mut().filter(..)`; Swift rejects assignment
through a lazy filter subscript.

Confirmed: the single-traversal idiom of P3725R3 works in all four languages; the hazard on
re-traversal exists in std and range-v3 and appears as a non-matching element; Flux v0.4 and
Julia re-evaluate; Swift cannot express mutation through the filter; Rust cannot re-traverse
the same iterator. The seed digest says the post places the hazard in Rust as well; for std
iterators the demonstration agrees with [rust disagreement 9] that it cannot arise within one
pipeline. D was not run (no D toolchain installed).

## 5. Design positions

| Position | Designs |
|---|---|
| Mutable, multipass, cached: re-traversal can yield non-matching elements (UB by the letter) | C++ std, range-v3 |
| Mutable, multipass, uncached: re-traversal re-evaluates (a smaller sequence, consistent with the current values) | Flux v0.4, Julia (through indices) |
| Mutable but single pass: hazard cannot recur | Rust, Flux 1.0 `filter`, C++ `as_input | filter` |
| Multipass but immutable elements | Flux 1.0 `filter_collection` (const by convention), Swift (by type), think-cell (predicate sees const) |
| Value semantics: the view never observes later writes | Swift |

## 6. What usage data could tell us

The deciding frequency is **the share of filter traversals whose loop body writes to the
element and where the written member is read by the predicate**, split by whether the same
filter object is traversed again afterwards (the only case where behaviour differs between the
designs) [cpp question 3]. A cheaper proxy: non-const reference bindings in range-for loops
over a filter view, and mutating algorithms applied to filter views. If writes that flip the
predicate occur almost only in single traversals (the P3725R3 example), single-pass `filter`
loses nothing.
