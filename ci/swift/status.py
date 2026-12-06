"""pilot/runs/swift/units-status.csv from the bulk layout (pilot/run-protocol.md §5).

    python3 ci/swift/status.py [--ci-minutes ci-minutes.json]
"""
import argparse
import csv
import gzip
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = "/home/user/research-work/pilot-runs/swift"
LEVELS = ["P0", "P1", "P2", "P3", "F"]


def sites(path):
    n = 0
    try:
        with gzip.open(path, "rt") as fh:
            for line in fh:
                if '"fact": "site"' in line:
                    n += 1
    except OSError:
        return ""
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci-minutes")
    a = ap.parse_args()
    state = json.load(open(os.path.join(OUT, "units.json")))
    cim = json.load(open(a.ci_minutes)) if a.ci_minutes else {}
    rows = [r for r in csv.DictReader(open(os.path.join(RESEARCH, "pilot", "units.csv"))) if r["language"] == "swift"]
    cols = ["unit_key", "slug", "frame_domain", "phase2_candidate", "checkout", "head_sha", "swift_lines", "swift_files",
            "vendored_share", "generated_share", "eligibility", "eligibility_note", "build_platform", "apple_imports"]
    for L in LEVELS:
        cols += [f"{L}_attempted", f"{L}_outcome", f"{L}_first_error", f"{L}_wall_s", f"{L}_cpu_s", f"{L}_peak_mb",
                 f"{L}_files_seen", f"{L}_files_analysed", f"{L}_files_failed", f"{L}_candidate_sites"]
    cols += ["F_where", "F_ci_job_minutes"]
    out_rows = []
    for r in rows:
        p = r["repository_url"].rstrip("/").split("/")
        slug = f"{p[-2]}__{p[-1]}".lower()
        st = state.get(slug, {})
        e = st.get("eligibility", {})
        pl = st.get("platform", {})
        lines = e.get("lines") or 0
        row = {"unit_key": r["unit_key"], "slug": slug, "frame_domain": r["frame_domain"],
               "phase2_candidate": r["phase2_candidate"], "checkout": st.get("checkout", ""),
               "head_sha": r["head_sha"], "swift_lines": lines, "swift_files": e.get("files", ""),
               "vendored_share": round(e["vendored_lines"] / lines, 4) if lines else "",
               "generated_share": round(e["generated_lines"] / lines, 4) if lines else "",
               "eligibility": e.get("outcome", ""), "eligibility_note": ("E1 not tested" +
                   (f"; duplicate of {e['duplicate_of']}" if e.get("duplicate_of") else "")),
               "build_platform": pl.get("build_platform", ""), "apple_imports": " ".join(pl.get("apple_imports", [])[:8])}
        for L in LEVELS:
            d = os.path.join(OUT, slug, L)
            rj = os.path.join(d, "run.json")
            if not os.path.exists(rj):
                row[f"{L}_attempted"] = 0
                continue
            m = json.load(open(rj))
            row[f"{L}_attempted"] = 1
            if L in ("P3", "F"):
                row[f"{L}_outcome"] = m.get("build_outcome") or ""
                row[f"{L}_first_error"] = (m.get("first_error") or "").replace("\n", " ")[:200]
            else:
                row[f"{L}_outcome"] = "ok" if os.path.exists(os.path.join(d, "facts.jsonl.gz")) else "other"
                row[f"{L}_first_error"] = (m.get("front_end_error") or "")[-200:].replace("\n", " ")
            row[f"{L}_wall_s"] = m.get("wall_seconds")
            row[f"{L}_cpu_s"] = m.get("cpu_seconds")
            row[f"{L}_peak_mb"] = m.get("peak_memory_mb")
            for k in ("files_seen", "files_analysed", "files_failed"):
                row[f"{L}_{k}"] = m.get(k)
            row[f"{L}_candidate_sites"] = sites(os.path.join(d, "facts.jsonl.gz"))
        if row.get("F_attempted"):
            row["F_where"] = "macos-26 runner" if pl.get("needs_apple_platform") else "Linux"
            row["F_ci_job_minutes"] = cim.get(slug, "")
        out_rows.append(row)
    os.makedirs(os.path.join(RESEARCH, "pilot", "runs", "swift"), exist_ok=True)
    with open(os.path.join(RESEARCH, "pilot", "runs", "swift", "units-status.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        for row in out_rows:
            w.writerow(row)


if __name__ == "__main__":
    main()
