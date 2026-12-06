"""Download the F artifacts of a CI run into the pilot bulk layout and record CI job-minutes.

    python3 ci/swift/collect_pilot.py <run-id>

Writes /home/user/research-work/pilot-runs/swift/<slug>/F/{facts.jsonl.gz, run.json, build.log, env.txt}
and /home/user/research-work/pilot-runs/swift/ci-minutes.json ({slug: job minutes}).
run.json is the runner's facts-only run.json with the front end's statistics merged in.
"""
import datetime as dt
import gzip
import io
import json
import os
import shutil
import subprocess
import sys
import zipfile

REPO = "tothambrus11/hylo-new"
OUT = "/home/user/research-work/pilot-runs/swift"


def gh(path, raw=False):
    r = subprocess.run(["gh", "api", path], capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode()[:300])
    return r.stdout if raw else json.loads(r.stdout)


def ts(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def main():
    run = sys.argv[1]
    jobs = gh(f"repos/{REPO}/actions/runs/{run}/jobs?per_page=100")["jobs"]
    mins = {}
    for j in jobs:
        key = j["name"].split(" ", 1)[1] if " " in j["name"] else j["name"]
        if j.get("completed_at") and j.get("started_at"):
            mins[key] = round((ts(j["completed_at"]) - ts(j["started_at"])).total_seconds() / 60, 2)
        mins.setdefault(key + "#conclusion", j.get("conclusion"))
    json.dump({k: v for k, v in mins.items() if "#" not in k}, open(os.path.join(OUT, "ci-minutes.json"), "w"), indent=1)
    arts = gh(f"repos/{REPO}/actions/runs/{run}/artifacts?per_page=100")["artifacts"]
    for a in arts:
        slug = a["name"][len("swift-F-"):]
        d = os.path.join(OUT, slug, "F")
        os.makedirs(d, exist_ok=True)
        z = zipfile.ZipFile(io.BytesIO(gh(f"repos/{REPO}/actions/artifacts/{a['id']}/zip", raw=True)))
        names = set(z.namelist())
        if "F.facts.jsonl" in names:
            with z.open("F.facts.jsonl") as fi, gzip.open(os.path.join(d, "facts.jsonl.gz"), "wb") as fo:
                shutil.copyfileobj(fi, fo)
        meta = json.loads(z.read("F.run.json")) if "F.run.json" in names else {}
        stats = json.loads(z.read("F.facts.jsonl.stats.json")) if "F.facts.jsonl.stats.json" in names else {}
        meta.setdefault("build_outcome", stats.get("build_outcome") or "other")
        meta.setdefault("first_error", stats.get("first_error"))
        meta["ci"] = {"run_id": run, "job_minutes": mins.get(slug), "conclusion": mins.get(slug + "#conclusion"),
                      "runner_wall_seconds_incl_setup": stats.get("ci_wall_seconds")}
        if not meta.get("files_seen"):
            for k in ("files_seen", "files_analysed", "files_failed"):
                meta[k] = stats.get(k)
        json.dump(meta, open(os.path.join(d, "run.json"), "w"), indent=1)
        if "build.log.gz" in names:
            with z.open("build.log.gz") as fi, gzip.open(fi) as g, open(os.path.join(d, "build.log"), "wb") as fo:
                shutil.copyfileobj(g, fo)
        if "env.txt" in names:
            open(os.path.join(d, "env.txt"), "wb").write(z.read("env.txt"))
        print(slug, meta.get("build_outcome"), mins.get(slug))
    # jobs that produced no artifact (cancelled or timed out before upload)
    for key, m in mins.items():
        if "#" in key:
            continue
        d = os.path.join(OUT, key, "F")
        if not os.path.exists(os.path.join(d, "run.json")):
            os.makedirs(d, exist_ok=True)
            json.dump({"level": "F", "build_outcome": "timeout" if mins.get(key + "#conclusion") == "cancelled" else "other",
                       "first_error": f"CI job {mins.get(key + '#conclusion')} without artifact",
                       "ci": {"run_id": run, "job_minutes": m}}, open(os.path.join(d, "run.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
