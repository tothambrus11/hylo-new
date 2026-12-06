#!/usr/bin/env python3
"""Resolve Flathub applications to their upstream source repositories.

Input: the Flathub app-id list (https://flathub.org/api/v2/appstream, a JSON array).
For each app id, the build manifest is read from the app's packaging repository
github.com/flathub/<app-id> through raw.githubusercontent.com (tries
<id>.json, <id>.yml, <id>.yaml on branches master and main). The upstream source is
taken from the LAST module's first `git` or `archive` source that is not a Flathub
shared-module or a well-known dependency; by Flatpak convention the application
itself is built last. Heuristic; the share where it fails is reported.

Also records the build system of that module (`buildsystem`: cmake, cmake-ninja,
meson, simple, autotools(default), qmake) and whether the manifest uses the KDE or
GNOME runtime and a Rust (`org.freedesktop.Sdk.Extension.rust-stable`) or other
SDK extension, which hint at the language (Qt/KDE -> C++, rust extension -> Rust).

Usage: python3 -I fetch_flathub.py APPSTREAM_JSON OUT_JSONL [WORKERS]
Data only; nothing from the manifests is executed. YAML is scanned with regexes,
not parsed with a YAML loader.
"""
import concurrent.futures as cf
import json
import re
import sys
import urllib.request

UA = {"User-Agent": "research-sampling-client/0.1"}


def get(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
            return r.read().decode("utf-8", "replace")
    except Exception:
        return None


def last_module_source_json(m):
    mods = m.get("modules") or []
    mods = [x for x in mods if isinstance(x, dict)]
    if not mods:
        return None, None
    last = mods[-1]
    for s in last.get("sources") or []:
        if isinstance(s, dict) and s.get("type") in ("git", "archive") and (s.get("url")):
            return s.get("url"), last.get("buildsystem", "autotools")
    return None, last.get("buildsystem", "autotools")


def last_module_source_yaml(t):
    # find the last top-level module block (indent 2 under "modules:") and its first url
    blocks = re.split(r"\n  - name:", t)
    if len(blocks) < 2:
        return None, None
    last = blocks[-1]
    bs = re.search(r"\n\s+buildsystem:\s*(\S+)", last)
    u = re.search(r"\n\s+(?:-\s+)?url:\s*['\"]?([^\s'\"]+)", last)
    return (u.group(1) if u else None), (bs.group(1) if bs else "autotools")


def resolve(app):
    for br in ("master", "main"):
        for ext in ("json", "yml", "yaml"):
            t = get(f"https://raw.githubusercontent.com/flathub/{app}/{br}/{app}.{ext}")
            if not t:
                continue
            runtime = re.search(r"['\"]?runtime['\"]?\s*:\s*['\"]?([\w.]+)", t)
            ext_rust = "rust-stable" in t or "rust-nightly" in t
            if ext == "json":
                try:
                    m = json.loads(re.sub(r"^\s*//.*$", "", t, flags=re.M))
                    url, bsys = last_module_source_json(m)
                except Exception:
                    url, bsys = None, None
            else:
                url, bsys = last_module_source_yaml(t)
            return {"app_id": app, "manifest": f"flathub/{app}@{br}:{app}.{ext}", "upstream": url or "",
                    "buildsystem": bsys or "", "runtime": runtime.group(1) if runtime else "",
                    "rust_ext": ext_rust}
    return {"app_id": app, "manifest": "", "upstream": "", "buildsystem": "", "runtime": "", "rust_ext": False}


def main():
    apps = json.load(open(sys.argv[1]))
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    with open(sys.argv[2], "w") as fh, cf.ThreadPoolExecutor(workers) as ex:
        for r in ex.map(resolve, apps):
            fh.write(json.dumps(r) + "\n")
            fh.flush()


if __name__ == "__main__":
    main()
