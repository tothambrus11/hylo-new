#!/usr/bin/env python3
"""Estimate the share of Swift repositories that need an Apple platform to build.

Two probes, each on a seeded random sample (PRN as in design.md 6.2):
  host  N repositories from the ClickHouse `repos` snapshot (language Swift,
        non-fork). For each: blob-less, depth-1 clone (tree only), file list,
        then up to MAXF .swift files (largest-path-depth-first is avoided; files are
        chosen by PRN) are read with `git show` and scanned for imports of
        Apple-only frameworks. Nothing from the repository is executed.
  spi   N packages from the Swift Package Index PackageList; the SPI platform
        badge endpoint reports the platforms SPI's own builds succeeded on.

Classification (host):
  apple-only      imports an Apple-only framework in any scanned file, or has an
                  .xcodeproj/.xcworkspace and no Package.swift
  portable?       Package.swift present and no Apple-only import in scanned files
                  (upper bound on Linux-buildable: only MAXF files are scanned and
                  nothing was built)
  no-swift-found  no .swift file at HEAD (language label wrong or repo emptied)
  unreachable     clone failed

Usage: python3 -I swift_platform_probe.py host HOST_SWIFT_TSV N WORKDIR > out.tsv
       python3 -I swift_platform_probe.py spi PACKAGES_JSON N > out.tsv
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request

SEED = "D3-pilot-2026-12-06"
MAXF = 12
APPLE = re.compile(r"^\s*(?:@testable\s+|@_exported\s+)?import\s+(?:class\s+|struct\s+|enum\s+|protocol\s+|func\s+)?"
                   r"(UIKit|AppKit|SwiftUI|Cocoa|WatchKit|WidgetKit|CoreData|MapKit|ARKit|SpriteKit|SceneKit|StoreKit|"
                   r"CoreLocation|AVFoundation|AVKit|Combine|CoreML|HealthKit|CloudKit|Photos|PhotosUI|UserNotifications|"
                   r"CoreImage|QuartzCore|CoreAnimation|GameKit|Metal|MetalKit|RealityKit|Vision|CoreBluetooth|"
                   r"SafariServices|WebKit|MessageUI|Contacts|EventKit|LocalAuthentication|CoreMotion|CoreGraphics|"
                   r"CoreText|ObjectiveC|Darwin|os)\b", re.M)
UA = {"User-Agent": "research-sampling-client/0.1"}


def prn(key, lang):
    return int(hashlib.sha256(f"{SEED}|{lang}|{key}".encode()).hexdigest(), 16) / 2 ** 256


def run(args, cwd=None, timeout=120):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_LFS_SKIP_SMUDGE="1")
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)


def host(tsv, n, work):
    rows = [l.split("\t") for l in open(tsv, encoding="utf-8")]
    rows.sort(key=lambda f: prn("https://github.com/" + f[0].lower(), "swift"))
    print("repo\tstars\tclass\thas_package_swift\thas_xcodeproj\tn_swift_files\tscanned\tapple_imports")
    for f in rows[:n]:
        name = f[0]
        d = os.path.join(work, name.replace("/", "__"))
        shutil.rmtree(d, ignore_errors=True)
        try:
            r = run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout",
                     f"https://github.com/{name}", d], timeout=180)
        except subprocess.TimeoutExpired:
            r = None
        if not r or r.returncode != 0:
            print(f"{name}\t{f[1]}\tunreachable\t\t\t\t\t")
            continue
        files = run(["git", "ls-tree", "-r", "--name-only", "HEAD"], cwd=d).stdout.splitlines()
        pkg = any(p == "Package.swift" or p.endswith("/Package.swift") for p in files)
        xc = any(".xcodeproj/" in p or ".xcworkspace/" in p for p in files)
        sw = [p for p in files if p.endswith(".swift") and not p.endswith("Package.swift")]
        sw.sort(key=lambda p: prn(name + "/" + p, "swiftfile"))
        imports = set()
        for p in sw[:MAXF]:
            try:
                t = run(["git", "show", "HEAD:" + p], cwd=d, timeout=60).stdout
            except subprocess.TimeoutExpired:
                continue
            imports.update(APPLE.findall(t))
        if not sw:
            cls = "no-swift-found"
        elif imports or (xc and not pkg):
            cls = "apple-only"
        elif pkg:
            cls = "portable?"
        else:
            cls = "unclear(no-manifest)"
        print(f"{name}\t{f[1]}\t{cls}\t{pkg}\t{xc}\t{len(sw)}\t{min(len(sw), MAXF)}\t{','.join(sorted(imports))}", flush=True)
        shutil.rmtree(d, ignore_errors=True)


def spi(pj, n):
    urls = json.load(open(pj))
    urls.sort(key=lambda u: prn(u.lower().rstrip("/").removesuffix(".git"), "swift"))
    print("package\tplatforms")
    for u in urls[:n]:
        m = re.match(r"https://github.com/([^/]+)/([^/]+?)(?:\.git)?/?$", u)
        if not m:
            continue
        try:
            with urllib.request.urlopen(urllib.request.Request(
                    f"https://swiftpackageindex.com/api/packages/{m.group(1)}/{m.group(2)}/badge?type=platforms",
                    headers=UA), timeout=30) as r:
                msg = json.load(r).get("message", "")
        except Exception as e:
            msg = f"error:{str(e)[:30]}"
        print(f"{u}\t{msg}", flush=True)
        time.sleep(1)


if __name__ == "__main__":
    if sys.argv[1] == "host":
        host(sys.argv[2], int(sys.argv[3]), sys.argv[4])
    else:
        spi(sys.argv[2], int(sys.argv[3]))
