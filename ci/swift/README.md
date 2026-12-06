# CI for the Swift analyzer (level F on macOS)

About four in five Swift pilot units import Apple-only frameworks (decision D-009), so their F
level must be built on macOS. These files run the F front end on GitHub's `macos-26` runners and
bring the facts back for the shared engine, which runs on Linux.

| File | Purpose |
|---|---|
| `swift-analyzer-ci.yml` | workflow (one job per unit, `macos-26`, max 5 parallel, 28-minute limit, artifacts `swift-F-<key>`) |
| `run_unit.sh` | on the runner: fetch the pinned commit, create a venv, run `analyzers/swift/analyze --level F --facts-only` |
| `units.json` | the pinned units of the matrix (same list as in the workflow) |
| `collect.sh` | locally: download a run's artifacts with `gh api`, run the engine (`analyze --from-facts`), write `analyzers/swift/pilot-runs/<key>/F.run.json` |
| `pilot_local.sh` | locally: every level on a Linux checkout (P0–P3 always; F for units that build on Linux) |

## Re-running

1. On a branch of the repository, place the workflow at `.github/workflows/swift-analyzer-ci.yml`
   and set its `on.push.branches` to that branch's name (it triggers on pushes to that branch
   only; as committed it names `claude/collection-usage-research-swift-ci`). The branch must
   contain `analyzers/swift/`, `ci/swift/` and `spec/tables/swift.json`,
   `spec/tables/swift.additions.json`. No secrets are used; the runner fetches public repositories.
2. Edit the matrix (key, URL, full commit SHA) and push. Each job prints the toolchain facts to
   `env.txt` and uploads facts, statistics, run.json and the last 200 kB of the build log.
3. List runs: `gh api "repos/<owner>/<repo>/actions/runs?branch=<branch>"`; jobs and logs:
   `gh api repos/<owner>/<repo>/actions/runs/<id>/jobs`, `.../actions/jobs/<job-id>/logs`.
4. `ci/swift/collect.sh <run-id> <records-dir> analyzers/swift/pilot-runs` (edit `repo=` in the
   script for another repository).

Runs made for the pilot (2026-12-06, repository tothambrus11/hylo-new, branch
`claude/collection-usage-research-swift-ci`): 47596472188, 47596781311, 47597021565 (development
rounds) and 47597445176 (front end at branch commit fa53a23; the facts in `pilot-runs`). Job time
summed over the four runs: 2093 s (about 35 macOS job-minutes). The front end in this directory's
sibling `analyzers/swift/` differs from fa53a23 only in emitting `var_type` as a `{value, lvl}` box
and in reporting a missing toolchain as `other`; the engine accepts both encodings.
