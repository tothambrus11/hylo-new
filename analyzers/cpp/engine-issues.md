# Engine issues found by the C++ front ends

Cases where the shared engine (`analyzers/common/engine/`, state of 2026-12-06) produced a wrong
or no record from facts that I believe are correct. The front end does not compensate for them.
Each entry gives the facts (abridged only where marked) and the record I expect.

## E1. Loop with an index that is a non-linear function of the induction variable: crash, no record

**Seen on:** google/snappy `snappy_unittest.cc:1211` (and three sibling loops at 1189-1211), and
loops of the same shape in venkamikaze/bitriot and acm-vit/reverse-coding-2022-solutions (the
engine log of every pilot run lists them as `AttributeError: 'Unit' object has no attribute 'pos_used'`).

**Minimal reproduction** (`for (uint8_t len = 1; len <= 64; ++len) { dst[4 | ((len - 1) << 2)] = 7; assigned++; }`
with `uint16_t dst[256]` a local):

```json
{"fact":"site","id":"f0.L1","lvl":"P0","anchor":{"path":"eng1.cpp","line":5,"col":3,"token":"for"},"construct":"loop",
 "function":{"id":"eng1.cpp:f@2","name":"f","qualified":"f","kind":"function","lvl":"P1"},
 "loop":{"syntax":"c_for","lvl":"P1",
   "induction":[{"name":"len","kind":"integer","init":{"kind":"const","value":1},"bound":{"kind":"const","value":65},"updates":[{"delta":1}]}],
   "accesses":[{"value":"v0","index":{"unknown":true},"mode":"write","syntax":"subscript"}],
   "effects":[{"kind":"update","var":"assigned","op":"+","rhs":"const","var_type":"int","lvl":"P2"}]},
 "values":[{"vid":"v0","expr":"dst","lvl":"P1","binding":{"name":"dst","id":"eng1.cpp:f@2#dst@3:12","decl":"local","reassigned":false},
            "types":[{"spelled":"uint16_t[256]","canonical":"uint16_t[256]","via":"declaration","lvl":"P2","element":"uint16_t"}]}]}
```

`python3 -m engine --level P2 ...` prints `engine: site f0.L1: AttributeError: 'Unit' object has no attribute 'pos_used'`
and emits no record (the same happens with `index: {"var": true}`, which earlier versions of the
front end emitted for this access).

**Expected:** one `index_loop` record (kind family `loop`), stages `for_each (terminal)`, one source
`dst` with role `sink` (written only), class `fixed_array`, mutation `assign`; access `random` (the
positions are not a unit-step sequence, `R-LOOP-2` last bullet / `R-ACC-1`, provided access is
contiguous) or `unknown` if the engine treats an `unknown` index as undecidable; `early_exit: count`
(the bound 65 is not the size of `dst`, `R-LOOP-4`). Not a crash.

## Conformance at spec v2 (front end 0.3.0, engine 2.0.0, 2026-12-06): failures whose facts I believe are right

Classified from the per-level reports in `conformance-results.md`. The facts are in
`/home/user/research-work/main-cpp/conf*/w<LEVEL>/facts.<LEVEL>.jsonl`; the engine was being changed in parallel while
these were taken, so some may already be fixed.

| Idiom | Level | What fails | Facts the front end supplies |
|---|---|---|---|
| I113.a, I114.a | P2-F | class of the source of `std::span<const int>(v).subspan(...)` | the temporary's type `std::span<const int>` (P2, `via: constructor`) and `v` as its argument; whether the class is the span's (`slice_view`) or the viewed vector's is an engine/expected-record question (R-CANON-0 identity views) |
| I117.a | P2-F | `std::strlen(s.c_str())` is not an access `raw_view` | stage `c_str` (method) whose result is `passed` to `strlen` with `callee` origin; the ISO C list (T3) is the engine's |
| I129.b, I130.a/b, I141.a | P2-F | retraversal group / passes | both traversal sites with the same binding ids of their sources (R-PASS-2 P1-P5 are engine rules) |
| I131.a, I133.a, I139.a, I171.a | P2-F | `idiom` (and for I139 `context.generic`) | loop facts with induction variables, accesses and effects as before |
| I132.a | P2-F | loop over `idxs` with `a[idx]` | loop with `element.names: [idx]` and access `a` at index `{terms: [{ivar: idx, coef: 1}]}` (R-UNIT-3a: element variables are loop variables) |
| I134.a | P2-F | no record for the outer index loop | outer loop with ivar `i` normalised against `m`; the inner range-for's header stage `m[i]` now carries the index in the outer induction variable (`{terms: [{ivar: i, coef: 1}]}`) |
| I170.a | P2-F | worklist loop | `condition_tests_empty` = vid of `st`, body calls `back`/`pop_back`/`push_back` on `st` |
| I174.a | F only | no record for `std::copy(..., std::ostream_iterator<int>(os, " "))` | identical to P2/P3 (which pass) except `decl` and `result_type` from the compiler (`std::ostream_iterator<int>`) |
| I183.a | P2-F | `consumption.mode` of `auto [a, b] = arr` | stage `{name: "=", syntax: "pattern", arity: 2}` with a literal index argument, result `bound` |
| I200.a | P2-F | `site_status` of `std::regex_search(s, std::regex(...))` | stage `regex_search` qualified `std`, argument `s` typed `std::string`, a `std::regex` temporary |
