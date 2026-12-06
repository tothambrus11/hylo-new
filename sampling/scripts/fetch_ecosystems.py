"""Download a registry's package list from packages.ecosyste.ms (paged).

Usage:
  python3 -I fetch_ecosystems.py <registry-name> <out.jsonl> [per_page]
  python3 -I fetch_ecosystems.py --lookup <registry-name> <names.txt> <out.jsonl>
      (one package per line; used for the sampled Rust units only, because the
      full crates.io listing would be about 800 requests)

e.g. registry-name = swiftpackageindex.com, juliahub.com, crates.io.
Keeps only the fields the frames use (see FIELDS / REPO_FIELDS) and writes one
JSON object per line. Uses a generic User-Agent (ecosyste.ms rejects the default
one); no personal details are sent. Anonymous rate limit is 5000 requests/hour.
"""
import json
import sys
import time
import urllib.request

UA = "sampling-frame-builder/0.1 (academic software-ecosystem study)"
FIELDS = ["name", "description", "repository_url", "keywords_array", "namespace",
          "versions_count", "first_release_published_at",
          "latest_release_published_at", "latest_release_number",
          "dependent_packages_count", "dependent_repos_count", "downloads",
          "downloads_period", "registry_url", "status", "licenses"]
REPO_FIELDS = ["full_name", "owner", "archived", "fork", "pushed_at", "size",
               "stargazers_count", "forks_count", "language", "created_at",
               "template", "host", "topics", "default_branch", "mirror_url"]


def slim(p):
    out = {k: p.get(k) for k in FIELDS}
    rm = p.get("repo_metadata") or {}
    r = {k: rm.get(k) for k in REPO_FIELDS}
    if isinstance(r.get("host"), dict):
        r["host"] = r["host"].get("name")
    cs = rm.get("commit_stats") or {}
    r["total_commits"] = cs.get("total_commits")
    r["total_committers"] = cs.get("total_committers")
    r["dds"] = cs.get("dds")
    orec = rm.get("owner_record") or {}
    # Organisation-level fields only; no person-level data is kept.
    r["owner_kind"] = orec.get("kind")
    if orec.get("kind") == "organization":
        r["owner_org_name"] = orec.get("name")
        r["owner_org_website"] = orec.get("website")
        r["owner_org_description"] = orec.get("description")
    out["repo_metadata"] = r if rm else None
    return out


def main(registry, out_path, per_page=500):
    page = 1
    n = 0
    with open(out_path, "w") as f:
        while True:
            url = ("https://packages.ecosyste.ms/api/v1/registries/%s/packages"
                   "?per_page=%d&page=%d&sort=id&order=asc" % (registry, per_page, page))
            for attempt in range(4):
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": UA})
                    with urllib.request.urlopen(req, timeout=300) as r:
                        data = json.load(r)
                    break
                except Exception as e:  # retry transient errors
                    print("retry", page, e, file=sys.stderr)
                    time.sleep(10 * (attempt + 1))
            else:
                raise SystemExit("failed page %d" % page)
            if not data:
                break
            for p in data:
                f.write(json.dumps(slim(p)) + "\n")
            n += len(data)
            print("page", page, "total", n, file=sys.stderr)
            page += 1
            time.sleep(1)
    print(n)


def lookup(registry, names_file, out_path):
    from urllib.parse import quote
    with open(out_path, "w") as f:
        for name in [ln.strip() for ln in open(names_file) if ln.strip()]:
            url = "https://packages.ecosyste.ms/api/v1/registries/%s/packages/%s" % (
                registry, quote(name, safe=""))
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=120) as r:
                    f.write(json.dumps(slim(json.load(r))) + "\n")
            except Exception as e:
                f.write(json.dumps({"name": name, "error": str(e)[:100]}) + "\n")
            time.sleep(1)


if __name__ == "__main__":
    if sys.argv[1] == "--lookup":
        lookup(sys.argv[2], sys.argv[3], sys.argv[4])
        raise SystemExit
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 500)
