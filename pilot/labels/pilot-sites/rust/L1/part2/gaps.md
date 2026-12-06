# Gaps and problems: labeller L1-rust-p2, Rust pilot, part 2 (codebook v1)

I worked through all 96 tasks in order. None was skipped. Each gap below gives the task, the anchor, the field, the readings I considered, the reading I chose and the rules I looked at.

## Inputs and process

1. **Commit missing for sample B tasks.** Every sample B task has `commit: null`. For repositories that also have a sample A task, I copied the commit from that task. checkouts.csv maps each repository to a single checkout, so I assumed one pinned commit per repository. Repository `ms-jpq/sad` has no sample A task, so its labels carry `commit: "unknown"`. The validator gives COMMIT-FORM warnings for this. Affected tasks: Tbdf18cd49100 and Tc7f85b2645df. I did not read `.git/` to recover the commit, because the brief forbids using git.
2. **Confidence field.** The labelling guide (written for v0) puts confidence in `notes` (`conf=...`). schema.md v1 §3 adds an optional `confidence` field and says it replaces the `notes` header. I wrote both, with the same value.
3. **Wrong line in a task anchor.** T0511207788ae gives `stylance-cli/src/lib.rs:234:20 contains`. Line 234 is `assert!(`. The `contains` at column 20 is on line 235. I labelled line 235 and marked it `anchor-differs`.
4. **Task anchor that is not a site token.** Td7ea6150c2e3 gives `allocator.rs:228:33 alloc_descriptor_sets`, which is a call to a trait method. The site is the lazy `(0..allocate).map(|_| layout)` argument on line 230. I labelled it there and marked it `anchor-differs`.
5. **Shared scratchpad (independence risk).** The session scratchpad directory is shared. It already held directories and files that appear to be other labellers' output and analyzer runs (for example `L2-rust-p2`, `L1-rust-p1`, `rust.F.jsonl`). I did not open any of them, and I kept my own helper files in a private subdirectory. For independence, labellers should get separate scratch space.

## Codebook gaps (by rule area)

### Slices that R-CANON-7 does not cover (affected 7 tasks)
- T83df15b3dbd8 `parser.rs:52:44` (`&mut headers[..]` passed to `httparse::Request::new`) and Tacfb5abb0595 `crypto.rs:262:35` (`&decoded[..]` inside `assert_eq!`).
  - Readings: (a) a `slice` access site; (b) an identity view, like `views::all`.
  - Chosen: (b). R-CANON-0 removes the view, and nothing else traverses or accesses the array at the site. So I answered **nosite**.
  - Rules looked at: R-CANON-0, R-CANON-7, R-EXCL-5, R-SCOPE.
- Tc7ffc33cb6f7 `split.rs:319:27` (`&output[ERR_RANGE]` with `const ERR_RANGE = 22..27`). Both bounds are constant, but the end is not counted from the back.
  - Readings: `drop`+`take` with literal k; `slice`.
  - Chosen: `slice` (kind access), `conf=low`.
- Tb465164f9084 and T63447b394c80: `[50..]` and `[1..]` are `drop` with a literal k. Here the only consumer is an excluded `==`, or nothing. I recorded the drop as the whole site.
- Tc7f85b2645df `argparse.rs:100` (`match exec[..] { [A, path] => .. }`). Slice patterns check `len == 2` and read two constant indices. No rule covers this.
  - Chosen: R-FALLBACK, required = used = `{random, exact}`.
- T335e1be70d1f `memory.rs:177` (`let map = &fullmap[..cnt]`). The local has four uses, and one of them passes a raw pointer to an FFI function pointer. R-UNIT-2 gives `multi_use`, but R-SCOPE gives `lazy_escape` for an escaping view.
  - Chosen: `multi_use` with `escapes: true`. The validator gives an ESCAPE-MODE warning.

### Consumers that are not known library operations (R-SCOPE, J9)
- T75522bc73a45 `lib.rs:477` and T49b4973d49d8 `lib.rs:704`. A lazy iterator bound to a local is consumed only by the `#(..)*` repetition of the external `quote!` macro.
  - Readings: an escape through `passed_unknown`; or one use merged as a terminal `for_each` (R-UNIT-2).
  - Chosen: escape. The codebook knows only R-OP and std operations, and macro bodies defined outside the repository produce no record.
- T9959d4910ff7 `bench_dispatch.rs:951-954`. `Vec::as_ptr()` is passed to FFI. I recorded `raw_view` with an escape, `consumption: position`.
- Tbdf18cd49100 `input.rs:86`. The tokio `split` reader goes into the state of `futures::try_unfold`, and the resulting stream is returned. Recorded as an escape.

### Streams, channels and endless loops
- T2c6f3acf698e `main.rs:82` (`for stream in listener.incoming()`). The stream never ends, but R-SIZE-1 gives `finite` to any loop without an early exit. I followed R-SIZE-1. A rule for sources known to be infinite (as R-ZIP-FIN has) would fix this.
- T09df50db0d70 `main.rs:45`. A `loop { match rx.recv() .. }` over a std mpsc Receiver.
  - Readings: a cursor loop over a `generator`-class source; or R-EXCL-8.
  - Chosen: the cursor loop, `conf=low`.
