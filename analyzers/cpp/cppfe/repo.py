"""Repository traversal: which files are C++, lexical include graph, submodules, file facts."""
import os
import re

CPP_SOURCE_EXT = {".cpp", ".cc", ".cxx", ".c++", ".C", ".cp", ".ino"}
CPP_HEADER_EXT = {".h", ".hpp", ".hh", ".hxx", ".h++", ".ipp", ".tpp", ".inl", ".tcc", ".ixx", ".cppm"}
SKIP_DIRS = {".git", ".hg", ".svn"}
INCLUDE_RE = re.compile(rb'^\s*#\s*include\s*["<]([^">]+)[">]', re.M)


def is_cpp(path):
    _, ext = os.path.splitext(path)
    return ext in CPP_SOURCE_EXT or ext in CPP_HEADER_EXT


def is_source(path):
    _, ext = os.path.splitext(path)
    return ext in CPP_SOURCE_EXT


def list_files(repo):
    """Repository-relative paths of C++ files (sources and headers), '/'-separated, sorted.

    Symlinks are not followed for directories; a symlinked file is listed under the path through
    which it was found (schema.md section 2.1).
    """
    out = []
    for dirpath, dirnames, filenames in os.walk(repo, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fn in sorted(filenames):
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, repo).replace(os.sep, "/")
            if is_cpp(rel) and os.path.isfile(full):
                out.append(rel)
    return sorted(out)


def submodule_paths(repo):
    p = os.path.join(repo, ".gitmodules")
    out = []
    if os.path.exists(p):
        with open(p, errors="replace") as f:
            for line in f:
                m = re.match(r"\s*path\s*=\s*(.+?)\s*$", line)
                if m:
                    out.append(m.group(1).strip().rstrip("/"))
    return out


def in_submodule(rel, subs):
    return any(rel == s or rel.startswith(s + "/") for s in subs)


def include_graph(repo, files, read):
    """Lexical include resolution (P0): `#include "x"` relative to the including file, then by suffix."""
    by_base = {}
    for f in files:
        by_base.setdefault(os.path.basename(f), []).append(f)
    fileset = set(files)
    included_by = {f: set() for f in files}
    includes = {f: set() for f in files}
    for f in files:
        data = read(f)
        for m in INCLUDE_RE.finditer(data):
            inc = m.group(1).decode("utf-8", "replace").strip()
            target = None
            cand = os.path.normpath(os.path.join(os.path.dirname(f), inc)).replace(os.sep, "/")
            if cand in fileset:
                target = cand
            else:
                for g in by_base.get(os.path.basename(inc), []):
                    if g.endswith("/" + inc) or g == inc:
                        target = g
                        break
            if target is not None and target != f:
                included_by[target].add(f)
                includes[f].add(target)
    return included_by, includes
