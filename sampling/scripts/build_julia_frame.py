"""Build the Julia registry frame from the General registry.

Usage:
  python3 -I build_julia_frame.py <General-checkout> <out-dir> \
      [--requests package_requests.csv.gz] [--ecosystems julia.jsonl]

Inputs:
  General checkout: https://github.com/JuliaRegistries/General (commit recorded
    in the summary).
  package_requests.csv.gz (optional): Julia package-server request statistics,
    https://julialang-logs.s3.amazonaws.com/public_outputs/current/package_requests.csv.gz
  julia.jsonl (optional): packages.ecosyste.ms listing for registry juliahub.com,
    from fetch_ecosystems.py.
Outputs in <out-dir>: julia-packages.csv, julia-frame.csv, julia-summary.json.
"""
import argparse
import csv
import gzip
import json
import os
import subprocess
import sys
import tomllib
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import canonical_url, e6_match, assign_tiers  # noqa: E402
from domain_rules import label, RULES_VERSION  # noqa: E402

STABILITY_DATE = "2018-08-08"  # Julia 1.0, rule E5
LANG_IMPL = {"https://github.com/julialang/julia"}


def vparse(s):
    s = s.strip()
    if s in ("*", ""):
        return ()
    out = []
    for x in s.split("."):
        x = x.split("-")[0].split("+")[0]
        out.append(int(x) if x.isdigit() else 0)
    return tuple(out)


def in_range(v, key):
    """Registry range key, e.g. '0', '0.21 - 1', '0.21.2 - 0', '1.3'."""
    for part in key.split(","):
        part = part.strip()
        if " - " in part:
            lo, hi = part.split(" - ")
        elif "-" in part and not part.startswith("-"):
            lo, hi = part.split("-", 1)
        else:
            lo = hi = part
        lo_t, hi_t = vparse(lo), vparse(hi)
        vv = v + (0,) * 3
        lo_pad = lo_t + (0,) * (3 - len(lo_t))
        if vv[:3] >= lo_pad[:3] and (not hi_t or vv[:len(hi_t)] <= hi_t):
            return True
    return False


def julia_lower_bound(compat_value):
    vals = compat_value if isinstance(compat_value, list) else [compat_value]
    best = None
    for s in vals:
        s = s.strip().lstrip("^~=>< ")
        lo = s.split("-")[0].strip().split(",")[0].strip()
        t = vparse(lo)
        if t and (best is None or t < best):
            best = t
    return ".".join(map(str, best[:2])) if best else ""


