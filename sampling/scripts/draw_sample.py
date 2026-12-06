"""Seeded stratified draw from a frame CSV (design.md sections 6.2-6.5).

Usage:
  python3 -I draw_sample.py draw  <frame.csv> <language> <seed> <per_stratum> <out.csv>
          [--strata tier] [--check] [--exclude pilot-units.txt]
  python3 -I draw_sample.py links <frame.csv> <language> <seed> <n> <out.csv>

draw:  within each stratum (default: popularity tier) eligible units are ordered by
       the permanent random number u = sha256(seed|language|unit_key); units are
       walked in that order. With --check, each unit's URL is verified with
       `git ls-remote` (or an HTTP HEAD for registry tarballs) and unresolvable units
       get outcome INEL-E10 and are replaced by the next unit. Every processed unit
       is written, with its outcome. pi = n_h / N_h (N_h eligible frame units),
       weight = 1/pi; the E10 rate observed in the walk is reported so that N_h can
       be corrected later (design.md 6.4).
links: dead-link check of a simple random sample of n eligible units (smallest
       PRNs with salt "links"), for the frame quality report.
"""
import argparse
import csv
import hashlib
import os
import subprocess
import sys
import urllib.request
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import prn  # noqa: E402

UA = "sampling-frame-builder/0.1 (academic software-ecosystem study)"


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def resolve(unit):
    """Return (ok, detail)."""
    key = unit["unit_key"]
    if key.startswith("crate:"):
        name = key.split(":", 1)[1]
        url = "https://static.crates.io/crates/%s/%s-%s.crate" % (
            name, name, unit.get("default_version", "") or "")
        if not unit.get("default_version"):
            return None, "no-version-known"
        try:
            req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status == 200, "http-%d" % r.status
        except Exception as e:
            return False, "http-error:%s" % str(e)[:60]
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="/bin/true")
    try:
        p = subprocess.run(["git", "ls-remote", "--symref", key, "HEAD"], env=env,
                           capture_output=True, text=True, timeout=90)
    except subprocess.TimeoutExpired:
        return False, "timeout"
    if p.returncode == 0 and p.stdout.strip():
        head = [ln for ln in p.stdout.splitlines() if ln.endswith("\tHEAD") and not ln.startswith("ref:")]
        return True, "head=%s" % (head[0].split()[0][:12] if head else "?")
    if p.returncode == 0:
        return False, "empty-repository"
    err = (p.stderr.strip().splitlines() or ["?"])[-1]
    return False, "git:%s" % err[:80]


def load(frame):
    with open(frame, newline="") as f:
        return [r for r in csv.DictReader(f)]


def draw(a):
    rows = [r for r in load(a.frame) if r.get("eligible_pre", "1") == "1"]
    excluded = set()
    if a.exclude:
        excluded = {ln.strip() for ln in open(a.exclude) if ln.strip()}
    fsha = sha256_file(a.frame)
    strata = defaultdict(list)
    for r in rows:
        if r["unit_key"] in excluded:
            continue
        r["_u"] = prn(a.seed, a.language, r["unit_key"])
        strata[tuple(r[s] for s in a.strata)].append(r)
    out = []
    draw_order = 0
    report = []
    for h in sorted(strata):
        units = sorted(strata[h], key=lambda r: r["_u"])
        N = len(units)
        n = min(a.per_stratum, N)
        got = 0
        walked = 0
        e10 = 0
        for rank, r in enumerate(units, 1):
            if got >= n:
                break
            walked += 1
            outcome, detail = "SELECTED", ""
            if a.check:
                ok, detail = resolve(r)
                if ok is False:
                    outcome = "INEL-E10"
                    e10 += 1
                elif ok is None:
                    outcome = "SELECTED-UNCHECKED"
            if outcome.startswith("SELECTED"):
                got += 1
            draw_order += 1
            out.append((h, N, n, rank, draw_order, outcome, detail, r))
        report.append((h, N, n, walked, e10))
    fields = ["provisional", "language", "frame_source", "frame_domain", "repository_url",
              "unit_key", "package_name", "n_packages", "stratum", "tier", "domain_prov",
              "size_proxy", "era", "lib_bin", "N_h", "n_h", "inclusion_prob", "weight",
              "prn", "seed", "stratum_rank", "draw_order", "outcome", "url_check",
              "frame_file_sha256"]
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for h, N, n, rank, order, outcome, detail, r in out:
            sel = outcome.startswith("SELECTED")
            key = r["unit_key"]
            era = r.get("edition_mode") or r.get("julia_era") or r.get("swift_era", "")
            lib_bin = ("%s%s" % (r.get("has_lib", ""), r.get("has_bin", ""))) if "has_lib" in r else ""
            w.writerow({
                "provisional": "yes", "language": a.language,
                "frame_source": r.get("frame_source", ""), "frame_domain": "registry",
                "repository_url": key if key.startswith("https://") else "",
                "unit_key": key, "package_name": r.get("lead_package") or r.get("package", ""),
                "n_packages": r.get("n_packages", "1"),
                "stratum": "registry|" + "|".join(h), "tier": r.get("tier", ""),
                "domain_prov": r.get("domain_prov", ""),
                "size_proxy": r.get("crate_size_total", ""), "era": era, "lib_bin": lib_bin,
                "N_h": N, "n_h": n,
                "inclusion_prob": "%.6g" % (n / N) if sel else "",
                "weight": "%.6g" % (N / n) if sel else "",
                "prn": "%.10f" % r["_u"], "seed": a.seed, "stratum_rank": rank,
                "draw_order": order, "outcome": outcome, "url_check": detail,
                "frame_file_sha256": fsha,
            })
    for h, N, n, walked, e10 in report:
        print("stratum=%s N_h=%d n_h=%d walked=%d E10=%d" % ("|".join(h), N, n, walked, e10))


def links(a):
    rows = [r for r in load(a.frame) if r.get("eligible_pre", "1") == "1"]
    for r in rows:
        r["_u"] = prn(a.seed, a.language, r["unit_key"], salt="links")
    rows.sort(key=lambda r: r["_u"])
    res = []
    for r in rows[:a.n]:
        ok, detail = resolve(r)
        res.append({"unit_key": r["unit_key"], "tier": r.get("tier", ""), "ok": ok, "detail": detail})
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["unit_key", "tier", "ok", "detail"])
        w.writeheader()
        w.writerows(res)
    bad = [x for x in res if x["ok"] is False]
    print("checked=%d unresolved=%d" % (len(res), len(bad)))
    for x in bad:
        print(" ", x["unit_key"], x["tier"], x["detail"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["draw", "links"])
    ap.add_argument("frame")
    ap.add_argument("language")
    ap.add_argument("seed")
    ap.add_argument("n", type=int)
    ap.add_argument("out")
    ap.add_argument("--strata", default="tier")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--exclude")
    a = ap.parse_args()
    a.strata = a.strata.split(",")
    a.per_stratum = a.n
    draw(a) if a.mode == "draw" else links(a)
