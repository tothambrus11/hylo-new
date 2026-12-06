#!/usr/bin/env python3
"""Rust pilot run following pilot/run-protocol.md (decisions D-012, D-014).

For every row of pilot/units.csv with language rust:
  1. checkout at the pinned commit (or download + SHA-256 check + unpack a registry tarball)
     into /home/user/research-work/pilot-units/rust/<slug>/ (no submodules);
  2. eligibility E12, E7 (lines of vendored/generated files excluded, using the codebook's
     context rules on the shared lexical front end's file facts), E4 (>= 300 lines), E3
     (Jaccard >= 0.8 of normalised file-content hashes against earlier units in draw order);
     E1 not tested;
  3. P0-P3 on eligible units, F on eligible units with phase2_candidate = 1, facts only
     (`analyze --facts-dir`), stored as <out>/<slug>/<LEVEL>/{facts.jsonl.gz,run.json,build.log};
  4. every stored facts file is validated against analyzers/common/ir.schema.json;
  5. pilot/runs/rust/units-status.csv.

Usage: run_pilot_protocol.py [--only SLUG ...] [--resume] [--levels P0 P1 P2 P3 F]
"""
import argparse
import csv
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
COMMON = os.path.join(ROOT, "analyzers", "common")
UNITS_CSV = os.path.join(ROOT, "pilot", "units.csv")
UNITS_DIR = "/home/user/research-work/pilot-units/rust"
OUT_DIR = "/home/user/research-work/pilot-runs/rust"
STATUS_CSV = os.path.join(ROOT, "pilot", "runs", "rust", "units-status.csv")
LEVELS = ["P0", "P1", "P2", "P3", "F"]

sys.path.insert(0, COMMON)
from engine import context as ctxrules  # noqa: E402  (the codebook's context rules, shared engine)
from engine.common import Res  # noqa: E402


def slug_of(row):
    url = row["repository_url"]
    if url:
        parts = url.rstrip("/").split("/")
        return "%s__%s" % (parts[-2], parts[-1])
    return "crate__" + row["unit_key"].split(":", 1)[1]


def sh(cmd, cwd=None, timeout=600):
    env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1", GIT_TERMINAL_PROMPT="0")
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)


def git_head(d):
    r = sh(["git", "-C", d, "rev-parse", "HEAD"])
    return r.stdout.strip() if r.returncode == 0 else None


def checkout(row, slug):
    d = os.path.join(UNITS_DIR, slug)
    if row["repository_url"]:
        sha = row["head_sha"]
        if os.path.isdir(os.path.join(d, ".git")) and git_head(d) == sha:
            return "OK", d, "existing checkout at pinned commit"
        shutil.rmtree(d, ignore_errors=True)
        try:
            r = sh(["git", "clone", "--depth", "1", "--no-recurse-submodules", row["repository_url"], d], timeout=900)
            if r.returncode != 0:
                return "NR-clone", None, r.stderr.strip()[-300:]
            if git_head(d) != sha:
                r1 = sh(["git", "-C", d, "fetch", "--depth", "1", "origin", sha], timeout=900)
                r2 = sh(["git", "-C", d, "checkout", "--detach", "-q", sha])
                if r1.returncode != 0 or r2.returncode != 0 or git_head(d) != sha:
                    return "NR-clone", None, "pinned commit not reachable: " + (r1.stderr or r2.stderr).strip()[-200:]
        except subprocess.TimeoutExpired:
            return "NR-clone", None, "clone timed out"
        return "OK", d, "git clone --depth 1 (HEAD verified)"
    # registry tarball: x_tarball_pin = name@version;sha256=<hex>; URL in url_check
    m = re.match(r"([^@]+)@([^;]+);sha256=([0-9a-f]{64})", row["x_tarball_pin"])
    url = row["url_check"].split(";", 1)[1] if ";" in row["url_check"] else None
    if not m or not url:
        return "NR-clone", None, "no tarball pin"
    name, ver, want = m.groups()
    marker = os.path.join(d, ".rsfacts-tarball-sha256")
    if os.path.exists(marker) and open(marker).read().strip() == want:
        return "OK", d, "existing unpacked tarball (SHA-256 verified)"
    shutil.rmtree(d, ignore_errors=True)
    tmp = tempfile.mkdtemp(dir=os.path.dirname(UNITS_DIR))
    try:
        p = os.path.join(tmp, "x.crate")
        req = urllib.request.Request(url, headers={"User-Agent": "research-pilot-analyzer"})
        with urllib.request.urlopen(req, timeout=300) as resp, open(p, "wb") as f:
            shutil.copyfileobj(resp, f)
        got = hashlib.sha256(open(p, "rb").read()).hexdigest()
        if got != want:
            return "NR-clone", None, "SHA-256 mismatch %s" % got
        with tarfile.open(p) as t:
            t.extractall(os.path.join(tmp, "x"), filter="data")
        top = os.path.join(tmp, "x", "%s-%s" % (name, ver))
        shutil.move(top, d)
        with open(marker, "w") as f:
            f.write(want)
        return "OK", d, "static.crates.io tarball, SHA-256 verified"
    except Exception as e:
        return "NR-clone", None, "%s: %s" % (type(e).__name__, str(e)[:200])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def norm_hashes(d, files):
    hs = set()
    for p in files:
        try:
            b = open(os.path.join(d, p), "rb").read()
        except OSError:
            continue
        hs.add(hashlib.sha1(re.sub(rb"\s+", b" ", b).strip()).hexdigest())
    return hs


