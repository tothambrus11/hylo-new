# Main-study repository sample

Status: **drawn and assembled, not yet walked** (2026-12-06). Governed by
`main-study/sampling-plan.md` (§4, §9), `sampling/design.md` v4 and decisions D-026, D-027.
Components: registry and take-all strata of Rust, Swift and Julia (this README); C++ (all
frame domains, take-all, supplementary H2, check strata U and CHK) and the A and H1 strata
of Rust, Swift and Julia (`README-cpp-host.md`). **`main-study/units.csv`** (2,486 rows,
SHA-256 `514ed1660d3c2f7ccdac96228bd784ef0ed19c2bba2ab36f02ee726e385916a1`) holds every
listed unit of every component in walk order within stratum; `full-arm-slots.csv`
(SHA-256 `a12fa6d6b2aea4c9b4bcc09a823990cdeb5e0c6ead9d9ccfb1bf2fcba8d67149`) holds the
full-level arm slots of every stratum. Final composition: section "Final composition".

## Freeze date, seed, sources

- **Freeze date: 2026-12-06.** All registry sources re-snapshotted that day.
- **Seed: `MAIN-2026-12-06`** (as instructed by the coordinator; see deviation 1).
- PRN and URL canonicalisation: `sampling/scripts/common.py` (`prn`, `canonical_url`).

| Source | Snapshot | SHA-256 |
|---|---|---|
| crates.io dump | `db-dump.tar.gz`, dump timestamp 2026-12-06T02:00:10Z, crates.io commit `2729798a` | `32efc2e0459e37c7aafd55f7f4fabc4d152dc361664aa68c01e591c96d4ed430` |
| Swift Package Index list | `SwiftPackageIndex/PackageList` `9e43e114736b29eea8947dc76979ea4222730875` (2026-12-06T05:07Z), `packages.json` | `9154bdb9154e25d374a2489b894bf411eaa77d874cfa9dbf733af5df1866424c` |
| Julia General | `JuliaRegistries/General` `819cca5bcccd197fde7a14e3d6a2ff6ba21ab36d` (2026-12-06T07:08Z); history log `versions-log.txt` | log `873dc0f18a9824a8a17ae8825594d769c2964bd951d09fe025c600a9f50d8e80` |
| Julia package-server statistics | `package_requests.csv.gz` (302 rows, window 2024-05-08..2026-12-06) | `e9b8b2efda6b991f8f4cc069f76f990ef0d0988fedc5955f2f9eb1b9cdb0725e` |
| packages.ecosyste.ms | `swiftpackageindex.com` 14,895 records; `juliahub.com` 13,730 records (fetched 2026-12-06) | Swift `89be4609fa75c70c9ddc3c7cb75c67ed8f256e1e42ce8dd3fe89bda78ec404db`; Julia `a20b39a9ac067e891c36b9bd212c0100669928b1070fe70cc3659086dd7e018d` |

Frame files (bulk, `/home/user/research-work/sampling/main/frames/`), built with
`sampling/scripts/build_{rust,swift,julia}_frame.py` (E6 on names only, D-008):

| Frame | Eligible units | SHA-256 |
|---|---|---|
| `rust-frame.csv` | 207,166 (of 223,059 units; E4pre 10,459, E9 5,402, E6 622, E5 405, E11 1) | `ce5ee0fbe12ff8d0123b55088e13f7872b4a6e799677684b718176951c4faef4` |
| `swift-frame.csv` | 12,671 (of 12,696; E5 15, E6 10) | `482ba50da7fc33832c93d48bbc4d07cf5b0bec17b43db241e668f25197fa1841` |
| `julia-frame.csv` | 12,415 (of 14,377 units; exclusion codes can overlap: E7jll 1,947, E6 13, E5 10, E9 1, E11 1) | `0b6839418ed0bcc6cd79400f25a257a7848e3c0c8e612df941a2d3af34edeae8` |

