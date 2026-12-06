"""Main-study draw of the registry component and the take-all stratum
(main-study/sampling-plan.md sections 4 and 9; sampling/design.md v4 section 6).

Usage:
  python3 -I draw_main.py <frame.csv> <language> <seed> <alloc> <K> <D-column>
          <pilot-exclusions.txt> <out-R.csv> <out-takeall.csv> <out-slots.csv>
          [--reserve 3] [--check-factor 1.5] [--no-check] [--crate-dir DIR]

  alloc: per-tier planned n_h, e.g. "T1=5,T2=14,T3=42,T4=50"
  K: size of the take-all stratum (top K eligible units by D, ties by PRN)

What it does:
  1. eligible frame units (eligible_pre == 1);
  2. take-all stratum: top K by D (descending), ties by PRN, over the whole eligible
     frame; units the pilot processed stay in it, flagged pilot_overlap; written whole;
  3. pilot units (pilot/units.csv) removed; tier strata over the remaining units: PRN order, ranks 1 .. min(N_h, (1+reserve) n_h)
     written with stratum_rank; pi_i and w_i are left empty (computed after the walk);
  4. URL check (git ls-remote HEAD) for ranks <= ceil(check_factor n_h) and for every
     take-all unit; registry-tarball units are pinned by name@version and the SHA-256
     of the downloaded .crate file;
  5. full-level arm (D-022): per tier stratum ceil(n_h/2) of the slots 1..n_h, chosen
     by smallest PRN prn(seed, language, "<stratum>|slot<s>", salt="full"); per
     take-all stratum the ceil(K/2) units with smallest prn(seed, language, url,
     salt="full"). Slots are written to <out-slots.csv>.
"""
import argparse
import csv
import hashlib
import math
import os
import subprocess
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import prn, canonical_url  # noqa: E402

UA = "sampling-frame-builder/0.1 (academic software-ecosystem study)"
CORE = ["provisional", "language", "frame_domain", "frame_source", "all_sources",
        "unit_key", "repository_url", "package_names", "stratum", "tier",
        "popularity_measure", "popularity_value", "domain_prov", "era",
        "lib_app_hint", "N_h", "n_h", "pi_i", "w_i", "prn", "seed", "stratum_rank",
        "draw_order", "outcome", "head_sha", "url_check", "frame_file_sha256"]
EXTRA = ["takeall", "pilot_overlap", "full_arm_provisional", "D_i", "check_rank_limit",
         "x_tarball_pin", "x_lead_package", "x_n_packages", "x_size_proxy",
         "x_first_release", "x_owner_kind"]
POP = {"rust": "downloads_90d", "julia": "req_user_addrs", "swift": "dependent_repos"}


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def git_head(url):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="/bin/true")
    try:
        p = subprocess.run(["git", "ls-remote", url, "HEAD"], env=env,
                           capture_output=True, text=True, timeout=90)
    except subprocess.TimeoutExpired:
        return "", "timeout"
    if p.returncode == 0 and p.stdout.strip():
        return p.stdout.split()[0], "ok"
    if p.returncode == 0:
        return "", "empty-repository"
    return "", "git:" + ((p.stderr.strip().splitlines() or ["?"])[-1])[:80]


def crate_pin(name, version, crate_dir):
    url = "https://static.crates.io/crates/%s/%s-%s.crate" % (name, name, version)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=120) as r:
            data = r.read()
    except Exception as e:
        return "", "http-error:%s" % str(e)[:60]
    if crate_dir:
        os.makedirs(crate_dir, exist_ok=True)
        open(os.path.join(crate_dir, "%s-%s.crate" % (name, version)), "wb").write(data)
    return "%s@%s sha256=%s" % (name, version, hashlib.sha256(data).hexdigest()), "http-200"


def check(r, a):
    key = r["unit_key"]
    if key in a.cache_map:
        return a.cache_map[key]
    a.n_checked_new += 1
    if key.startswith("crate:"):
        pin, st = crate_pin(key.split(":", 1)[1], r.get("default_version", ""), a.crate_dir)
        return "", pin, st
    head, st = git_head(key)
    return head, "", st