def era(lb):
    if not lb:
        return ""
    t = vparse(lb)
    if t[0] == 0:
        return "0.x"
    if t[:2] <= (1, 5):
        return "1.0-1.5"
    if t[:2] <= (1, 9):
        return "1.6-1.9"
    return "1.10+"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("general")
    ap.add_argument("out")
    ap.add_argument("--requests")
    ap.add_argument("--ecosystems")
    ap.add_argument("--versions-log", help="output of `git log --format='C %%cs' "
                    "--name-only --diff-filter=AM -- '*/Versions.toml'` in a blob-less "
                    "clone of General; gives registry-based first/last release dates")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    reg = tomllib.load(open(os.path.join(a.general, "Registry.toml"), "rb"))
    commit = subprocess.run(["git", "-C", a.general, "log", "-1", "--format=%H %cI"],
                            capture_output=True, text=True).stdout.strip()

    pkgs = {}
    for uuid, ent in reg["packages"].items():
        d = os.path.join(a.general, ent["path"])
        p = tomllib.load(open(os.path.join(d, "Package.toml"), "rb"))
        vers = tomllib.load(open(os.path.join(d, "Versions.toml"), "rb"))
        live = [v for v, info in vers.items() if not info.get("yanked", False)]
        latest = max(live, key=vparse) if live else ""
        deps, compat_jl = set(), ""
        if latest:
            lv = vparse(latest)
            dp = os.path.join(d, "Deps.toml")
            if os.path.exists(dp):
                for key, tbl in tomllib.load(open(dp, "rb")).items():
                    if in_range(lv, key):
                        deps |= set(tbl.values())
            cp = os.path.join(d, "Compat.toml")
            if os.path.exists(cp):
                for key, tbl in tomllib.load(open(cp, "rb")).items():
                    if "julia" in tbl and in_range(lv, key):
                        compat_jl = julia_lower_bound(tbl["julia"])
        pkgs[uuid] = {
            "uuid": uuid, "name": ent["name"], "path": ent["path"],
            "is_jll": ent["path"].startswith("jll/") or ent["name"].endswith("_jll"),
            "repo_raw": p.get("repo", ""), "subdir": p.get("subdir", ""),
            "n_versions": len(vers), "n_live_versions": len(live),
            "latest": latest, "deps": deps, "julia_lb": compat_jl,
        }

    # Dependents exclude JLL wrappers and packages whose repository has the same
    # owner (design.md 1.3, ruling R4: same-owner dependents are internal reuse).
    def owner_of(pk):
        c, _ = canonical_url(pk["repo_raw"])
        return "/".join(c.split("/")[:4]) if c else "pkg:" + pk["name"]
    dependents = defaultdict(set)
    for uuid, p in pkgs.items():
        if p["is_jll"] or not p["latest"]:
            continue  # generated JLL wrappers do not count as dependents
        for dep in p["deps"]:
            if dep in pkgs and dep != uuid and owner_of(pkgs[dep]) != owner_of(p):
                dependents[dep].add(uuid)

    req = defaultdict(lambda: {"user": 0, "ci": 0})
    req_window = ["9999", "0000"]
    if a.requests:
        with gzip.open(a.requests, "rt", newline="") as f:
            for r in csv.DictReader(f):
                # Since 2024-05 successful package downloads are served as 302
                # redirects (200 rows end 2026-06, 302 rows run 2024-05..now); only
                # 302 rows are used so every package has the same window.
                # Status semantics are inferred from the data, not documented.
                if r["status"] != "302":
                    continue
                kind = "ci" if r["client_type"] == "ci" else "user"
                req[r["package_uuid"]][kind] += int(r["request_addrs"] or 0)
                req_window[0] = min(req_window[0], r["date_min"])
                req_window[1] = max(req_window[1], r["date_max"])

    # Registry dates: first and last commit adding/modifying each Versions.toml.
    # ecosyste.ms dates for Julia are unreliable (1,847 units share the first
    # release date 2022-10-21 and many fall on the 1st of a month), so registry
    # dates take precedence when available.
    reg_first, reg_last = {}, {}
    if a.versions_log:
        date = None
        for line in open(a.versions_log):
            line = line.strip()
            if line.startswith("C "):
                date = line[2:]
            elif line.endswith("/Versions.toml") and date:
                path = line[:-len("/Versions.toml")]
                if path not in reg_first or date < reg_first[path]:
                    reg_first[path] = date
                if path not in reg_last or date > reg_last[path]:
                    reg_last[path] = date

    eco = {}
    if a.ecosystems:
        for line in open(a.ecosystems):
            e = json.loads(line)
            c, _ = canonical_url(e.get("repository_url") or "")
            eco.setdefault(e["name"], e)
            if c:
                eco.setdefault(c, e)

    rows = []
    url_notes = Counter()
    for uuid, p in pkgs.items():
        canon, note = canonical_url(p["repo_raw"])
        url_notes[note if canon else "invalid:" + note] += 1
        e = eco.get(p["name"]) or (eco.get(canon) if canon else None) or {}
        rm = e.get("repo_metadata") or {}
        kw = e.get("keywords_array") or rm.get("topics") or []
        desc = e.get("description") or ""
        dom, rid = label((), kw, desc, p["name"])
        rows.append({
            "uuid": uuid, "name": p["name"], "repo_canonical": canon or "", "url_note": note,
            "subdir": p["subdir"], "is_jll": int(p["is_jll"]),
            "n_versions": p["n_versions"], "n_live_versions": p["n_live_versions"],
            "latest": p["latest"], "julia_lb": p["julia_lb"], "julia_era": era(p["julia_lb"]),
            "n_deps": len(p["deps"]), "dependents": len(dependents[uuid]),
            "req_user_addrs": req[uuid]["user"] if a.requests else "",
            "req_ci_addrs": req[uuid]["ci"] if a.requests else "",
            "eco_found": int(bool(e)),
            "first_release": reg_first.get(p["path"]) or ("" if a.versions_log else (e.get("first_release_published_at") or "")[:10]),
            "last_release": reg_last.get(p["path"]) or ("" if a.versions_log else (e.get("latest_release_published_at") or "")[:10]),
            "date_source": "registry-git" if p["path"] in reg_first else ("ecosystems" if not a.versions_log and e else ""),
            "stars": rm.get("stargazers_count", ""), "fork": rm.get("fork", ""),
            "archived": rm.get("archived", ""), "owner_kind": rm.get("owner_kind", ""),
            "owner": rm.get("owner", "") if rm.get("owner_kind") == "organization" else "",
            "committers": rm.get("total_committers", ""), "repo_created": (rm.get("created_at") or "")[:10],
            "pushed_at": (rm.get("pushed_at") or "")[:10], "template": rm.get("template", ""),
            "keywords": ";".join(kw[:30]), "description": desc.replace("\n", " ")[:300],
            "domain_prov": dom, "domain_rule": rid,
        })
    with open(os.path.join(a.out, "julia-packages.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    units = defaultdict(list)
    for r in rows:
        units[r["repo_canonical"] or ("pkg:" + r["name"])].append(r)
    out = []
    for key, ps in units.items():
        uuids = {p["uuid"] for p in ps}
        deps_union = set()
        for p in ps:
            deps_union |= dependents[p["uuid"]]
        nonjll = [p for p in ps if not p["is_jll"]]
        lead = max(ps, key=lambda p: (p["dependents"], p["name"]))
        kws = sorted({k for p in ps for k in p["keywords"].split(";") if k})
        dom, rid = label((), kws, lead["description"], lead["name"])
        last = max((p["last_release"] for p in ps if p["last_release"]), default="")
        first = min((p["first_release"] for p in ps if p["first_release"]), default="")
        names = sorted(p["name"] for p in ps)
        excl = []
        if not nonjll:
            excl.append("E7jll")
        if all(p["n_live_versions"] == 0 for p in ps):
            excl.append("E9")
        if last and last < STABILITY_DATE:
            excl.append("E5")
        if any(p["fork"] is True for p in ps):
            excl.append("E1fork-flag")  # recorded; registry-declared forks are kept
        if e6_match(key, *names) or e6_match(lead["description"]):
            excl.append("E6")
        if key in LANG_IMPL:
            excl.append("E11")
        lbs = [p["julia_lb"] for p in ps if p["julia_lb"]]
        lb = min(lbs, key=vparse) if lbs else ""
        user_addrs = sum(int(p["req_user_addrs"] or 0) for p in ps) if a.requests else None
        out.append({
            "unit_key": key, "frame_source": "julia-general", "n_packages": len(ps),
            "n_jll": len(ps) - len(nonjll),
            "packages": ";".join(names[:20]) + (";..." if len(names) > 20 else ""),
            "lead_package": lead["name"], "host": key.split("/")[2] if key.startswith("https://") else "",
            "dependents": len(deps_union - uuids),
            "req_user_addrs": user_addrs if user_addrs is not None else "",
            "req_ci_addrs": sum(int(p["req_ci_addrs"] or 0) for p in ps) if a.requests else "",
            "stars": lead["stars"], "owner_kind": lead["owner_kind"], "owner": lead["owner"],
            "committers": lead["committers"], "archived": lead["archived"],
            "fork_flag": lead["fork"], "template": lead["template"],
            "first_release": first, "last_release": last, "pushed_at": lead["pushed_at"],
            "julia_lb": lb, "julia_era": era(lb), "eco_found": lead["eco_found"],
            "keywords": ";".join(kws[:30]), "domain_prov": dom, "domain_rule": rid,
            "excluded": ";".join(e for e in excl if e != "E1fork-flag"),
            "flags": ";".join(e for e in excl if e == "E1fork-flag"),
            "description": lead["description"][:200],
        })
    for r in out:
        r["eligible_pre"] = int(not r["excluded"])
    elig = [r for r in out if r["eligible_pre"]]
    pop_key = "req_user_addrs" if a.requests else "dependents"
    for r in elig:
        r["_pop"] = int(r[pop_key] or 0)
    assign_tiers(elig, "_pop", "stars")
    for r in out:
        r.pop("_pop", None)
        r.setdefault("tier", "")
    out.sort(key=lambda r: r["unit_key"])
    with open(os.path.join(a.out, "julia-frame.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)

    def cnt(rs, k):
        return dict(Counter(r[k] for r in rs).most_common())

    deps_sorted = sorted((r["dependents"] for r in elig), reverse=True)
    k1 = max(1, len(deps_sorted) // 100)
    s = {
        "general_commit": commit, "rules_version": RULES_VERSION,
        "requests_window": req_window if a.requests else None, "popularity_measure": pop_key,
        "packages": len(pkgs), "jll_packages": sum(1 for p in pkgs.values() if p["is_jll"]),
        "packages_with_subdir": sum(1 for p in pkgs.values() if p["subdir"]),
        "url_notes": dict(url_notes), "units": len(out),
        "units_by_host": dict(Counter(r["host"] for r in out).most_common(10)),
        "packages_per_unit": dict(sorted(Counter(min(r["n_packages"], 10) for r in out).items())),
        "largest_units": sorted(((r["n_packages"], r["unit_key"]) for r in out), reverse=True)[:12],
        "exclusions": dict(Counter(e for r in out for e in r["excluded"].split(";") if e)),
        "fork_flagged": sum(1 for r in out if r["flags"]),
        "eligible_units": len(elig), "eligible_by_tier": cnt(elig, "tier"),
        "eligible_by_domain": cnt(elig, "domain_prov"), "eligible_by_era": cnt(elig, "julia_era"),
        "eligible_by_owner_kind": cnt(elig, "owner_kind"),
        "eligible_eco_found": sum(r["eco_found"] for r in elig),
        "eligible_archived": sum(1 for r in elig if r["archived"] is True),
        "eligible_zero_dependents": sum(1 for r in elig if r["dependents"] == 0),
        "eligible_by_first_year": dict(sorted(Counter(r["first_release"][:4] for r in elig).items())),
        "eligible_by_last_year": dict(sorted(Counter(r["last_release"][:4] for r in elig).items())),
        "tier_by_domain": {t: cnt([r for r in elig if r["tier"] == t], "domain_prov") for t in ("T1", "T2", "T3", "T4")},
        "dependents_share_top1pct": round(sum(deps_sorted[:k1]) / (sum(deps_sorted) or 1), 3),
        "domain_rule_kind": dict(Counter(r["domain_rule"].split(":")[0] for r in elig)),
    }
    tb = {}
    for t in ("T1", "T2", "T3", "T4"):
        v = [int(r[pop_key] or 0) for r in elig if r["tier"] == t]
        tb[t] = (min(v), max(v)) if v else None
    s["tier_bounds"] = tb
    json.dump(s, open(os.path.join(a.out, "julia-summary.json"), "w"), indent=1)
    print(json.dumps(s, indent=1))


if __name__ == "__main__":
    main()
