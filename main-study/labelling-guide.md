# Labelling guide for the reference standard (main study, codebook v2)

Status: version 2, for the main study (decisions D-016, D-019 to D-021, D-024). Built from
`pilot/labelling-guide.md` and the proposal `spec/labelling-guide-changes.md`. Labels carry
`schema_version: "2"` and analyzer version `codebook-v2`. Field meanings are in
`spec/schema.md` (version 2); decision rules in `spec/codebook.md` (version 2). This guide adds
only procedure: what you may look at, in what order you decide, how you write the answer, and
what to do when the codebook is silent. Where this guide and the codebook disagree, the codebook
wins and you report the disagreement (section 7).

Why this matters: the main study's estimates come from labels (D-018). Every sampled region is
labelled once and a random quarter twice; the doubly labelled quarter is compared by
`analyzers/common/compare.py` and `main-study/tools/double_label.py`, disagreements are
adjudicated, and the adjudicated quarter estimates the label error that enters the reported
uncertainty (D-024).

## 1. Working rules and independence (D-016, D-024)

1. **Your working directory.** Your instructions name one working directory for you alone.
   Write helpers, drafts and notes **only there**. There is no shared scratch folder.
2. **Your batch.** Your instructions name one batch directory
   (`main-study/labels/<language>/<batch>/`). It holds `tasks.jsonl`; you write your outputs
   next to it: `labels.jsonl`, `answers.jsonl`, `gaps.md`. Write nothing into any other batch.
3. **What you may open.** Outside your working directory, open only: your batch's
   `tasks.jsonl`, the checkout of the task's repository at the task's commit, and `spec/`
   (`schema.md`, `codebook.md`, `conformance/`, `tables/`) and this guide. Open **no file you
   did not create** anywhere else: not other batches, not other labellers' working
   directories, not manifests (`main-study/labels/_manifests/`), not analyzer output (records,
   facts, run summaries, region frames), not build status or sample files.
4. You label alone: you do not see, ask for or discuss another labeller's labels. A region may
   be labelled by a second labeller in another batch; you are not told which.
5. Every batch passes the independence audit (`main-study/tools/audit_labels.py`): your outputs
   must hold only your own records, for your own tasks; your session log is searched for
   references to other batches, manifests, analyzer output and other working directories. A
   batch that fails is discarded and relabelled by a fresh labeller (preregistration 9).

## 2. What you may read and run

