# Deviation log (main study)

Changes after the freeze of `preregistration.md` on 2026-12-06, with date, reason and expected
effect. Departures that happened before the freeze are in section 0.5 of the pre-registration.

## DV-1 (2026-12-06) The full-level arm is processed in random order under a time budget

- **Plan.** The full level runs on a random half of the labelled repositories (D-022): 120
  C++, 101 Rust, 112 Swift and 84 Julia units of the primary population.
- **Change.** The arm's units are processed in a seeded random order
  (`main-study/full-arm-order.csv`: PRN of the unit key with salt `full-order`), with the
  pilot's limits per unit (20 minutes for the build, 10 for extraction, no manual fixes) and a
  wall-clock budget of about 10 hours per language. Units not reached when the budget ends are
  not attempted. The arm's supplementary and check units are not attempted.
- **Reason.** 417 builds at up to 30 minutes each do not fit the machine (4 cores, shared with
  labelling). Decided before any full-level run of the main study.
- **Effect.** The attempted units are a random subsample of a random half, so reach and accuracy
  estimates stay unbiased for the primary population; their intervals are wider. The number
  attempted per language is reported. No label-based estimate is affected.

## DV-2 (2026-12-06) Added: a labeller-model trial on 50 doubled regions per language

- **Change.** A smaller model labels a seeded sample of 50 doubled regions per language,
  under the same brief and isolation rules (`main-study/model-trial/protocol.md`). The
  owner asked for it.
- **Reason.** To find out whether the cheaper model is accurate enough for this labelling job.
  The decision rule was fixed before any trial label existed.
- **Effect.** None on the pre-registered estimates: trial labels go to
  `main-study/labels-model-trial/` and enter no estimate. The main labellers are not told
  about the trial.

## DV-3 (2026-12-06) Labeller training is practice, not a blind test

- **Plan.** Section 0.4 of the pre-registration says each labeller labels the worked examples
  W21 to W30 "blind" before its batch.
- **Change.** The brief also tells labellers to read the whole codebook first, which contains
  the answers. The first labeller to finish reported this. Training is now described as
  practice: the labeller writes its own label for each example before rereading that answer.
  Reworded in `main-study/labeller-brief.md`. Labellers already running keep the old wording.
- **Effect.** None on the estimates. Training results are not used as an accuracy measure;
  label accuracy comes from the doubled quarter.