Pilot exclusion (coordinator ruling 1): `pilot-exclusions.txt` (160 canonical keys,
SHA-256 `0607c376351c037aa5a7b68e2acf878dd3d5ace585b88c69c8dc00140993fc5e`) = the rows of
`pilot/units.csv` only (units the pilot cloned, screened, analysed or labelled). Units that
appeared only in the provisional 40-unit registry draws and were never cloned are
re-admitted. Removed from the registry tier strata: Rust 20, Swift 19, Julia 19 (the
first version of this draw removed 43, 40 and 40 using all provisional draws; **23 Rust,
21 Swift and 21 Julia units came back**). Pilot units that fall in a take-all stratum stay
as certainty units with `pilot_overlap = 1` (see below).

## Procedure (`sampling/scripts/draw_main.py`)

1. Eligible frame units.
2. **Take-all** (plan §4.2): top `K` by owner-filtered dependents `D_i` over the whole
   eligible frame (Swift: ecosyste.ms dependent packages, not owner-filtered, see
   deviation 4), ties by PRN; written whole (`*-takeall.csv`, stratum `TA`,
   `pi_i = w_i = 1`); pilot units in it flagged `pilot_overlap = 1`.
3. Pilot units removed; **tier strata** over the remaining non-take-all units (tiers as computed on the full eligible
   frame, design §4.6): PRN order, ranks `1 .. min(N_h, 4 n_h)` written (`n_h` planned
   units plus a reserve of `3 n_h`). `N_h` = eligible frame units in the stratum after
   removing pilot and take-all units. `pi_i`, `w_i` empty until the walk.
4. **URL check** to rank `ceil(1.5 n_h)` and for every take-all unit: `git ls-remote
   <url> HEAD`; `head_sha` is the provisional pin. Registry-tarball units (Rust, key
   `crate:<name>`) are pinned in `x_tarball_pin` as `name@version sha256=<hash of the
   downloaded .crate>`; the files are kept in `/home/user/research-work/sampling/main/crates/`.
5. **Full-level arm** (D-022) drawn now, before any clone: `full-arm-slots-registry.csv`.

## Final composition (all components, from `units.csv`)

Roles: *primary* strata and the *take-all* stratum form the primary population;
*supplementary* = C++ H2 (D-027: walked and labelled, reported on its own and in a
sensitivity analysis, outside the primary estimates); *check* = C++ U (language unknown)
and CHK (C-labelled) strata, which estimate the loss from the language screen. "listed
(reserve)" = rows written in PRN order (reserve = rows beyond the planned `n_h`);
"URL-checked" = rows with a `git ls-remote` (or `.crate`) check, normally to rank
`ceil(1.5 n_h)`, take-all all; "check failures" = rows whose single check failed (all stay
`PENDING`; the walk retries and applies E10); "full-arm slots" = slots selected for the
full-level arm (take-all: units).

