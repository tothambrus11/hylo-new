# Proposed changes to the labelling guide for spec version 2

Proposal for `pilot/labelling-guide-v2.md` (the spec author does not own `pilot/`). It lists,
section by section of the current `pilot/labelling-guide.md`, what to replace or add so that
labellers in the main study (D-024: every sampled region labelled once, a random quarter
twice) apply codebook v2. The sources of each change are the pilot labellers' gaps files
(items P01–P08 and G01–G129 of `CHANGELOG.md` v2 §2) and decisions D-016, D-019, D-021, D-024.

## 0. Title and status

- Title: "Labelling guide for the reference standard (main study, codebook v2)". Labels carry
  `schema_version: "2"` and analyzer version `codebook-v2`.
- Remove "sample A / sample B": under D-019 the labelling unit is a **code region** (a function,
  or a fixed block of top-level code) drawn in proxy-defined strata, and every site in it is
  labelled. Regions do not overlap, which removes the pilot's shared-site problem (P03).

## 1. Independence (D-016, D-024)

- Each labeller works in a private directory created for the batch; no shared scratch
  folder exists, and helpers are written only there (P05: every one of the sixteen pilot
  sessions reported overwriting or seeing a shared helper).
- Each batch passes the independence audit before its labels are used.

## 2. What you may read (replace the table's left column, rows 3 and 4)

| Allowed (v2) | Not allowed |
|---|---|
| The source files of the repository at the pinned commit, any number, and plain text search in the checkout | anything that compiles, type-checks, runs or indexes the code |
| The three sources of type knowledge of codebook v2: the repository, the standard-library documentation of the four languages with schema §7, and the third-party rows of `spec/tables/` | **general knowledge of third-party libraries the tables do not list** (v2: such types are `unknown`, and a candidate whose receiver has one is `undetermined`) |
| `spec/schema.md`, `spec/codebook.md`, `spec/conformance/`, this guide | web searches, issues, history, blame |

## 3. Procedure per region (replaces section 3)

The task gives a region (path and line range, the enclosing function's name when the region
is a function) and the pinned commit.

1. **Find the candidates.** Every token sequence that a §1 unit rule could make a site, with
   its anchor (schema §2.2, R-ANCHOR-1..9; byte columns in UTF-8). Sites whose anchor lies
   outside the region are not labelled.
2. **Decide each candidate's status (codebook §0.1, R-STATUS).** First the receiver's type,
   then its uses. Before answering `undetermined`, do the four checklist steps and record them
   in `status_checked`: `declaration` (the receiver's declaration in the function, its
   parameters, its class), `repository` (search the whole repository by name for the type, the
   field or the function that returned the value), `uses` (other uses of the same value in the
   function: for-each, a standard sequence operation, an integer subscript), `tables` (schema §7
   and `spec/tables/`). Record `status_basis`. Write a record for every `site` and every
   `undetermined` candidate; for a `not_site` candidate write a record only when you want to
   document the rejection (with `site_status: "not_site"` and the excluding rule in `rules`).
3. **Unit, kind and stages** (codebook §1): canonical forms first; `kind_family` by the R-ACCESS
   rule (one access-table op, no other input sequence → `access`); for access sites write
   `access_class` and, on every index stage, `args.k` (`literal`, `constant`, `variable`) and
   `args.from_end`.
4. **Sources** (codebook R-PROV-6..8 for the class; `raw_buffer`, `float_range`,
   `sparse_array` are new; `expr` is now required).
5. **Required per source** (codebook §4), then `required_min` (R-REQ-MIN).
6. **Retraversal, as a separate step for every traversal site (R-PASS-2 P1-P5).** List the
   other traversal sites of the same function that read the same value (also those outside the
   region) and write their anchors in `retraversal_with` (`[]` if none); give grouped sites a
   shared `retraversal_group` and at least `restartable`; mark `rerun: true` for traversals
   re-run by an enclosing loop. In the pilot this step was skipped in 18 of the 66 labeller
   errors; the validator now checks it (`RETRAV-*`).
