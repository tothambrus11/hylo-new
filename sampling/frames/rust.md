# Rust registry frame (crates.io)

Status: **built**, provisional strata. Governed by `../design.md` (v2). Built
2026-12-06. This is the *registry* frame domain only; the host-level and application
frame domains for Rust are in `host-level.md` and `applications.md` (colleague).

## Source and reproduction

| Item | Value |
|---|---|
| Source | `https://static.crates.io/db-dump.tar.gz` (redirects to cloudfront-static.crates.io) |
| Dump timestamp / crates.io commit | `2026-12-05T02:00:14Z` / `2729798a228cbc384e3b340a7e48a1efe6f24a9f` (dump `metadata.json`) |
| Archive SHA-256 | `c1bae0ae5bcf552d1ee82bd85480dac111c921786f410e77fcea6ab4ec70b52b` (2.4 GB) |
| Frame file | `/home/user/research-work/sampling/frames/rust-frame.csv` (62 MB), SHA-256 `6c353a223a82151ae8a3cdf9687650bc849a46934f0352222eed650d672a5a45` (build with E6-v2 and the same-owner rule) |
| Package-level file | `/home/user/research-work/sampling/frames/rust-crates.csv`; summary `rust-summary.json` |
| Script | `../scripts/build_rust_frame.py` (uses `common.py`, `domain_rules.py` rules-v1) |

```
curl -sSL -o db-dump.tar.gz https://static.crates.io/db-dump.tar.gz
tar -xzf db-dump.tar.gz <dir>/metadata.json <dir>/data/{crates,versions,default_versions,dependencies,version_downloads,crate_downloads,categories,crates_categories,keywords,crates_keywords,crate_owners,teams}.csv
python3 -I scripts/build_rust_frame.py <dir> <out-dir>      # about 15 minutes on 4 cores
```

`users.csv` and the OAuth tables are never extracted or read. Crate ownership is
reduced to "owned by a GitHub team" and the team's organisation login (no person data).
The `crates.io/api` itself was not used (returns 403 to bare requests, per
CONVENTIONS).

## Frame size

- 397,096 crates in the dump; aggregated to **222,730 repository units**
  (179,589 with a repository URL, 43,141 tarball-only units for crates without a
  usable URL; design.md 2.3).
- Pre-exclusions (design.md section 5): E4pre (`.crate` < 1 KB, placeholders) 10,450;
  E9 (all versions yanked) 5,400; E6 (tutorial/coursework pattern E6-v2) 1,990 (1,736 under v1);
  E5 (last release before 2015-05-15) 405; E11 (`rust-lang/rust`) 1.
- **Eligible units: 205,656** (205,900 under E6 v1, of which 173,768 repository units and
  32,132 tarball units; the shares below are from the v1 build and move by less than
  0.2 percentage points).

## Strata (eligible units)

Popularity measure: downloads in the 90-day window 2026-09-05..2026-12-05 summed over
the unit's crates (`version_downloads.csv`, which per the dump README holds only the
last 90 days); tie-break all-time downloads.

| Tier | N | 90-day downloads range |
|---|---|---|
| T1 head (top 1%) | 2,057 | 3,850,628 to 6,139,102,452 |
| T2 (1-10%) | 18,509 | 5,097 to 3,847,701 |
| T3 (10-50%) | 82,262 | 40 to 5,097 |
| T4 long tail (bottom 50%) | 102,828 | 0 to 40 |

Provisional domain x tier (v1 build, before E6-v2 removed 244 units; rules-v1; 86% labelled: 52% by crates.io category, 24% by
description, 9% by keyword, 2% by package name; 14% `unknown`):

| Tier | N | core | systems | net | data | science | ml | devtools | media | security | fin | vertical | unknown |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T1 | 2059 | 384 | 283 | 237 | 326 | 73 | 11 | 267 | 153 | 119 | 25 | 27 | 154 |
| T2 | 18531 | 2208 | 1903 | 2435 | 2443 | 1121 | 160 | 2725 | 1695 | 1196 | 532 | 322 | 1791 |
| T3 | 82360 | 7114 | 6475 | 12381 | 9089 | 5604 | 1044 | 13179 | 9238 | 3630 | 2027 | 2839 | 9740 |
| T4 | 102950 | 8721 | 5630 | 15307 | 8219 | 5813 | 1604 | 16650 | 10011 | 3430 | 2170 | 8275 | 17120 |
| all | 205900 | 18427 | 14291 | 30360 | 20077 | 12611 | 2819 | 32821 | 21097 | 8375 | 4754 | 11463 | 28805 |

Other provisional variables (eligible units):
- Library/binary (from `versions.has_lib`, `bin_names` of default versions):
  lib only 130,056; lib+bin 47,389; bin only 28,385; neither 70.
