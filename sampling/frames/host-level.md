# Host-level and long-tail frames for C++, Rust, Swift and Julia (D3), provisional

Status: **provisional**. Checked 2026-12-06 from this environment. Aligned with
`sampling/design.md` v1 (host-level = lowest-priority frame domain, "catch-all").
Scripts: `sampling/scripts/host/`. Bulk data: `/home/user/research-work/sampling-cpp/`.
Methods-lessons ids cited: F2, F3, F5, F7, F9.

Goal: repositories in each language that are **not conditioned on popularity or on
being a published package**, using only services reachable from here (the GitHub REST
and search APIs are not, `CONVENTIONS.md`).

## 1. Summary

| Source | Reach | Language filter | Popularity gate | Size (non-fork) | Usable for |
|---|---|---|---|---|---|
| ClickHouse playground `repos` table | GitHub, snapshot to 2022-07 | yes (`language`) | **effectively ≥1 star** (§2.1) | C++ 364,176; Swift 90,520; Rust 65,844; Julia 11,520 | stratified draw by stars tier × era, **chosen for the pilot** |
| ClickHouse `github_events` (GH Archive) | GitHub public events 2011-02 → now | no (resolve per repo) | none (creation events) | 411M creation events; ≈13.5M (2016) to 57.8M (2024) distinct new repo names per year | popularity-free sample of *created* repos, 2011 – Sept 2025 |
| repos.ecosyste.ms | GitHub 355.6M repos, GitLab 4.6M, Bitbucket 1.7M, Codeberg, salsa.debian.org, … | no list filter; per-repo `language` | none, but **coverage gap** (§2.3) | — | resolver: language, stars, forks, size, dates, owner, topics, license, commit stats |
| Software Heritage | all forges + distributions, 464.7M origins | none | none | 464.7M origins | uniform random origins via random `page_token` (§2.4); archival pinning (SWHID) |
| GitLab.com API | gitlab.com public projects | per-project `/languages` | none | ids up to ≈89.9M; ≈12% of random ids are public projects | random-id or id-window sampling |
| invent.kde.org, salsa, other GitLab instances | same API | per project | none | KDE 671 product projects | domain-specific (C++) |
| Codeberg API | Codeberg | — | — | — | returned 429 (rate-limited) on first request; not tested further |
| GitHub Search/REST, GHS, SEART | — | — | GHS/SEART ≥10 stars (F3) | — | **not used** (unreachable / star-gated) |
| BigQuery `github_repos` | GitHub | yes | none | — | `bq` installed but **no credentials** ("Invalid Credentials") |
| Hugging Face The Stack v2 metadata | SWH-derived | yes | none | — | API reachable, dataset **gated** (`gated: auto`); not accessed |
| OpenHub, libraries.io API | — | — | — | — | 403 / 401 |

## 2. Sources in detail

### 2.1 ClickHouse `repos` (pilot host frame)

- Access: `POST https://play.clickhouse.com/?user=play` with SQL (`scripts/host/clickhouse.py`).
  Public, anonymous, no key. **Verified** reachable.
- Content: one row per GitHub repository with `full_name, owner_type, description,
  fork, created_at, updated_at, pushed_at, homepage, size, stargazers_count,
  forks_count, subscribers_count, language, has_*, archived, disabled, is_template,
  open_issues_count, license_key, topics, default_branch`; 12,969,883 rows.
  `max(created_at)` 2022-07-18 and `max(pushed_at)` 2022-07-20: a **mid-2022 snapshot**.
  3,882,915 rows have `created_at` 1970 (failed fetch; excluded). `owner_type` and
  `license_key` are empty in every row checked (all 12.97M for owner_type; all rows of
  the four languages for license), so owner type and licence must come from
  ecosyste.ms.
- Inclusion rule: **not documented where I looked; inferred**: only 5.7% (C++) to 1.6%
  (Julia) of valid rows have 0 stars, whereas a popularity-free sample of created repos
  has ≈80% zero-star repos (§2.2), so the table is almost certainly built from repos
  that received at least one star event (WatchEvent) in GH Archive. Treat as
  **star-gated at ≥1** (F2): it excludes the never-starred majority.
- Language strata (non-fork, valid dates; counts by stars tier):

