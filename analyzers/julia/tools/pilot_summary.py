"""Summarise analyzers/julia/pilot-runs/*/<LEVEL>.run.json into pilot-runs/summary.md."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = os.path.join(HERE, "..", "pilot-runs")
LEVELS = ["P0", "P1", "P2", "P3", "F"]


def main():
    out = ["# Pilot runs, Julia analyzer, all levels", "",
           "One row per repository and level, from the `run.json` files beside this summary (written by "
           "`tools/run_pilot.sh`; regenerate with `tools/pilot_summary.py`). Times are wall-clock seconds of the whole "
           "`analyze` run on a 4-core machine shared with other teams; F times are with a warm package depot unless "
           "stated (first runs: `F.first-run.json`).", "",
           "| Repository | Level | wall s | CPU s | peak MB | files seen/analysed/failed | records | build outcome | env / load / tests ran / passed | resolved / abstract / unreached | executed by tests |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for name in sorted(os.listdir(RUNS)):
        d = os.path.join(RUNS, name)
        if not os.path.isdir(d) or name == "pairwise":
            continue
        for L in LEVELS:
            p = os.path.join(d, f"{L}.run.json")
            if not os.path.exists(p):
                continue
            m = json.load(open(p))
            f = m.get("files") or {}
            b = m.get("build") or {}
            t = m.get("types") or {}
            env = "/".join(str(b.get(k)) for k in ("environment_instantiated", "package_loaded", "tests_ran", "tests_passed")) if b else ""
            n = t.get("sites") or 0
            rau = (f"{t.get('resolved')} / {t.get('abstract')} / {t.get('unreached')} of {n} "
                   f"({100 * t.get('resolved', 0) / max(1, n):.0f} / {100 * t.get('abstract', 0) / max(1, n):.0f} / "
                   f"{100 * t.get('unreached', 0) / max(1, n):.0f} %)") if t else ""
            ex = f"{t.get('sites_executed')} of {t.get('sites_with_coverage_data')}" if t.get("sites_with_coverage_data") else ""
            out.append(f"| {m.get('repo')} | {L} | {m.get('wall_seconds')} | {m.get('cpu_seconds')} | {m.get('peak_memory_mb')} | "
                       f"{f.get('seen')}/{f.get('analysed')}/{f.get('failed')} | {m.get('records')} | {b.get('outcome', '')} | "
                       f"{env} | {rau} | {ex} |")
    out += ["", "## First F runs (cold package depot)", ""]
    for name in sorted(os.listdir(RUNS)):
        p = os.path.join(RUNS, name, "F.first-run.json")
        if os.path.exists(p):
            m = json.load(open(p))
            b = m.get("build") or {}
            out.append(f"- {m.get('repo')}: {m.get('wall_seconds')} s wall, instantiate {b.get('instantiate_seconds')} s, "
                       f"load+tests {b.get('load_test_seconds')} s, outcome `{b.get('outcome')}`"
                       + (f" ({(b.get('first_error') or '')[:160]})" if b.get("first_error") else "") + ".")
    with open(os.path.join(RUNS, "summary.md"), "w") as fo:
        fo.write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    sys.exit(main())