7. **Site fields**: `consumption` (raw views are always `position`; escaping loops keep
   `loop`), `early_exit` (only element-dependent exits that continue normally; assertions are
   not exits), `mutation`, `execution`, `escapes`, `idiom`, `nest_depth`, `joint`, `continues`.
8. **Context**: path rules case-insensitively; `conditional` for code in a branch of
   conditional compilation; `macro` by R-CTX-MACRO v2.
9. **Rules, confidence, gaps** (section 6 below).

## 4. Compact label format (replace the table and the example)

- `schema_version` `"2"`; `analyzer.version` `"codebook-v2"`.
- Required in addition to v1's list: `function`, `sources[].expr`, `site_status` (may be
  omitted for `site`), `status_basis` and `status_checked` for `undetermined`,
  `access_class` and index `args.k` for access sites, `retraversal_with` for traversal sites.
- `confidence` is the field (no `conf=` header any more); the fields you are unsure of go in
  `low_confidence_fields` (field paths as in the comparator: `sources.structure.class`,
  `required.order`, `early_exit`, …); `J=` and `gap=` stay in `notes`.
- Update the example to a v2 record: add `"site_status": "site"`, `"function"`, `"expr"`,
  `"retraversal_with": []`, drop the `conf=` header.

## 5. `answers.jsonl`

- One line per region: `status` `labelled` (with the number of `site` and `undetermined`
  records), `nosite`, or `skipped` (say why). A `nosite` answer lists the rules that excluded
  the candidates it rejected.
- Tasks carry the pinned commit (P01: in the pilot every sample-B task had `commit: null`);
  if a task lacks it, answer `skipped` and report it, instead of copying a commit from another
  task.

## 6. Rules applied and confidence (replace)

- `rules` as before; add the v2 tags `R-DIR-CONV`, `R-STATUS-*`, `R-ACCESS`, `R-LANG-2` when
  used.
- Confidence: the field `confidence` and `low_confidence_fields`; `J=` names judgement cases
  J1–J38 (codebook §7, v2 numbering).

## 7. When the codebook does not cover a case (keep, with two additions)

- Before calling something a gap, check the v2 rules that settle the pilot's gaps: the
  `CHANGELOG.md` v2 §2 table lists each pilot gap and the rule that now decides it.
- A case that needs knowledge of an unlisted third-party library is not a gap: it is
  `undetermined` (`external_type` or `external_value`). Report the library name in `gaps.md`
  so that the tables can be extended (open question Q29).

## 8. Before you submit (replace item 1, add items)

1. `python3 -I analyzers/common/validate.py labels.jsonl --profile compact` reports no errors
   (with the v2 checks V-1…V-11 of `CHANGELOG.md` v2 §7 once implemented; until then also run
   the RETRAV self-check: every traversal site has `retraversal_with`, and no two traversal
   sites of one function read the same `expr` without a shared group or a `continues` link).
2. Every region has one line in `answers.jsonl`.
3. Every `undetermined` record has a basis and all four checklist steps.
4. `gaps.md` exists (it may say "none").

## 9. What happens to your labels (update)

- Every region is labelled once; a random quarter twice (D-024). Pairwise comparison follows
  schema §2.3 v2 (items 9-10: statuses reported three ways). Disagreements in the
  double-labelled quarter are adjudicated; the adjudicated quarter estimates the label error
  rate, which enters the reported uncertainty.

## 10. Training material

- Use the v2 worked examples (codebook §5 W21–W30) and the v2 idioms of the conformance
  catalogue (I111–I180) as the training set; each cites the pilot task it comes from.
- Before the first batch, each labeller labels the v2 idioms blind and the result is compared
  with `expected.jsonl` (the v2 idioms have not had an independent check yet; open questions §3).
