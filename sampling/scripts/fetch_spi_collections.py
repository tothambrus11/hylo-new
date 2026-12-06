"""Fetch Swift Package Index per-owner package collections for given units.

Usage:
  python3 -I fetch_spi_collections.py <units.csv> <out.jsonl>

<units.csv> needs a unit_key (or repository_url) column with GitHub URLs.
For each distinct owner, GET https://swiftpackageindex.com/<owner>/collection.json
(a public, signed package collection), and keep, per package of interest, the
latest version's tools version, product types, target count and SPI's verified
platform compatibility. One request per owner, 2 s apart.
"""
import csv
import json
import sys
import time
import urllib.request

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
from common import canonical_url  # noqa: E402

UA = "sampling-frame-builder/0.1 (academic software-ecosystem study)"


def main(units_csv, out):
    want = {}
    for r in csv.DictReader(open(units_csv)):
        u = r.get("unit_key") or r.get("repository_url")
        if u and u.startswith("https://github.com/"):
            want.setdefault(u.split("/")[3], set()).add(u)
    with open(out, "w") as f:
        for owner, keys in sorted(want.items()):
            url = "https://swiftpackageindex.com/%s/collection.json" % owner
            try:
                req = urllib.request.Request(url, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=120) as r:
                    data = json.load(r)
            except Exception as e:
                for k in keys:
                    f.write(json.dumps({"unit_key": k, "error": str(e)[:100]}) + "\n")
                continue
            found = set()
            for p in data.get("packages", []):
                c, _ = canonical_url(p.get("url", ""))
                if c not in keys:
                    continue
                found.add(c)
                vers = p.get("versions") or []
                v = vers[0] if vers else {}
                man = (v.get("manifests") or {}).get(v.get("defaultToolsVersion"), {})
                prods = man.get("products") or []
                kinds = sorted({list(pr.get("type", {}).keys())[0] for pr in prods if pr.get("type")})
                compat = v.get("verifiedCompatibility") or []
                plats = sorted({c_["platform"]["name"] for c_ in compat})
                f.write(json.dumps({
                    "unit_key": c, "version": v.get("version"),
                    "tools_version": man.get("toolsVersion") or v.get("defaultToolsVersion"),
                    "product_kinds": kinds, "n_targets": len(man.get("targets") or []),
                    "verified_platforms": plats,
                    "linux_verified": "linux" in plats,
                }) + "\n")
            for k in keys - found:
                f.write(json.dumps({"unit_key": k, "error": "not-in-collection"}) + "\n")
            time.sleep(2)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