| Allowed | Not allowed |
|---|---|
| The task: repository, commit, file, line range (and `line_ranges` when the region's lines skip a function) | anything else about the region: analyzer output, records, predicted classes, strata, probabilities, manifests, build status |
| The source files of the repository at the pinned commit, any number of them, and plain text search inside the checkout | anything that compiles, type-checks, runs or indexes the code (compilers, `cargo check`, `swift build`, Julia `using`/`include`, language servers, clang tooling) |
| The three sources of type knowledge of codebook v2: the repository, the standard-library documentation of the four languages with schema §7, and the third-party rows of `spec/tables/` | **general knowledge of third-party libraries the tables do not list**: such types are `unknown`, and a candidate whose receiver has one is `undetermined` (section 3, step 2) |
| `spec/schema.md`, `spec/codebook.md`, `spec/conformance/` (as examples), this guide | web searches, the repository's issues, history or blame |
| A mechanical helper in your working directory that computes byte columns or checks JSON syntax, and `analyzers/common/validate.py --profile compact` | any helper that decides a field for you |

## 3. Procedure per region

A task gives `task_id`, `repo`, `commit`, `path`, `start_line`, `end_line` and, for a block of
top-level code that skips a function, `line_ranges`. The commit is always given: check out (or
read) the repository at exactly that commit. If a task has no commit, answer `skipped` and say
so; never copy a commit from another task.

Label **every** candidate whose anchor token lies in the range (in one of the `line_ranges` when
they are given), whether or not you think an analyzer would find it. Sites whose anchor lies
outside the range are not labelled, even if part of them is inside. When the range is part of a
long function (the range does not start at the function's signature), read the whole function:
required capability is judged within the enclosing function (D-003), but label only the sites
anchored in the range. Regions do not overlap, so every site belongs to exactly one task.

1. **Find the candidates.** Every token sequence that a codebook §1 unit rule could make a site,
   with its anchor (schema §2.2, R-ANCHOR-1..9; 1-based byte columns in UTF-8; the token as
   spelled). Decide the unit first (R-UNIT-*, canonical forms R-CANON-*).
2. **Decide each candidate's status (codebook §0.1, R-STATUS-1..5).** First the receiver's type
   (R-STATUS-1.1), then its uses (R-STATUS-1.2). The answer is one of three values:
   - `site`: the candidate is a site and no §2 exclusion applies;
   - `not_site`: a §2 exclusion applies, or the receiver is shown **not** to be a sequence;
   - `undetermined`: neither can be shown from the three sources of type knowledge.

   **Before you answer `undetermined`, complete this checklist** and record the steps in
   `status_checked` (all four are required; the validator rejects an `undetermined` label
   without them):

   | Step | `status_checked` | What you must have done |
   |---|---|---|
   | 1 | `declaration` | read the receiver's declaration in the enclosing function, the function's parameters, and the class or struct that holds the field |
   | 2 | `repository` | searched the whole repository, by name, for the definition of the receiver's type, of the field, or of the function that returned the value |
   | 3 | `uses` | looked at the other uses of the same value in the enclosing function: a for-each loop or comprehension over it, a standard sequence operation on it, an integer subscript (R-STATUS-1.2) |
   | 4 | `tables` | looked the type up in schema §7 and in `spec/tables/`, including the third-party rows |

   Then record `status_basis`: `external_type`, `external_value`, `generic_unconstrained`,
   `tuple_homogeneity` or `external_macro` (never `declaration_not_read`, which is for analyzers
   that read one file). An `undetermined` record carries every field it would carry as a site,
   with `structure.class: unknown` and `required` from the code (R-STATUS-4).
   Write a record for every `site` and every `undetermined` candidate. For a `not_site`
   candidate a record is optional: write one only to document a rejection
   (`"site_status": "not_site"` and the excluding rule in `rules`).
3. **Kind and stages** (codebook §1, schema §5.1): `kind`, `kind_family`, `stages` in data-flow
   order after canonicalisation, each with `op` and `form`; `uses` for multi-use lazy bindings
   (R-UNIT-2). `kind_family` is `access` exactly when the canonical site has one stage, its op is
   in the R-ACCESS table, and there is no input sequence besides the accessed container. For
   access sites write `access_class` (R-ACCESS) and, on every index stage (`index_read`,
   `index_write`, `front`, `back`, `swap_elements`, `insert`, `erase`, `nth`), `args.k`
   (`literal`, `constant`, `variable`, `absent`) and `args.from_end` when the index counts from
   the end. Access sites have `early_exit: none`.
4. **Sources**: one per distinct sequence value, ids `s0`, `s1`, ... in order of first
   appearance; `role`; `expr` (required: the expression as spelled); `structure.class` by
   R-PROV-6..8 and the tables (`raw_buffer`, `float_range`, `sparse_array` are new in v2;
   `unknown` otherwise); `element_unit` for strings.
5. **Required, per source** (the headline field): codebook §4 (R-REQ-0, R-RW-*, axis rules,
   R-OP, R-LOOP-*). Write all nine axes. Then `required_min` by R-REQ-MIN; `inner_required` and
   `declared` where they apply; R-ACC-CONV when provided access is unknown.
6. **Retraversal, as a separate step for every traversal site (R-PASS-2 P1-P5).** For each site
   of family `library`, `loop` or `recursion`:
   1. list the other traversal sites of the **same function** that read the same value through
      an `input` or `inout` source (P2: same local or parameter not reassigned in between, same
      field path, or a visible alias; a call or keyed lookup is a fresh value), including sites
      **outside your region**;
   2. write their anchors in `retraversal_with` (`[]` if none);
   3. give the grouped sites one shared `retraversal_group` id and at least `restartable` on
      the grouped sources;
   4. mark `rerun: true`, with `restartable`, for a traversal re-run by an enclosing loop or
      per-element body over a source defined outside it (P4);
   5. for a cursor continued by a later loop (R-PASS-3a), record the earlier site in
      `continues` instead of a group.

   In the pilot this step was skipped in 18 of the 66 adjudicated labeller errors. The
   validator checks it (`RETRAV-TRACE`, `RETRAV-SINGLE`, `RETRAV-PASSES` are errors,
   `RETRAV-MISSED` and `RETRAV-SYMMETRY` warnings).
7. **Site fields**: `consumption` (raw views are always `position`; escaping loops keep
   `loop`; v2 mode `view` for a slice or view bound to a local), `early_exit` (only
   element-dependent exits after which the program continues normally; assertions, panics and
   aborts are not exits), `mutation` (the strongest source flag; writes through reference
   elements are not mutations of the container), `execution`, `escapes` and `escape_kinds`
   (R-SCOPE), `idiom` for loops and recursion (R-IDIOM), `nest_depth`, `joint`.
8. **Context**: `code_role`, `vendored`, `generated` from the path (case-insensitive) and the
   first 20 lines; `conditional` for code in a branch of conditional compilation; `macro` by
   R-CTX-MACRO v2; `generic` by R-CTX-GENERIC v2 (generic only when the sequence type depends on
   a type parameter); `header`, `text_op` (closed list of R-SCOPE-TEXT).
9. **Language** is the file's language by R-LANG (extension table; `.h` by R-LANG-2). Files of
   other languages (`.c`, `.m`, `.mm`, `.cu`) are outside the population: no record.
10. **Provided** (optional): only from the class via schema §7; omit it when the class is
    `unknown`.
11. **Rules, confidence, gaps** (sections 6 and 7).

## 4. The compact label format

A compact label is a **record of `spec/record.schema.json` with fewer required fields**: every
key it contains has exactly the meaning, vocabulary and structure of the record schema, and no
other keys are allowed. `analyzers/common/validate.py --profile compact` checks it.

Required in every label (labellers never write instantiation or file records):

| Field | Notes |
|---|---|
| `schema_version` | `"2"` |
| `record_type` | `"site"` |
| `anchor` | `{path, line, col, ordinal}` (+ optional `token`), computed by you |
| `repo`, `commit` | copied from the task |
| `language` | the file's language by R-LANG |
| `analyzer` | `{"name": "<your labeller id>", "version": "codebook-v2", "level": "L"}` |
| `function` | the enclosing function as spelled, or `"<toplevel>"` |
| `site_status` | may be omitted for `site`; `undetermined` needs `status_basis` and all four `status_checked` steps |
| `kind`, `kind_family`, `stages` (each `op`, `form`; `args.k` on index stages of access sites) | |
| `access_class` | for access sites |
| `sources` | each with `id`, `role`, `expr`, `structure` (`class`, `element_unit` for strings), `required` (all nine axes) |
| `consumption` (`mode`, `into`), `early_exit`, `mutation`, `execution`, `escapes` | |
| `retraversal_with` | for every traversal site (`[]` when none) |
| `context` | `code_role`, `macro`, `vendored`, `generated` (+ `generic`, `header`, `text_op`, `conditional`, `macro_name` where they apply) |
| `confidence` | `high`, `medium`, `low` (section 6) |

Optional but expected whenever they apply: `required_min`, `inner_required`, `declared`,
`declared_native`, `uses`, `escape_kinds` (present **iff** `escapes` is true), `idiom`,
`nest_depth`, `joint`, `retraversal_group`, `rerun`, `continues`, `low_confidence_fields`,
`access_pattern`, `rules` (strongly recommended), `notes`. Optional for labellers: `provided`,
`provided_basis`, `provided_traits`, `native_type`, `used`, `resolution` (if written, every value
is `L` or `unknown`, and a field is `unknown` exactly when its value is).

Unknown values: write `unknown` (mutation: `["unknown"]`) where codebook §6 says the value cannot
be determined from what you may read. Never guess to avoid `unknown`.

Example (a C++ `std::accumulate` over a local `std::vector<int>`):

```json
{"schema_version": "2", "record_type": "site", "site_status": "site",
 "anchor": {"path": "src/stats.cpp", "line": 33, "col": 15, "token": "accumulate", "ordinal": 0},
 "repo": "https://github.com/example/project", "commit": "0123456789abcdef0123456789abcdef01234567",
 "language": "cpp", "analyzer": {"name": "labeller-1", "version": "codebook-v2", "level": "L"},
 "function": "mean", "kind": "call", "kind_family": "library",
 "stages": [{"op": "fold", "form": "terminal"}],
 "sources": [{"id": "s0", "role": "input", "expr": "v", "structure": {"class": "contiguous_growable"},
   "required": {"passes": "single", "direction": "forward", "access": "sequential", "size": "finite",
                "position": "none", "stability": "none", "mutation": [], "element": "value", "order": "none"},
   "required_min": {"passes": "single", "direction": "forward", "access": "sequential", "size": "finite",
                "position": "none", "stability": "none", "mutation": [], "element": "value", "order": "none"}}],
 "consumption": {"mode": "scalar", "into": null}, "early_exit": "none", "mutation": "none",
 "execution": "sequential", "escapes": false, "retraversal_with": [],
 "context": {"code_role": "src", "macro": "none", "vendored": false, "generated": false},
 "rules": ["R-OP", "R-ORDER-2", "R-SIZE-1"], "confidence": "high"}
```

One label per line in `labels.jsonl`.

## 5. `answers.jsonl`: one line per task

```json
{"task_id": "T8a3ad1461d53", "status": "labelled", "sites": 3, "undetermined": 1, "minutes": 14}
{"task_id": "T5cf5ce9dbca8", "status": "nosite", "rules": ["R-EXCL-1", "R-EXCL-7"], "minutes": 4}
{"task_id": "T0b7e5d2c9a11", "status": "skipped", "minutes": 1, "notes": "file missing at the pinned commit"}
```

`status` is `labelled` (with the number of `site` and `undetermined` records), `nosite` (the
region holds no site and no undetermined candidate; list the rules that excluded the candidates
you rejected), or `skipped` (only when the task cannot be done at all; say why). Every task gets
exactly one line.

## 6. Rules applied and confidence

- **`rules`**: the codebook rule ids that decided the label: at least every rule that decided a
  `required` axis away from the baseline, every canonical form applied, `R-STATUS-*`,
  `R-ACCESS`, `R-LANG-2` when used, and always the special tags `R-FALLBACK`, `R-ACC-CONV`,
  `R-DIR-CONV`, `R-CANON-14-GUESS`, `R-PROV-2-INTERIOR`, `R-LINT-ALIAS-UNSEEN` when you used them.
- **Confidence** goes in the record field `confidence` (`high`: the codebook decides every field
  and you read every relevant definition; `medium`: one field rests on a judgement case or on a
  definition you could not open; `low`: you are unsure of the site boundary or of a `required`
  axis). The fields you are unsure of go in `low_confidence_fields`, as field paths
  (`sources.structure.class`, `required.order`, `consumption.mode`, `early_exit`, ...); the
  validator warns when an entry names no field. There is no `conf=` or `low=` header in `notes`
  any more; `notes` may still carry `J=<J-id>,...` (judgement cases J1-J38, codebook §7), `gap=`
  and free text.

## 7. When the codebook does not cover a case

1. Do not invent a rule and do not ask another labeller.
2. First check whether a v2 rule settles it: `spec/CHANGELOG.md` v2 §2 lists each pilot gap and
   the rule that now decides it.
3. A case that needs knowledge of an unlisted third-party library is **not** a gap: the
   candidate is `undetermined` (`external_type` or `external_value`). Name the library in
   `gaps.md` so that the tables can be extended.
4. For `required`, apply `R-FALLBACK` (`required = used`) and list it in `rules`. For any other
   field, choose the reading closest to the nearest rule, set `confidence: low`, name the field
   in `low_confidence_fields` and describe the gap in `notes` (`gap=`).
5. Add an entry to `gaps.md`: task id, anchor, field, the readings you considered, which you
   chose and why, the rule ids you looked at. Codebook errors found during the main study are
   recorded and not fixed mid-study (preregistration 10).
6. If two rules contradict each other, follow the more specific one (an R-OP row or a worked
   example over a general axis rule), record both ids in `rules` and describe the conflict in
   `gaps.md`.

## 8. Before you submit

1. `python3 -I analyzers/common/validate.py labels.jsonl --profile compact` reports no errors.
   Warnings are acceptable only when deliberate (a partly unknown vector); `RETRAV-MISSED`
   warnings must be checked one by one.
2. Every task has one line in `answers.jsonl`; the counts per task match your records.
3. Every `undetermined` record has a basis and all four checklist steps.
4. No label contains a key outside the record schema.
5. `gaps.md` exists (it may say "none").
6. Your helpers and drafts are in your working directory and nowhere else.

## 9. What happens to your labels

Every region is labelled once; a random quarter twice, by labellers in different batches. The
two labels of a doubled region are matched by anchor (schema §2.3 v2: exact match on path,
line, column and ordinal; statuses reported three ways: `site` only, `undetermined` counted as
`site`, and the 3x3 status table) and compared field by field (`main-study/tools/double_label.py`:
raw agreement, kappa, AC1, alpha with repository-clustered intervals). Disagreements are
adjudicated by a third party; the first labeller against the adjudicated label gives the label
error rate used in the sensitivity analysis (`estimators.label_error_sensitivity`). The labels
are then the reference against which each analyzer level is measured
(`main-study/tools/accuracy.py`).

## 10. Training

Before the first batch, label the v2 worked examples (codebook §5 W21-W30) and the v2 idioms of
the conformance catalogue (I111-I207) blind, in your working directory; the result is compared
with `spec/conformance/expected.jsonl` by `compare.py conformance`.
