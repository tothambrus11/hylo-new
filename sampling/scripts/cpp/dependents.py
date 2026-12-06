#!/usr/bin/env python3
"""Registry dependents D_i for the C++ registry frame domain (design.md 1.3).

D for a port/recipe = number of distinct ports/recipes that declare a direct,
non-build dependency on it:
  vcpkg: vcpkg.json "dependencies" (string or object), excluding entries with
         "host": true and the vcpkg-* helper ports (build tooling).
  Conan: self.requires("name/...") in conanfile.py of the newest version folder;
         tool_requires/build_requires/test_requires are excluded.
Dependents are counted within each registry and stored as "vcpkg:N" / "conan:N".
Repository-level D_i is the number of distinct (registry, dependent) pairs over
all packages mapping to the repository, EXCLUDING dependents whose own repository
has the same owner (computed in draw_pilot.py). Without that exclusion the ~170
modular Boost ports (one repository each under boostorg, depending on each other)
fill the head tier.

Usage: python3 -I dependents.py DATA_DIR OUT_TSV
"""
import collections
import json
import os
import re
import sys


def vcpkg(data):
    ports = os.path.join(data, "vcpkg", "ports")
    dep = collections.defaultdict(set)
    for name in os.listdir(ports):
        man = os.path.join(ports, name, "vcpkg.json")
        if not os.path.exists(man):
            continue
        try:
            m = json.load(open(man, encoding="utf-8"))
        except Exception:
            continue
        for d in m.get("dependencies", []):
            if isinstance(d, dict):
                if d.get("host"):
                    continue
                d = d.get("name", "")
            if d and not d.startswith("vcpkg-"):
                dep[d].add(name)
    return dep


def conan(data):
    rec = os.path.join(data, "cci", "recipes")
    dep = collections.defaultdict(set)
    for name in os.listdir(rec):
        cfg = os.path.join(rec, name, "config.yml")
        if not os.path.exists(cfg):
            continue
        m = re.search(r"folder:\s*\"?([^\s\"]+)", open(cfg, encoding="utf-8").read())
        if not m:
            continue
        cf = os.path.join(rec, name, m.group(1), "conanfile.py")
        if not os.path.exists(cf):
            continue
        t = open(cf, encoding="utf-8", errors="replace").read()
        for d in re.findall(r"self\.requires\(\s*f?[\"']([A-Za-z0-9_.\-+]+)/", t):
            if d != name:
                dep[d].add(name)
    return dep


def main():
    data, out = sys.argv[1], sys.argv[2]
    with open(out, "w") as fh:
        fh.write("registry\tpackage\tdependents\tdependent_names\n")
        for reg, fn in (("vcpkg", vcpkg), ("conan", conan)):
            for k, v in sorted(fn(data).items()):
                fh.write(f"{reg}\t{k}\t{len(v)}\t{','.join(sorted(v))}\n")


if __name__ == "__main__":
    main()
