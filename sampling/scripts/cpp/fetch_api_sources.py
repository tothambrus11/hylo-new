#!/usr/bin/env python3
"""Fetch paginated API listings used by the C++ frame (and the Julia/Swift
application frames). Polite: one request per second, generic client name.

Usage: python3 -I fetch_api_sources.py OUT_RAW_DIR [joss] [platformio]

Writes JSONL in the common frame columns of build_frames.py:
  OUT_RAW_DIR/joss_papers.jsonl      all published JOSS papers, every language
                                      (languages kept in lang_signal)
  OUT_RAW_DIR/platformio_libs.jsonl  all PlatformIO registry libraries
"""
import json
import sys
import time
import urllib.request

UA = {"User-Agent": "research-sampling-client/0.1"}


def get(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.load(r)
        except Exception as e:  # retry with backoff
            print("retry", url, e, file=sys.stderr)
            time.sleep(5 * (attempt + 1))
    return None


def joss(out):
    with open(out + "/joss_papers.jsonl", "w") as fh:
        page = 1
        while True:
            js = get(f"https://joss.theoj.org/papers/published.json?page={page}")
            if not js:
                break
            for p in js:
                langs = p.get("languages") or []
                if isinstance(langs, str):  # the API returns "Kotlin, C++, Python"
                    langs = [x.strip() for x in langs.split(",") if x.strip()]
                fh.write(json.dumps({
                    "name": p.get("title", "")[:120], "version": p.get("doi", ""),
                    "repo_url": p.get("software_repository", ""), "pkg_type": "joss-paper",
                    "lang_signal": "declared:" + ",".join(langs),
                    "domain_hint": "research:" + ",".join((p.get("tags") or [])[:4]),
                    "extra": f"year:{p.get('year')}"}) + "\n")
            page += 1
            time.sleep(1)


def platformio(out):
    with open(out + "/platformio_libs.jsonl", "w") as fh:
        page = 1
        while True:
            js = get(f"https://api.registry.platformio.org/v3/search?query=type%3Alibrary&page={page}&limit=50")
            if not js or not js.get("items"):
                break
            for it in js["items"]:
                owner = (it.get("owner") or {}).get("username", "")
                fh.write(json.dumps({
                    "name": f"{owner}/{it.get('name')}", "version": (it.get("version") or {}).get("name", ""),
                    "repo_url": "", "homepage": f"https://registry.platformio.org/libraries/{owner}/{it.get('name')}",
                    "pkg_type": "library", "lang_signal": "", "domain_hint": "embedded",
                    "license": it.get("license") or "",
                    "extra": f"stars:{it.get('stars_count')};rank:{it.get('popularity_rank')};updated:{it.get('updated_at')}"}) + "\n")
            page += 1
            time.sleep(1)


if __name__ == "__main__":
    out = sys.argv[1]
    which = sys.argv[2:] or ["joss", "platformio"]
    if "joss" in which:
        joss(out)
    if "platformio" in which:
        platformio(out)
