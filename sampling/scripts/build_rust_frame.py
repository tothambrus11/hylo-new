"""Build the Rust registry frame from the crates.io database dump.

Usage:
  python3 -I build_rust_frame.py <dump-dir> <out-dir>

<dump-dir> is the extracted dump directory (contains data/ and metadata.json),
from https://static.crates.io/db-dump.tar.gz. Outputs in <out-dir>:
  rust-crates.csv      one row per crate (package level)
  rust-frame.csv       one row per repository unit (design.md section 2), with
                       pre-exclusion flags, strata and covariates
  rust-summary.json    counts used in frames/rust.md
No personal data is read: users.csv and oauth tables are never opened; crate
owners are reduced to "has a GitHub-team owner" and the team's organisation name.
"""
import csv
import json
import os
import sys
from collections import defaultdict, Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import canonical_url, is_code_host, e6_match, assign_tiers, E6_VERSION  # noqa: E402
from domain_rules import label, RULES_VERSION  # noqa: E402

csv.field_size_limit(1 << 31)

STABILITY_DATE = "2015-05-15"   # Rust 1.0, rule E5
LANG_IMPL = {"https://github.com/rust-lang/rust"}  # rule E11


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        yield from csv.DictReader(f)


def main(dump, out):
    d = os.path.join(dump, "data")
    meta = json.load(open(os.path.join(dump, "metadata.json")))
    os.makedirs(out, exist_ok=True)

    crates = {}
    for r in rows(os.path.join(d, "crates.csv")):
        crates[r["id"]] = {
            "crate_id": r["id"], "name": r["name"], "created_at": r["created_at"][:10],
            "description": (r["description"] or "").replace("\n", " ").strip(),
            "repository_raw": r["repository"] or "", "homepage_raw": r["homepage"] or "",
            "readme_len": len(r["readme"] or ""),
        }
    print("crates", len(crates), file=sys.stderr)

    default_version = {}
    num_versions = {}
    for r in rows(os.path.join(d, "default_versions.csv")):
        default_version[r["crate_id"]] = r["version_id"]
        num_versions[r["crate_id"]] = int(r["num_versions"] or 0)
    dv_set = set(default_version.values())

    version_crate = {}
    first_rel, last_rel = {}, {}
    nonyanked = Counter()
    dv_info = {}
    for r in rows(os.path.join(d, "versions.csv")):
        cid = r["crate_id"]
        vid = r["id"]
        version_crate[vid] = cid
        date = r["created_at"][:10]
        if cid not in first_rel or date < first_rel[cid]:
            first_rel[cid] = date
        if cid not in last_rel or date > last_rel[cid]:
            last_rel[cid] = date
        if r["yanked"] != "t":
            nonyanked[cid] += 1
        if vid in dv_set:
            dv_info[cid] = {
                "version": r["num"], "crate_size": int(r["crate_size"] or 0),
                "edition": r["edition"] or "", "rust_version": r["rust_version"] or "",
                "has_lib": r["has_lib"], "bin_names": r["bin_names"] or "",
                "license": r["license"] or "", "dv_yanked": r["yanked"],
                "dv_repository": r["repository"] or "",
            }
    print("versions", len(version_crate), file=sys.stderr)

    downloads = {r["crate_id"]: int(r["downloads"]) for r in rows(os.path.join(d, "crate_downloads.csv"))}
    recent = Counter()
    dates = set()
    for r in rows(os.path.join(d, "version_downloads.csv")):
        cid = version_crate.get(r["version_id"])
        if cid:
            recent[cid] += int(r["downloads"])
        dates.add(r["date"])
    dl_window = (min(dates), max(dates)) if dates else ("", "")

    # Reverse dependencies: distinct crates whose default version has a normal
    # (kind 0) dependency on the crate. kind: 0 normal, 1 build, 2 dev.
    dependents = defaultdict(set)
    dev_dependents = defaultdict(set)
    for r in rows(os.path.join(d, "dependencies.csv")):
        vid = r["version_id"]
        if vid not in dv_set:
            continue
        src = version_crate.get(vid)
        tgt = r["crate_id"]
        if src is None or src == tgt:
            continue
        if r["kind"] == "0":
            dependents[tgt].add(src)
        else:
            dev_dependents[tgt].add(src)

    cats = {r["id"]: r["slug"] for r in rows(os.path.join(d, "categories.csv"))}
    crate_cats = defaultdict(set)
    for r in rows(os.path.join(d, "crates_categories.csv")):
        crate_cats[r["crate_id"]].add(cats.get(r["category_id"], ""))
    kws = {r["id"]: r["keyword"] for r in rows(os.path.join(d, "keywords.csv"))}
    crate_kws = defaultdict(set)
    for r in rows(os.path.join(d, "crates_keywords.csv")):
        crate_kws[r["crate_id"]].add(kws.get(r["keyword_id"], ""))

    teams = {r["id"]: r["login"] for r in rows(os.path.join(d, "teams.csv"))}
    team_org = defaultdict(set)
    for r in rows(os.path.join(d, "crate_owners.csv")):
        if r["owner_kind"] == "1" and r["owner_id"] in teams:
            parts = teams[r["owner_id"]].split(":")
            if len(parts) >= 2:
                team_org[r["crate_id"]].add(parts[1].lower())

    # ---- package level
    pkg_rows = []
    url_notes = Counter()
    for cid, c in crates.items():
        info = dv_info.get(cid, {})
        repo_raw = c["repository_raw"] or info.get("dv_repository", "")
        canon, note = canonical_url(repo_raw)
        url_source = "repository"
        if canon is None:
            hcanon, hnote = canonical_url(c["homepage_raw"])
            if hcanon and is_code_host(hcanon):
                canon, note, url_source = hcanon, hnote, "homepage"
            else:
                url_source = "none"
        url_notes[note if canon else ("missing" if not repo_raw.strip() else "invalid:" + note)] += 1
        dom, rid = label(crate_cats[cid], crate_kws[cid], c["description"], c["name"])
        pkg_rows.append({
            "crate_id": cid, "name": c["name"], "repo_canonical": canon or "",
            "url_source": url_source, "url_note": note,
            "repository_raw": repo_raw.strip(),
            "created_at": c["created_at"], "first_release": first_rel.get(cid, ""),
            "last_release": last_rel.get(cid, ""),
            "num_versions": num_versions.get(cid, 0), "nonyanked_versions": nonyanked[cid],
            "default_version": info.get("version", ""), "crate_size": info.get("crate_size", 0),
            "edition": info.get("edition", ""), "rust_version": info.get("rust_version", ""),
            "has_lib": info.get("has_lib", ""), "bin_names": info.get("bin_names", ""),
            "license": info.get("license", ""),
            "downloads_total": downloads.get(cid, 0), "downloads_90d": recent[cid],
            "dependents": len(dependents[cid]), "dev_dependents": len(dev_dependents[cid]),
            "categories": ";".join(sorted(x for x in crate_cats[cid] if x)),
            "keywords": ";".join(sorted(x for x in crate_kws[cid] if x)),
            "team_orgs": ";".join(sorted(team_org[cid])),
            "domain_prov": dom, "domain_rule": rid,
            "description": c["description"][:300], "readme_len": c["readme_len"],
        })
    pkg_fields = list(pkg_rows[0].keys())
    with open(os.path.join(out, "rust-crates.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=pkg_fields)
        w.writeheader()
        w.writerows(pkg_rows)

    # ---- repository units
    units = {}
    for p in pkg_rows:
        key = p["repo_canonical"] or ("crate:" + p["name"])
        u = units.get(key)
        if u is None:
            u = units[key] = {"unit_key": key,
                              "frame_source": "crates.io" if p["repo_canonical"] else "crates.io-tarball",
                              "pkgs": [], "deps_union": set()}
        u["pkgs"].append(p)
        u["deps_union"] |= dependents[p["crate_id"]]
    # Same-owner rule (design.md 1.3, ruling R4): a dependent counts only if its
    # repository owner differs (owner = host/first path segment of the canonical URL;
    # crates without a URL are their own owner).
    crate_owner = {p["crate_id"]: ("/".join(p["repo_canonical"].split("/")[:4])
                                   if p["repo_canonical"] else "crate:" + p["name"])
                   for p in pkg_rows}
    out_rows = []
    for key, u in units.items():
        ps = u["pkgs"]
        names = sorted(p["name"] for p in ps)
        own = {p["crate_id"] for p in ps}
        uowner = crate_owner[ps[0]["crate_id"]]
        dep_ext = len({d for d in u["deps_union"] - own if crate_owner.get(d) != uowner})
        dep_same_repo_excl = len(u["deps_union"] - own)
        first = min((p["first_release"] for p in ps if p["first_release"]), default="")
        last = max((p["last_release"] for p in ps if p["last_release"]), default="")
        cats_u = sorted({c for p in ps for c in p["categories"].split(";") if c})
        kws_u = sorted({k for p in ps for k in p["keywords"].split(";") if k})
        # Provisional domain of the unit: label of its most downloaded crate.
        lead = max(ps, key=lambda p: (p["downloads_90d"], p["downloads_total"], p["name"]))
        dom, rid = label(cats_u, kws_u, lead["description"], lead["name"])
        editions = Counter(p["edition"] for p in ps if p["edition"])
        all_yanked = all(p["nonyanked_versions"] == 0 for p in ps)
        size_total = sum(p["crate_size"] or 0 for p in ps)
        has_bin = any(p["bin_names"] not in ("", "{}", "[]") for p in ps)
        has_lib = any(p["has_lib"] == "t" for p in ps)
        e6 = e6_match(key, *names) or e6_match(lead["description"])
        excl = []
        if all_yanked:
            excl.append("E9")
        if size_total < 1024:
            excl.append("E4pre")
        if last and last < STABILITY_DATE:
            excl.append("E5")
        if e6:
            excl.append("E6")
        if key in LANG_IMPL:
            excl.append("E11")
        out_rows.append({
            "unit_key": key, "frame_source": u["frame_source"], "n_packages": len(ps),
            "packages": ";".join(names[:20]) + (";..." if len(names) > 20 else ""),
            "lead_package": lead["name"], "default_version": lead["default_version"],
            "host": key.split("/")[2] if key.startswith("https://") else "",
            "downloads_total": sum(p["downloads_total"] for p in ps),
            "downloads_90d": sum(p["downloads_90d"] for p in ps),
            "dependents": dep_ext, "dependents_incl_same_owner": dep_same_repo_excl,
            "first_release": first, "last_release": last,
            "crate_size_total": size_total,
            "edition_mode": editions.most_common(1)[0][0] if editions else "",
            "msrv_present": int(any(p["rust_version"] for p in ps)),
            "has_lib": int(has_lib), "has_bin": int(has_bin),
            "team_owned": int(any(p["team_orgs"] for p in ps)),
            "team_orgs": ";".join(sorted({o for p in ps for o in p["team_orgs"].split(";") if o})),
            "categories": ";".join(cats_u), "keywords": ";".join(kws_u[:30]),
            "domain_prov": dom, "domain_rule": rid,
            "excluded": ";".join(excl), "eligible_pre": int(not excl),
            "description": lead["description"][:200],
        })
    elig = [r for r in out_rows if r["eligible_pre"]]
    assign_tiers(elig, "downloads_90d", "downloads_total")
    for r in out_rows:
        r.setdefault("tier", "")
    fields = list(out_rows[0].keys())
    out_rows.sort(key=lambda r: r["unit_key"])
    with open(os.path.join(out, "rust-frame.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(out_rows)

    def cnt(rs, k):
        return dict(Counter(r[k] for r in rs).most_common())

    excl_counts = Counter(e for r in out_rows for e in r["excluded"].split(";") if e)
    pkg_per_unit = Counter(min(r["n_packages"], 10) for r in out_rows)
    summary = {
        "dump_timestamp": meta["timestamp"], "crates_io_commit": meta["crates_io_commit"],
        "rules_version": RULES_VERSION, "e6_version": E6_VERSION, "downloads_90d_window": dl_window,
        "crates": len(crates),
        "crates_with_repository_field": sum(1 for p in pkg_rows if p["repository_raw"]),
        "crates_url_source": cnt(pkg_rows, "url_source"),
        "url_notes": dict(url_notes.most_common()),
        "units": len(out_rows), "units_by_source": cnt(out_rows, "frame_source"),
        "units_by_host": dict(Counter(r["host"] for r in out_rows).most_common(15)),
        "packages_per_unit_capped10": dict(sorted(pkg_per_unit.items())),
        "largest_units": sorted(((r["n_packages"], r["unit_key"]) for r in out_rows), reverse=True)[:15],
        "exclusions": dict(excl_counts), "eligible_units": len(elig),
        "eligible_by_tier": cnt(elig, "tier"), "eligible_by_domain": cnt(elig, "domain_prov"),
        "eligible_by_source": cnt(elig, "frame_source"),
        "eligible_by_edition": cnt(elig, "edition_mode"),
        "eligible_by_first_year": dict(sorted(Counter(r["first_release"][:4] for r in elig).items())),
        "eligible_by_last_year": dict(sorted(Counter(r["last_release"][:4] for r in elig).items())),
        "eligible_libbin": cnt([{"k": "%d%d" % (r["has_lib"], r["has_bin"])} for r in elig], "k"),
        "eligible_team_owned": sum(r["team_owned"] for r in elig),
        "eligible_zero_dependents": sum(1 for r in elig if r["dependents"] == 0),
        "eligible_zero_dl90": sum(1 for r in elig if r["downloads_90d"] == 0),
        "tier_by_domain": {t: cnt([r for r in elig if r["tier"] == t], "domain_prov") for t in ("T1", "T2", "T3", "T4")},
        "domain_rule_kind": dict(Counter(r["domain_rule"].split(":")[0] for r in elig)),
        "dependents_share_top1pct": None,
    }
    deps_sorted = sorted((r["dependents"] for r in elig), reverse=True)
    tot = sum(deps_sorted) or 1
    k1 = max(1, len(deps_sorted) // 100)
    summary["dependents_share_top1pct"] = round(sum(deps_sorted[:k1]) / tot, 3)
    summary["dependents_share_top100"] = round(sum(deps_sorted[:100]) / tot, 3)
    dl = sorted((r["downloads_90d"] for r in elig), reverse=True)
    summary["dl90_share_top1pct"] = round(sum(dl[:k1]) / (sum(dl) or 1), 3)
    tier_bounds = {}
    for t in ("T1", "T2", "T3", "T4"):
        v = [r["downloads_90d"] for r in elig if r["tier"] == t]
        tier_bounds[t] = (min(v), max(v)) if v else None
    summary["tier_dl90_bounds"] = tier_bounds
    json.dump(summary, open(os.path.join(out, "rust-summary.json"), "w"), indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