| language | stratum | role | N_h | planned n_h | plan §4.1 | listed (reserve) | URL-checked | check failures | full-arm slots |
|---|---|---|---|---|---|---|---|---|---|
| cpp | A\|T1 | primary | 29 | 5 | 5 | 15 (10) | 8 | 0 | 3 |
| cpp | A\|T2 | primary | 255 | 5 | 5 | 15 (10) | 8 | 0 | 3 |
| cpp | A\|T3 | primary | 1,139 | 5 | 5 | 15 (10) | 8 | 0 | 3 |
| cpp | A\|T4 | primary | 1,410 | 5 | 5 | 15 (10) | 8 | 1 | 3 |
| cpp | CHK\|c-labelled | check | 3,865 | 20 | – | 60 (40) | 30 | 3 | 10 |
| cpp | D\|arduino | primary | 10,449 | 8 | 8 | 24 (16) | 12 | 1 | 4 |
| cpp | D\|ros2-jazzy | primary | 200 | 5 | 5 | 15 (10) | 8 | 0 | 3 |
| cpp | D\|spack | primary | 1,403 | 5 | 5 | 15 (10) | 8 | 0 | 3 |
| cpp | H1\|T1 | primary | 3,445 | 5 | 5 | 15 (10) | 8 | 0 | 3 |
| cpp | H1\|T2 | primary | 32,010 | 17 | 17 | 51 (34) | 26 | 0 | 9 |
| cpp | H1\|T3 | primary | 148,109 | 56 | 56 | 168 (112) | 84 | 2 | 28 |
| cpp | H1\|T4 | primary | 160,912 | 58 | 58 | 174 (116) | 87 | 6 | 29 |
| cpp | H2\|all | supplementary | 3,118,018 | 18 | – | 18 (0) | 18 | 2 | 9 |
| cpp | R\|T1 | primary | 18 | 5 | 5 | 15 (10) | 8 | 0 | 3 |
| cpp | R\|T2 | primary | 162 | 5 | 5 | 15 (10) | 8 | 0 | 3 |
| cpp | R\|T3 | primary | 720 | 5 | 5 | 15 (10) | 8 | 0 | 3 |
| cpp | R\|T4 | primary | 900 | 5 | 5 | 15 (10) | 8 | 0 | 3 |
| cpp | TA\|D | take-all | 33 | 33 | 33 | 33 (0) | 33 | 0 | 17 |
| cpp | U\|unknown | check | 9,881 | 20 | – | 60 (40) | 30 | 2 | 10 |
| rust | A\|T1 | primary | 3 | 3 (whole stratum) | 5 | 3 (0) | 3 | 0 | 2 |
| rust | A\|T2 | primary | 25 | 5 | 5 | 15 (10) | 8 | 0 | 3 |
| rust | A\|T3 | primary | 65 | 5 | 5 | 15 (10) | 8 | 0 | 3 |
| rust | A\|T4 | primary | 178 | 5 | 5 | 15 (10) | 8 | 0 | 3 |
| rust | H1\|T1 | primary | 410 | 5 | 5 | 15 (10) | 8 | 0 | 3 |
| rust | H1\|T2 | primary | 3,737 | 5 | 5 | 15 (10) | 8 | 0 | 3 |
| rust | H1\|T3 | primary | 20,162 | 15 | 15 | 45 (30) | 23 | 1 | 8 |
| rust | H1\|T4 | primary | 16,528 | 12 | 12 | 36 (24) | 18 | 2 | 6 |
| rust | R\|T1 | primary | 2,039 | 5 | 5 | 20 (15) | 8 | 0 | 3 |
| rust | R\|T2 | primary | 18,639 | 14 | 14 | 56 (42) | 21 | 1 | 7 |
| rust | R\|T3 | primary | 82,862 | 42 | 42 | 168 (126) | 63 | 7 | 21 |
| rust | R\|T4 | primary | 103,578 | 50 | 50 | 200 (150) | 75 | 9 | 25 |
| rust | TA | take-all | 28 | 28 | 28 | 28 (0) | 28 | 0 | 14 |
| swift | A\|T1 | primary | 18 | 5 | 5 | 15 (10) | 8 | 0 | 3 |
| swift | A\|T2 | primary | 158 | 5 | 5 | 15 (10) | 8 | 0 | 3 |
| swift | A\|T3 | primary | 623 | 5 | 5 | 15 (10) | 8 | 0 | 3 |
| swift | A\|T4 | primary | 956 | 5 | 5 | 15 (10) | 8 | 0 | 3 |
| swift | H1\|T1 | primary | 727 | 5 | 5 | 15 (10) | 8 | 0 | 3 |
| swift | H1\|T2 | primary | 6,591 | 16 | 16 | 48 (32) | 24 | 1 | 8 |
| swift | H1\|T3 | primary | 32,737 | 52 | 52 | 156 (104) | 78 | 3 | 26 |
| swift | H1\|T4 | primary | 32,400 | 52 | 52 | 156 (104) | 78 | 8 | 26 |
| swift | R\|T1 | primary | 104 | 5 | 5 | 20 (15) | 8 | 0 | 3 |
| swift | R\|T2 | primary | 1,132 | 5 | 5 | 20 (15) | 8 | 0 | 3 |
| swift | R\|T3 | primary | 5,083 | 13 | 13 | 52 (39) | 20 | 0 | 7 |
| swift | R\|T4 | primary | 6,302 | 15 | 15 | 60 (45) | 23 | 0 | 8 |
| swift | TA | take-all | 31 | 31 | 31 | 31 (0) | 31 | 0 | 16 |
| julia | A\|T1 | primary | 1 | 1 (whole stratum) | 5 | 1 (0) | 1 | 0 | 1 |
| julia | A\|T2 | primary | 5 | 5 | 5 | 5 (0) | 5 | 0 | 3 |
| julia | A\|T3 | primary | 7 | 5 | 5 | 7 (2) | 7 | 0 | 3 |
| julia | A\|T4 | primary | 28 | 5 | 5 | 15 (10) | 8 | 1 | 3 |
| julia | H1\|T1 | primary | 52 | 5 | 5 | 15 (10) | 8 | 0 | 3 |
| julia | H1\|T2 | primary | 478 | 5 | 5 | 15 (10) | 8 | 0 | 3 |
| julia | H1\|T3 | primary | 2,649 | 17 | 17 | 51 (34) | 26 | 1 | 9 |
| julia | H1\|T4 | primary | 2,016 | 14 | 14 | 42 (28) | 21 | 0 | 7 |
| julia | R\|T1 | primary | 100 | 5 | 5 | 20 (15) | 8 | 0 | 3 |
| julia | R\|T2 | primary | 1,108 | 9 | 9 | 36 (27) | 14 | 0 | 5 |
| julia | R\|T3 | primary | 4,962 | 29 | 29 | 116 (87) | 44 | 0 | 15 |
| julia | R\|T4 | primary | 6,201 | 34 | 34 | 136 (102) | 51 | 2 | 17 |
| julia | TA | take-all | 25 | 25 | 25 | 25 (0) | 25 | 0 | 13 |

