"""Engine version: release, date and a content hash of engine/*.py and spec/tables/*.json (base tables and additions).

The hash makes the version change whenever the code or a table changes, so a records file can be traced to the exact
engine and tables that produced it (README "Frozen version").
"""
import glob
import hashlib
import os

RELEASE = "2.0.0"
DATE = "2026-12-06"
_HERE = os.path.dirname(os.path.abspath(__file__))
_TABLES = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(_HERE))), "spec", "tables")


def content_hash():
    h = hashlib.sha256()
    files = sorted(glob.glob(os.path.join(_HERE, "*.py"))) + sorted(glob.glob(os.path.join(_TABLES, "*.json")))
    for f in files:
        h.update(os.path.relpath(f, os.path.dirname(_TABLES)).replace(os.sep, "/").encode())
        with open(f, "rb") as fh:
            h.update(fh.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:12]


ENGINE_VERSION = f"{RELEASE}+{DATE}.{content_hash()}"