def main():
    ap = argparse.ArgumentParser()
    for x in ["frame", "language", "seed", "alloc", "K", "dcol", "pilot", "out_r",
              "out_ta", "out_slots"]:
        ap.add_argument(x)
    ap.add_argument("--reserve", type=float, default=3.0)
    ap.add_argument("--check-factor", type=float, default=1.5)
    ap.add_argument("--no-check", action="store_true")
    ap.add_argument("--crate-dir")
    ap.add_argument("--cache", nargs="*", default=[],
                    help="earlier output files whose URL checks are reused by unit_key")
    a = ap.parse_args()
    cache = {}
    for cf in a.cache:
        for r in csv.DictReader(open(cf, newline="")):
            if r.get("url_check") not in ("", "not-checked", None):
                cache[r["unit_key"]] = (r.get("head_sha", ""), r.get("x_tarball_pin", ""), r["url_check"])
    a.cache_map = cache
    a.n_checked_new = 0
    alloc = {k: int(v) for k, v in (x.split("=") for x in a.alloc.split(","))}
    K = int(a.K)
    fsha = sha256_file(a.frame)
    pilot = set()
    for ln in open(a.pilot):
        c = canonical_url(ln.strip())[0] if ln.strip().startswith("http") else ln.strip()
        if c:
            pilot.add(c)
    allrows = [r for r in csv.DictReader(open(a.frame, newline="")) if r["eligible_pre"] == "1"]
    n_elig = len(allrows)
    for r in allrows:
        r["_u"] = prn(a.seed, a.language, r["unit_key"])
        r["_D"] = int(float(r.get(a.dcol) or 0))
    # take-all on the full eligible frame (coordinator ruling: pilot units in the
    # take-all stratum stay as certainty units, flagged pilot_overlap)
    ranked = sorted(allrows, key=lambda r: (-r["_D"], r["_u"]))
    takeall = ranked[:K]
    ta_keys = {r["unit_key"] for r in takeall}
    d_total = sum(r["_D"] for r in allrows) or 1
    d_cut = takeall[-1]["_D"] if takeall else 0
    pilot_above = sorted(((r["_D"], r["unit_key"]) for r in takeall if r["unit_key"] in pilot), reverse=True)
    removed = [r for r in allrows if r["unit_key"] in pilot and r["unit_key"] not in ta_keys]
    rows = [r for r in allrows if r["unit_key"] not in pilot]
    full_ta = {r["unit_key"] for r in sorted(takeall, key=lambda r: prn(a.seed, a.language, r["unit_key"], salt="full"))[:math.ceil(K / 2)]}
    # tier strata
    strata = {}
    for r in rows:
        if r["unit_key"] in ta_keys:
            continue
        strata.setdefault(r["tier"], []).append(r)
    order = 0
    out_r, slots = [], []
    report = []

    def base(r, stratum, N, n, rank):
        pm = POP.get(a.language, "")
        lib_app = ""
        if "has_lib" in r:
            lib_app = {"10": "lib", "11": "lib+bin", "01": "bin", "00": ""}[r["has_lib"] + r["has_bin"]]
        elif a.language == "julia":
            lib_app = "lib"
        return {
            "provisional": "no", "language": a.language, "frame_domain": "R",
            "frame_source": r.get("frame_source", ""), "all_sources": r.get("frame_source", ""),
            "unit_key": r["unit_key"],
            "repository_url": r["unit_key"] if r["unit_key"].startswith("https://") else "",
            "package_names": r.get("packages") or r.get("package", ""),
            "stratum": stratum, "tier": r.get("tier", ""),
            "popularity_measure": pm, "popularity_value": r.get(pm, ""),
            "domain_prov": r.get("domain_prov", ""),
            "era": r.get("edition_mode") or r.get("julia_era") or "",
            "lib_app_hint": lib_app, "N_h": N, "n_h": n, "pi_i": "", "w_i": "",
            "prn": "%.12f" % r["_u"], "seed": a.seed, "stratum_rank": rank,
            "outcome": "PENDING", "frame_file_sha256": fsha,
            "D_i": r["_D"], "x_lead_package": r.get("lead_package") or r.get("package", ""),
            "x_n_packages": r.get("n_packages", "1"), "x_size_proxy": r.get("crate_size_total", ""),
            "x_first_release": r.get("first_release", ""), "x_owner_kind": r.get("owner_kind", ""),
        }

    for tier in sorted(strata):
        units = sorted(strata[tier], key=lambda r: r["_u"])
        N = len(units)
        n = min(alloc.get(tier, 0), N)
        stratum = "R|" + tier
        limit = min(N, int(math.ceil((1 + a.reserve) * n)))
        chk = int(math.ceil(a.check_factor * n))
        ns = math.ceil(n / 2)
        sp = sorted(range(1, n + 1), key=lambda s: prn(a.seed, a.language, "%s|slot%d" % (stratum, s), salt="full"))
        chosen = set(sp[:ns])
        for s in range(1, n + 1):
            slots.append({"language": a.language, "stratum": stratum, "n_h": n, "slot": s,
                          "prn": "%.12f" % prn(a.seed, a.language, "%s|slot%d" % (stratum, s), salt="full"),
                          "full_arm": int(s in chosen), "seed": a.seed})
        fails = 0
        for rank, r in enumerate(units[:limit], 1):
            order += 1
            row = base(r, stratum, N, n, rank)
            row.update({"draw_order": order, "takeall": 0, "pilot_overlap": 0,
                        "full_arm_provisional": int(rank <= n and rank in chosen),
                        "check_rank_limit": chk})
            if rank <= chk and not a.no_check:
                head, pin, st = check(r, a)
                row.update({"head_sha": head, "x_tarball_pin": pin, "url_check": st})
                if st not in ("ok", "http-200"):
                    fails += 1
            else:
                row["url_check"] = "not-checked"
            out_r.append(row)
        report.append((stratum, N, n, limit, chk, fails))
    ta_rows = []
    fails_ta = 0
    for rank, r in enumerate(takeall, 1):
        order += 1
        row = base(r, "TA", K, K, rank)
        row.update({"draw_order": order, "takeall": 1, "pi_i": "1", "w_i": "1",
                    "pilot_overlap": int(r["unit_key"] in pilot),
                    "full_arm_provisional": int(r["unit_key"] in full_ta), "check_rank_limit": K,
                    "tier": r.get("tier", "")})
        if not a.no_check:
            head, pin, st = check(r, a)
            row.update({"head_sha": head, "x_tarball_pin": pin, "url_check": st})
            if st not in ("ok", "http-200"):
                fails_ta += 1
        ta_rows.append(row)
    for path, rs in ((a.out_r, out_r), (a.out_ta, ta_rows)):
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=CORE + EXTRA, extrasaction="ignore")
            w.writeheader()
            w.writerows(rs)
    with open(a.out_slots, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["language", "stratum", "n_h", "slot", "prn", "full_arm", "seed"])
        w.writeheader()
        w.writerows(slots)
    print("frame_sha256", fsha)
    print("eligible", n_elig)
    print("takeall K=%d D_share=%.3f largest_share=%.3f cut_D=%d failures=%d" % (
        K, sum(r["_D"] for r in takeall) / d_total, (takeall[0]["_D"] / d_total) if takeall else 0, d_cut, fails_ta))
    print("take-all units that the pilot processed (kept, pilot_overlap=1):", pilot_above)
    print("pilot units removed from tier strata:", len(removed), "new URL checks:", a.n_checked_new)
    for s in report:
        print("stratum=%s N_h=%d n_h=%d written=%d checked_to_rank=%d url_failures=%d" % s)


if __name__ == "__main__":
    main()
