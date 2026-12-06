#!/usr/bin/env python3
"""Covariate group 4 (age and activity) and the main-contributor sets for 9.1.

For every unit, in the order of a seeded permutation (seed COV-2026-12-06,
key = sha256(seed + "|" + unit_key)), make a history-only bare clone
(`git clone --bare --filter=tree:0`), abort on > 300 s or > 300 MB, extract
figures, delete the clone.

Public output (repository level): HIST_OUT csv with
  unit_key, hist_status, pin_date, first_commit_date, commits_3y, authors_3y,
  main_contributors_n, main_share
Private output (person level, only under /home/user/research-work/covariates-private/):
  main-contributors.jsonl  (names, e-mails, GitHub handles from noreply addresses)

Rules (fixed before running):
- pin_date: committer date of the pinned commit (UTC date).
- first_commit_date: earliest author date among root commits reachable from the pin.
- window: commits reachable from the pin with committer date in (pin - 1095 days, pin].
  Merge commits excluded (--no-merges). All files count.
- author identity: lower-cased e-mail; e-mails that share an identical normalised
  author name (lower case, accents stripped, non-letters collapsed) are merged;
  GitHub noreply addresses carry the handle.
- main contributors: identities sorted by window commits (desc, ties by identity
  string), smallest prefix whose commits reach >= 50% of window commits, capped at 5.
"""
import csv, hashlib, json, os, re, shutil, subprocess, sys, time, unicodedata
from datetime import datetime, timedelta, timezone

ROOT = "/home/user/research"
UNITS = os.path.join(ROOT, "main-study/units-final.csv")
WORK = "/home/user/research-work/covariates-work/hist"
PRIV = "/home/user/research-work/covariates-private"
HIST_OUT = "/home/user/research-work/covariates-work/history.csv"
SEED = "COV-2026-12-06"
MAX_S, MAX_BYTES = 300, 300 * 1024 * 1024


def perm_order(units):
    return sorted(units, key=lambda u: hashlib.sha256(
        (SEED + "|" + u["unit_key"]).encode()).hexdigest())


def dir_bytes(p):
    t = 0
    for dp, _, fs in os.walk(p):
        for f in fs:
            try:
                t += os.path.getsize(os.path.join(dp, f))
            except OSError:
                pass
    return t


def run_limited(cmd, dest, t0):
    p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    while p.poll() is None:
        time.sleep(1)
        if time.time() - t0 > MAX_S:
            p.kill(); p.wait(); return "timeout"
        if os.path.exists(dest) and dir_bytes(dest) > MAX_BYTES:
            p.kill(); p.wait(); return "toolarge"
    return "ok" if p.returncode == 0 else "fail"


def git(d, *a):
    return subprocess.run(["git", "-C", d] + list(a), capture_output=True,
                          text=True, errors="replace", timeout=300)


def norm_name(n):
    n = unicodedata.normalize("NFKD", n)
    n = "".join(c for c in n if not unicodedata.combining(c)).lower()
    return " ".join(re.findall(r"[a-z]+", n))


NOREPLY = re.compile(r"^(?:\d+\+)?([A-Za-z0-9-]+)@users\.noreply\.github\.com$", re.I)


