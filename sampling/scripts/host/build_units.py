#!/usr/bin/env python3
"""Assemble pilot/units.csv from the per-language pilot-sample files.

Composition per language (coordinator brief, 2026-12-06; design.md 6.3):
  cpp:   every SELECTED row of pilot-sample/cpp.csv (R 12, D 8, A 10, H 10, and the
         U units kept by the post-draw census; CHK units are all INEL-E12)
  rust, swift, julia: registry component = the first 5 SELECTED rows in PRN order
         (stratum_rank) of each tier in pilot-sample/<lang>.csv, with n_h, pi_i, w_i
         recomputed for n_h = 5 (taking the first k of a PRN-ordered walk is a simple
         random sample of size k); plus every SELECTED row of pilot-sample/<lang>-ha.csv.
Added columns:
  phase2_candidate  1/0: seeded random half per (language, frame_domain), smallest
                    common.prn(seed, language, unit_key, salt="phase2") first,
                    m = ceil(n/2). Drawn from keys only, before any build.
  phase2_pi         pi_i * m / n
  x_head_sha_at_draw  head_sha recorded by the draw; head_sha is re-checked here
                    (git ls-remote) and is the pin used from now on
  x_tarball_pin     registry-tarball units (crate:<name>): name@version and the
                    SHA-256 of the downloaded .crate; they have no commit (design.md 2.3)
  swift_needs_apple_platform, swift_platform_evidence, swift_build_platform_rule71
                    (Swift rows only; see swift_platform())
Usage: python3 -I build_units.py OUT_CSV WORKDIR
"""
import csv
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from common import prn  # noqa: E402
from draw_sample import resolve, CORE  # noqa: E402
from swift_platform_probe import APPLE  # noqa: E402

PS = os.path.join(HERE, "..", "..", "pilot-sample")
SEED = "D3-pilot-2026-12-06"
UA = {"User-Agent": "research-sampling-client/0.1"}
MAXF = 20


def rows(p):
    return list(csv.DictReader(open(p, newline="", encoding="utf-8")))


def spi_platforms(url):
    m = re.match(r"https://github.com/([^/]+)/([^/]+)$", url)
    if not m:
        return ""
    try:
        with urllib.request.urlopen(urllib.request.Request(
                f"https://swiftpackageindex.com/api/packages/{m.group(1)}/{m.group(2)}/badge?type=platforms",
                headers=UA), timeout=30) as r:
            return json.load(r).get("message", "")
    except Exception as e:
        return f"error:{str(e)[:30]}"


def swift_platform(url, work, registry):
    d = os.path.join(work, "sw")
    shutil.rmtree(d, ignore_errors=True)
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_LFS_SKIP_SMUDGE="1")
    r = subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout", url, d],
                       capture_output=True, text=True, timeout=300, env=env)
    if r.returncode != 0:
        return "unknown", "clone-failed", ""
    files = subprocess.run(["git", "ls-tree", "-r", "--name-only", "HEAD"], cwd=d, capture_output=True,
                           text=True).stdout.splitlines()
    pkg = any(p == "Package.swift" for p in files)
    xc = any(".xcodeproj/" in p or ".xcworkspace/" in p for p in files)
    sw = [p for p in files if p.endswith(".swift") and not p.endswith("Package.swift")]
    sw.sort(key=lambda p: prn(SEED, "swift", url + "/" + p, salt="swiftfile"))
    imports = set()
    for p in sw[:MAXF]:
        t = subprocess.run(["git", "show", "HEAD:" + p], cwd=d, capture_output=True, text=True, timeout=60).stdout
        imports.update(APPLE.findall(t))
    shutil.rmtree(d, ignore_errors=True)
    spi = spi_platforms(url) if registry else ""
    linux_spi = "Linux" in spi
    spi_ok = registry and spi and not spi.startswith("error") and spi != "unavailable"
    if imports or (xc and not pkg):
        need = "yes"            # Apple-only framework imported, or Xcode-only project
    elif linux_spi:
        need = "no"             # SPI's own Linux build succeeded
    elif spi_ok:
        need = "probably-yes"   # SPI built it, but not on Linux
    elif pkg and sw:
        need = "no?"            # SwiftPM package, no Apple-only import in scanned files; not built
    else:
        need = "unclear"
    rule71 = "linux" if (pkg or linux_spi or not imports) else "macos"
    ev = (f"Package.swift={pkg};xcodeproj={xc};swift_files={len(sw)};scanned={min(len(sw), MAXF)};"
          f"apple_imports={','.join(sorted(imports)) or 'none'}" + (f";spi_platforms={spi}" if registry else ""))
    return need, ev, rule71


