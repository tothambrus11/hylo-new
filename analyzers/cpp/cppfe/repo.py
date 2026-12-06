"""Repository traversal: which files are C++, lexical include graph, submodules, file facts."""
import os
import re

CPP_SOURCE_EXT = {".cpp", ".cc", ".cxx", ".c++", ".cp", ".ino"}
CPP_HEADER_EXT = {".h", ".hpp", ".hh", ".hxx", ".h++", ".ipp", ".tpp", ".inl", ".ixx", ".cppm"}
SKIP_DIRS = {".git", ".hg", ".svn"}
INCLUDE_RE = re.compile(rb'^\s*#\s*include\s*["<]([^">]+)[">]', re.M)


def is_cpp(path):
    _, ext = os.path.splitext(path)
    return ext.lower() in CPP_SOURCE_EXT or ext.lower() in CPP_HEADER_EXT


def is_source(path):
    _, ext = os.path.splitext(path)
    return ext.lower() in CPP_SOURCE_EXT


def list_files(repo):
    """Repository-relative paths of the C++ files by codebook v2 R-LANG ('/'-separated, sorted): the C++
    extensions of the table, `.ino`, and `.h` files that R-LANG-2 assigns to C++ (a C++-only token, or no `.c`
    file in the repository). `.c`, `.m`, `.mm`, `.cu` files are not C++. Symlinks are not followed."""
    from .filectx import list_candidate_files, repo_has_c_files, language_of
    cands = list_candidate_files(repo)
    has_c = repo_has_c_files(cands)
    out = []
    for rel in cands:
        data = None
        if rel.lower().endswith(".h"):
            try:
                with open(os.path.join(repo, rel), "rb") as f:
                    data = f.read()
            except OSError:
                continue
        if language_of(rel, data, has_c)[0] == "cpp":
            out.append(rel)
    return out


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
