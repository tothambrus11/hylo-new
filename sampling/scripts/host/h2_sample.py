#!/usr/bin/env python3
"""H2: popularity-free host-level sample of GitHub repositories created
2022-07-19 .. 2025-09-30, from GH Archive repository-creation events
(design.md ruling R2; main-study/sampling-plan.md 4.1). H1 (the 2022 `repos`
snapshot) ends at created_at 2022-07-18; GH Archive has no creation events after
2025-09 (frames/host-level.md 2.2).

Stage 1 (ClickHouse `github_events`, per creation period p):
  names with CreateEvent(ref_type=repository) in p whose
  hex(SHA256(SEED || '|h2|' || repo_name)) starts with '000' (a 1/4096 Bernoulli
  subsample, reproducible); U_p = approximate distinct created names in p.
Stage 2 (local): order the subsample by common.prn(SEED, "h2", canonical_url) and keep
  the first NPER names. Inclusion probability of a created name: NPER / U_p.
Stage 3 (resolution, per name): ecosyste.ms lookup (language label, fork, stars,
  dates, latest commit); if ecosyste.ms does not have it: git ls-remote (exists?) and,
  if it exists, a depth-1 blob-less tree listing with source-file counts per language
  (no file contents). Language: ecosyste.ms label if present, else the language with
  most source files among cpp/c/rust/swift/julia/other (C++ headers .hpp etc. count
  as cpp; .h counts as c unless C++ files outnumber C files).

Usage: python3 -I h2_sample.py SEED NPER OUT_TSV [WORKERS] [RESUME_TSV]
RESUME_TSV: an earlier (partial) output; names resolved there are not resolved again.
Rate: ecosyste.ms at most ~1 request/s overall (anonymous limit 5,000/hour, shared).
"""
import concurrent.futures as cf
import csv
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from common import prn, canonical_url  # noqa: E402
from clickhouse import query  # noqa: E402

PERIODS = [("2022H2", "2022-07-19", "2023-01-01"), ("2023", "2023-01-01", "2024-01-01"),
           ("2024", "2024-01-01", "2025-01-01"), ("2025Q1-3", "2025-01-01", "2025-10-01")]
UA = {"User-Agent": "research-sampling-client/0.1"}
EXT = {"cpp": (".cc", ".cpp", ".cxx", ".c++", ".hpp", ".hh", ".hxx", ".ipp", ".tpp", ".cppm", ".ixx"),
       "c": (".c",), "h": (".h",), "rust": (".rs",), "swift": (".swift",), "julia": (".jl",),
       "other": (".py", ".go", ".java", ".kt", ".js", ".ts", ".tsx", ".jsx", ".rb", ".php", ".cs", ".m", ".mm",
                 ".dart", ".scala", ".lua", ".r", ".vue", ".html", ".ipynb", ".sh")}
LABEL = {"C++": "cpp", "C": "c", "Rust": "rust", "Swift": "swift", "Julia": "julia", "Cuda": "cpp",
         "Objective-C++": "cpp"}
_lock = threading.Lock()
_last = [0.0]


def eco(name):
    with _lock:
        wait = 1.0 - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
    url = "https://repos.ecosyste.ms/api/v1/repositories/lookup?url=" + urllib.parse.quote(
        f"https://github.com/{name}", safe="")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return {"_status": e.code}
    except Exception as e:
        return {"_status": str(e)[:40]}


def census(name, work):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="/bin/true", GIT_LFS_SKIP_SMUDGE="1")
    url = f"https://github.com/{name}"
    try:
        r = subprocess.run(["git", "ls-remote", url, "HEAD"], capture_output=True, text=True, timeout=60, env=env)
    except subprocess.TimeoutExpired:
        return "timeout", "", {}
    if r.returncode != 0:
        return "gone", "", {}
    if not r.stdout.strip():
        return "empty", "", {}
    head = r.stdout.split()[0]
    d = os.path.join(work, name.replace("/", "__"))
    shutil.rmtree(d, ignore_errors=True)
    try:
        c = subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout", url, d],
                           capture_output=True, text=True, timeout=300, env=env)
        files = subprocess.run(["git", "ls-tree", "-r", "--name-only", "HEAD"], cwd=d, capture_output=True,
                               text=True, timeout=120).stdout.splitlines() if c.returncode == 0 else []
    except subprocess.TimeoutExpired:
        files = []
    shutil.rmtree(d, ignore_errors=True)
    cnt = {k: 0 for k in EXT}
    for f in files:
        fl = f.lower()
        for k, ex in EXT.items():
            if fl.endswith(ex):
                cnt[k] += 1
                break
    return "exists", head, cnt


