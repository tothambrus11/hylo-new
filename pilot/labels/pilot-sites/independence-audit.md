# Independence audit of the pilot labelling batch

Produced by `pilot/labels/audit_independence.py` after all sixteen labelling runs finished (decision D-016).

| Labeller | Records | Foreign ids | Duplicate anchors | Outside own tasks | Refs to counterpart output | Forbidden-input refs beyond the instructions | Scratch files shared with counterpart |
|---|---|---|---|---|---|---|---|
| L1-cpp-p1 | 136 | 0 | 0 | 0 | 0 | none | none |
| L1-cpp-p2 | 155 | 0 | 0 | 0 | 0 | none | none |
| L2-cpp-p1 | 135 | 0 | 0 | 0 | 0 | none | none |
| L2-cpp-p2 | 165 | 0 | 0 | 0 | 0 | none | none |
| L1-julia-p1 | 258 | 0 | 0 | 0 | 0 | none | none |
| L1-julia-p2 | 191 | 0 | 0 | 0 | 0 | build\.csv: 1 | none |
| L2-julia-p1 | 244 | 0 | 0 | 0 | 0 | none | none |
| L2-julia-p2 | 194 | 0 | 0 | 0 | 0 | none | none |
| L1-rust-p1 | 88 | 0 | 0 | 0 | 0 | none | lab.py |
| L1-rust-p2 | 113 | 0 | 0 | 0 | 0 | none | none |
| L2-rust-p1 | 93 | 0 | 0 | 0 | 0 | none | lab.py |
| L2-rust-p2 | 111 | 0 | 0 | 0 | 0 | none | none |
| L1-swift-p1 | 98 | 0 | 0 | 0 | 0 | none | none |
| L1-swift-p2 | 85 | 0 | 0 | 0 | 0 | none | none |
| L2-swift-p1 | 95 | 0 | 0 | 0 | 0 | none | none |
| L2-swift-p2 | 83 | 0 | 0 | 0 | 0 | none | none |

## Reading the table

- **Output integrity holds for all sixteen runs.** No labels file contains a record
  with another labeller's id, a duplicate anchor, or a record or answer outside its
  own task set.
- **No run referenced the output directory of the labeller working on the same
  tasks.**
- **Forbidden inputs.** One run (`L1-julia-p2`) shows one reference to `build.csv`
  beyond the baseline: a directory listing that showed the file's name. The file
  itself was not opened.
- **Shared scratch files.** The two labellers of the first half of the Rust tasks
  both reference `lab.py`: each wrote its own helper to the same path in the shared
  folder, and one overwrote the other's. The helpers format labels and compute byte
  columns; they hold no labels.
- **Self-reported exposure**, recorded in the labellers' `gaps.md` files: thirteen of
  the sixteen runs address the shared folder in their notes. Twelve report that a
  helper write collided with a same-named file, or that they saw the folder's file
  names or the first lines of another session's helper script; one of those saw the
  first record of a leftover analyzer test file. One reports keeping to a private
  sub-folder throughout. None reports seeing another labeller's labels or analyzer
  output for its own tasks. The three runs that do not mention the folder finished
  before the coordinator's notice.

- **A consequence found later by the error analysis.** Four Rust labels carry the same
  wrong anchor column in both labellers. The two labellers of the first half of the
  Rust tasks used the same column helper after the file-name collision above, so the
  error was shared. It affects anchor columns only, not any judgement field, but it
  is a real loss of independence for that field on those tasks, and it shows that
  the shared folder had an effect and not merely a risk.

## Limits

A log search finds files opened by name. It cannot show a file read through a
wildcard, and it relies on the labellers' own logs. This is evidence against
copying, not proof. Labellers in the main study get isolated working directories.
