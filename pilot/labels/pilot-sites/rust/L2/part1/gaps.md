# Gaps and decisions, labeller L2-rust-p1 (Rust pilot, part 1)

Codebook v1, labels written with schema_version "1" and analyzer version "codebook-v1". All 96 tasks were done; no task is missing.

Each entry: id, task(s) and anchor, field, the readings considered, the choice and the rule ids consulted.

## G-commit

- Task(s): all sample-B tasks
- Field: commit
- Sample B tasks carry commit null and no label_skeleton. Readings: (a) copy the pinned commit from a sample-A task of the same repo (one checkout per repo), (b) write unknown. Chose (a) where an A task exists; for panbanda/higgs and meshtrade/protochain no A task exists, so commit "unknown" (validator warning COMMIT-FORM). Guide 4, schema 3.

## G-conf

- Task(s): all labels
- Field: confidence
- Guide 6 puts confidence in a conf= header in notes; schema v1 3 adds an optional confidence field "replacing" the header. Wrote both (same value).

## G-generic-elem

- Task(s): T9be34736e7e5 L195; Tb0f42eabb029 (all sites)
- Field: context.generic, declared
- R-CTX-GENERIC: "the static type of one of its sources depends on a type parameter". Vec<Individual<G>> depends on G only through the element type. Readings: (a) literal: in_generic_definition true; (b) the rule is about the sequence type (W17), so false. Chose (a) literally; declared omitted because the constraint (G: Genome) constrains elements, not the sequence. R-CTX-GENERIC, W17.

## G-image

- Task(s): T4a8fdb6b795b L113 (and get_pixel/put_pixel in content-aware-resize)
- Field: sources, required.order
- 2-D image positional access by coordinates (put_pixel(x, y, ..), get_pixel(x, y)) on external image types is not covered: is the image a sequence and the write a positional sink write (O2)? Chose: put_pixel/get_pixel not treated as sequence operations (no sink sources); loop order none by O2 reading, conf low. R-UNIT-3, R-ORDER O2, R-EXCL-7.

## G-pixel-index

- Task(s): T4a8fdb6b795b L101/114-116; Tc40e2298caa9
- Field: site boundary
- Section 6 receiver test accepts "indexed in the file" as proof of a sequence, which makes any subscript (pixel[0] on Rgba/Luma channel structs) self-qualifying. Readings: (a) site (front/index_read, class unknown); (b) not a site (R-EXCL-7, pixel is not a sequence). Chose (a), conf medium. Codebook 6 row stages[].op.

## G-index-mut

- Task(s): Tefced0e86ce1 L333
- Field: stages.op
- layouts[subidx].0.move_to(..) mutates the element through IndexMut by a method call. Readings: index_read with mutation assign, or index_write. R-MUT says field mutation through a reference is assign; R-OP has no row for read-modify via subscript. Chose index_write, role inout.

## G-iter-last

- Task(s): Taeefc90d60ec L40
- Field: stages.op, required
- Iterator::last on a forward-only iterator: R-CANON-12 maps v.last() to back (R-OP Delta{reverse_only, finite}, O3 order none), but Iterator::last is a forward traversal to the end. Readings: back with Delta{finite} by R-REQ-0's "algorithm already pays" clause, or a fold-like traversal (R-FALLBACK). Chose back, Delta{finite}, order none (O3), conf low.

## G-sink-retrav

- Task(s): T4a8fdb6b795b-related (T3c7b0aaa61a6 L77), T8c9cf8fba0d3
- Field: retraversal_group
- R-PASS-2 groups "all traversal sites ... whose sources are the same value"; unclear whether a loop that only appends to a source (sink) counts as traversing it. Chose: append-only sinks are not traversals (not grouped).

## G-slice-local

- Task(s): T7b48ee1135a2 (L393/394), Tb1c2b587f839 (L177/188), Tfec7b724381e (L67)
- Field: site boundary, anchor
- R-UNIT-2 merges "a lazy pipeline (last stage form: lazy) bound to a local". A Rust slice &v[a..] is a view (form lazy) but schema 1 also lists slice among single positional accesses. Readings: (a) slice bound to a local is merged with its uses (one use: appended terminal, anchor moves to the use; several uses: multi_use anchored at the slice); (b) the slice is its own access site and each use its own site. Chose (a) literally in all three tasks (anchor-differs in two of them, conf low). In Tb1c2b587f839 this merges a for loop, two size queries and a raw-pointer cast into one multi_use site, which also triggers validator warning ESCAPE-MODE (escapes true with multi_use). R-UNIT-2, R-OP slice, schema 1/5.1.