def process(u):
    key, pin = u["unit_key"], u["commit"]
    if not key.startswith("http"):
        return {"hist_status": "unknown:no-repository"}, None
    dest = os.path.join(WORK, u["slug"] + ".git")
    shutil.rmtree(dest, ignore_errors=True)
    t0 = time.time()
    env_url = key + ("" if key.endswith(".git") else "")
    st = run_limited(["git", "clone", "-q", "--bare", "--filter=tree:0", env_url, dest], dest, t0)
    try:
        if st != "ok":
            return {"hist_status": "unknown:clone-" + st}, None
        if git(dest, "cat-file", "-e", pin + "^{commit}").returncode != 0:
            st = run_limited(["git", "-C", dest, "fetch", "-q", "--filter=tree:0", "origin", pin], dest, t0)
            if st != "ok" or git(dest, "cat-file", "-e", pin + "^{commit}").returncode != 0:
                return {"hist_status": "unknown:pin-missing-" + st}, None
        pin_ts = int(git(dest, "log", "-1", "--format=%ct", pin).stdout.strip())
        pin_dt = datetime.fromtimestamp(pin_ts, timezone.utc)
        roots = git(dest, "log", "--max-parents=0", "--format=%at", pin).stdout.split()
        first = min(int(x) for x in roots) if roots else None
        since = pin_ts - 1095 * 86400
        out = git(dest, "log", "--no-merges", "--format=%ct%x09%an%x09%ae", pin).stdout
        recs = []
        for line in out.splitlines():
            parts = line.split("\t")
            if len(parts) != 3:
                continue
            ct = int(parts[0])
            if since < ct <= pin_ts:
                recs.append((parts[1], parts[2].strip().lower()))
        # identities: union e-mails sharing a normalised name
        parent = {}
        def find(x):
            while parent.setdefault(x, x) != x:
                parent[x] = parent[parent[x]]; x = parent[x]
            return x
        name_rep = {}
        for n, e in recs:
            ek = "e:" + e
            find(ek)
            nn = norm_name(n)
            if nn:
                if nn in name_rep:
                    a, b = find(ek), find(name_rep[nn])
                    if a != b:
                        parent[max(a, b)] = min(a, b)
                else:
                    name_rep[nn] = ek
        counts, names, emails = {}, {}, {}
        for n, e in recs:
            r = find("e:" + e)
            counts[r] = counts.get(r, 0) + 1
            names.setdefault(r, set()).add(n)
            emails.setdefault(r, set()).add(e)
        total = len(recs)
        ranked = sorted(counts, key=lambda r: (-counts[r], r))
        main, acc = [], 0
        for r in ranked:
            if total == 0 or acc * 2 >= total or len(main) >= 5:
                break
            main.append(r); acc += counts[r]
        priv = []
        for r in main:
            hs = sorted({m.group(1).lower() for e in emails[r] for m in [NOREPLY.match(e)] if m})
            priv.append({"names": sorted(names[r]), "emails": sorted(emails[r]),
                         "handles": hs, "commits": counts[r]})
        pub = {"hist_status": "ok",
               "pin_date": pin_dt.date().isoformat(),
               "first_commit_date": datetime.fromtimestamp(first, timezone.utc).date().isoformat() if first else "unknown",
               "commits_3y": total, "authors_3y": len(counts),
               "main_contributors_n": len(main),
               "main_share": "%.3f" % (acc / total) if total else ""}
        return pub, {"unit_key": key, "main": priv, "total_3y": total}
    except Exception as ex:  # noqa
        return {"hist_status": "unknown:error"}, None
    finally:
        shutil.rmtree(dest, ignore_errors=True)


def main():
    os.makedirs(WORK, exist_ok=True); os.makedirs(PRIV, exist_ok=True)
    units = list(csv.DictReader(open(UNITS)))
    order = perm_order(units)
    shard, nshard = int(sys.argv[1]), int(sys.argv[2])
    done = set()
    if os.path.exists(HIST_OUT + ".%d" % shard):
        done = {r["unit_key"] for r in csv.DictReader(open(HIST_OUT + ".%d" % shard))}
    cols = ["perm_rank", "unit_key", "hist_status", "pin_date", "first_commit_date",
            "commits_3y", "authors_3y", "main_contributors_n", "main_share"]
    outp = HIST_OUT + ".%d" % shard
    privp = os.path.join(PRIV, "main-contributors.jsonl.%d" % shard)
    new = not os.path.exists(outp)
    with open(outp, "a", newline="") as fo, open(privp, "a") as fp:
        w = csv.DictWriter(fo, cols)
        if new:
            w.writeheader()
        for rank, u in enumerate(order, 1):
            if rank % nshard != shard or u["unit_key"] in done:
                continue
            pub, priv = process(u)
            row = {"perm_rank": rank, "unit_key": u["unit_key"]}
            row.update(pub)
            w.writerow(row); fo.flush()
            if priv:
                fp.write(json.dumps(priv) + "\n"); fp.flush()


if __name__ == "__main__":
    main()