| Language | 0–1 | 2–9 | 10–99 | 100–999 | ≥1000 | total | ≥10 stars | created < 2016 | pushed ≥ 2021 |
|---|---|---|---|---|---|---|---|---|---|
| C++ | 98,414 | 186,718 | 65,037 | 12,239 | 1,768 | 364,176 | 21.7% | 90,956 | 112,713 |
| Rust | 10,585 | 34,882 | 16,115 | 3,640 | 622 | 65,844 | 30.9% | 4,867 | 36,550 |
| Swift | 22,642 | 44,368 | 17,993 | 4,594 | 923 | 90,520 | 26.0% | 12,219 | 24,027 |
| Julia | 1,581 | 6,216 | 3,224 | 476 | 23 | 11,520 | 32.3% | 1,850 | 6,439 |

  A ≥10-star gate inside this already ≥1-star table keeps 22–32%; relative to all
  created repos it keeps a few percent (§2.2). **Verified** (queries in this session).
- Frame files: `host_{Cpp,Rust,Swift,Julia}.tsv` in the bulk directory (SHA-256
  `afa68f09…` C++, `814112d5…` Rust, `cc1bb5c9…` Swift, `0b02d3b3…` Julia; full hashes
  in the draw log); query in `draw_pilot.py` docstring and below:
  `SELECT full_name, stargazers_count, forks_count, size, created_at, pushed_at, archived,
  license_key, arrayStringConcat(topics, ','), description FROM repos WHERE language = '<L>'
  AND NOT fork AND created_at > '1971-01-01'`.
- Limits: GitHub only (B10); language is GitHub's primary-language label (F11);
  no repositories created after July 2022; deleted/renamed since 2022 must be resolved
  at clone time (E10, E2); the table is a third-party mirror whose maintenance is
  outside our control (record the snapshot hash).

### 2.2 GH Archive creation events (popularity-free, via ClickHouse `github_events`)

- `github_events` has all GH Archive event types, `file_time` 2011-02-12 → 2026-12-05.
  Distinct repository names with `CreateEvent` and `ref_type = 'repository'` per year
  (approximate `uniq`): 2011 0.53M, 2014 6.0M, 2016 13.5M, 2018 20.2M, 2020 32.6M,
  2022 50.6M, 2023 52.6M, 2024 57.8M, 2025 43.7M.
- **Finding: repository-creation events stop in October 2025.** Monthly counts of
  `CreateEvent/repository`: Sept 2025 4.11M, Oct 2025 1.04M, Nov 2025 onward 0. Checked
  in the raw GH Archive, not only the mirror: the hour 2026-11-15-12 contains no
  `CreateEvent` with `ref_type: repository` and about 8× fewer events than the hour
  2025-06-15-12 (7.6 MB vs 62 MB compressed). Total event volume in the mirror also
  falls sharply through 2026 (PushEvents 112.9M in July 2026, 2.0M in November 2026).
  Cause not established (probably a change in GitHub's public events feed;
  **unverified**). Consequence: GH Archive cannot enumerate repositories created after
  September 2025, and activity-based measures after mid-2026 are unreliable.
- Design (`sample_created.py`): per creation year, hash subsample
  `cityHash64(seed || name) % MOD = 0`, first N in hash order, each resolved with the
  ecosyste.ms lookup. Inclusion probability `N / U_y`.
- Pilot test (seed `d3pilot2026`, 150 names each for 2016, 2020, 2024 = 450):
  - ecosyste.ms found 157 (35%); of the 293 not found, `git ls-remote` showed 129 still
    exist and 164 are gone (deleted, private or renamed without redirect).
    So **≈36% of created repos are gone** and **≈45% of surviving repos are missing
    from ecosyste.ms**.
  - Among the 157 found: 139 zero-star repos (89%), 4 with ≥10 stars (2.5%), 40 with no
    language (empty), languages: C++ 3, C 5, Swift 2, Rust 0, Julia 0.
  - Yield: about 1 C++ repo per 150 created names; for Rust, Swift, Julia far less.
    A popularity-free C++ sample of 40 needs ≈6,000 resolved names; Julia needs a
    different route (registry and research catalogues), because its share of created
    repos is far below 0.1%.
- Use: (a) as the measurement of what star-gated frames miss (the long tail is
  overwhelmingly empty, tiny or abandoned repositories; the E4/E6 rules then remove most
  of it, which should be reported as such, F7); (b) as a second host-level stratum for
  2022-07 → 2025-09 creations, which the `repos` snapshot lacks.

### 2.3 repos.ecosyste.ms (resolver, not a frame)

- `GET /api/v1/repositories/lookup?url=<repo url>` returns `language, stargazers_count,
  forks_count, size, created_at, pushed_at, fork, archived, license, topics, owner,
  default_branch, latest_commit_sha (often null), commit_stats (total_commits,
  total_committers, dds, last_synced_commit), metadata.files (readme, citation, …)`.
  Owner kind from `/hosts/GitHub/owners/<login>` (`kind: organization|user`).
  Anonymous rate limit **5,000 requests/hour** (`x-ratelimit-limit`), shared by everyone
  on this machine.