## G-assert-panic

- Task(s): T38ada091fa09 L319/L348, T69b146b1b046 L210/L211
- Field: early_exit, required.size
- R-EXIT counts "throw under a condition depending on elements". assert!/assert_eq!/unwrap panics in test loops depend on element-derived values. Readings: data early exit (no finite) or none (assertion failures are not control flow; R-REQ-0 excludes only library checks). Chose data (literal), conf medium.

## G-anchor-line

- Task(s): T559fe42b7616
- Field: anchor
- Task anchor line 498 col 35 is ");" in the checkout; the len token at col 35 is on line 499 (file has LF only, no stray CR/FF). Labelled at 499 with anchor-differs; possibly the checkout differs from what the proxy saw.

## G-dup-site

- Task(s): T3ae7521a0ee2 / Tb25688a6a882
- Field: answers
- A sample-A anchor (moonwalk logger.rs 189:22 collect) is also inside a sample-B range. Recorded once (under the B task); the A task's answer says labelled with labels 0 and points to it. The guide does not say how to count a site shared by two tasks.

## G-chain-anchor

- Task(s): Taeefc90d60ec (span), T7513f36f137d (and_then)
- Field: anchor
- The task token is a non-sequence method applied to the result of a sequence site earlier in the same chain (TokenTree::span after Iterator::last; Option::and_then after Vec::get). Readings: nosite at the task token, or label the real site with anchor-differs (guide 3 step 2). Chose the latter in both.

## G-raw-ptr

- Task(s): T8e4c39426841 L406
- Field: consumption.mode, required
- A raw pointer from as_ptr used later by pointer arithmetic in a loop: R-RESULT would make it a position (adding multi, equality), the R-OP raw_view row has no position need. Chose consumption position with the raw_view row only (more specific rule).

## G-stream

- Task(s): Tce57e3d47afc L104
- Field: stages.op, required.order, execution
- futures stream::iter(..).map(..).buffer_unordered(n).collect(): buffer_unordered (concurrent, completion order) has no operation id; order of results is not the source order. Chose op unknown (eager by R-CANON-4), order sequenced by O4, execution async, R-FALLBACK listed, conf low.

## G-flatmap-quote

- Task(s): T6d2b7444a9e4 L570
- Field: stages.op, escapes
- flat_map with a closure returning Option is "skipping absent values" (R-CANON-11 by meaning, not listed); the iterator is consumed only by #(..)* repetition inside quote! (external macro). Chose filter_map, escapes passed_unknown (lazy_escape), conf low.

## G-copy-offset

- Task(s): T931207fdf027 L121
- Field: stages
- path[4..].copy_from_slice(..): a constant-offset slice used as copy destination. Readings: drop(k literal) stage + copy, or copy with an offset operand (R-POS-3, like begin()+k). Chose single copy stage.

## G-map-size

- Task(s): Tff7345ac5757 L215
- Field: site, structure.class
- len() of a keyed collection from an external crate (cells filled by insert(key, value)). Keyed operations are excluded (R-EXCL-1) but size queries of maps are not mentioned. Chose a size site with R-CANON-14-GUESS, class unknown, conf low.

## G-outer-restart

- Task(s): T69b146b1b046 L211
- Field: required.passes
- An inner loop over a literal array re-traversed for every iteration of an outer loop over a different source: R-PASS-2 only covers nested loops over the same source. Chose single.

## G-append-order

- Task(s): Ta681b16f9f33, T484489423419, T38ada091fa09
- Field: required.order
- O3 says append access sites carry order none, while the R-OP append row gives the input Delta{finite, sequenced}. For extend (sink + input) followed the R-OP row for the input and none for the sink.

## Procedural notes

- Validator: python3 -I analyzers/common/validate.py labels.jsonl --profile compact gives 0 errors and 13 warnings: 12 COMMIT-FORM (10 labels of panbanda/higgs written with commit "unknown" because no sample-A task gives its commit, and 2 labels of crate:datex-crypto-facade whose task skeleton commit is a crate version and sha256 rather than 40 hex digits) and 1 ESCAPE-MODE (see G-slice-local). Both are deliberate.
- The shared session scratchpad held files written by other agents (analyzer outputs among them). Before I moved my helper into a private subfolder, I saw the first 300 characters of one such file (t.jsonl: one analyzer record for an unrelated repo "r", src/cli.rs line 14, map_err). It was not used for any label, and no other file there was opened.
- Codebook rules R-FALLBACK used once (Tce57e3d47afc); R-CANON-14-GUESS once (Tff7345ac5757).
