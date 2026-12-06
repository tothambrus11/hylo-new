# Labelling guide for the reference standard (pilot, codebook v0)

Status: updated for spec version 1 (`spec/CHANGELOG.md`; labels carry `schema_version: "1"` and
analyzer version `codebook-v1`). Built on `spec/codebook.md` section 6
("Labelling without a compiler") and section 7 (judgement-dependent cases). Field
meanings are in `spec/schema.md`; decision rules in `spec/codebook.md`. This guide adds
only procedure: what you may look at, in what order you decide, how you write the
answer, and what to do when the codebook is silent. Where this guide and the codebook
disagree, the codebook wins and you report the disagreement (section 8).

Why this matters: double labels are the reference standard against which every proxy
and the full analyzer are measured (`PLAN.md` D5; `sampling/design.md` 7.2). Your labels
are compared with the other labeller's by `analyzers/common/compare.py pairwise` and
`analyzers/common/metrics.py agreement`, field by field and per capability class.

## 1. Independence

- You label alone. You do not see, ask for or discuss the other labeller's labels, the
  analyzers' output, the sample manifest (`manifest_A.csv`, `manifest_B.csv`, which hold
  the proxy-predicted class and build status) or the build status of the repository
  (`sampling/design.md` 7.2, "Labelling protocol").
- Write into your own output directory only:
  `labels/<sample-id>/<labeller-id>/{labels.jsonl, answers.jsonl, gaps.md}`.
- Adjudication happens later, by a third party, and only on disagreements.

## 2. What you may read and run

| Allowed | Not allowed |
|---|---|
| The task file (`tasks.jsonl`): repository, commit, file, line, anchor (sample A) or line range (sample B) | Any analyzer output, `records.jsonl`, proxy predictions, manifests, `run.json`, build logs |
| The source file at the pinned commit, read in full | Compiling, building, type-checking, running tests or any program of the repository |
| Other files of the same repository, opened **by name**, and plain text search inside the checkout to find a declaration or definition by name (codebook §6 first paragraph) | Language servers, IDE indexers, compilers, `cargo check`, `swift build`, Julia `using`/`include`, clang tooling |
| `spec/schema.md`, `spec/codebook.md`, `spec/conformance/` (as examples), this guide | Web searches about the repository; the repository's issues, history or blame |
| Library documentation and standard-library source of the four languages, to read what an API does | Asking an analyzer or another labeller |
| A mechanical helper that computes byte columns or checks JSON syntax, and `analyzers/common/validate.py --profile compact` | Any helper that decides a field for you |

Record roughly how long each task took (`answers.jsonl`, section 5); labelling cost per
site is a pilot quantity (`sampling/design.md` 10, item 9).

## 3. Procedure per task

### Sample A (a proxy-detected position)

The task gives an anchor (`path`, `line`, `col`, `token`). Proceed in this order:

1. **Is there a site here?** Read the enclosing function. Apply codebook §2
   (`R-EXCL-1`..`10`) and the receiver test of codebook §6 (`stages[].op`: if the
   receiver is not shown to be a sequence by a declaration, constructor, iteration or
   indexing in the files you read, it is not a site, `R-EXCL-7`). If there is no site,
   write no label and answer `nosite` in `answers.jsonl` with the rule that excluded it.
2. **Which site, and where is its anchor?** Decide the unit (codebook §1, `R-UNIT-*`,
   canonical forms `R-CANON-*`) and compute the anchor yourself with schema §2.2
   (`R-ANCHOR-1`..`6`): byte column in UTF-8, 1-based, the token as spelled. If the
   correct anchor differs from the task's (another token of the same line, or the site
   is part of a larger site anchored elsewhere), label the site at **your** anchor and
   say so in `notes` (`anchor-differs`). The comparator then reports it as a near match
   or a miss, which is what it should measure. Do not copy the task's anchor to make the
   match exact.
3. **Kind and stages**: `kind`, `kind_family` (schema §5.1), `stages` in data-flow order
   after canonicalisation, each with `op` and `form`; `uses` for multi-use lazy
   bindings (`R-UNIT-2`).
4. **Sources**: one per distinct sequence value, ids `s0`, `s1`, … in order of first
   appearance in the text; `role`; `structure.class` from what you can see (codebook §6
   row `sources[].structure.class`; `unknown` otherwise); `element_unit` for strings.
5. **Required, per source** (the headline field): codebook §4 (`R-REQ-0`, rewrites
   `R-RW-*`, axis rules, operation table `R-OP`, loop rules `R-LOOP-*`). Write all nine
   axes. Then `required_min` by `R-REQ-MIN`. Add `inner_required` and `declared` where
   they apply. Use `R-ACC-CONV` when provided access is unknown.
