# Main-study repository sample

Status: **drawn, not yet walked** (2026-12-06). Governed by `main-study/sampling-plan.md`
(§4, §9) and `sampling/design.md` v4. Registry components for Rust, Swift and Julia and
their take-all strata are complete; the C++ components and the A/H components for Rust,
Swift and Julia are drawn by the colleague into this directory. **`main-study/units.csv`
is not yet assembled**: the colleague's files did not exist when this was written (see
"Assembly" below for the command).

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

Pilot exclusion: `pilot-exclusions.txt` (244 canonical keys, SHA-256
`d2bae4ef558abdf50e5bcc2e8ce98d2d9f4a29c8a2bde232b2ffa8d0fdb40d4a`): every row of
`pilot/units.csv`, every row of `sampling/pilot-sample/*.csv` (all languages, including
units processed in the pilot walks but not used), and the superseded first registry
draws. Removed from all languages' frames before the draw: Rust 43, Swift 40, Julia 40.

## Procedure (`sampling/scripts/draw_main.py`)

1. Eligible frame units minus pilot units.
2. **Take-all** (plan §4.2): top `K` by owner-filtered dependents `D_i` (Swift: ecosyste.ms
   dependent packages, see deviation 4), ties by PRN; written whole (`*-takeall.csv`,
   stratum `TA`, `pi_i = w_i = 1`).
3. **Tier strata** over the remaining units (tiers as computed on the full eligible
   frame, design §4.6): PRN order, ranks `1 .. min(N_h, 4 n_h)` written (`n_h` planned
   units plus a reserve of `3 n_h`). `N_h` = eligible frame units in the stratum after
   removing pilot and take-all units. `pi_i`, `w_i` empty until the walk.
4. **URL check** to rank `ceil(1.5 n_h)` and for every take-all unit: `git ls-remote
   <url> HEAD`; `head_sha` is the provisional pin. Registry-tarball units (Rust, key
   `crate:<name>`) are pinned in `x_tarball_pin` as `name@version sha256=<hash of the
   downloaded .crate>`; the files are kept in `/home/user/research-work/sampling/main/crates/`.
5. **Full-level arm** (D-022) drawn now, before any clone: `full-arm-slots-registry.csv`.

## Composition (registry components and take-all)

| Language | Stratum | N_h | planned n_h | listed (ranks) | URL-checked to rank | check failures |
|---|---|---|---|---|---|---|
| rust | R\|T1 | 2,034 | 5 | 20 | 8 | 0 |
| rust | R\|T2 | 18,632 | 14 | 56 | 21 | 1 |
| rust | R\|T3 | 82,857 | 42 | 168 | 63 | 7 |
| rust | R\|T4 | 103,572 | 50 | 200 | 75 | 9 |
| rust | TA | 28 | 28 | 28 | 28 | 0 |
| swift | R\|T1 | 98 | 5 | 20 | 8 | 0 |
| swift | R\|T2 | 1,127 | 5 | 20 | 8 | 0 |
| swift | R\|T3 | 5,078 | 13 | 52 | 20 | 0 |
| swift | R\|T4 | 6,297 | 15 | 60 | 23 | 0 |
| swift | TA | 31 | 31 | 31 | 31 | 0 |
| julia | R\|T1 | 95 | 5 | 20 | 8 | 0 |
| julia | R\|T2 | 1,102 | 9 | 36 | 14 | 0 |
| julia | R\|T3 | 4,957 | 29 | 116 | 44 | 0 |
| julia | R\|T4 | 6,196 | 34 | 136 | 51 | 2 |
| julia | TA | 25 | 25 | 25 | 25 | 0 |

Planned registry labelled units: Rust 111 + 28 take-all, Swift 38 + 31, Julia 77 + 25
(plan §4.1 table). Take-all shares of registry `D`: Rust 0.467 (plan 0.50), Swift 0.467
(0.46), Julia 0.359 (0.36); largest single unit 0.059, 0.039, 0.039.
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
`takeall = 1` or stratum `TA`), writes one row per unit in walk order within stratum
(language, frame domain, stratum, tier, take-all flag, `N_h`, planned `n_h`, rank,
provisional pin, full-arm slot flag) and recomputes the full-arm slots for every stratum
by the rule above (it reproduces the registry slots exactly; checked). It refuses to
write until C++ and the A/H components of every language are present.

## Deviations from the plan

1. **Seed** `MAIN-2026-12-06` (coordinator) instead of the plan §9 pattern
   `D3-main-<freeze date>` (= `D3-main-2026-12-06`); the pre-registration must name it.
2. **PRN order, not a systematic draw over the implicit sort** (plan §4.1, §9): replacing
   ineligible units by the next unit is incompatible with a systematic interval, and the
   coordinator required PRN-ordered lists with reserves. Domain coverage was checked
   instead (above).
3. **Pilot exclusion is wider than the pilot sample**: every unit processed in any pilot
   walk is out, including `serde-rs/serde`, which was only URL-checked at rank 7 of the
   first pilot registry draw (the pilot used ranks 1-5) and was never labelled. It is
   the largest Rust unit by `D` (6.9% of registry `D`), so the Rust take-all stratum holds
   0.467 of `D` instead of 0.50. With serde re-admitted it would rank first and push out
   the 28th unit. Also excluded although above the take-all cut: `drmohundro/swxmlhash`
   (Swift, a pilot unit) and `juliadata/csv.jl` (Julia, a pilot unit). Coordinator to
   decide whether units processed but never used in the pilot should be re-admitted.
4. **Swift `D_i` is not owner-filtered**: ecosyste.ms gives counts, not dependent lists
   (design B36).
5. **Allocation kept from the plan's table** although `N_h` changed after the
   re-snapshot and after removing pilot and take-all units (by 0.1 to 23%; the largest
   change is T1, which loses most of the take-all units: Swift T1 127 -> 98, Julia
   125 -> 95, Rust 2,072 -> 2,034). Recomputing q = 0.75 within the Rust registry gives
   the same 5/14/42/50; a full recomputation across frame domains needs the colleague's
   `N_h` and the plan's script.
6. **Tier boundaries** come from the full eligible frame (including pilot and take-all
   units), as in the pilot frames; the units are removed afterwards.
7. **Full-level arm by slots** rather than the plan §8 unit-keyed PRN over the labelled
   units, because the coordinator required the arm to be fixed before any clone; both
   give a simple random half.
8. **Reserve** written to rank `4 n_h` (`n_h` plus `3 n_h`).
9. Rust URL failures at the check (17 of 167 checked, 10%) are higher than in the pilot
   frame check (7%); Rust T3/T4 reserves cover them.
