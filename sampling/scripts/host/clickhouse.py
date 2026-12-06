#!/usr/bin/env python3
"""Minimal client for the public ClickHouse playground (play.clickhouse.com),
which hosts the `github_events` table (GH Archive, updated hourly) and a
`repos` table (GitHub repository metadata snapshot, latest created_at
2022-07; see frames/host-level.md).

Library use:  from clickhouse import query  (run scripts with python3 -I and
put this directory on sys.path explicitly).
CLI use:      python3 -I clickhouse.py "SELECT 1 FORMAT TSV"
"""
import sys
import time
import urllib.request

URL = "https://play.clickhouse.com/?user=play"
UA = {"User-Agent": "research-sampling-client/0.1"}


def query(sql, retries=4):
    data = sql.encode("utf-8")
    for attempt in range(retries):
        try:
            req = urllib.request.Request(URL, data=data, headers=UA)
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.read().decode("utf-8")
        except Exception as e:
            print("clickhouse retry:", e, file=sys.stderr)
            time.sleep(5 * (attempt + 1))
    raise RuntimeError("clickhouse query failed")


def lookup_repos(full_names, cols="full_name, language, stargazers_count, forks_count, size, created_at, pushed_at, fork, archived, license_key, topics"):
    """Return {lower(full_name): tsv_row_list} from the `repos` snapshot."""
    out = {}
    names = sorted(set(n.lower() for n in full_names))
    for i in range(0, len(names), 1500):
        chunk = names[i:i + 1500]
        lst = ",".join("'" + n.replace("\\", "").replace("'", "") + "'" for n in chunk)
        res = query(f"SELECT {cols} FROM repos WHERE lower(full_name) IN ({lst}) FORMAT TSV")
        for line in res.splitlines():
            f = line.split("\t")
            out[f[0].lower()] = f
    return out


if __name__ == "__main__":
    sys.stdout.write(query(sys.argv[1]))
