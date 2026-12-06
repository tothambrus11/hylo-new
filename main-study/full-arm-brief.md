# Brief: the full-level arm of the main study, one language

The main study estimates everything from labels. The full level (build the project, analyse
with the compiler's own type information) is a comparison arm: on a random subsample of the
labelled repositories we measure how many can be built under a generic procedure, and how
accurate the full level is where it runs, next to the syntax levels (decisions D-018, D-022,
deviation DV-1 in `main-study/deviations.md`). You run this arm for **one language**, named in
your instructions. All paths are relative to `/home/user/research`.

## What exists

- `analyzers/<language>/`: the front ends at every level, frozen. `README.md` says how the full
  level (`F`) is invoked; `build-env.md` is the frozen build environment and generic build
  procedure of the pilot; `pilot-runs/` and the pilot wrappers show how the pilot ran F.
- `main-study/full-arm-order.csv`: the units of the arm in their fixed random order (columns
  `language`, `order`, `unit_key`, `slug`, `commit`, `stratum`, `takeall`, `L_i`).
- Checkouts, source only, at the pinned commit: `/home/user/research-work/main-units/<language>/<slug>/`.
- `pilot/run-protocol.md` section 3: the build rules. They apply unchanged.

## What to do

1. Write `analyzers/<language>/run_full_arm.py`: it takes the units of your language from
   `full-arm-order.csv` **in `order`**, and for each one runs the generic build procedure and
   the full-level front end, then moves on. It must be resumable (a unit with a recorded
   outcome is not run again) and must stop cleanly when a wall-clock budget given on the
   command line is used up.
2. Rules, the same for every language:
   - The build procedure is the pilot's (`build-env.md`), applied mechanically. **No per-unit
     fix of any kind.** A unit that does not build is a build failure, and that is the result.
   - Limits per unit: 20 minutes for dependency resolution and build, 10 minutes for
     extraction. One build at a time (the machine has 4 cores and is shared with three other
     languages and with labelling); inside a build use at most 2 parallel jobs.
   - Work on a copy of the checkout (the checkout itself must stay untouched: labellers are
     reading it). Delete the copy and its build products after each unit.
   - Do not change any front end, the engine, the spec or the tables. If the full-level front
     end crashes on a unit, record it as an extraction failure with the message.
   - Write F facts only for units whose build outcome is ok or partial. Never write fallback
     facts from a lower level under the name F.
3. Outputs per unit, under `/home/user/research-work/main-runs/<language>/<slug>/F/`:
   `facts.jsonl.gz` (IR 2 facts, as the analyzer contract defines), `run.json` (analyzer name
   and version, level, tool versions, timings, build outcome from the contract's closed list,
   the first error message, files seen / analysed / failed), `build.log`.
4. Committed summary: `main-study/runs/<language>/full-arm-status.csv`, one row per attempted
   unit: `order`, `unit_key`, `slug`, `commit`, build outcome, first error, seconds for build
   and extraction, peak memory if you have it, files seen / analysed / failed, number of
   candidate sites in the facts, and whether the unit needed a platform this machine does not
   have. Rewrite it after every unit so that an interrupted run leaves a correct table.
   Add a section "Full-level arm" to `main-study/runs/<language>/README.md`: environment,
   budget used, units attempted, outcomes by class, the commonest failure causes, and every
   departure from this brief.
5. Budget: about 10 hours of wall-clock time in total, including your own preparation. Start
   the run as a background process as soon as the script works on the first two or three
   units, and report when it ends or the budget is used up. Units not reached are simply not
   attempted; because the order is random that is fine.

## Disk and machine

- Free disk is about 20 GB for everything. Keep your language's caches (package registries,
  dependency sources, compiler caches) under 4 GB: prune them when they grow beyond that, and
  never leave build products of a finished unit on disk. Check free space before each unit and
  pause if less than 6 GB is free.
- Do not delete or modify anything outside your own outputs, your caches and your scratch
  copies. In particular leave `/home/user/research-work/main-units`, `main-records`,
  `main-regions`, `labellers` and everything under `main-study/labels` alone, and do not read
  `main-study/labels` at all.
- Do not run git in `/home/user/research` (the coordinator commits). Do not put personal
  details or the names of AI models in any file.

## Report

When the run ends, reply with: units attempted, outcomes by class, median and total build
time, the three commonest failure causes with counts, disk used, and departures from this
brief. Keep it under 25 lines.