Totals:

| language | part | planned n_h | plan | listed | URL-checked | check failures | full-arm slots |
|---|---|---|---|---|---|---|---|
| cpp | primary+take-all | 227 | 227 | 615 | 330 | 10 | 120 |
| cpp | supplementary | 18 | – | 18 | 18 | 2 | 9 |
| cpp | check | 40 | – | 120 | 60 | 5 | 20 |
| rust | primary+take-all | 194 | 196 | 631 | 279 | 20 | 101 |
| swift | primary+take-all | 214 | 214 | 618 | 310 | 12 | 112 |
| julia | primary+take-all | 159 | 163 | 484 | 226 | 4 | 85 |
| all | all | 852 | – | 2486 | 1223 | 53 | 447 |

Take-all units the pilot processed (`pilot_overlap = 1`, certainty units; a sensitivity
analysis drops them): C++ `boostorg/filesystem`, `hdfgroup/hdf5`, `google/snappy`,
`gitlab.com/libeigen/eigen`; Swift `drmohundro/swxmlhash`; Julia `juliadata/csv.jl`.

### Cross-component checks (all passed)
- One schema: the 27 core columns of design 6.5 are identical, in the same order, in all 20
  component files; extras differ by component and are not carried into `units.csv` except
  as flags.
- One seed (`MAIN-2026-12-06`) in every row; every `https` key equals
  `common.canonical_url(key)`.
- No unit appears in two strata of the same language. The priority rule (take-all, then R,
  D, A, H) was also checked against the main registry frames: none of the 745 listed
  Rust/Swift/Julia A and H1 units is in its language's main registry frame (the colleague
  applied the rule with the pilot-era registry frames; the main frames add no conflict).
- Planned sizes equal the plan §4.1 table in every primary stratum except two strata taken
  whole (Rust A|T1, N = 3; Julia A|T1, N = 1); C++ H allocation in H1 per D-027.

## Registry components and take-all (detail)

