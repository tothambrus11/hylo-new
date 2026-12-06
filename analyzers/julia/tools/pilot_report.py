"""Write pilot/runs/julia/units-status.csv and the figures for pilot/runs/julia/README.md from the pilot outputs.

    python3 pilot_report.py      (prints the figures as JSON; the README is written by hand from them)
"""
import csv
import json
import os
import statistics
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = "/home/user/research-work/pilot-runs/julia"
STATE = os.path.join(OUT, "_state.json")
DEST = os.path.join(ROOT, "pilot", "runs", "julia")
LEVELS = ["P0", "P1", "P2", "P3", "F"]


def main():
    st = json.load(open(STATE))
    units = [r for r in csv.DictReader(open(os.path.join(ROOT, "pilot", "units.csv"))) if r["language"] == "julia"]
    os.makedirs(DEST, exist_ok=True)
    cols = ["unit_key", "slug", "frame_domain", "phase2_candidate", "checkout", "commit", "lines", "files", "vendored_share",
            "generated_share", "eligibility", "e1"]
    for L in LEVELS:
        cols += [f"{L}_attempted", f"{L}_outcome", f"{L}_first_error", f"{L}_wall_s", f"{L}_cpu_s", f"{L}_peak_mb",
                 f"{L}_files_seen", f"{L}_files_analysed", f"{L}_files_failed", f"{L}_sites"]
    cols += ["F_tests_ran", "F_tests_passed", "F_resolve_s", "F_precompile_s", "F_load_test_s", "F_resolved", "F_abstract",
             "F_unreached", "P3_resolved", "P3_abstract", "P3_unreached"]
    rows, fig = [], {"levels": {}, "f_by_domain": {}, "shares": {}}
    times = {L: [] for L in LEVELS}
    f_wo_pre = []
    shares = {"P3": [], "F": []}
    for u in units:
        slug = "__".join(u["repository_url"].rstrip("/").split("/")[-2:])
        s = st.get(slug, {})
        row = {"unit_key": u["unit_key"], "slug": slug, "frame_domain": u["frame_domain"], "phase2_candidate": u["phase2_candidate"],
               "checkout": s.get("checkout"), "commit": u["head_sha"], "lines": s.get("lines"), "files": s.get("files"),
               "vendored_share": s.get("vendored_share"), "generated_share": s.get("generated_share"),
               "eligibility": s.get("eligibility"), "e1": "not tested"}
        for L in LEVELS:
            p = os.path.join(OUT, slug, L, "run.json")
            if not os.path.exists(p):
                row[f"{L}_attempted"] = 0
                continue
            m = json.load(open(p))
            b = m.get("build") or {}
            f = m.get("files") or {}
            outcome = b.get("outcome") if L in ("P3", "F") else ("ok" if m.get("facts_file") and not m.get("error") else "other")
            row.update({f"{L}_attempted": 1, f"{L}_outcome": outcome,
                        f"{L}_first_error": (b.get("first_error") or m.get("error") or "")[:200].replace("\n", " "),
                        f"{L}_wall_s": m.get("wall_seconds"), f"{L}_cpu_s": m.get("cpu_seconds"), f"{L}_peak_mb": m.get("peak_memory_mb"),
                        f"{L}_files_seen": f.get("seen"), f"{L}_files_analysed": f.get("analysed"), f"{L}_files_failed": f.get("failed"),
                        f"{L}_sites": m.get("candidate_sites")})
            if m.get("wall_seconds") is not None:
                times[L].append(m["wall_seconds"])
            t = m.get("types") or {}
            if L in ("P3", "F") and t:
                row[f"{L}_resolved"], row[f"{L}_abstract"], row[f"{L}_unreached"] = t.get("resolved"), t.get("abstract"), t.get("unreached")
                if t.get("sites"):
                    shares[L].append((slug, t["resolved"] / t["sites"], t["abstract"] / t["sites"], t["unreached"] / t["sites"]))
            if L == "F":
                row.update(F_tests_ran=b.get("tests_ran"), F_tests_passed=b.get("tests_passed"), F_resolve_s=b.get("resolve_seconds"),
                           F_precompile_s=b.get("precompile_seconds"), F_load_test_s=b.get("load_test_seconds"))
                d = fig["f_by_domain"].setdefault(u["frame_domain"], {})
                d[outcome] = d.get(outcome, 0) + 1
                if m.get("wall_seconds") is not None:
                    f_wo_pre.append(m["wall_seconds"] - (b.get("precompile_seconds") or 0))
        rows.append(row)
    with open(os.path.join(DEST, "units-status.csv"), "w", newline="") as fo:
        w = csv.DictWriter(fo, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow(r)
    for L in LEVELS:
        if times[L]:
            fig["levels"][L] = {"n": len(times[L]), "median_s": round(statistics.median(times[L]), 2), "max_s": round(max(times[L]), 2),
                                "total_s": round(sum(times[L]), 1)}
    if f_wo_pre:
        fig["levels"]["F_without_precompile"] = {"median_s": round(statistics.median(f_wo_pre), 2), "max_s": round(max(f_wo_pre), 2)}
    for L, xs in shares.items():
        if xs:
            def q(i):
                v = sorted(x[i] for x in xs)
                return {"min": round(v[0], 3), "median": round(statistics.median(v), 3), "max": round(v[-1], 3),
                        "q1": round(v[len(v) // 4], 3), "q3": round(v[(3 * len(v)) // 4], 3)}
            fig["shares"][L] = {"n": len(xs), "resolved": q(1), "abstract": q(2), "unreached": q(3),
                                "per_unit": [(s, round(a, 3), round(b, 3), round(c, 3)) for s, a, b, c in xs]}
    fig["bulk_size"] = subprocess.run(["du", "-sh", OUT], capture_output=True, text=True).stdout.split()[0]
    fig["bulk_bytes"] = int(subprocess.run(["du", "-sb", OUT], capture_output=True, text=True).stdout.split()[0])
    fig["eligibility"] = {}
    for r in rows:
        fig["eligibility"][r["eligibility"]] = fig["eligibility"].get(r["eligibility"], 0) + 1
    print(json.dumps(fig, indent=1))


if __name__ == "__main__":
    main()
