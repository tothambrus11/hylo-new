# 10. Unicode strings: stepping versus offsetting positions

Demonstration: [demos/10-unicode-strings/](demos/10-unicode-strings/),
[output.txt](demos/10-unicode-strings/output.txt).

## 1. The problem

A string stored in a variable-width encoding has cheap byte offsets but no cheap "k-th
character". Stepping to the next character is O(1); offsetting by k characters is O(k), and a
loop that offsets from the start at each iteration is quadratic. Some views (UTF-8 code units)
are random access in fact but not in type; others (UTF-16 offsets over UTF-8 storage) are made
fast by caches.

```swift
for k in 0..<s.count { use(s[s.index(s.startIndex, offsetBy: k)]) }   // O(n^2)
```

## 2. Why it strains a protocol

- **Complexity of offset and distance.** A protocol that ties O(1) offsets to the random-access
  level must classify strings as bidirectional; a type whose offsets are O(1) for some
  representations (native UTF-8) but not others cannot advertise it [swift C.6, surprise 4].
- **Position validity.** Byte positions are cheap and ordered, but not every byte offset is a
  valid character position [julia F4.3]; positions may need to be shared across views (Swift
  `String.Index` is common to all views) [swift C.3].
- **Caches inside value types.** A cache that makes offsets fast (breadcrumbs) must be
  published safely in a type that is shared between threads [swift C.7, surprise 7].

## 3. How each design handles it

| Design | Position | Character offset | Code-unit offset | Caches | Source |
|---|---|---|---|---|---|
| C++ std | `std::string` iterators address bytes; no code point or grapheme view in the standard library | not applicable | O(1) | none | [cpp F2.15] |
| range-v3 / Flux | no Unicode views in the versions surveyed (Flux has `split_string`) | not applicable | — | — | [cpp F3, F4] |
| Rust std | byte offsets (`usize`); `&s[a..b]` checks char boundaries (panics otherwise); `chars()` is double-ended, not exact-size | `chars().nth(k)`: O(k) | O(1) slicing | none; `CharIndices::offset` recovers positions | [rust §3, §1.3] |
| Swift stdlib | one `String.Index` for all views; `String` is bidirectional (graphemes) | O(n) documented | `utf8`: O(1) for native strings, undocumented; `utf16`: breadcrumbs | breadcrumbs: one index every 64 UTF-16 units, built lazily, published atomically; 6-bit grapheme-distance cache in each index | [swift C.6-7] |
| Julia Base | byte indices; `isvalid` O(1); invalid index throws `StringIndexError` | `nextind(s, 0, k)`: O(k) | O(1) with a known valid byte index | none; `length` is linear yet `IteratorSize(String)` is `HasLength` | [julia F4, disagreement 3] |
| D ranges | narrow strings are bidirectional only ("auto-decoding"), excluded from `hasLength` and random access | O(k) | via `representation`/byte arrays | none documented | [shallow §1 F1] |
| EoP | not applicable (no strings); `IndexedIterator` would be the level of a UTF-8 code-unit view | — | — | — | [eop F1] |
| Shallow tier | Python `str` is indexed by code point (O(1) by fixed-width internal storage); Java `String.charAt` indexes UTF-16 units; Go indexes bytes and ranges over runes | — | — | — | [shallow §13] (Python storage detail **unverified**) |

## 4. Demonstration

Instructions executed inside one operation (callgrind, deterministic), on a string of n
characters alternating `a` and `é` (1.5 n UTF-8 bytes), from `output.txt`:

| n | Swift `index(offsetBy: n/4)` (Character) | Swift `utf8` offset n/2 | Swift `utf16.count` + offset (first) | Swift `utf16` offset (second) | Swift `String.count` | Swift `utf8.count` | Rust `chars().nth(n/3)` | Rust boundary slice | Rust `chars().count()` |
|---|---|---|---|---|---|---|---|---|---|
| 10 000 | 752 517 | 232 | 425 759 | 808 | 1 780 960 | 182 | 3 695 | 25 | 9 787 |
| 100 000 | 7 502 517 | 232 | 4 205 062 | 920 | 17 800 960 | 182 | 35 301 | 25 | 97 162 |
| 1 000 000 | 75 002 517 | 232 | 42 053 326 | 1 144 | 178 000 960 | 182 | 351 692 | 25 | 970 782 |

Julia (minimum wall time, a timing measurement; no instruction counter for JIT code was set up):
`s[nextind(s, 0, n/4)]` 4.0 µs, 40 µs, 396 µs; `length(s)` 6.7 µs, 67 µs, 671 µs; `ncodeunits`
and a byte-indexed read about 20-30 ns at all sizes. Byte index 3 inside `é` throws
`StringIndexError`.

Confirmed: Swift character offsets and `count` are linear (about 150 and 178 instructions per
character); `utf8` offsets and `utf8.count` are constant for native strings, as [swift C.6]
found in the implementation although the documentation promises nothing; the first UTF-16 offset
pays a linear cost (breadcrumb construction) and later ones are nearly constant (808 to 1 144
instructions as n grows 100-fold, consistent with an O(log n) lookup) — this settles
[swift disagreement 2] in favour of the "O(log n)" comment for lookup, at this size range. Rust
and Julia character offsets are linear; byte operations constant. Julia `length` is linear while
`IteratorSize` says `HasLength` (confirms [julia disagreement 3]).

## 5. Design positions

| Position | Designs |
|---|---|
| Positions are byte offsets; character offsets walk; no cache | Rust, Julia, Go |
| One shared opaque index across views; O(1) code-unit offsets in fact, bidirectional in type; lazily built cache for UTF-16 | Swift |
| String is bidirectional only, by decoding in the range protocol | D |
| Random access by fixed-width storage | Python (per code point), Java (per UTF-16 unit) |
| No Unicode-aware view in the standard library | C++ |

## 6. What usage data could tell us

The deciding frequency is **the share of string traversal sites that offset by a character
count from a fixed position** (`index(_:offsetBy:)`, `chars().nth(k)`, `nextind(s, i, k)`,
`s.chars().count()` in a loop condition) versus sites that step or use byte offsets obtained from
searches [swift question 1; rust question 9]. Offsets by a constant (k = 1, 2) are harmless; a
loop-dependent k is the quadratic pattern. A second frequency: how often UTF-16 offsets are
needed at all (interop), which is what the breadcrumb cache pays for.