| Language | Stratum | N_h | planned n_h | listed (ranks) | URL-checked to rank | check failures |
|---|---|---|---|---|---|---|
| rust | R\|T1 | 2,039 | 5 | 20 | 8 | 0 |
| rust | R\|T2 | 18,639 | 14 | 56 | 21 | 1 |
| rust | R\|T3 | 82,862 | 42 | 168 | 63 | 7 |
| rust | R\|T4 | 103,578 | 50 | 200 | 75 | 9 |
| rust | TA | 28 | 28 | 28 | 28 | 0 |
| swift | R\|T1 | 104 | 5 | 20 | 8 | 0 |
| swift | R\|T2 | 1,132 | 5 | 20 | 8 | 0 |
| swift | R\|T3 | 5,083 | 13 | 52 | 20 | 0 |
| swift | R\|T4 | 6,302 | 15 | 60 | 23 | 0 |
| swift | TA | 31 | 31 | 31 | 31 | 0 |
| julia | R\|T1 | 100 | 5 | 20 | 8 | 0 |
| julia | R\|T2 | 1,108 | 9 | 36 | 14 | 0 |
| julia | R\|T3 | 4,962 | 29 | 116 | 44 | 0 |
| julia | R\|T4 | 6,201 | 34 | 136 | 51 | 2 |
| julia | TA | 25 | 25 | 25 | 25 | 0 |

Planned registry labelled units: Rust 111 + 28 take-all, Swift 38 + 31, Julia 77 + 25
(plan §4.1 table). Take-all shares of registry `D`: Rust 0.499 (plan 0.50), Swift 0.458
(0.46), Julia 0.354 (0.36); largest single unit 0.069 (serde), 0.038, 0.038.

**Changes from the first version of this draw (ruling 1).** Re-admitted units only take
their own PRN positions, so: take-all Rust: `serde-rs/serde` in, `tokio-rs/axum` out (now
in R|T1, beyond the first `n_h`); Swift: `drmohundro/swxmlhash` in (pilot_overlap), 
`apple/swift-protobuf` out (to R|T1); Julia: `juliadata/csv.jl` in (pilot_overlap),
`juliamath/interpolations.jl` out (to R|T1). Among the first `n_h` ranks of the tier
strata one position changed: Swift R|T1 rank 3 is now `combinecommunity/combineext`
(re-admitted), `vapor/fluent-sqlite-driver` moved beyond rank 5. Reserve ranks above `n_h`
shift by the inserted units. Four URLs were newly checked (all resolved); earlier checks
were reused. Full-arm slots are unchanged (they depend only on seed, stratum and `n_h`);
the take-all arm halves were recomputed for the new membership.

**Take-all units the pilot processed (`pilot_overlap = 1`, kept as certainty units; a
sensitivity analysis drops them):** Swift `https://github.com/drmohundro/swxmlhash`
(`D_i` 119), Julia `https://github.com/juliadata/csv.jl` (`D_i` 686). None in Rust.

**Domain balance check** (design v4 §6.3: implicit stratification by domain is not
applied, PRN order instead). Provisional domains among the first `n_h` ranks of the tier
strata: Rust net 19, devtools 17, unknown 17, data 14, media 10, core 10, systems 9,
security 6, science 5, vertical 3, fin 1, ml 0; Swift unknown 10, media 9, data 5, net 4,
core 3, systems 2, one each of vertical, ml, science, fin, devtools, security 0; Julia
unknown 18, ml 17, science 17, core 10, media 5, net 3, data 2, devtools 2, vertical 2,
fin 1, systems 0, security 0. Against the frame shares (`sampling/frames/*.md`) no labelled
domain with a frame share of 5% or more is missing; the missing codes (Rust `ml` 1.4% of
the frame, Swift `security` 2.2%, Julia `systems` 0.7% and `security` 0.5%) have expected
counts below 2.5 at these sample sizes.