- Listing endpoint `/hosts/GitHub/repositories` is alphabetical; `created_after`,
  `sort` and a `language` parameter had no effect in a test (returned the same
  alphabetical page). So it is not a language-filterable listing.
- Coverage gap: ≈45% of surviving random repos missing (§2.2). Missing repos are
  presumably the least active (bias: toward active, depended-on repos).

### 2.4 Software Heritage (all forges)

- `GET /api/1/origins/?origin_count=k&page_token=<int64>` lists origins ordered by a
  64-bit token; tokens chosen uniformly at random gave apparently random origins
  (3 probes, GitHub-heavy as expected). Uniformity of the token space over origins is
  **unverified** (if the token is a hash of the URL, it is uniform).
  `/api/1/stat/counters/`: 464,725,719 origins. Rate limit 700/hour anonymous
  (header `X-Ratelimit-Limit`).
- No language field. Language needs either ecosyste.ms (GitHub/GitLab) or walking the
  latest snapshot's root directory (`/origin/<url>/visit/latest/` → snapshot → revision
  → directory) and checking file extensions/manifests: 3–5 requests per origin, so
  ≈150 origins/hour, far too slow for C++-sized yields; feasible as a **coverage
  check** (share of non-GitHub origins and of C++/Rust/Swift/Julia among them), not as
  the main frame.
- Valuable for: pinning (`swh:1:rev:…`), deleted-repository recovery (B3 sensitivity),
  non-GitHub forges (F5).

### 2.5 GitLab-family APIs

- gitlab.com: `GET /api/v4/projects/<id>` for random ids: 3 of 25 random ids in
  1…77M were public projects; `GET /projects/<id>/languages` gives byte shares.
  Unauthenticated limit observed `ratelimit-limit: 500` (per minute, header
  `throttle_unauthenticated_api`). Cheaper: `GET /projects?order_by=id&sort=asc&id_after=<random>`
  returns 100 consecutive public projects per request. Not built further.
- invent.kde.org (KDE), salsa.debian.org, gitlab.gnome.org use the same API; KDE used in
  `frames/cpp.md`.

## 3. Proposed host-level design per language

1. **Primary host stratum (pilot):** `repos` snapshot, non-fork, valid dates, language
   label = X, E5/E6 applied, tiers by stars (T1 top 1%, T2 1–10%, T3 10–50%, T4 rest),
   PRN order (design §6.2). Units also present in a registry/application source are
   removed by the priority rule. Weight `N_h / n_h`.
2. **Long-tail supplement (main study):** creation-event sample 2011–2025-09, resolved
   with ecosyste.ms and, for the ≈45% it lacks, with `git ls-remote` plus a blob-less
   tree listing for the language census. This stratum is the only one not star-gated.
3. **Non-GitHub check:** a small SWH random-origin sample to estimate the share of
   in-scope repositories outside GitHub (B10).
4. Post-2025-09 repositories: reachable only through registries and application
   sources; state the gap.

## 4. Metadata availability (host level)

| Field | `repos` snapshot | ecosyste.ms lookup | SWH | GitLab API |
|---|---|---|---|---|
| stars | yes (2022) | yes (current) | no | star_count |
| forks | yes | yes | no (fork graph not exposed) | forks_count |
| size | yes (KB, incl. history) | yes | no | statistics (auth) |
| created / last push | yes | yes | visit dates | created_at / last_activity_at |
| owner type | **empty** | owners endpoint `kind` | no | namespace kind |
| topics | yes | yes | no | topics |
| license | **empty** | yes | no | license (on request) |
| language | primary label | primary label | no | byte shares |
| commit/committer counts | no | `commit_stats` (if synced) | no | no |
| pinned commit | no | sometimes | snapshot/revision ids | via repository API |

## 5. Biases (host level)

| # | Bias | Direction |
|---|---|---|
| H1 | `repos` table gated at ≥1 star (inferred) | up (excludes the never-starred ≈80–90%) |
| H2 | Snapshot ends 2022-07 | toward older code; misses newest language versions (B11/B12) |
| H3 | GH Archive lost repository-creation events after 2025-09 | newest repos unreachable host-level |
| H4 | ecosyste.ms misses ≈45% of surviving random repos | toward active repos when used as the resolver |
| H5 | ≈36% of created repos are gone by now | survivorship (B3) |
| H6 | GitHub primary-language label | mixed repos misassigned (F11); C++ libraries with C tests labelled C |
| H7 | GitHub-only frames | B10; SWH check proposed |
| H8 | E6 keyword screen removes ≈5% of C++ snapshot repos | removes coursework (intended) and some real code (false positives); report count |
