# Swift registry frame (Swift Package Index)

Status: **built**, provisional strata. Governed by `../design.md` (v2). Built
2026-12-06. Registry frame domain only; Swift host-level and application frame
domains are in `host-level.md` and `applications.md` (colleague). **This frame must
not be used alone** (design.md section 3, bias B28): it is build-filtered and holds
almost no application code.

## Sources and reproduction

| Item | Value |
|---|---|
| Frame list | `github.com/SwiftPackageIndex/PackageList` `packages.json`, commit `54914a266aa4d2efa518eb7d1c26e9033d0ba6af` (2026-12-05), SHA-256 of `packages.json` `d502427f5e31118ecd5706c81990e6f9a11e5262dd3006109e467e5287451478` |
| Metadata | packages.ecosyste.ms registry `swiftpackageindex.com` (14,894 records, fetched 2026-12-06), `swift.jsonl` SHA-256 `2afa94311e51eee35338237338c64d21ab4c2a3cc45c185c1b003b4edd22d9e7` |
| Per-unit manifest data | `https://swiftpackageindex.com/<owner>/collection.json` (public signed package collections), pilot units only |
| Frame file | `/home/user/research-work/sampling/frames/swift-frame.csv`, SHA-256 `758448b91768783a1aaac63aeb0bd4e48d62e6417b7f4a8ca1b604d1aa7f7fdc` |
| Scripts | `../scripts/fetch_ecosystems.py`, `build_swift_frame.py`, `fetch_spi_collections.py` |

```
git clone --depth 1 https://github.com/SwiftPackageIndex/PackageList
python3 -I scripts/fetch_ecosystems.py swiftpackageindex.com swift.jsonl 500   # 30 requests
python3 -I scripts/build_swift_frame.py PackageList swift.jsonl <out-dir>
python3 -I scripts/fetch_spi_collections.py ../pilot-sample/swift.csv spi.jsonl
```

ecosyste.ms rejects the default client User-Agent; a generic one is used (no
personal details). SPI's own API needs a token and was not used.

## Admission rules of the source (why the frame is biased)

The PackageList README (commit above, "requirements" list; **verified**) requires a
public repository, a valid `Package.swift` at the root, Swift 5.0 or later, a
semantic-version tag, valid `swift package dump-package` output, and "The packages
must all compile without errors". So the frame is (i) SwiftPM-only (no
CocoaPods/Carthage-only or Xcode-project code), (ii) build-filtered at submission,
(iii) self-submitted. Observed nuance: 5 of the 37 pilot units with collection data
declare tools version 4.x, so "Swift 5.0 or later" refers to the compiler, not the
manifest's tools version (inference).

## Frame size

- 12,695 list entries, 12,695 distinct canonical units (no duplicates; every entry is
  on github.com; one repository per package by construction, so no aggregation was
  needed). 75 denylist entries (none in the list).
- Pre-exclusions: E6 (pattern E6-v2) 39, E5 (last release before 2016-09-13) 15.
- **Eligible units: 12,641**; 12,693 units matched an ecosyste.ms record.

## Strata (eligible units)

Popularity measure: ecosyste.ms `dependent_repos_count` (GitHub repositories whose
manifests depend on the package; no download counts exist for SwiftPM); tie-break
stars. 83.4% of units have zero dependent repositories, so the T3/T4 boundary is a
star boundary (design.md 4.6).

| Tier | N | dependent repositories |
|---|---|---|
| T1 | 127 | 33 to 1,755 |
| T2 | 1,138 | 1 to 33 |
| T3 | 5,084 | 0 to 1 (ordered by stars) |
| T4 | 6,292 | 0 (lowest stars) |

Provisional domain x tier (from the build before E6-v2, which removed 6 units; rules-v1; 72% labelled: keywords/topics 41%, description
30%, name 2%; 28% `unknown`):