def eligibility(d, earlier):
    sys.path.insert(0, HERE)
    from frontend.files import rust_files
    files = rust_files(d)
    info = {"files": len(files), "lines": 0, "vendored_share": 0.0, "generated_share": 0.0}
    if not files:
        return "INEL-E12", info, set()
    with tempfile.NamedTemporaryFile(suffix=".jsonl", delete=False) as tf:
        fp = tf.name
    subprocess.run([sys.executable, "-m", "p0", "--language", "rust", "--repo", d, "--out", fp], cwd=COMMON,
                   capture_output=True, text=True)
    ffacts = {}
    for line in open(fp):
        if '"fact": "file"' in line:
            o = json.loads(line)
            ffacts[o["path"]] = o
    os.remove(fp)
    tot = ven = gen = 0
    for p in files:
        try:
            n = sum(1 for _ in open(os.path.join(d, p), "rb"))
        except OSError:
            n = 0
        tot += n
        ff = ffacts.get(p, {"path": p, "head_comments": []})
        v = ctxrules.vendored(p, ff, set(), Res("P0"))
        g = ctxrules.generated(p, ff, set(), Res("P0"))
        ven += n if v else 0
        gen += n if (g and not v) else 0
    info.update(lines=tot, vendored_share=round(ven / tot, 4) if tot else 0.0,
                generated_share=round(gen / tot, 4) if tot else 0.0, lines_after_e7=tot - ven - gen)
    hs = norm_hashes(d, files)
    if tot - ven - gen < 300:
        return "INEL-E4", info, hs
    for other, ohs in earlier:
        if hs and ohs and len(hs & ohs) / len(hs | ohs) >= 0.8:
            info["duplicate_of"] = other
            return "INEL-E3", info, hs
    return "OK", info, hs


def validate_facts(gz):
    with tempfile.NamedTemporaryFile(suffix=".jsonl", delete=False) as tf:
        with gzip.open(gz, "rb") as fi:
            shutil.copyfileobj(fi, tf)
        p = tf.name
    r = subprocess.run([sys.executable, "-m", "engine.validate_ir", p], cwd=COMMON, capture_output=True, text=True)
    os.remove(p)
    m = re.search(r"(\d+) facts, (\d+) invalid", r.stdout + r.stderr)
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def run_level(row, slug, d, L):
    od = os.path.join(OUT_DIR, slug, L)
    os.makedirs(od, exist_ok=True)
    commit = row["head_sha"] or ("sha256:" + row["x_tarball_pin"].split("sha256=")[-1])
    cmd = [os.path.join(HERE, "analyze"), "--level", L, "--repo", d, "--facts-dir", od, "--run-meta",
           os.path.join(od, "run.json"), "--repo-id", row["unit_key"], "--commit", commit, "--jobs", "2"]
    subprocess.run(cmd, capture_output=True, text=True)
    meta = json.load(open(os.path.join(od, "run.json"))) if os.path.exists(os.path.join(od, "run.json")) else {}
    for fn in ("facts.jsonl.gz", "partial-facts.jsonl.gz"):
        p = os.path.join(od, fn)
        if os.path.exists(p):
            n, bad = validate_facts(p)
            meta.setdefault("ir_validation", {})[fn] = {"facts": n, "invalid": bad}
    with open(os.path.join(od, "run.json"), "w") as f:
        json.dump(meta, f, indent=1)
    return meta


