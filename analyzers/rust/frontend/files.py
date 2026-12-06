"""Which files of a checkout or unpacked crate are examined and analysed.

Per-file language (codebook R-LANG-1/2, frozen with D-023): every file whose extension is in the R-LANG table
is examined and gets a `file` fact; only `.rs` files are analysed by the Rust front end. The engine makes the
R-LANG decision for the records; `language` here is what the front end treated the file as (IR 2 §16.4).
"""
import os
import re

SKIP_DIRS = {".git", "target", "node_modules", ".cargo"}

# R-LANG-1 extension table (codebook §0.3); `.h` by R-LANG-2 (decided by the engine from our facts).
LANG_EXT = {}
for _e in (".cpp .cc .cxx .c++ .cp .hpp .hh .hxx .h++ .ipp .tpp .inl .ixx .cppm .ino").split():
    LANG_EXT[_e] = "cpp"
LANG_EXT.update({".c": "c", ".m": "objc", ".mm": "objcpp", ".cu": "other", ".cuh": "other", ".rs": "rust",
                 ".swift": "swift", ".jl": "julia", ".h": "h"})

CPP_ONLY = re.compile(rb"\b(namespace|template|class|typename|constexpr|nullptr)\b|\b(public|private|protected)\s*:|::|"
                      rb"#\s*include\s*<[a-z_]+>")


def _walk(repo):
    for d, dirs, files in os.walk(repo):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and not os.path.islink(os.path.join(d, x)))
        for f in sorted(files):
            p = os.path.join(d, f)
            if os.path.islink(p) or not os.path.isfile(p):
                continue
            yield os.path.relpath(p, repo).replace(os.sep, "/")


def rust_files(repo):
    return sorted(p for p in _walk(repo) if p.lower().endswith(".rs"))


def examined_files(repo):
    """[(path, language)] for every file with an extension of the R-LANG table (`h` = undecided header)."""
    out = []
    for p in _walk(repo):
        ext = os.path.splitext(p)[1].lower()
        if ext in LANG_EXT:
            out.append((p, LANG_EXT[ext]))
    return sorted(out)


def cpp_only_token(path):
    """R-LANG-2 step 1 for a `.h` file: first C++-only token outside comments and string literals."""
    try:
        b = open(path, "rb").read(1 << 20)
    except OSError:
        return None
    b = re.sub(rb"/\*.*?\*/", b" ", b, flags=re.S)
    b = re.sub(rb"//[^\n]*", b" ", b)
    b = re.sub(rb'"(\\.|[^"\\\n])*"', b'""', b)
    m = CPP_ONLY.search(b)
    return {"value": True, "token": m.group(0).decode("latin-1").strip()} if m else {"value": False}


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