| Tier | N | core | systems | net | data | science | ml | devtools | media | security | fin | vertical | unknown |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T1 | 127 | 5 | 19 | 19 | 20 | 0 | 0 | 18 | 17 | 10 | 0 | 1 | 18 |
| T2 | 1140 | 101 | 45 | 182 | 89 | 33 | 18 | 117 | 290 | 28 | 10 | 11 | 216 |
| T3 | 5088 | 360 | 155 | 721 | 368 | 105 | 151 | 602 | 1244 | 100 | 50 | 45 | 1187 |
| T4 | 6292 | 494 | 129 | 1083 | 351 | 118 | 142 | 643 | 980 | 142 | 70 | 69 | 2071 |
| all | 12647 | 960 | 348 | 2005 | 828 | 256 | 311 | 1380 | 2531 | 280 | 130 | 126 | 3492 |

`media` (UI components) is the largest labelled domain, as expected for an iOS-centred
ecosystem; `science` and `ml` are small.

## Metadata fields and completeness (eligible units)

| Field | Source | Completeness |
|---|---|---|
| repository URL | PackageList | 100% |
| stars, forks, fork flag, archived, repo created, last push | ecosyste.ms `repo_metadata` | 99.7% |
| owner kind (user / organization) | ecosyste.ms `owner_record.kind` | 97.2% (user 7,813; organization 4,482) |
| first release / last release | ecosyste.ms | 90.1% / ~100% |
| description | ecosyste.ms | 90.2% |
| keywords / topics | ecosyste.ms | 51.9% |
| contributors / commits | ecosyste.ms `commit_stats` | 18.9% |
| dependents (packages / repositories) | ecosyste.ms | 100% as counts; 80.8% / 83.4% are zero |
| tools version, product types, platform compatibility | SPI collections | pilot only: 37 of 40 found |

Concentration: top 1% of units hold 69.7% of within-index dependent packages.

## Quality problems

1. **Build filter and Apple-platform skew.** Of the 37 pilot units with collection data,
   only 16 have SPI-verified Linux compatibility; 21 are verified only on Apple
   platforms. A Linux-only build environment would fail on most of the sample by
   construction (B10, B28); macOS CI is needed for phase 2.
2. **Prolific owners**: `googleapis` 238 units (generated per-API clients, E7 will
   fire after cloning), one individual 158, `apple` 69, `perfectlysoft` 58, `kitura`
   55. 5,141 distinct owners for 12,695 units (B27).
3. **Forks**: 518 eligible units are GitHub forks (registry-declared, kept per E1,
   flagged), mostly in T4 (455).
4. **Not primarily Swift**: GitHub's language label is not Swift for 1,096 eligible
   units (Objective-C 283, C 268, C++ 155): wrappers around C/C++ libraries. E12
   decides after per-file counting.
5. **Archived**: 646 eligible units (kept, E8).
6. **Dead links**: 0 of 150 randomly drawn eligible units failed `git ls-remote`
   (SPI removes dead packages; survivorship is therefore built in, B3).
7. **Almost no application code**: product types in the pilot: 31 library-only,
   2 executable-only, 4 mixed. Swift apps live in Xcode projects outside SwiftPM.

## Variables not measurable without the GitHub API, and substitutes

Most GitHub-derived fields are available through ecosyste.ms (above). Remaining gaps:
contributor counts (19% coverage; substitute: blob-less clone of sampled units),
first commit (Software Heritage visits, sampled units only), organisation type
beyond user/organisation (labellers), and download-like usage (none exists for
SwiftPM; dependent repositories is the substitute and undercounts apps whose
manifests are in `.xcodeproj` files rather than `Package.swift`, inference).

## Pilot draw (provisional)

`../pilot-sample/swift.csv`: seed `D3-pilot-2026-12-06`, 10 per tier, 40 processed,
40 selected, no URL failures. Redrawn after E6-v2 and the common CSV schema: same 40
units. Provisional domains: unknown 9, data 7, media 7, net 6,
core 4, systems 3, devtools 3, ml 1. Two units test-cloned and deleted.
SPI collection data for pilot units:
`/home/user/research-work/sampling/checks/swift-pilot-spi.jsonl` (tools versions
4.0 to 6.3).
