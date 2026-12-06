"""Which files of a checkout or unpacked crate are analysed."""
import os
import re

SKIP_DIRS = {".git", "target", "node_modules", ".cargo"}


def rust_files(repo):
    out = []
    for d, dirs, files in os.walk(repo):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and not os.path.islink(os.path.join(d, x)))
        for f in sorted(files):
            if f.endswith(".rs"):
                p = os.path.join(d, f)
                if os.path.islink(p):
                    continue
                out.append(os.path.relpath(p, repo).replace(os.sep, "/"))
    return sorted(out)


def submodule_paths(repo):
    p = os.path.join(repo, ".gitmodules")
    if not os.path.exists(p):
        return []
    out = []
    with open(p, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = re.match(r"\s*path\s*=\s*(.+?)\s*$", line)
            if m:
                out.append(m.group(1).strip("/"))
    return out