def lang_from_census(cnt):
    if not cnt:
        return ""
    c = dict(cnt)
    if c["cpp"] > c["c"]:
        c["cpp"] += c.pop("h")
    else:
        c["c"] += c.pop("h")
    best = max(c, key=c.get)
    return best if c[best] > 0 else ""


def resolve(item, work):
    period, name = item
    m = eco(name)
    if "full_name" in m:
        lab = m.get("language") or ""
        lang = LABEL.get(lab, "other" if lab else "")
        rec = dict(status="eco", language=lang, label=lab, fork=m.get("fork"), stars=m.get("stargazers_count"),
                   created=m.get("created_at"), pushed=m.get("pushed_at"), head=m.get("latest_commit_sha") or "",
                   census="")
        if not lab:  # no label: look at the tree
            st, head, cnt = census(name, work)
            rec.update(status="eco+" + st, language=lang_from_census(cnt), head=head or rec["head"],
                       census=";".join(f"{k}={v}" for k, v in cnt.items()))
        return period, name, rec
    st, head, cnt = census(name, work)
    return period, name, dict(status="noeco:" + st, language=lang_from_census(cnt), label="", fork="", stars="",
                              created="", pushed="", head=head, census=";".join(f"{k}={v}" for k, v in cnt.items()))


def main():
    seed, nper, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    workers = int(sys.argv[4]) if len(sys.argv) > 4 else 4
    work = out + ".work"
    os.makedirs(work, exist_ok=True)
    items, meta = [], []
    for pname, a, b in PERIODS:
        base = (f"FROM github_events WHERE event_type='CreateEvent' AND ref_type='repository' "
                f"AND created_at >= '{a}' AND created_at < '{b}'")
        U = query(f"SELECT uniq(repo_name) {base} FORMAT TSV").strip()
        names = query(f"SELECT DISTINCT repo_name {base} AND startsWith(hex(SHA256(concat('{seed}|h2|', repo_name))), '000') "
                      f"FORMAT TSV").split()
        names = [n for n in names if canonical_url("https://github.com/" + n)[0]]
        names.sort(key=lambda n: prn(seed, "h2", canonical_url("https://github.com/" + n)[0]))
        meta.append((pname, U, len(names)))
        print(f"# period {pname}: U~{U} subsample={len(names)} kept={min(nper, len(names))}", file=sys.stderr, flush=True)
        items += [(pname, n) for n in names[:nper]]
    done = {}
    if len(sys.argv) > 5 and os.path.exists(sys.argv[5]):
        for r in csv.DictReader(open(sys.argv[5]), delimiter="\t"):
            done[r["repo"]] = dict(status=r["status"], language=r["language"], label=r["label"], fork=r["fork"],
                                   stars=r["stars"], created=r["created"], pushed=r["pushed"], head=r["head"],
                                   census=r["census"])
    Umap = {p: int(U) for p, U, _ in meta}
    nmap = {p: min(nper, k) for p, _, k in meta}
    with open(out, "w") as fh:
        fh.write("period\tU_p\tn_p\tpi_name\trepo\tunit_key\tprn_h2\tstatus\tlanguage\tlabel\tfork\tstars\tcreated\tpushed\thead\tcensus\n")
        with cf.ThreadPoolExecutor(workers) as ex:
            def run(it):
                return (it[0], it[1], done[it[1]]) if it[1] in done else resolve(it, work)
            for period, name, r in ex.map(run, items):
                cu = canonical_url("https://github.com/" + name)[0]
                fh.write("\t".join(str(x) for x in [period, Umap[period], nmap[period], f"{nmap[period] / Umap[period]:.4e}",
                                                    name, cu, f"{prn(seed, 'h2', cu):.12f}", r["status"], r["language"],
                                                    r["label"], r["fork"], r["stars"], r["created"], r["pushed"], r["head"],
                                                    r["census"]]) + "\n")
                fh.flush()
    shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