Check failures are all "Authentication failed"/"repository not found" (deleted or
private) except one sr.ht and one gitcode.com host error; they are **not yet** coded
`INEL-E10` (rule E10 needs two failures 24 h apart) and stay `PENDING` for the walk.
Rust's first-`n_h` ranks hold 16 registry-tarball units. Provisional domains among the
first `n_h` ranks: Rust has 11 of the 12 codes (no `ml`), Swift 11 (no `security`),
Julia 10 (no `systems`, `security`), `unknown` 15% (Rust) to 26% (Swift).

## Walk, inclusion probabilities and weights (plan §9)

Units of a non-take-all stratum `h` are processed in `stratum_rank` order. Outcomes:
`OK` (eligible, cloned), `INEL-Ek` (replaced by the next rank), `NR-clone` (eligible but
not cloned; replaced), `PILOT` (should not occur; replaced). The walk stops at `n_h`
`OK` units (or when the listed ranks or the stratum run out; then extend from the frame
in PRN order with the same seed, which reproduces the same order). Let, after the walk,
`P_h` = units processed, `I_h` = ineligible among them, `R_h` = `NR-clone`, `r_h` = `OK`
units (= `n_h` unless the stratum ran out). Then

- `Nhat_h^elig = N_h x (P_h - I_h) / P_h`
- `pi_i = r_h / Nhat_h^elig` for every `OK` unit (non-response absorbed within stratum),
  `w_i = 1 / pi_i`
- take-all: `pi_i = w_i = 1`; an ineligible take-all unit is recorded and not replaced
- strata listed whole (`listed = N_h`: Rust A|T1, Julia A|T1, A|T2, A|T3, C++ H2's 18 drawn
  units are its whole sample): the walk cannot replace beyond the list, so `r_h` may fall
  below `n_h`; the formula above still holds with the observed `r_h`
- supplementary C++ H2: `pi_i` from its own creation-event sample (`README-cpp-host.md`),
  used only in the supplementary report and the sensitivity analysis
- check strata U and CHK: units are not replaced when ineligible (they estimate the
  eligible share, eligible units over units processed); kept units get `pi_i = n_h / N_h` and enter as in the
  pilot (`pilot/README.md`)
- full-level arm: `pi_i^full = pi_i x ceil(r_h/2) / r_h` (take-all: `ceil(K/2)/K`)
- region and site: `pi_r|i = m_g / M_g`, `pi_j = pi_i pi_r|i` (plan §5, §9)

Write the outcome, `pi_i` and `w_i` into the stratum's rows (`units.csv`); unprocessed
reserve rows keep `PENDING`.

## Full-level arm: how the flag is applied

Drawn now (seed above, before any clone): for every non-take-all stratum, among the slot
numbers `1..n_h` the `ceil(n_h/2)` with the smallest
`prn("MAIN-2026-12-06", language, f"{stratum}|slot{s}", salt="full")` are selected
(`full-arm-slots-registry.csv`, column `full_arm`). After the walk, number the `OK` units
of the stratum `1, 2, ...` in walk order (rank order, skipping ineligible and `NR-clone`
units); the unit holding number `s` is in the arm if slot `s` is selected. Because the
slots are chosen independently of the units, the arm is a simple random sample of
`ceil(n_h/2)` of the labelled units. If the stratum ends with `r_h < n_h` units, the arm
is the selected slots among `1..r_h`, topped up or trimmed to `ceil(r_h/2)` by slot PRN
order. For the take-all stratum the arm is fixed now: the `ceil(K/2)` units with the
smallest `prn(seed, language, unit_key, salt="full")` (`full_arm_provisional = 1`).
`full_arm_provisional` in the non-take-all rows assumes every unit up to rank `n_h` is
`OK`; it is only valid until the first replacement.

## Assembly of `main-study/units.csv`

When every component exists here:

```
python3 -I sampling/scripts/assemble_units.py main-study/sample main-study/units.csv \
    main-study/sample/full-arm-slots.csv
```

