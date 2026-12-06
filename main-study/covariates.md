# Repository-level covariates for the main study

Status: collected 2026-12-06, blind to labels and analyzer output (nothing under
`main-study/labels*`, `main-records`, `main-regions`, `main-runs` or the labellers'
work area was opened). Table: `main-study/covariates.csv`, 823 rows, one per unit of
`main-study/units-final.csv`. Scripts: `main-study/covariates/`. Use: exploratory
covariate breakdowns only (preregistration §7.6). All rules below were written into
the scripts before their output was looked at; three later changes are listed in §9.

## 1. Pipeline and regeneration

```
python3 main-study/covariates/history.py <k> 4   # k = 0..3, history-only clones (shards)
python3 main-study/covariates/checkout.py        # build files, deps, platform, era, lib/app, size
python3 main-study/covariates/domain.py          # rule-table domain + text sheets
python3 main-study/covariates/fetch_owners.py    # repos.ecosyste.ms owner records (private)
python3 main-study/covariates/orgtype.py         # organisation type
python3 main-study/covariates/refs.py            # expert reference lists (private)
python3 main-study/covariates/link.py            # expert flags (private match table)
python3 main-study/covariates/assemble.py        # -> main-study/covariates.csv
python3 main-study/covariates/coverage.py        # coverage table of §8
```

Intermediate repository-level files go to `/home/user/research-work/covariates-work/`;
person-level files (owner records, contributor names/addresses, reference lists,
match tables) went only to `/home/user/research-work/covariates-private/`, which was
deleted at the end. Re-running `refs.py`/`link.py`/`fetch_owners.py` needs the
sources of §6 to be fetched again into that directory. Hand-made inputs that are
committed: `covariates/data/domain_judgement.csv` (judgement domain for the units the
rule table leaves `unknown`), `covariates/data/domain_double_labels.csv` (the 60-unit
double labelling), `covariates/data/orgtype_judgement.csv` (organisation type for
organisation accounts the rules leave open, keyed by a 16-hex SHA-256 prefix of
`host/owner`, no names).

RULES_PLACEHOLDER
