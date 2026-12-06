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
