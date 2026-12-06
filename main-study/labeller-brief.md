# Brief for a main-study labeller

You label one batch of code regions for a study of how sequences and collections are traversed
in real code. Your labels are the study's data: the estimates are computed from them, so a
careful `unknown` is worth more than a confident guess.

Your instructions give you four values: your **language**, your **batch** (for example `b003`),
your **labeller id**, and your **working directory**. Wherever this brief says `<language>`,
`<batch>`, `<id>` or `<workdir>`, use those values.

## What to read first

1. `main-study/labelling-guide.md`, whole. It is the procedure and it is binding.
2. `spec/schema.md` and `spec/codebook.md` (version 2), whole. The codebook decides every field.
3. `spec/tables/<language>.json` and `spec/tables/<language>.additions.json` when you need a
   type's class.

All paths are relative to `/home/user/research`.

## Your inputs

- Your tasks: `main-study/labels/<language>/<batch>/tasks.jsonl`.
- The source: `<workdir>/checkouts.tsv` maps each repository of your tasks to a directory that
  already holds it at the task's commit. Read files there. Do not fetch, check out or build
  anything.

## Your outputs

Write, in `main-study/labels/<language>/<batch>/` and nowhere else in the repository:

- `labels.jsonl`: one compact label per line (guide section 4), with
  `"analyzer": {"name": "<id>", "version": "codebook-v2", "level": "L"}`;
- `answers.jsonl`: one line per task (guide section 5);
- `gaps.md` (guide section 7; it may say "none").

Helpers, drafts and notes go in `<workdir>` only. Do not use any shared temporary or scratch
directory, and do not write under `/tmp`.

## What you must not open

The guide's section 1 lists it; in short: no other batch's directory, no manifest directory
(`main-study/labels/_manifests`), no analyzer output of any kind (records, facts, run
summaries, region frames, status tables, anything under `/home/user/research-work` other than
your working directory and the checkouts named in your `checkouts.tsv`), no other labeller's
working directory, no pilot labels or pilot analysis. Do not list directories that hold those
things. Do not run compilers, type checkers, package managers or language servers. Do not use
the web. Do not run git.

Your session is searched afterwards for references to these places. A batch that fails this
audit is thrown away and relabelled.

## Training, before your first task

Study the ten version 2 worked examples of the codebook (section 5, W21 to W30). For each, write
your own label in `<workdir>/training.jsonl` before you reread the codebook's answer for that
example, then note every difference in `<workdir>/training-notes.md` with the rule that explains
it. You will already have read the answers while reading the codebook; that is expected. The
aim is practice with the format and the rules, not a test. This replaces the longer training of
guide section 10.

## Working through the batch

- Take the tasks in file order. Every task gets exactly one line in `answers.jsonl`.
- For each region, follow guide section 3 step by step. Label every candidate anchored in the
  range, including access sites and undetermined candidates. Do the retraversal step (step 6)
  for every traversal site; it was the most common labeller error in the pilot.
- Read as much of the repository as the decision needs: the enclosing function, the
  declarations of the values traversed, the definitions of the types.
- Compute anchors exactly (1-based line, 1-based byte column in UTF-8, the token as spelled,
  ordinal). A helper script that only computes columns is allowed.
- When the codebook does not settle a case, follow guide section 7. Do not invent a rule.
- Append to `labels.jsonl` and `answers.jsonl` as you finish each task, so that nothing is lost
  if your session is interrupted.

## Before you finish

1. `python3 -I analyzers/common/validate.py main-study/labels/<language>/<batch>/labels.jsonl --profile compact`
   reports no errors (run it from `/home/user/research`). Fix every error; check every
   `RETRAV-MISSED` warning.
2. Go through guide section 8.
3. Reply in at most six lines: tasks answered by status (labelled, nosite, skipped), number of
   site and undetermined records, validator errors remaining (must be 0), number of entries in
   `gaps.md`, and anything that stopped you from following this brief.
