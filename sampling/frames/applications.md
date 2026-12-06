# Application frames for C++, Rust, Swift and Julia (D3), provisional

Status: **provisional**. Checked 2026-12-06. Aligned with `sampling/design.md` v1
(application sources = frame domain between registry and host-level). "Application"
as in design §4.2 (executable, service, app; research/analysis code is a fourth value).
Scripts: `sampling/scripts/cpp/` (`build_frames.py`, `fetch_api_sources.py`) and
`sampling/scripts/host/` (`fetch_flathub.py`, `swift_platform_probe.py`). Bulk data:
`/home/user/research-work/sampling-cpp/data/raw/`.

Language counts below use the GitHub primary-language label from the ClickHouse
`repos` snapshot (2022; `host-level.md` §2.1), so units created after mid-2022 or not on
GitHub are not counted: they are **lower bounds**. **Verified** = computed in this
session.

## 1. Sources and their language yield

| Source | Enumeration | Entries → repos | C++ | Rust | Swift | Julia | Build info | Bias |
|---|---|---|---|---|---|---|---|---|
| Debian stable sources | `deb.debian.org/debian/dists/stable/main/source/Sources.xz` | 37,652 → 15,863 (Homepage on a forge) | 872 | 821 (3,243 packages build-depend on cargo/rustc, mostly `rust-*` library crates) | 1 | 0 | buildd logs | mature, Linux, C/Python/Go-heavy |
| Homebrew core | `formulae.brew.sh/api/formula.json` | 8,759 → 6,345 | 753 | 372 (1,177 build with `rust`) | 39 | 2 | bottles (macOS/Linux CI) | notable CLI tools, popular |
| Flathub | app ids `flathub.org/api/v2/appstream` + manifests `github.com/flathub/<id>` | 3,425 → 3,054 upstreams (1,965 on GitHub) | 318 (848 apps on KDE runtime or qmake) | 27 by label; 455 manifests use the Rust SDK extension | 0 | 0 | flatpak manifest builds | Linux desktop GUI; GNOME/KDE upstreams off GitHub |
| osgameclones | clone `opengaming/osgameclones@3a6994d` | games with C/C++: 1,733 | 401 by label, 859 declared | few (langs field; not counted) | — | — | none | hobby game remakes |
| KDE (invent.kde.org) | GitLab group listing | 671 | 571 (≥10% C++) | — | — | — | KDE CI | Qt C++ applications |
| JOSS | `joss.theoj.org/papers/published.json?page=N` | 3,821 papers → 3,791 repos | 485 list C++ (150 primary) | 56 (12 primary) | 2 (1) | 242 (92 primary) | none | research code, Python-dominated |
| Research Software Directory | `research-software-directory.org/api/v1/software` | 1,481 (1,105 with repo languages) | 58 primary | 8 | 0 | 36 | none | Dutch/EU academic |
| ASCL | `ascl.net/code/json` | 4,144 (2,960 with GitHub link) | no language field ("c++" in 188 abstracts/keywords) | — | — | "julia" in 35 | none | astrophysics |
| open-source-ios-apps | `raw.githubusercontent.com/dkhamsing/open-source-ios-apps/master/contents.json` | 1,789 (1,745 on GitHub) | — | — | 1,112 tagged swift (622 not tagged `archive`) | — | none (Xcode projects) | iOS apps, many abandoned (873 `archive`) |
| open-source-mac-os-apps | `…/serhii-londar/open-source-mac-os-apps/master/applications.json` | 741 Swift-language apps on GitHub (C++ 72, Rust 179) | 72 | 179 | 742 | — | none | macOS apps, popular |
| awesome-rust "Applications" | `raw.githubusercontent.com/rust-unofficial/awesome-rust/main/README.md` (reachable; not parsed) | — | — | — | — | — | — | curated, popular |
| crates.io binary crates | colleague's registry frame (`bin_names`) | — | — | — | — | — | — | registry-published applications only |
| F-Droid | `f-droid.org/repo/index-v2.json` reachable | Android apps | NDK C++ only | rare | — | — | F-Droid build recipes | Java/Kotlin; low value here |
| swiftpackageindex.com | colleague's frame; executable products only after clone | — | — | — | — | — | SPI builds | buildable-only (F4) |
| JuliaHub / Julia apps | no application catalogue found; Julia apps are rare (design §4.2) | — | — | — | — | via JOSS/RSD/ASCL | — | research code |

