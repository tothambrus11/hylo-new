# Analyzer contract (all languages)

Every language gets the same ladder of analyzers, the same command-line interface
and the same output format, so that results and costs are comparable across
languages. The record format and the decision rules are defined in `spec/`
(`schema.md`, `record.schema.json`, `codebook.md`); this file fixes everything else.

## Levels

| Level | Name | May use | May not use |
|---|---|---|---|
| P0 | Token | Lexical scanning of source text | A parser |
| P1 | Syntax | A concrete syntax tree of each file | Name or type resolution |
| P2 | Syntax + local inference | P1, plus declared types of locals, parameters and fields in the same file, imports, and a fixed table of known library types and return types | Other files of the project, dependencies, the build system |
| P3 | Partial semantic | A compiler front end or language server run without a successful project build (guessed flags, missing dependencies tolerated) | The project's own build |
| F | Full | The project built or loaded with its own build system; every type resolved by the compiler | n/a |

Rules that keep the ladder honest:

- A level must not use information reserved for a higher level. A P1 analyzer that
  quietly resolves types is a P2 or P3 analyzer and must be labelled so.
- P1 uses the same parsing technology in every language where one exists
  (tree-sitter grammars), so that differences between languages are not differences
  between parsers. Deviations are recorded in the language's own README.
- For Julia, F means: the package is instantiated and loaded, and types come from
  inference over the methods reachable from its tests and precompile workload,
  supplemented by tracing while the test suite runs. Sites that inference leaves
  abstract are emitted with their fields marked unknown; their share is a reported
  result.
- For C++, F analyses each translation unit with the project's real compile command.
  Sites in headers are deduplicated across translation units by anchor. Template
  definitions are recorded once; instantiations are recorded separately as the
  codebook prescribes.

## Architecture: front ends and one shared engine

Every analyzer is split in two.

- A **front end**, specific to a language and a level, reports only facts it can see
  (constructs, names, types where known, loop shapes, what happens to results) in the
  site-facts format defined in `analyzers/common/ir.md`.
- The **shared engine** (`analyzers/common/engine/`) applies the codebook to those
  facts and emits records. It is the only implementation of the codebook. It uses the
  machine-readable mapping tables in `spec/tables/`.

A proxy therefore differs from the full analyzer only in which facts its front end
could supply, and two languages differ only in their front ends and tables. Front
ends must not make codebook decisions (required capability, operation mapping,
canonicalisation); if the engine lacks a rule a front end needs, the fix goes into
the engine and `analyzers/common/codebook-issues.md`, not into the front end.

P0 is one lexical front end shared by all four languages (`analyzers/common/p0/`).
P1 and P2 are syntax-tree front ends per language. P3 and F share one compiler-based
front end per language and differ only in how it is driven (guessed flags and
tolerated errors versus the project's own build).

### Field tiers for the pilot

The record is rich. For the pilot, fields are tiered so that accuracy figures are
comparable and the scope is deliverable:

- **Core** (every level reports them or reports `unknown`; headline accuracy is
  computed on these): detection and anchor; `kind` and `kind_family`; the stage
  operation sequence; per source `role`, `structure.class`, `provided` and `required`
  on the axes passes, direction, access, size, position and mutation; `consumption`;
  `early_exit`; `mutation`; `escapes`; `context` (`code_role`, `vendored`,
  `generated`, generic definition).
- **Extended** (expected from F, best effort below it; reported separately):
  `required_min`, `used`, `inner_required`, `declared`, the axes stability, element
  and order, `provided_traits`, `access_pattern`, `retraversal_group`, `idiom`,
  instantiation records.

## Command-line interface

Each analyzer is invoked the same way:

```
analyze --level {P0|P1|P2|P3|F} --repo <checkout dir> --out <records.jsonl> --run-meta <run.json>
```

- `records.jsonl`: one record per traversal site, valid against
  `spec/record.schema.json`.
- `run.json`: analyzer name and version, level, tool and compiler versions, start
  and end time, wall-clock and CPU seconds, peak memory, number of files seen,
  analysed and failed, and for P3 and F a build outcome from this closed list:
  `ok`, `partial` (some targets or translation units failed), `dependency-failure`,
  `toolchain-mismatch`, `platform-unsupported`, `build-script-failure`, `timeout`,
  `other`, with the first error message.
- Exit status is zero when records were produced, even if some files failed;
  failures are data and go into `run.json`.
- No network access during analysis of a repository at levels P0 to P2. P3 and F may
  fetch dependencies and must record that they did.
- Analyzers never write inside the analysed checkout.

## Acceptance

1. `analyzers/<language>/README.md` documents design, limits, and how to install
   and run every level from a clean machine.
2. Every level runs on `spec/conformance/<language>/` and its output is compared to
   the expected records with the shared comparator (`spec/conformance/compare.py`,
   or `analyzers/common/compare.py` if the spec does not ship one). Per-field
   agreement per level is committed as `analyzers/<language>/conformance-results.md`.
   Level F is expected to match every field the language can express; lower levels
   are expected to fall short, and how far is the result.
3. Every level has been run end to end on at least three real repositories from
   `sampling/pilot-sample/<language>.csv`, with `run.json` kept, so that cost per
   repository is known.
4. Unit tests for the analyzer's own logic live beside it and pass.

## Layout

```
analyzers/
  common/        shared comparator, record validation, anchor matching
  cpp/  rust/  swift/  julia/
    README.md
    p0/ p1/ p2/ p3/ full/     (levels may share code; keep entry points separate)
    tests/
    conformance-results.md
```
