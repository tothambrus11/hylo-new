"""Shared helpers for the main-study draws of the C++, application (A) and
host-level (H) components (main-study/sampling-plan.md sections 4 and 9).

Pure standard library; import from scripts run with `python3 -I` after putting
sampling/scripts on sys.path.
"""
import csv
import hashlib
import math
import os

from common import prn, canonical_url, E6_PATTERN

SEED = "MAIN-2026-12-06"
Q_POWER = 0.75
MIN_N = 5
RESERVE = 3          # rows written per stratum: RESERVE * n_h (or the whole stratum)
CHECK = 1.5          # URL check up to rank CHECK * n_h
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

CORE = ["provisional", "language", "frame_domain", "frame_source", "all_sources",
        "unit_key", "repository_url", "package_names", "stratum", "tier",
        "popularity_measure", "popularity_value", "domain_prov", "era",
        "lib_app_hint", "N_h", "n_h", "pi_i", "w_i", "prn", "seed", "stratum_rank",
        "draw_order", "outcome", "head_sha", "url_check", "frame_file_sha256"]


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def canon(u):
    return canonical_url(u)[0] or ""


def e6_name(*names):
    """D-008: the coursework rule matches repository and package names only."""
    return any(n and E6_PATTERN.search(n) for n in names)


def pilot_keys():
    """Every unit of pilot/units.csv and every row processed in the pilot walk
    (all rows of sampling/pilot-sample/*.csv, including INEL and check rows)."""
    keys = set()
    paths = [os.path.join(ROOT, "pilot", "units.csv")]
    ps = os.path.join(ROOT, "sampling", "pilot-sample")
    paths += [os.path.join(ps, f) for f in sorted(os.listdir(ps)) if f.endswith(".csv")]
    for p in paths:
        for r in csv.DictReader(open(p, newline="", encoding="utf-8")):
            k = r.get("unit_key") or ""
            keys.add(canon(k) if k.startswith("http") else k)
    keys.discard("")
    return keys


def power_allocation(N, n_total, q=Q_POWER, min_n=MIN_N):
    """n_h proportional to N_h^q, n_h >= min(min_n, N_h), n_h <= N_h, sum = n_total.
    Largest-remainder rounding; strata hitting a bound are fixed and the rest re-solved."""
    fixed = {}
    free = {h: v for h, v in N.items() if v > 0}
    while True:
        rem = n_total - sum(fixed.values())
        tot = sum(v ** q for v in free.values())
        raw = {h: rem * v ** q / tot for h, v in free.items()} if tot else {}
        changed = False
        for h, x in list(raw.items()):
            lo = min(min_n, free[h])
            if x < lo:
                fixed[h] = lo
                changed = True
            elif x > free[h]:
                fixed[h] = free[h]
                changed = True
        for h in fixed:
            free.pop(h, None)
        if not changed:
            break
    base = {h: math.floor(x) for h, x in raw.items()}
    left = n_total - sum(fixed.values()) - sum(base.values())
    for h in sorted(raw, key=lambda h: raw[h] - base[h], reverse=True)[:left]:
        base[h] += 1
    out = dict(fixed)
    out.update(base)
    return {h: out.get(h, 0) for h in N}


def write_stratum_rows(units, lang, dom, stratum, N_h, n_h, fsha, extra_fields, whole=False, pi_override=None):
    """Return rows for one stratum: units sorted by PRN, the first RESERVE*n_h (or all)."""
    for u in units:
        u["_prn"] = prn(SEED, lang, u["unit_key"])
    us = sorted(units, key=lambda u: u["_prn"])
    if not whole:
        us = us[:max(RESERVE * n_h, 0)]
    rows = []
    for rank, u in enumerate(us, 1):
        pi = pi_override if pi_override is not None else (n_h / N_h if N_h else 0)
        r = {
            "provisional": "no", "language": lang, "frame_domain": dom,
            "frame_source": u.get("frame_source", ""), "all_sources": u.get("all_sources", ""),
            "unit_key": u["unit_key"],
            "repository_url": u["unit_key"] if u["unit_key"].startswith("https://") else "",
            "package_names": u.get("package_names", ""), "stratum": stratum, "tier": u.get("tier", ""),
            "popularity_measure": u.get("popularity_measure", ""), "popularity_value": u.get("popularity_value", ""),
            "domain_prov": u.get("domain_prov", ""), "era": u.get("era", ""), "lib_app_hint": u.get("lib_app_hint", ""),
            "N_h": N_h, "n_h": n_h, "pi_i": f"{pi:.6g}" if pi else "", "w_i": f"{1 / pi:.6g}" if pi else "",
            "prn": f"{u['_prn']:.12f}", "seed": SEED, "stratum_rank": rank, "draw_order": "",
            "outcome": "PENDING", "head_sha": "", "url_check": "", "frame_file_sha256": fsha,
        }
        for k in extra_fields:
            r[k] = u.get(k, "")
        rows.append(r)
    return rows


def write_csv(path, rows, extra_fields):
    for i, r in enumerate(rows, 1):
        r["draw_order"] = i
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=CORE + extra_fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
