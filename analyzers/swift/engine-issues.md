# Engine issues found with the Swift front ends

Cases where the shared engine (`analyzers/common/engine/`) produced a record that disagrees with
`spec/conformance/expected.jsonl` although the Swift facts carry what the codebook needs.
Nothing here is compensated in the front end.

Reproduce: facts in `analyzers/swift/conformance/{P2,P3,F}.facts.jsonl` (written by
`tools/conformance_report.py`); from `analyzers/common` run
`python3 -m engine --facts ../swift/conformance/F.facts.jsonl --language swift --level F --repo conformance --commit 0000000000000000000000000000000000000000 --out /tmp/r.jsonl`.
Fact ids below refer to these files.

## Open

None. Re-checked against the spec-version-1 engine (oracle 201/201) after `codebook-issues.md`
section F: **E-a** (I69 `consumption.mode`) is fixed in the engine (a raw view taken through a
closure that passes it to a project function is `lazy_escape`, `passed_unknown`); **E-b** (I91) was
a front-end error, as the engine owner found: the front end replaced the `$` of the additions'
pseudo type `$StandardInputLines` by `_`; corrected in `syntax.py` (`library_return`), I91 passes.
Conformance at v1: P2 84/85, P3 84/85, F 84/85 (`conformance-results.md`).

### Former open items (state of 02:40 UTC)

| # | Idiom | Then |
|---|---|---|
| E-a | I69.a | `escapes` agreed, `consumption.mode` `scalar` instead of `lazy_escape` |
| E-b | I91.a | source class `unknown` instead of `io` (front-end cause, see above) |

## Found during development and resolved by the engine owner

Reported while both sides were changing (facts as in the files above); each was confirmed fixed by
re-running the conformance comparison at 02:40 UTC.

| # | Idiom | Symptom then | Rule |
|---|---|---|---|
| E1 | I68 insertion sort | engine crash `AttributeError: 'Unit' object has no attribute 'pos_used'`, no record | — |
| E2/E3 | I39, I42 | local lazy bindings with `binding.uses` / `binding.init.site_result` not merged | R-UNIT-2 |
| E4 | I37 | `literal_list` of `[a, b].joined()` not canonicalised to `concat` | R-CANON-10 |
| E5 | I45 (and I81 from P3) | fold `+` over Int through a lazy stage recorded `sequenced` | R-ORDER-2 |
| E6 | I43, I44 | `a.lazy.map {…}` returned or passed recorded as eager `materialize` | table `lazy_if_lazy_receiver`, R-SCOPE |
| E7 | I33, I38 (P3, F) | stage `result_type` not used for `consumption.into` | §5.4 |
| E8 | I56, I109 | order of a loop nest whose update is in the inner loop | R-ORDER-3 |
| E9 | I57, I58 | `bound.from_size_of` ignored (`early_exit: count`) | R-LOOP-4 |
| E10 | I103 | subscript with a `range` argument mapped to `index_read` | R-CANON-7 |
| E11 | I41 | `reversed()` on a lazy receiver: op `unknown` | table conditions |
| E12 | I101 | written subscript (`x_mode`, ir-requests.md R1) not read | R-MUT |
| E13 | I72 | searched string literal not a second source | R-OP `search_subseq` |
| E14 | I79 | `idiom: map` for a read-modify-write loop | R-IDIOM |
| E15 | I40 | lazy map indexed: `random` not derived | W16 |
| E16 | I30 | size `finite` instead of `none` for `prefix(10)` of an infinite range | R-SIZE-1 |
| E17 | I12 | `required_min` dropped `sequenced` | R-REQ-MIN |

Not engine issues: I44 at F (an instantiation record of the generic helper `projectHelper`,
prescribed by R-CTX-GENERIC 4 and absent from the expected records: suspected omission in the
expected records); I33, I38, I81 at P2 (table gap / inherent to P2, see conformance-results.md);
I94.i below F (instantiations are F-only).