It reads every `*.csv` here in the common schema (design 6.5; take-all strata marked
`takeall = 1` or stratum `TA`/`TA|...`), writes one row per unit in walk order within
stratum with: language, frame domain, stratum, tier, flags `takeall`, `supplementary`,
`check_stratum`, `pilot_overlap`, `N_h`, planned `n_h`, `listed_length`, `stratum_rank`,
unit key and URL, provisional pin (`head_sha`, or `x_tarball_pin` for crates), the raw
`url_check`, `precheck_failed`, `full_arm_slot_selected` (whether the slot equal to this
rank is selected; empty beyond rank `n_h`), `full_arm_provisional`, `outcome = PENDING`,
`pi_i`/`w_i` (1 for take-all, empty otherwise) and the component file. It draws the
full-level slots for every stratum, C++, A, H1, H2, U and CHK included, by the rule above,
with the same seed, before anything is cloned; it reproduces the registry slots exactly
(checked). Slots of U and CHK apply only to units kept as eligible.

## Deviations from the plan

1. **Seed** `MAIN-2026-12-06` (coordinator) instead of the plan §9 pattern
   `D3-main-<freeze date>` (= `D3-main-2026-12-06`); the pre-registration must name it.
2. **PRN order, not a systematic draw over the implicit sort** (plan §4.1, §9; accepted
   by the coordinator): replacing ineligible units by the next unit is incompatible with a
   systematic interval. The implicit stratification by domain is therefore not applied;
   the domain balance check is above.
3. **Pilot exclusion and take-all** follow coordinator ruling 1 (above): only
   `pilot/units.csv` is excluded, and take-all strata are formed on the whole frame with
   `pilot_overlap` flags.
4. **Swift `D_i` is not owner-filtered** (accepted limit, design bias B38): ecosyste.ms
   gives counts, not dependent lists, so same-owner reuse is counted for Swift but not
   for Rust, Julia or C++; this affects Swift take-all membership and Swift per-dependents
   results, and cross-language per-dependents comparisons.
5. **Allocation kept from the plan's table** although `N_h` changed after the
   re-snapshot and after removing pilot and take-all units (by 0.1 to 20%; the largest
   change is T1, which loses most of the take-all units: Swift T1 127 -> 104, Julia
   125 -> 100, Rust 2,072 -> 2,039). Recomputing q = 0.75 within the Rust registry gives
   the same 5/14/42/50; a full recomputation across frame domains needs the colleague's
   `N_h` and the plan's script.
6. **Tier boundaries** come from the full eligible frame (including pilot and take-all
   units), as in the pilot frames; the units are removed afterwards.
7. **Full-level arm by slots** rather than the plan §8 unit-keyed PRN over the labelled
   units, because the coordinator required the arm to be fixed before any clone; both
   give a simple random half.
8. **Reserve** written to rank `4 n_h` (`n_h` plus `3 n_h`).
9. Rust URL failures at the check (17 of 167 checked, 10%; they stay `PENDING` and the walk retries them) are higher than in the pilot
   frame check (7%); Rust T3/T4 reserves cover them.
10. **Pre-check outcomes normalised**: the C++/A/H components coded 34 single URL-check
    failures as `INEL-E10-precheck`; in `units.csv` every unit starts `PENDING` (the raw
    check is kept in `url_check`, flag `precheck_failed`), as the coordinator ruled for the
    registry components. The walk retries and applies E10.
11. **Strata smaller than planned**: Rust A|T1 (N = 3, planned 5) and Julia A|T1 (N = 1,
    planned 5) are taken whole, so the primary planned totals are Rust 194 (plan 196) and
    Julia 159 (plan 163); C++ 227 and Swift 214 as planned. Julia A|T2 (N = 5) and A|T3
    (N = 7) have no or almost no reserve.
12. **C++ H2 supplementary** (D-027): 18 units listed whole, no reserve; C++'s whole H
    allocation is in H1.
13. **Frame hashes differ by component**: the A and H1 strata of Rust, Swift and Julia were
    drawn from frames whose priority check used the pilot-era registry frames
    (`README-cpp-host.md`); the registry and take-all strata use the re-snapshotted main
    frames. No listed unit conflicts (checked above); `N_h` of A and H1 could be lower by
    the handful of packages registered between the snapshots.