6. **Site fields**: `consumption`, `early_exit`, `mutation` (the strongest source
   flag, schema §3), `execution`, `escapes` and `escape_kinds` (`R-SCOPE`; a callee in a
   file you did not read is `passed_unknown`), `idiom` for loops and recursion
   (`R-IDIOM`), `nest_depth`, `joint`, `retraversal_group`.
7. **Context**: `code_role`, `vendored`, `generated` from the path and the first 20 lines;
   `macro` (`argument` only for a visible macro invocation; `body` only if the definition
   is in the file); `generic` from the enclosing declaration; `header`, `text_op`.
8. **Provided** (optional for labellers): only from the class via schema §7; if the class
   is `unknown`, omit `provided` (do not write a vector of guesses).
9. **Rules, confidence, gaps** (section 6 and 7 below).

### Sample B (a random code region)

The task gives a line range (the enclosing function, or a 50-line block). Mark **every**
traversal site whose anchor token lies in the range, whether or not you think an analyzer
would find it, one label per site, each built with steps 2-9 above. Sites whose anchor is
outside the range are not labelled even if part of them is inside. Answer `labelled` with
the number of labels, or `nosite` if the range holds no site.

## 4. The compact label format

A compact label is a **record of `spec/record.schema.json` with fewer required fields**:
every key it contains has exactly the meaning, vocabulary and structure of the record
schema, and no other keys are allowed. `analyzers/common/validate.py --profile compact`
checks it; `analyzers/common/compare.py` accepts it in both modes (missing optional
fields are reported as `absent`, `unknown` values as `unknown`).

Required in every label (site records only; labellers never write instantiation
records, codebook `R-CTX-GENERIC` 4):

| Field | Notes |
|---|---|
| `schema_version` | `"1"` (spec version 1; `"0"` is still schema-valid) |
| `record_type` | `"site"` |
| `anchor` | `{path, line, col, ordinal}` (+ optional `token`), computed by you (section 3 step 2) |
| `repo`, `commit`, `language` | copy from the task's `label_skeleton` |
| `analyzer` | `{"name": "<labeller id>", "version": "codebook-v1", "level": "L"}` |
| `kind`, `kind_family`, `stages` (each `op`, `form`) | |
| `sources` | each with `id`, `role`, `structure` (`class`, and `element_unit` for strings), `required` (all nine axes) |
| `consumption` (`mode`, `into`), `early_exit`, `mutation`, `execution`, `escapes` | |
| `context` | `code_role`, `macro`, `vendored`, `generated` (+ `generic`, `header`, `text_op`, `macro_name` where they apply) |

Optional but expected whenever they apply: `required_min` (always, if you can apply
`R-REQ-MIN`), `inner_required`, `declared`, `declared_native`, `uses`, `escape_kinds` (present
**iff** `escapes` is true), `idiom`, `nest_depth`, `joint`, `retraversal_group`, `function`,
`expr` and `access_pattern` per source, `rules` (strongly recommended), `confidence` (strongly
recommended; schema v1), `notes`.

Optional for labellers: `provided`, `provided_basis`, `provided_traits`, `native_type`, `used`,
`resolution`. If you write `resolution`, every value is `L` or `unknown`, and a field is
`unknown` exactly when its value is `unknown` (schema §6). If you omit it, `L` is implied for
every determined field and `unknown` for every unknown one.

Unknown values: write `unknown` (mutation: `["unknown"]`) where codebook §6 says the value
cannot be determined from what you may read. Never guess to avoid `unknown`; its share per
field is itself a reported result (codebook §6, last paragraph).

Example (a C++ `std::accumulate` over a local `std::vector<int>`):

```json
{"schema_version": "1", "record_type": "site",
 "anchor": {"path": "src/stats.cpp", "line": 33, "col": 15, "token": "accumulate", "ordinal": 0},
 "repo": "https://github.com/example/project", "commit": "0123456789abcdef0123456789abcdef01234567",
 "language": "cpp", "analyzer": {"name": "labeller-1", "version": "codebook-v1", "level": "L"},
 "function": "mean", "kind": "call", "kind_family": "library",
 "stages": [{"op": "fold", "form": "terminal"}],
 "sources": [{"id": "s0", "role": "input", "expr": "v", "structure": {"class": "contiguous_growable"},
   "required": {"passes": "single", "direction": "forward", "access": "sequential", "size": "finite",
                "position": "none", "stability": "none", "mutation": [], "element": "value", "order": "none"},
   "required_min": {"passes": "single", "direction": "forward", "access": "sequential", "size": "finite",
                "position": "none", "stability": "none", "mutation": [], "element": "value", "order": "none"}}],
 "consumption": {"mode": "scalar", "into": null}, "early_exit": "none", "mutation": "none",
 "execution": "sequential", "escapes": false,
 "context": {"code_role": "src", "macro": "none", "vendored": false, "generated": false},
 "rules": ["R-OP", "R-ORDER-2", "R-SIZE-1"], "confidence": "high",
 "notes": "conf=high"}
```