- For contrast, two similar loops were answered **not a site** (R-EXCL-7/R-EXCL-8), because the receiver is not a std sequence type: T4e6d6c8e31b3 (the project's own channel type, line 263) and T403c2540e26a (a tokio `accept()` loop).

### R-OP rows against axis rules
- Td43da570c53f `logger.rs:70` (`path.pop()`). The R-OP insert/erase row gives `+reverse_only` only. R-SIZE-2 would add `finite` for `reverse_only`. I followed the R-OP row, as the more specific rule.
- Td43da570c53f `logger.rs:62`, `:64` (`str::replace`, which returns a new String). R-OP has only an in-place `replace`.
  - Chosen: op `replace` with form `eager`, using the eager-row analogy (`finite`, `sequenced`). With a substring pattern, haystack and pattern take the `search_subseq` requirements. `conf=low`.
- Tc388b84175b6 `capabilities.rs:732` (`BTreeSet::difference`). The merge row covers union/merge (`finite`) and intersection (R-ZIP-FIN), but not difference. I gave `finite` to the first input only.

### R-CANON-5 with a mapped collection
- T2323df1b3376 (`items.iter().map(as_ref).collect()` followed by `sort_unstable`) and T4e6d6c8e31b3 lines 285/287 (`map_into` followed by `sort_by`).
  - Readings: fuse them as copy-then-reorder (an eager sort over the original source, which in T2323df1b3376 is a generic `&[S]`); or keep an in-place sort of the local.
  - Chosen: not fused. R-CANON-5 says "a whole copy or collection of X", and here a mapping is applied first.
  - Tf8d85d22e1eb (`files.iter().collect()` followed by `sort_unstable_by`) was fused, because nothing is mapped there.

### Size queries on strings, and `len() > 0`
- T071242573e56 and Td9823e1502e2. `str::len()` returns the byte length in O(1), so I recorded `size` with `exact` and `element_unit: byte`. The schema §7.2 String row lists size `finite`, which fits only views that count characters.
- `len() > 0` is an emptiness test, but the codebook has no canonical form that maps it to `is_empty`. I kept `size`.

### Early exit through assertions
- Tea26ebfc1e9f `paged_prefix_cache.rs:1267` and T2c242563fd52 `mars_list.rs:260`. An `assert!` on element values inside a loop can panic.
  - Chosen: `early_exit: data` (R-EXIT, throw under an element-dependent condition), `conf=medium`.
  - In T00bdbcda5b57, `expect` calls that do not depend on the element were not counted as an exit.

### Loop bounds and induction variables
- T9959d4910ff7 `bench_dispatch.rs:975` (`for i in 0..n_layers`). Every indexed vector was built from `(0..n_layers)`, but the bound is not a size query. R-LOOP-4 therefore makes the loop a prefix (`early_exit: count`), as in J27.
- In the same loop, `ss[gdn_idx]` uses a loop-carried counter that the body advances by one under a condition. I treated it as an induction variable of the loop (source `ss`, `inc_data`), not as two separate access sites. `conf=low`.
- T615834819ac2 `assistant.rs:669`. A `for` loop over `themes` sits inside `while at < 13` and indexes `theme[at]` with the outer counter. That subscript belongs to the while loop (R-UNIT-3), and the for loop restarts on every outer iteration (R-PASS-2).

### Order (R-ORDER)
- Taa52e2645b5c `hyper_log_log.rs:1066` (`acc.extend(y.iter().zip(m).map(f))`, with `acc` cleared just before).
  - Readings: O2 (a positional element-wise output); O4 (appending in order).
  - Chosen: O4 `sequenced`, because O2 lists positional writes and not appends.
  - `declared` was omitted: the source type `&[W]` is a concrete slice, and only its element type is generic.
- T4e6d6c8e31b3 lines 284/286 (evmap `map_into` from a hash map into a Vec). Recorded as `sequenced` by O4 (J11), although the map provides no order.

### Element: reference for collected sub-slices
- Td43da570c53f `logger.rs:69` and Tc7f85b2645df `argparse.rs:99` (`split(..).collect::<Vec<&str>>()`). The collected `&str` borrow the source, so I recorded `element: reference` (R-ELEM). It is not clear whether sub-slice borrows count as element borrows.

## Independence disclosure (in reply to the coordinator notice)

- My helper files are now in `scratchpad/L1-rust-p2/`. They were first in a sub-folder I named `zz_L1rp2_private`. Before that, my first two helper files sat directly in the shared scratchpad, as `lab.py` and `b01.py`.
- When I wrote `lab.py` and `b01.py` there, the file tool reported "updated" instead of "created". So files with those names probably already existed (another labeller's), and I overwrote them.
  - My first run of `b01.py` did `from lab import *`. It imported a `lab.py` that was not mine, because mine had disappeared by then, and it failed with `NameError: name 'label' is not defined`.
  - I did not see the contents of that module, and it produced no other output.
  - Nothing was written to my labels by that run. I then rewrote my helper in my own folder.
- I once listed the top level of the shared scratchpad (`ls -la`), which showed file and folder names such as `L2-rust-p2`, `L1-rust-p1` and `rust.F.jsonl`.
  - I did not open, list or run anything inside them.
  - I have seen no part of another labeller's draft and no analyzer output for any of my tasks.
