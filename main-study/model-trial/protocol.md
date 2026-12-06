# Labeller-model trial: can a smaller model label accurately enough?

Status: protocol written on 2026-12-06, **before any trial label existed**. Logged as deviation
DV-2 in `main-study/deviations.md`. The owner asked for this trial.

## Question

The main study's labels are produced by agents of one larger model (the "main labeller").
Would a smaller, cheaper model (the "trial labeller") produce labels accurate enough for
the same job?

## Design

- **Regions.** For each language, the 50 doubled regions of the main draw with the smallest
  `prn(MAIN_SEED, language, region_key, "model-trial")` (`setup_trial.py`). Doubled regions
  are labelled twice by main labellers in two batches and then adjudicated (D-024), so every
  trial region will have the two main labels **and** the adjudicated reference.
- **Labelling.** One trial labeller per batch of 50, using the same brief, guide, codebook,
  training and isolation rules as the main labellers (`main-study/labeller-brief.md`). Task ids
  are new and opaque; the trial labeller cannot see the main labels and the main labellers do
  not know about the trial. Outputs live under `main-study/labels-model-trial/`, separate from
  the main study.
- **Languages.** Rust, Swift and Julia now; C++ once its region draw exists.
- **Isolation audit.** `audit_labels.py` with `--labels-root main-study/labels-model-trial`.
  A batch that fails is relabelled.

## Measures (computed per language, on the trial regions only)

For each labeller (the trial labeller; main copy 1; main copy 2) against the adjudicated
reference, with the matching rule of `spec/schema.md` 2.3 inside each region:

1. **Site detection F1** in the `site_only` view (undetermined candidates removed on both
   sides), with precision and recall.
2. **Needed-class accuracy** over sites matched with the reference.
3. **Above-single classification** (the primary property P1): sensitivity and specificity.
4. **All nine required axes identical**, over matched sites.
5. **Bias of the P1 share**: the unweighted share of traversal sites above single from the
   labeller's labels minus the same share from the reference, over the trial regions.

Intervals: repository-clustered bootstrap (B = 2,000, seed from the main seed). The comparison
of main interest is the paired difference **trial labeller minus main copy 1**: same regions,
single labeller each.

Interim, before adjudication: agreement of the trial labeller with each main copy (raw,
kappa, AC1) next to the agreement of the two main copies with each other. This is reported
descriptively. No decision is taken on it.

## Decision rule (fixed now)

The trial labeller counts as **accurate enough** in a language if all three hold:

- the lower 95% bound of the paired difference in site-detection F1 is above **-0.05**;
- the lower 95% bound of the paired difference in needed-class accuracy is above **-0.05**;
- the 95% interval of its P1-share bias lies inside **[-0.05, 0.05]**.

If a language's intervals are inconclusive (an interval contains both the margin and 0), one
more batch of 50 doubled regions is labelled for that language, once, with the next PRNs
(`--exclude-from` the first batch). After that, the result stands whatever it is.

## What the result can change

- **This study's estimates do not use trial labels.** The frozen pre-registration fixes the
  main labeller. Changing labellers part way through would mix two instruments with different
  error models.
- If the trial labeller passes, it may be used, by a new decision with its own deviation
  entry, for work that has not started: the one sample extension that D-025 allows, the
  labelling of the C++ supplementary and check strata, and later studies. Any such use
  estimates the label-error model separately for each labeller model, from doubled regions
  of each.
- The result is reported either way, with the figures.

## Limits

- 50 regions per language hold roughly 75 to 130 traversal sites (pilot rates). The trial
  detects large differences; it cannot show the two labellers are equivalent to within a
  point or two.
- The reference is adjudicated by the main model's agents. That favours the main labeller
  wherever the two models make different but defensible choices. The pairwise agreement
  figures show how large that effect could be.