def main():
    out, work = sys.argv[1], sys.argv[2]
    os.makedirs(work, exist_ok=True)
    units = [r for r in rows(os.path.join(PS, "cpp.csv")) if r["outcome"] == "SELECTED"]
    for lang in ("rust", "swift", "julia"):
        reg = [r for r in rows(os.path.join(PS, f"{lang}.csv")) if r["outcome"].startswith("SELECTED")]
        for t in ("T1", "T2", "T3", "T4"):
            tr = sorted((r for r in reg if r["tier"] == t), key=lambda r: int(r["stratum_rank"]))[:5]
            for r in tr:
                N = int(r["N_h"])
                r["n_h"], r["pi_i"], r["w_i"] = "5", f"{5 / N:.6g}", f"{N / 5:.6g}"
                units.append(r)
        units += [r for r in rows(os.path.join(PS, f"{lang}-ha.csv")) if r["outcome"] == "SELECTED"]
    # phase 2: seeded half per (language, frame_domain)
    groups = {}
    for r in units:
        groups.setdefault((r["language"], r["frame_domain"]), []).append(r)
    for (lang, dom), g in groups.items():
        g.sort(key=lambda r: prn(SEED, lang, r["unit_key"], salt="phase2"))
        m = math.ceil(len(g) / 2)
        for i, r in enumerate(g):
            r["phase2_candidate"] = "1" if i < m else "0"
            r["phase2_pi"] = f"{float(r['pi_i']) * m / len(g):.6g}" if r["phase2_candidate"] == "1" else ""
            r["x_phase2_m_n"] = f"{m}/{len(g)}"
    crate_ver = {}
    if any(r["unit_key"].startswith("crate:") for r in units):
        for fr in csv.DictReader(open("/home/user/research-work/sampling/frames/rust-frame.csv", encoding="utf-8")):
            if fr["unit_key"].startswith("crate:"):
                crate_ver[fr["unit_key"]] = fr["default_version"]
    for r in units:
        r["x_head_sha_at_draw"] = r["head_sha"]
        if r["unit_key"].startswith("crate:"):
            # registry-tarball unit (design.md 2.3): pinned by name, version and .crate hash
            name, ver = r["unit_key"][6:], crate_ver.get(r["unit_key"], "")
            url = f"https://static.crates.io/crates/{name}/{name}-{ver}.crate"
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as f:
                    data = f.read()
                r["url_check"] = f"http-200;{url}"
                r["x_tarball_pin"] = f"{name}@{ver};sha256={hashlib.sha256(data).hexdigest()}"
            except Exception as e:
                r["url_check"] = f"http-error:{str(e)[:40]};{url}"
            r["head_sha"] = ""
            print(r["language"], r["frame_domain"], r["unit_key"], r.get("x_tarball_pin", ""), file=sys.stderr, flush=True)
            continue
        ok, detail = resolve({"unit_key": r["unit_key"]})
        r["head_sha"] = detail[5:] if (ok and detail.startswith("head=")) else ""
        r["url_check"] = detail
        if r["language"] == "swift":
            need, ev, rule = swift_platform(r["unit_key"], work, r["frame_domain"] == "R")
            r["swift_needs_apple_platform"], r["swift_platform_evidence"], r["swift_build_platform_rule71"] = need, ev, rule
        print(r["language"], r["frame_domain"], r["unit_key"], r["head_sha"][:10], r.get("swift_needs_apple_platform", ""),
              file=sys.stderr, flush=True)
    extras = []
    for r in units:
        for k in r:
            if k.startswith("x_") and k not in extras:
                extras.append(k)
    fields = CORE + ["phase2_candidate", "phase2_pi", "swift_needs_apple_platform", "swift_platform_evidence",
                     "swift_build_platform_rule71"] + extras
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in units:
            w.writerow({k: r.get(k, "") for k in fields})


if __name__ == "__main__":
    main()
