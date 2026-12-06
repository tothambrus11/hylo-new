# Gaps and notes, labeller L2-rust-p2 (Rust, part 2)

All 96 tasks were done; no task was skipped.

## Independence and process notes

- I listed the file names in the shared scratch folder once (no file opened). I also wrote my first helper as
  `fmt.py` in the scratch folder root. That may have overwritten another labeller's helper of the same name, which was
  then overwritten again. The tool harness showed me the text of that other `fmt.py`: a Delta-to-vector formatter
  and column helper. It held no labels and no analyzer output, and I never ran it. From then on every helper and
  draft of mine sits in `scratchpad/L2-rust-p2/`. I saw no other labeller's labels or analyzer output for any task.
- Helper used: my own `L2-rust-p2/fmt.py`. It expands Delta shorthand into nine-axis vectors, computes byte columns,
  copies repo and commit from the task file, and checks JSON. It decides no field.
- Commit: sample B tasks have `commit: null`. I copied the commit from a sample A task of the same repository, because
  `checkouts.csv` has one directory per repository. `ms-jpq/sad` (Tbdf18cd49100, Tc7f85b2645df) has no sample A task,
  so its commit is written as `unknown` (validator warning COMMIT-FORM). `crate:datex-crypto-facade` copies the
  task's non-hex commit string.
- Confidence goes both in the v1 `confidence` field (schema.md section 3) and in the `conf=` header of `notes` (the
  guide). The guide and schema v1 disagree on where it goes.

## Codebook gaps (task, anchor, field, readings, choice)

1. **T2c6f3acf698e** main.rs:82 `for stream in listener.incoming()`, `required.size`. R-SIZE-1 gives `finite` to
   any exhaustive loop, but `TcpListener::incoming` never ends. Readings: finite (rule) / none. I chose finite (rule).
   Rules: R-SIZE-1, R-EXIT.
2. **Tc388b84175b6** capabilities.rs:732 `BTreeSet::difference().collect()`, `required.size` and `joint` per input.
   The merge row and R-ZIP-FIN cover only union/merge and intersection. I chose finite for the first input and none
   for the second. Rules: R-OP merge, R-ZIP-FIN.
3. **Td43da570c53f** logger.rs:62 and 64, eager `str::replace` (a new string), `stages.op` and `required`. The R-OP
   `replace` row is for in-place replace only. I used op `replace` with form `eager` and R-FALLBACK (required = used).
   At 64 the pattern is a substring, so I applied the search_subseq row to the haystack and the pattern. I did not
   record the replacement string as a source.
4. **Tbb54693e9b54** lib.rs:132 `CHARS[k]` on a constant 16-byte array, `required.access`. The definition in R-ACC-1
   says time would not grow when stepping over a fixed n; the mechanical clause gives random. I chose random.
5. **Tc7ffc33cb6f7** split.rs:319 `&output[22..27]` (a const range with two constant bounds), `stages.op`.
   R-CANON-7 has no case for two constant bounds. Readings: slice with constant k / drop+take. I chose `slice`.
6. **Tc7f85b2645df** argparse.rs:100 slice pattern `match exec[..] { [A, path] => .. }`. This is a length test plus
   constant-index reads, and no rule covers slice patterns. I did not label it.
7. **T2323df1b3376** select_basic.rs:36. The R-CANON-5 list names plain collect/clone; here the local is a collect
   of `iter().map(as_ref)`. I fused it, keeping the map as a stage, and recorded `kind` pipeline at low confidence.
   T4e6d6c8e31b3 (map_into then sort_by) was not fused, because map_into is not in the list.
8. **T335e1be70d1f** memory.rs:177 `let map = &fullmap[..cnt]`. Readings: a Rust slice view bound to a local is a
   lazy pipeline merged with its uses (R-UNIT-2), or an access site with separate later sites. I followed R-UNIT-2
   (multi_use, 4 uses). One use passes a raw pointer to an unknown callee, so `escapes` is true and conflicts with
   `consumption: multi_use` (R-SCOPE says lazy_escape). The validator flags this as ESCAPE-MODE, and I left it as is.
9. **T09df50db0d70** main.rs:45 `loop { log_receiver.recv() }` on a std mpsc channel. The codebook has no row for a
   Rust channel. I labelled it as a cursor loop over class `generator`. The project-wrapper channel in
   T4e6d6c8e31b3:263 and the tokio accept loop in T403c2540e26a are not labelled (R-EXCL-7, R-EXCL-8).
10. **T9959d4910ff7** bench_dispatch.rs:975/979/990: does a conditionally incremented counter (`gdn_idx`) count as an
    induction variable (R-UNIT-3)? I read it as not one, so `ss[gdn_idx]` became separate variable-index sites
    (random). The other reading makes `ss` a forward inout source of the loop. A related question: the loop bound
    `n_layers` is not a size query, so R-LOOP-4 gives `early_exit: count`, even though each Vec was built with
    n_layers elements.
11. **Taa52e2645b5c** hyper_log_log.rs:1066 `acc.extend(zip.map)` into a cleared `acc`. The order step could be O2
    (positional in effect) or O4 ("appending to an output in order"). I chose O4 (sequenced).
12. **T06862bacbba9** filereader.rs:10 `chars().nth(0)`. R-CANON-12 lists first-element forms but not `nth(0)`. I kept
    `nth` with a literal k.
13. **Td43da570c53f** logger.rs:71 and T4e6d6c8e31b3:296 `[String]::join`. The flatten row's `inner_required` adds only
    finite, though the inner order also reaches the output. `text_op` for join (J16): false.
14. **Te65eccd91692**, **T615834819ac2** `idiom` for `text.push_str(f(x))` / `result += f(x)` in a loop. It fits both
    the `fold` (join-to-string) and the `map` (push(out, f(x))) signatures. I chose fold.
15. String conversions such as `String::from_utf8`, which validate by traversal inside the library, are not labelled
    (R-EXCL-3 versus R-EXCL-6), e.g. in Tadfc693886b1.