Rust and Swift numbers for Debian/Homebrew mix applications and libraries; the
library/application covariate (design §4.2) is assigned after clone.

## 2. Recommended application sources per language

- **C++**: Debian, Homebrew, Flathub, KDE, osgameclones, JOSS (built; see `cpp.md` §2.3,
  frame domain A, 2,854 eligible units after pre-rules).
- **Rust**: Flathub manifests with the Rust SDK extension (455; resolve upstream as
  done for C++), Homebrew formulae built with `rust` (1,177), Debian packages with
  `dh-cargo` that ship binaries (filter `Package-List` for non-`librust-` binaries; not
  done), open-source-mac-os-apps (179), awesome-rust Applications section (curated;
  covariate only, as awesome-cpp).
- **Swift**: open-source-ios-apps (1,789, of which 1,112 tagged swift) and
  open-source-mac-os-apps (742 Swift); Homebrew (39 Swift CLI tools); host-level Swift.
  These lists are curated and skew popular and abandoned at the same time (873 iOS
  entries tagged `archive`): use the tag as a stratum or covariate.
- **Julia**: there is no application catalogue; "application" Julia code is research
  code. Sources: JOSS (242 papers list Julia), RSD (36 Julia-primary), ASCL (Julia in 35
  descriptions), plus host-level Julia (11,520 non-fork in the snapshot). Recommend that
  the Julia frame treat research/analysis code (design §4.2 fourth value) as its
  application domain.

## 3. Swift: share needing an Apple platform to build

Two seeded probes (seed `D3-pilot-2026-12-06`, PRN order; `swift_platform_probe.py`):

1. **Host-level Swift** (80 repos from the `repos` snapshot, non-fork; blob-less tree
   listing plus up to 12 PRN-chosen `.swift` files scanned for imports of Apple-only
   frameworks; nothing built): apple-only **73/80 (91%)**, portable-looking (Package.swift,
   no Apple-only import in the scanned files) 4 (5%), unclear 2, unreachable 1.
   The most frequent Apple-only import was UIKit (56 repos), then SwiftUI 7, Combine 5.
   All 15 sampled repos with ≥ 10 stars were apple-only. Exact binomial 95% interval for
   73/79 reachable: ≈ 84%–97%. "Portable" is an upper bound (only 12 files scanned,
   nothing compiled). **Verified** (raw output `swift_host_probe.tsv` in the bulk directory).
2. **Swift Package Index** (80 packages from the PackageList; SPI's platform badge,
   i.e. platforms on which SPI's own builds succeeded): Linux listed for **26/78
   (33%)**; **52/78 (67%)** without Linux; 2 errors (HTTP 503). A missing Linux badge
   means SPI's Linux build did not succeed, not necessarily that the package is
   Apple-only by design.

Implication for macOS CI: with the design's provisional 50/25/25 split, a Swift sample
needs macOS for ≈67% of registry units, ≈100% of application units (iOS/macOS apps)
and ≈90% of host-level units, i.e. **roughly 80% of all Swift units** (0.5·0.67 +
0.25·1.0 + 0.25·0.91 ≈ 0.81). Linux-only analysis of Swift would therefore cover about
a fifth of the sample and would be strongly biased toward server-side and
algorithmic packages (B10, F4). Proxy rungs (syntax only) run on Linux for all units.

## 4. Biases (application sources)

| # | Bias | Direction |
|---|---|---|
| P1 | Distribution and Homebrew packaging requires notability and maintenance | up (polished), but old code bases also present |
| P2 | Flathub/KDE are Linux desktop only; Windows/macOS-only applications missing | GUI coverage platform-skewed |
| P3 | Non-GitHub upstreams (GNOME GitLab, KDE invent, SourceForge) not classified by the GitHub snapshot | under-represents GNOME/KDE in label-based screens |
| P4 | Curated app lists (iOS/macOS) skew to popular, showcase apps, many abandoned | up for showcase; down for abandoned old-Swift code |
| P5 | JOSS/RSD/ASCL list any language present; C++ is often a minor part | mixed units; E12 post-clone |
| P6 | No industrial/product code (B1); apps that ship to stores mostly closed | up (B1) |
| P7 | Julia has no application population distinct from research code | Julia app share structurally ≈0 |
| P8 | Swift Linux-buildable subset is server/algorithm code | if analysed only on Linux: up for generic code, down for UI loops |
