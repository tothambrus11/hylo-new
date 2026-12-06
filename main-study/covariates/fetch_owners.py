#!/usr/bin/env python3
"""Fetch repos.ecosyste.ms owner records for the owners of all units (group 3).

Owner records can name a person, so they are stored only under
/home/user/research-work/covariates-private/owners/. Sequential, 1 request/s;
on HTTP 429 wait 60 s and retry at most 3 times, then record the owner as failed.
"""
import csv, json, os, sys, time, urllib.request, urllib.error

UNITS = "/home/user/research/main-study/units-final.csv"
OUT = "/home/user/research-work/covariates-private/owners"
HOSTS = {"github.com": "GitHub", "gitlab.com": "GitLab.com", "codeberg.org": "codeberg.org"}


def owners():
    s = set()
    for u in csv.DictReader(open(UNITS)):
        k = u["unit_key"]
        if not k.startswith("http"):
            continue
        p = k.split("/")
        if p[2] in HOSTS:
            s.add((p[2], p[3].lower()))
    return sorted(s)


def main():
    os.makedirs(OUT, exist_ok=True)
    for host, own in owners():
        fn = os.path.join(OUT, "%s__%s.json" % (host, own))
        if os.path.exists(fn):
            continue
        url = "https://repos.ecosyste.ms/api/v1/hosts/%s/owners/%s" % (HOSTS[host], own)
        rec = None
        for attempt in range(4):
            try:
                with urllib.request.urlopen(urllib.request.Request(
                        url, headers={"User-Agent": "covariate-collector/1.0"}), timeout=60) as r:
                    rec = {"status": 200, "record": json.load(r)}
                break
            except urllib.error.HTTPError as e:
                if e.code == 429 and attempt < 3:
                    time.sleep(60); continue
                rec = {"status": e.code}
                break
            except Exception as e:  # noqa
                rec = {"status": "error:" + type(e).__name__}
                break
        json.dump(rec, open(fn, "w"))
        time.sleep(1)


if __name__ == "__main__":
    main()
