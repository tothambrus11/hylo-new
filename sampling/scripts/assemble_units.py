"""Assemble main-study/units.csv from the component files in main-study/sample/.

Usage:
  python3 -I assemble_units.py <sample-dir> <out-units.csv> <out-slots.csv> [--seed S]
         [--require cpp,rust,swift,julia] [--partial]

Every *.csv in <sample-dir> in the common schema (sampling/design.md 6.5) is read,
except files named full-arm-slots*.csv. One output row per listed unit, in walk order
within stratum (stratum_rank). Full-level arm (design 7.1, D-022): for every non-take-all
stratum the ceil(n_h/2) slots among 1..n_h with the smallest
prn(seed, language, f"{stratum}|slot{s}", salt="full") are selected; for every take-all
stratum the ceil(K/2) units with the smallest prn(seed, language, unit_key, salt="full").
The slots depend only on (seed, language, stratum, n_h), so recomputing them here gives
the same result as draw_main.py. Without --partial the script refuses to write if a
required language has no component outside the registry (the colleague's files).
"""
import argparse
import csv
import glob
import math
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import prn  # noqa: E402

OUT = ["language", "frame_domain", "stratum", "tier", "takeall", "supplementary",
       "check_stratum", "pilot_overlap", "N_h", "n_h_planned", "listed_length",
       "stratum_rank", "unit_key", "repository_url", "package_names", "frame_source",
       "prn", "seed", "provisional_pin", "url_check", "precheck_failed",
       "full_arm_slot_selected",
       "full_arm_provisional", "outcome", "pi_i", "w_i", "component_file",
       "frame_file_sha256"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sample_dir")
    ap.add_argument("out_units")
    ap.add_argument("out_slots")
    ap.add_argument("--seed", default="MAIN-2026-12-06")
    ap.add_argument("--require", default="cpp,rust,swift,julia")
    ap.add_argument("--partial", action="store_true")
    a = ap.parse_args()
    files = sorted(f for f in glob.glob(os.path.join(a.sample_dir, "*.csv"))
                   if not os.path.basename(f).startswith("full-arm-slots"))
    rows = []
    for f in files:
        for r in csv.DictReader(open(f, newline="")):
            r["_file"] = os.path.basename(f)
            rows.append(r)
    langs_domains = defaultdict(set)
    for r in rows:
        langs_domains[r["language"]].add(r["frame_domain"])
    missing = [l for l in a.require.split(",") if l not in langs_domains
               or not (langs_domains[l] - {"R"})]
    print("components:", {l: sorted(d) for l, d in langs_domains.items()})
    if missing and not a.partial:
        raise SystemExit("missing components for: %s (use --partial to test)" % missing)
    by_stratum = defaultdict(list)
    for r in rows:
        ta = str(r.get("takeall", "0")) == "1" or r["stratum"] == "TA" or r["stratum"].startswith("TA|")
        r["_ta"] = ta
        by_stratum[(r["language"], r["stratum"], ta)].append(r)
    out, slots = [], []
    for (lang, stratum, ta), rs in sorted(by_stratum.items()):
        rs.sort(key=lambda r: int(r["stratum_rank"]))
        n = int(rs[0]["n_h"] or 0)
        if ta:
            k = math.ceil(len(rs) / 2)
            chosen_units = {r["unit_key"] for r in sorted(rs, key=lambda r: prn(a.seed, lang, r["unit_key"], salt="full"))[:k]}
            chosen_slots = set()
        else:
            sp = sorted(range(1, n + 1), key=lambda s: prn(a.seed, lang, "%s|slot%d" % (stratum, s), salt="full"))
            chosen_slots = set(sp[:math.ceil(n / 2)])
            chosen_units = set()
            for s in range(1, n + 1):
                slots.append({"language": lang, "stratum": stratum, "n_h": n, "slot": s,
                              "prn": "%.12f" % prn(a.seed, lang, "%s|slot%d" % (stratum, s), salt="full"),
                              "full_arm": int(s in chosen_slots), "seed": a.seed})
        for r in rs:
            rank = int(r["stratum_rank"])
            pin = r.get("head_sha") or r.get("x_tarball_pin") or ""
            chk = r.get("url_check", "")
            failed = int(bool(chk) and not (chk in ("ok", "http-200") or chk.startswith("head="))
                         and chk != "not-checked")
            fd = r["frame_domain"]
            out.append({
                "language": lang, "frame_domain": r["frame_domain"], "stratum": stratum,
                "tier": r.get("tier", ""), "takeall": int(ta),
                "supplementary": int(str(r.get("supplementary", "0")) == "1" or fd == "H2"),
                "check_stratum": int(fd in ("U", "CHK") or stratum.split("|")[0] in ("U", "CHK")),
                "pilot_overlap": int(str(r.get("pilot_overlap", "0")) == "1"),
                "N_h": r.get("N_h", ""), "n_h_planned": n, "listed_length": len(rs),
                "stratum_rank": rank, "unit_key": r["unit_key"],
                "repository_url": r.get("repository_url", ""),
                "package_names": r.get("package_names", ""), "frame_source": r.get("frame_source", ""),
                "prn": r.get("prn", ""), "seed": r.get("seed", ""), "provisional_pin": pin,
                "url_check": chk, "precheck_failed": failed,
                "full_arm_slot_selected": ("" if ta else int(rank in chosen_slots)) if (ta or rank <= n) else "",
                "full_arm_provisional": int(r["unit_key"] in chosen_units) if ta else int(rank <= n and rank in chosen_slots),
                # every unit starts the walk PENDING (coordinator: a single URL failure
                # is not yet E10); the component's precheck code is kept in url_check
                "outcome": "PENDING", "pi_i": "1" if ta else "", "w_i": "1" if ta else "",
                "component_file": r["_file"], "frame_file_sha256": r.get("frame_file_sha256", ""),
            })
    seeds = {r["seed"] for r in out}
    if len(seeds) != 1:
        print("WARNING: more than one seed:", seeds)
    with open(a.out_units, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=OUT)
        w.writeheader()
        w.writerows(out)
    with open(a.out_slots, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["language", "stratum", "n_h", "slot", "prn", "full_arm", "seed"])
        w.writeheader()
        w.writerows(slots)
    summ = defaultdict(lambda: [0, 0, 0])
    for (lang, stratum, ta), rs in by_stratum.items():
        summ[(lang, stratum)] = [int(rs[0]["N_h"] or 0), int(rs[0]["n_h"] or 0), len(rs)]
    for k in sorted(summ):
        print("%s %s N_h=%d n_h=%d listed=%d" % (k[0], k[1], *summ[k]))
    print("rows", len(out))


if __name__ == "__main__":
    main()
