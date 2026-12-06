#!/usr/bin/env python3
"""Host-level, popularity-free sample of GitHub repositories by creation event.

Frame: distinct repo names with a CreateEvent(ref_type=repository) in GH Archive
(ClickHouse playground table `github_events`), creation years 2011-2025.
GH Archive stopped carrying repository-creation events in October 2025 (see
frames/host-level.md), so later creations are not in this frame.

Design: for each year, a deterministic hash subsample
  cityHash64(concat(SEED, repo_name)) % MOD = 0
is taken (an equal-probability Bernoulli-like draw, reproducible from SEED), then
the first N names in hash order are kept. Each kept name is resolved with the
ecosyste.ms repos lookup (current language, stars, forks, size, dates, owner,
license, topics, fork flag). Not-found means deleted, renamed, private or not
yet indexed by ecosyste.ms; that share is reported, not hidden.

Inclusion probability of a repo created in year y: N / U_y where U_y is the number
of distinct created names in year y (reported in the output header).

Usage: python3 -I sample_created.py SEED MOD N YEAR [YEAR ...] > out.tsv
Rate: one ecosyste.ms request per 0.8 s (anonymous limit is 5000/hour per IP and
is shared with everyone on this machine).
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clickhouse import query  # noqa: E402

UA = {"User-Agent": "research-sampling-client/0.1"}


def eco_lookup(full_name, host="github.com"):
    url = "https://repos.ecosyste.ms/api/v1/repositories/lookup?url=" + urllib.parse.quote(f"https://{host}/{full_name}", safe="")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return {"_status": e.code}
    except Exception as e:
        return {"_status": str(e)[:40]}


def owner_kind(meta):
    o = meta.get("owner_record") or {}
    return o.get("kind", "")


COLS = ["seed", "year", "draw_order", "repo", "inclusion_prob", "status", "language", "stars", "forks",
        "size_kb", "created_at", "pushed_at", "fork", "archived", "license", "topics", "latest_commit_sha"]


def main():
    seed, mod, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    years = [int(y) for y in sys.argv[4:]]
    print("\t".join(COLS))
    for y in years:
        base = (f"FROM github_events WHERE event_type='CreateEvent' AND ref_type='repository' "
                f"AND created_at >= '{y}-01-01' AND created_at < '{y + 1}-01-01'")
        total = query(f"SELECT uniq(repo_name) {base} FORMAT TSV").strip()
        names = query(f"SELECT DISTINCT repo_name {base} AND cityHash64(concat('{seed}', repo_name)) % {mod} = 0 "
                      f"ORDER BY cityHash64(concat('{seed}', repo_name)) LIMIT {n} FORMAT TSV").split()
        print(f"# year={y} distinct_created_names~{total} (uniq, approx.) drawn={len(names)}", file=sys.stderr)
        for i, name in enumerate(names, 1):
            m = eco_lookup(name)
            time.sleep(0.8)
            st = "ok" if "full_name" in m else f"notfound:{m.get('_status')}"
            vals = [seed, str(y), str(i), name, f"{len(names) / float(total):.3e}" if total else "", st,
                    str(m.get("language") or ""), str(m.get("stargazers_count", "")), str(m.get("forks_count", "")),
                    str(m.get("size", "")), str(m.get("created_at", "")), str(m.get("pushed_at", "")),
                    str(m.get("fork", "")), str(m.get("archived", "")), str(m.get("license") or ""),
                    ",".join(m.get("topics") or [])[:100], str(m.get("latest_commit_sha") or "")]
            print("\t".join(v.replace("\t", " ") for v in vals), flush=True)


if __name__ == "__main__":
    main()