One label per line in `labels.jsonl`. The older ad-hoc format used for the conformance
labels in `pilot/labels/conformance/` (keys `is_site`, `file`, `anchor_col`, `ops`, `forms`,
`confidence`) is still read by `compare.py` (converted on load), but it has no slot for
`inner_required`, `joint`, `uses`, `text_op`, `macro`, `header` or `element_unit` (labeller
L1's notes), so new labels use the compact format.

## 5. `answers.jsonl`: one line per task

```json
{"task_id": "T8a3ad1461d53", "status": "labelled", "labels": 1, "minutes": 6}
{"task_id": "T5cf5ce9dbca8", "status": "nosite", "rules": ["R-EXCL-1"], "minutes": 2, "notes": "m.find(k) on a map"}
{"task_id": "T0b7e5d2c9a11", "status": "skipped", "minutes": 1, "notes": "file missing at the pinned commit"}
```

`status` is `labelled`, `nosite` or `skipped` (only when the task cannot be done at all;
say why). Every task gets exactly one line, so a missing answer is distinguishable from a
"no site" answer.

## 6. Rules applied and confidence

- **`rules`**: list the codebook rule ids that decided the label, at least every rule that
  decided a `required` axis away from the baseline, every canonical form applied, and
  always the special tags `R-FALLBACK`, `R-ACC-CONV`, `R-CANON-14-GUESS`, `R-PROV-2-INTERIOR`
  and `R-LINT-ALIAS-UNSEEN` when you used them. Only ids defined in the codebook go here.
- **Confidence** goes in the `confidence` field (`high`, `medium`, `low`; added in schema
  version 1). Repeat it at the start of `notes` together with the details below, in this fixed
  form (machine-readable; the rest of `notes` is free text). The analysis reads the field first
  and the `conf=` header as a fallback, so v0-style labels stay usable:

  ```
  conf=<high|medium|low>[; low=<field>,<field>...][; J=<J-id>,...][; gap=<short text>][; anchor-differs]; <free text>
  ```

  `conf` is your confidence in the label as a whole; `low=` lists fields you are unsure of,
  using the field ids of the comparator (`required.order`, `sources.structure.class`,
  `consumption.mode`, `escapes`, …); `J=` names the judgement cases of codebook §7 you met
  (J1-J21); `gap=` marks a codebook gap (section 7). `high`: the codebook decides every field
  and you read every relevant definition. `medium`: one field rests on a judgement case or on
  a definition you could not open. `low`: you are unsure of the site boundary or of a
  `required` axis.

## 7. When the codebook does not cover a case

1. Do not invent a rule and do not ask the other labeller.
2. For `required`, apply `R-FALLBACK` (`required = used`, codebook §4.1) and list it in
   `rules`.
3. For any other field, choose the reading closest to the nearest rule, set `conf=low`,
   name the field in `low=` and describe the gap in `gap=`.
4. Add an entry to `gaps.md`: task id, anchor, field, the two (or more) readings you
   considered, which you chose and why, and the rule ids you looked at. The gap list is an
   input to the codebook revision after the pilot; every `R-FALLBACK` is a codebook gap
   (codebook J18).
5. If two codebook rules contradict each other on your case, follow the more specific rule
   (an `R-OP` row or a worked example over a general axis rule), record both ids in `rules`
   and describe the conflict in `gaps.md` (labeller L1's W14 / `R-ORDER-1` finding is an
   example of what to report).

## 8. Before you submit

1. `python3 -I analyzers/common/validate.py labels.jsonl --profile compact` must report no
   errors. Warnings (for example a partly unknown vector) are acceptable when deliberate.
2. Every task has one line in `answers.jsonl`; the number of labels per task matches.
3. No label contains a key outside the record schema (the validator rejects them).
4. `gaps.md` exists (it may say "none").

## 9. What happens to your labels

`compare.py pairwise --ref labeller-1/labels.jsonl --test labeller-2/labels.jsonl` matches
labels by anchor (schema §2.3: exact match on path, line, column and ordinal; near matches on
the same line and kind family reported separately), then reports agreement per field over
the exact matches, including the needed-capability class and every axis of `required`, with
`unknown` kept as its own category. `metrics.py agreement` adds raw agreement, Cohen's
kappa, Gwet's AC1 and Krippendorff's alpha per class with repository-clustered intervals
(`analyzers/common/docs/validation.md`). After adjudication the agreed label is the
reference against which each proxy rung and the full analyzer are scored.