def level_cols(L, meta, attempted):
    b = meta.get("build") or {}
    if not attempted:
        return {L + "_attempted": 0}
    if L in ("P3", "F"):
        outcome = b.get("outcome", "other")
    else:
        outcome = "ok" if meta.get("facts_file") else "failed"
    v = (meta.get("ir_validation") or {})
    inval = sum((x.get("invalid") or 0) for x in v.values()) if v else None
    return {L + "_attempted": 1, L + "_outcome": outcome,
            L + "_first_error": (b.get("first_error") or "").replace("\n", " ")[:300],
            L + "_wall_s": meta.get("wall_seconds"), L + "_cpu_s": meta.get("cpu_seconds"),
            L + "_peak_mb": meta.get("peak_memory_mb"), L + "_files_seen": meta.get("files_seen"),
            L + "_files_analysed": meta.get("files_analysed"), L + "_files_failed": meta.get("files_failed"),
            L + "_candidate_sites": meta.get("candidate_facts"),
            L + "_facts_file": meta.get("facts_file") or meta.get("partial_facts_file") or "",
            L + "_facts_invalid": inval}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--resume", action="store_true", help="skip levels whose run.json exists")
    ap.add_argument("--levels", nargs="*", default=LEVELS)
    a = ap.parse_args()
    rows = [r for r in csv.DictReader(open(UNITS_CSV)) if r["language"] == "rust"]
    os.makedirs(UNITS_DIR, exist_ok=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    state_p = os.path.join(OUT_DIR, "_status.json")
    state = json.load(open(state_p)) if os.path.exists(state_p) else {}
    earlier = []
    for row in rows:
        slug = slug_of(row)
        if a.only and slug not in a.only:
            # keep earlier units' hashes for E3
            d = os.path.join(UNITS_DIR, slug)
            if state.get(slug, {}).get("checkout") == "OK" and os.path.isdir(d):
                sys.path.insert(0, HERE)
                from frontend.files import rust_files
                earlier.append((slug, norm_hashes(d, rust_files(d))))
            continue
        st = state.get(slug, {})
        print("==", slug, flush=True)
        co, d, note = checkout(row, slug)
        st.update(unit_key=row["unit_key"], slug=slug, checkout=co, checkout_note=note,
                  pinned=row["head_sha"] or row["x_tarball_pin"], frame_domain=row["frame_domain"],
                  phase2=row["phase2_candidate"])
        if co == "OK":
            el, info, hs = eligibility(d, earlier)
            earlier.append((slug, hs))
            st.update(eligibility=el, **{k: v for k, v in info.items()})
        else:
            st["eligibility"] = "not assessed (no checkout)"
        st.setdefault("levels", {})
        if co == "OK" and st["eligibility"] == "OK":
            for L in a.levels:
                if L == "F" and row["phase2_candidate"] != "1":
                    continue
                if a.resume and os.path.exists(os.path.join(OUT_DIR, slug, L, "run.json")) and L in st["levels"]:
                    continue
                print("   ", L, flush=True)
                st["levels"][L] = level_cols(L, run_level(row, slug, d, L), True)
        state[slug] = st
        with open(state_p, "w") as f:
            json.dump(state, f, indent=1)
    write_status(rows, state)


def write_status(rows, state):
    os.makedirs(os.path.dirname(STATUS_CSV), exist_ok=True)
    base = ["unit_key", "slug", "frame_domain", "phase2_candidate", "checkout_outcome", "checkout_note",
            "pinned_commit", "rust_lines", "rust_files", "vendored_share", "generated_share", "lines_after_e7",
            "eligibility", "eligibility_note", "e1_forks"]
    per = ["attempted", "outcome", "first_error", "wall_s", "cpu_s", "peak_mb", "files_seen", "files_analysed",
           "files_failed", "candidate_sites", "facts_file", "facts_invalid"]
    cols = base + ["%s_%s" % (L, c) for L in LEVELS for c in per]
    with open(STATUS_CSV, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for row in rows:
            st = state.get(slug_of(row), {})
            rec = {"unit_key": row["unit_key"], "slug": slug_of(row), "frame_domain": row["frame_domain"],
                   "phase2_candidate": row["phase2_candidate"], "checkout_outcome": st.get("checkout", ""),
                   "checkout_note": st.get("checkout_note", ""), "pinned_commit": st.get("pinned", ""),
                   "rust_lines": st.get("lines", ""), "rust_files": st.get("files", ""),
                   "vendored_share": st.get("vendored_share", ""), "generated_share": st.get("generated_share", ""),
                   "lines_after_e7": st.get("lines_after_e7", ""), "eligibility": st.get("eligibility", ""),
                   "eligibility_note": ("duplicate of " + st["duplicate_of"]) if st.get("duplicate_of") else "",
                   "e1_forks": "not tested"}
            for L in LEVELS:
                lc = (st.get("levels") or {}).get(L) or {L + "_attempted": 0}
                for c in per:
                    rec["%s_%s" % (L, c)] = lc.get("%s_%s" % (L, c), "")
            w.writerow(rec)


if __name__ == "__main__":
    main()
