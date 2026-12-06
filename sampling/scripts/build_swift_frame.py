"""Build the Swift registry frame from the Swift Package Index package list.

Usage:
  python3 -I build_swift_frame.py <PackageList-checkout> <swift.jsonl> <out-dir>

Inputs:
  PackageList checkout: https://github.com/SwiftPackageIndex/PackageList
    (packages.json = list of repository URLs; denylist.json).
  swift.jsonl: packages.ecosyste.ms listing for registry swiftpackageindex.com,
    from fetch_ecosystems.py (stars, owner kind, fork/archived flags, release
    dates, dependents).
Outputs in <out-dir>: swift-frame.csv, swift-summary.json.
The SPI list is the frame; ecosyste.ms only adds metadata (a list unit missing
from ecosyste.ms stays in the frame with empty metadata).
"""
import csv
import json
import os
import subprocess
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import canonical_url, e6_match, assign_tiers  # noqa: E402
from domain_rules import label, RULES_VERSION  # noqa: E402

STABILITY_DATE = "2016-09-13"  # Swift 3.0, rule E5
LANG_IMPL = {"https://github.com/swiftlang/swift", "https://github.com/apple/swift"}


def main(plist, eco_path, out):
    os.makedirs(out, exist_ok=True)
    commit = subprocess.run(["git", "-C", plist, "log", "-1", "--format=%H %cI"],
                            capture_output=True, text=True).stdout.strip()
    urls = json.load(open(os.path.join(plist, "packages.json")))
    deny = {canonical_url(d["package_url"])[0] for d in json.load(open(os.path.join(plist, "denylist.json")))}
    eco = {}
    eco_n = 0
    for line in open(eco_path):
        e = json.loads(line)
        eco_n += 1
        c, _ = canonical_url(e.get("repository_url") or "")
        if not c and e.get("name", "").startswith("github.com/"):
            c, _ = canonical_url("https://" + e["name"])
        if c:
            eco.setdefault(c, e)
    units = {}
    notes = Counter()
    dup_in_list = 0
    for u in urls:
        c, note = canonical_url(u)
        notes[note if c else "invalid:" + note] += 1
        if not c:
            continue
        if c in units:
            dup_in_list += 1
            continue
        units[c] = u
    rows = []
    for c, raw in units.items():
        e = eco.get(c) or {}
        rm = e.get("repo_metadata") or {}
        kw = e.get("keywords_array") or rm.get("topics") or []
        desc = (e.get("description") or "").replace("\n", " ")
        dom, rid = label((), kw, desc, c)
        last = (e.get("latest_release_published_at") or "")[:10]
        excl = []
        if c in deny:
            excl.append("E9deny")
        if last and last < STABILITY_DATE:
            excl.append("E5")
        if e6_match(c) or e6_match(desc):
            excl.append("E6")
        if c in LANG_IMPL:
            excl.append("E11")
        name = c.rstrip("/").split("/")[-1]
        rows.append({
            "unit_key": c, "frame_source": "swiftpackageindex", "url_raw": raw,
            "package": name, "host": c.split("/")[2], "owner": c.split("/")[3],
            "eco_found": int(bool(e)),
            "dependent_packages": e.get("dependent_packages_count") or 0,
            "dependent_repos": e.get("dependent_repos_count") or 0,
            "stars": rm.get("stargazers_count", ""), "forks": rm.get("forks_count", ""),
            "fork_flag": rm.get("fork", ""), "archived": rm.get("archived", ""),
            "template": rm.get("template", ""), "gh_language": rm.get("language", ""),
            "owner_kind": rm.get("owner_kind", ""),
            "committers": rm.get("total_committers", ""), "commits": rm.get("total_commits", ""),
            "repo_size_kb": rm.get("size", ""), "repo_created": (rm.get("created_at") or "")[:10],
            "pushed_at": (rm.get("pushed_at") or "")[:10],
            "first_release": (e.get("first_release_published_at") or "")[:10],
            "last_release": last, "versions_count": e.get("versions_count", ""),
            "keywords": ";".join(kw[:30]), "domain_prov": dom, "domain_rule": rid,
            "excluded": ";".join(excl), "eligible_pre": int(not excl),
            "description": desc[:200],
        })
    elig = [r for r in rows if r["eligible_pre"]]
    for r in elig:
        r["_pop"] = int(r["dependent_repos"] or 0)
    assign_tiers(elig, "_pop", "stars")
    for r in rows:
        r.pop("_pop", None)
        r.setdefault("tier", "")
    rows.sort(key=lambda r: r["unit_key"])
    with open(os.path.join(out, "swift-frame.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    def cnt(rs, k):
        return dict(Counter(r[k] for r in rs).most_common())

    owners = Counter(r["owner"] for r in rows)
    deps = sorted((int(r["dependent_packages"] or 0) for r in elig), reverse=True)
    k1 = max(1, len(deps) // 100)
    tb = {}
    for t in ("T1", "T2", "T3", "T4"):
        v = [int(r["dependent_repos"] or 0) for r in elig if r["tier"] == t]
        tb[t] = (min(v), max(v)) if v else None
    s = {
        "packagelist_commit": commit, "rules_version": RULES_VERSION,
        "list_entries": len(urls), "url_notes": dict(notes), "duplicates_in_list": dup_in_list,
        "units": len(rows), "denylist_entries": len(deny), "ecosystems_records": eco_n,
        "units_with_ecosystems_metadata": sum(r["eco_found"] for r in rows),
        "units_by_host": dict(Counter(r["host"] for r in rows).most_common(10)),
        "distinct_owners": len(owners), "top_owners": owners.most_common(10),
        "exclusions": dict(Counter(e for r in rows for e in r["excluded"].split(";") if e)),
        "eligible_units": len(elig), "eligible_by_tier": cnt(elig, "tier"),
        "tier_bounds_dependent_repos": tb,
        "eligible_by_domain": cnt(elig, "domain_prov"),
        "eligible_by_owner_kind": cnt(elig, "owner_kind"),
        "eligible_gh_language": dict(Counter(r["gh_language"] for r in elig).most_common(8)),
        "eligible_fork_flag": sum(1 for r in elig if r["fork_flag"] is True),
        "eligible_archived": sum(1 for r in elig if r["archived"] is True),
        "eligible_zero_dependent_packages": sum(1 for r in elig if not r["dependent_packages"]),
        "eligible_zero_dependent_repos": sum(1 for r in elig if not r["dependent_repos"]),
        "eligible_missing_first_release": sum(1 for r in elig if not r["first_release"]),
        "eligible_by_first_year": dict(sorted(Counter(r["first_release"][:4] for r in elig).items())),
        "eligible_by_last_year": dict(sorted(Counter(r["last_release"][:4] for r in elig).items())),
        "tier_by_domain": {t: cnt([r for r in elig if r["tier"] == t], "domain_prov") for t in ("T1", "T2", "T3", "T4")},
        "dependent_packages_share_top1pct": round(sum(deps[:k1]) / (sum(deps) or 1), 3),
        "domain_rule_kind": dict(Counter(r["domain_rule"].split(":")[0] for r in elig)),
    }
    json.dump(s, open(os.path.join(out, "swift-summary.json"), "w"), indent=1)
    print(json.dumps(s, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