- Edition (mode over the unit's crates, `versions.edition`): 2021 98,354; 2024 67,297;
  2018 29,321; 2015 explicit 105; empty 10,823. Cargo assumes 2015 when the key is
  absent (cargo `doc/book/src/reference/manifest.md:157`, commit `17f7fa48`,
  **verified**), but the dump cannot tell "absent key" from "published before
  crates.io stored the field"; empty is kept as its own value. MSRV
  (`rust_version`) present in 49,759 units.
- First release year: 2026 alone accounts for 71,894 eligible units (35%), 2025 for
  29,129; at crate level 186,382 of 397,096 crates (47%) were first published in
  2026. By tier: T1 28, T2 4,109, T3 34,312, T4 33,445 of the 2026 newcomers.
- Team-owned (GitHub team among owners): 5,189 units (2.5%).

## Metadata fields and completeness (eligible units)

| Field | Source table | Completeness |
|---|---|---|
| repository URL | `crates.repository` (fallback `homepage` on a code host) | 84.4% of units have a usable URL (crate level: 351,350 repository + 2,605 homepage of 397,096) |
| description | `crates.description` | ~100% |
| categories | `crates_categories` | 51.7% |
| keywords | `crates_keywords` | 62.5% |
| downloads (total, 90 d) | `crate_downloads`, `version_downloads` | 100% |
| reverse dependencies `D_i` | `dependencies` (normal deps of default versions; dependents with the same repository owner excluded, design.md 1.3) | 100% (computable); 83.9% of units have `D_i = 0` (75.7% before the same-owner rule) |
| first/last release | `versions.created_at` | 100% |
| size proxy | `versions.crate_size` (compressed) | 100% |
| edition / MSRV | `versions.edition`, `rust_version` | 94.7% / 24.2% |
| lib/bin | `versions.has_lib`, `bin_names` | ~100% |
| owner type, stars, fork, archived, contributors | not in dump | 0% (see below) |

Concentration: the top 1% of units hold 94.4% of all within-registry dependents
(same-owner rule; 92.3% without it) and 97.2% of 90-day downloads; the top 100 units
hold 67.5% of dependents. `theta_D`
(design.md 1.2) is therefore essentially a statement about about 2,000 repositories;
the main study's take-all stratum is needed.

## Quality problems

1. **Many crates per repository.** Of all 222,730 units, 36,716 host 2 or more crates; 4,579 host 10
   or more. The largest: `byron/google-apis-rs` 705 crates, `azure/azure-sdk-for-rust`
   646, `bouzuya/googleapis-tonic` 607, `paritytech/polkadot-sdk` 501,
   `awslabs/aws-sdk-rust` 491. Without aggregation these would have hundreds of
   times the selection probability. Many are generated SDKs (E7 will fire after
   cloning).
2. **Missing or unusable repository URLs**: 42,366 crates have none; 769 have a URL
   without a repository path; 4,628 point at unknown hosts (kept, host recorded);
   6,523 point into a subdirectory (`/tree/...`) and were stripped to the repository.
   Tarball units concentrate in the tail (T1 11, T2 1,016, T3 10,699, T4 20,406).
3. **Dead links**: a seeded random sample of 150 eligible units (`draw_sample.py
   links`, salt `links`) found 11 unresolvable (7.3%; all "Authentication failed",
   which GitHub/GitLab return for deleted or private repositories), 10 in T3/T4.
   All 30 tarball units in the check resolved. Results:
   `/home/user/research-work/sampling/checks/rust-links.csv`.
4. **Publishing surge in 2026** (47% of all crates first published in 2026). Origin
   not investigated (owner data deliberately not read). It changes the meaning of the
   per-repository estimand and is bias B30.
5. **Download counts include mirrors and bots**: T4 tops out at 40 downloads in 90
   days, consistent with automated mirroring of every crate (inference,
   **unverified**). Tiers T3/T4 are therefore separated near the bot floor.
6. **Placeholder / squatted crates**: 10,450 units below 1 KB compressed.
7. Edition field ambiguity (above).

## Variables not measurable without the GitHub API, and substitutes

| Variable | Why missing | Substitute |
|---|---|---|
| organisation type (owner is org or user) | not in dump | packages.ecosyste.ms `repo_metadata.owner_record.kind` (fetched for the 40 pilot units: 23 user, 9 organisation, 8 no record); for the whole frame about 800 paged requests (feasible, not done); crates.io team ownership as a weak pre-clone proxy |
| stars, forks, fork flag, archived | not in dump | ecosyste.ms `repo_metadata` (same) |
| contributor count, commit history, first commit | not in dump | blob-less clone of sampled units; ecosyste.ms `commit_stats` (sparse); Software Heritage visit history (120 requests/hour anonymous, sampled units only) |
| repository size / language share | not in dump | `crate_size` proxy pre-clone; count after clone |
| topics | not in dump | crates.io keywords |

## Pilot draw (provisional)

`../pilot-sample/rust.csv` (common schema, design.md 6.5): seed `D3-pilot-2026-12-06`,
10 per tier, URL checked with `git ls-remote` (tarball units: HTTP HEAD on
static.crates.io). 41 units processed, 40 selected, 1 `INEL-E10` (T2, deleted
repository) replaced by the next unit in PRN order. Redrawn after the E6-v2 and
same-owner rebuild: 39 of the 40 units are unchanged; removing 244 E6-v2 units shifted
the T2/T3 download boundary from 5,088 to 5,097, which moved `vi/readwrite` into T2's
first ten and `jesof/mikrotik-exporter` out of T3's first ten. Selected: 33 repository
units and 7 tarball units; provisional domains core 7, net 7, data 6, devtools 4,
security 4, media 4, unknown 4, science 3, systems 2 (v1 draw); no `ml`, `fin` or
`vertical` unit (expected with n = 40). ecosyste.ms metadata for the pilot units:
`/home/user/research-work/sampling/checks/rust-pilot-eco.jsonl` (owner kind: 23 user,
9 organisation, 8 no record). Two units (serde-rs/serde, huahuadeliaoliao/rosetree)
were test-cloned shallowly and deleted again.

Canonicalisation note: one crate (`ravy.dev/root/shedron/-/tree/...`) gets a different
key after the `common.py` fix in design.md R4; the current frame file already uses the
fixed function.
