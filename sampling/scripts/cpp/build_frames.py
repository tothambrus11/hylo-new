#!/usr/bin/env python3
"""Build per-source C/C++ candidate frames from locally downloaded listings.

Provisional (workstream D3, preliminary phase). Reads only data files; never
executes anything from them. Run with `python3 -I`.

Usage:
  python3 -I build_frames.py DATA_DIR OUT_DIR

DATA_DIR must contain (see fetch_sources.sh for how each was obtained):
  vcpkg/            shallow clone of github.com/microsoft/vcpkg
  cci/              shallow clone of github.com/conan-io/conan-center-index
  spack-packages/   shallow clone of github.com/spack/spack-packages
  osgameclones/     shallow clone of github.com/opengaming/osgameclones
  raw/brew_formula.json, raw/arduino_library_index.json,
  raw/ros_jazzy_distribution.yaml, raw/awesome-cpp.md, raw/debian_Sources.xz,
  raw/platformio_libs.jsonl, raw/joss_papers.jsonl (fetch_api_sources.py)
  raw/flathub_frame.jsonl (../host/fetch_flathub.py + conversion, see frames/applications.md)
  raw/kde_frame.jsonl (invent.kde.org group listing + languages API, see frames/cpp.md)

Writes OUT_DIR/<source>.tsv with a common header (COLUMNS) and
OUT_DIR/summary.json with per-source counts.
"""
import json
import lzma
import os
import re
import sys

COLUMNS = [
    "source", "name", "version", "repo_url", "homepage", "pkg_type",
    "lang_signal", "min_cppstd", "domain_hint", "license", "extra",
]

GH_RE = re.compile(
    r"(?:https?://|git@|git://)(?:www\.)?(github\.com|gitlab\.com|codeberg\.org|bitbucket\.org)[/:]"
    r"([A-Za-z0-9_.\-]+)/([A-Za-z0-9_.\-]+)")
GH_ARCHIVE_RE = re.compile(r"https?://codeload\.github\.com/([^/]+)/([^/]+)/")


def norm_repo(url):
    """Normalise a URL to https://host/owner/repo if it points at a known forge."""
    if not url:
        return ""
    m = GH_RE.search(url)
    if m:
        host, owner, repo = m.group(1).lower(), m.group(2), m.group(3)
        if repo.endswith(".git"):
            repo = repo[:-4]
        if owner.lower() in ("sponsors", "orgs", "topics", "marketplace", "features"):
            return ""
        return f"https://{host}/{owner}/{repo}"
    m = GH_ARCHIVE_RE.search(url)
    if m:
        return f"https://github.com/{m.group(1)}/{m.group(2)}"
    return ""


def clean(s):
    return re.sub(r"[\t\r\n]+", " ", str(s or "")).strip()


def row(**kw):
    return [clean(kw.get(c, "")) for c in COLUMNS]


# ---------------------------------------------------------------- vcpkg
def vcpkg(data):
    ports = os.path.join(data, "vcpkg", "ports")
    out = []
    for name in sorted(os.listdir(ports)):
        d = os.path.join(ports, name)
        man, pf = os.path.join(d, "vcpkg.json"), os.path.join(d, "portfile.cmake")
        meta = {}
        if os.path.exists(man):
            try:
                meta = json.load(open(man, encoding="utf-8"))
            except Exception:
                meta = {}
        text = open(pf, encoding="utf-8", errors="replace").read() if os.path.exists(pf) else ""
        repo = ""
        m = re.search(r"vcpkg_from_github\s*\((?:[^)]*?)\bREPO\s+([^\s)]+)", text, re.S)
        if m:
            repo = "https://github.com/" + m.group(1).strip('"')
        else:
            m = re.search(r"vcpkg_from_gitlab\s*\((?:[^)]*?)GITLAB_URL\s+(\S+)(?:[^)]*?)\bREPO\s+([^\s)]+)", text, re.S)
            if m:
                repo = m.group(1).strip('"').rstrip("/") + "/" + m.group(2).strip('"')
            else:
                m = re.search(r"vcpkg_from_git\s*\((?:[^)]*?)\bURL\s+(\S+)", text, re.S)
                if m:
                    repo = norm_repo(m.group(1).strip('"')) or m.group(1).strip('"')
        if "${" in repo:
            repo = ""
        version = meta.get("version") or meta.get("version-semver") or meta.get("version-date") or meta.get("version-string") or ""
        empty = "VCPKG_POLICY_EMPTY_PACKAGE" in text
        header_only = bool(re.search(r"VCPKG_BUILD_TYPE\s+release", text)) and "vcpkg_cmake_configure" not in text
        desc = meta.get("description", "")
        if isinstance(desc, list):
            desc = " ".join(desc)
        out.append(row(source="vcpkg", name=name, version=version, repo_url=repo,
                       homepage=meta.get("homepage", ""),
                       pkg_type=("empty/meta" if empty else ("header-only?" if header_only else "")),
                       license=meta.get("license", ""), extra=desc[:200]))
    return out


# ---------------------------------------------------------------- Conan Center Index
def conan(data):
    rec = os.path.join(data, "cci", "recipes")
    out = []
    for name in sorted(os.listdir(rec)):
        d = os.path.join(rec, name)
        cfg = os.path.join(d, "config.yml")
        if not os.path.exists(cfg):
            continue
        cfgt = open(cfg, encoding="utf-8").read()
        m = re.search(r'^\s+"?([^":\n]+)"?:\s*\n\s+folder:\s*(\S+)', cfgt, re.M)
        if not m:
            continue
        version, folder = m.group(1).strip(), m.group(2).strip().strip('"')
        cf = os.path.join(d, folder, "conanfile.py")
        cd = os.path.join(d, folder, "conandata.yml")
        cft = open(cf, encoding="utf-8", errors="replace").read() if os.path.exists(cf) else ""
        cdt = open(cd, encoding="utf-8", errors="replace").read() if os.path.exists(cd) else ""
        g = lambda pat: (re.search(pat, cft, re.M).group(1) if re.search(pat, cft, re.M) else "")
        homepage = g(r'^\s+homepage\s*=\s*["\']([^"\']+)')
        ptype = g(r'^\s+package_type\s*=\s*["\']([^"\']+)')
        lic = g(r'^\s+license\s*=\s*\(?["\']([^"\']+)')
        topics = g(r'^\s+topics\s*=\s*\(?([^)\n]+)')
        langs = g(r'^\s+languages\s*=\s*(.+)$')
        # language signals
        sig = []
        if langs:
            sig.append("declared:" + re.sub(r"[^A-Za-z+,]", "", langs))
        if re.search(r'rm_safe\(\s*["\']compiler\.(libcxx|cppstd)', cft) or re.search(r"del self\.settings\.compiler\.(libcxx|cppstd)", cft):
            sig.append("drops-libcxx(C-only?)")
        mcs = ""
        m2 = (re.search(r'check_min_cppstd\(\s*self\s*,\s*["\']?(\d+)', cft)
              or re.search(r'def _min(?:imum)?_(?:cppstd|cpp_standard)\(self\):\s*\n?\s*return\s*["\']?(\d+)', cft)
              or re.search(r'min_cppstd\s*=\s*["\']?(\d+)', cft))
        if m2:
            mcs = m2.group(1)
            sig.append("min_cppstd")
        # repository: first URL in conandata for the selected version
        repo = ""
        vm = re.search(r'^\s+"?' + re.escape(version) + r'"?:\s*\n((?:\s{4,}.*\n?)+)', cdt, re.M)
        block = vm.group(1) if vm else cdt[:2000]
        for u in re.findall(r'https?://[^\s"\'\]]+', block):
            repo = norm_repo(u)
            if repo:
                break
        if not repo:
            repo = norm_repo(homepage)
        out.append(row(source="conan", name=name, version=version, repo_url=repo, homepage=homepage,
                       pkg_type=ptype, lang_signal=";".join(sig), min_cppstd=mcs, license=lic,
                       extra=topics[:200]))
    return out


# ---------------------------------------------------------------- Spack
def spack(data):
    base = os.path.join(data, "spack-packages", "repos", "spack_repo", "builtin", "packages")
    out = []
    for d in sorted(os.listdir(base)):
        pf = os.path.join(base, d, "package.py")
        if not os.path.exists(pf):
            continue
        t = open(pf, encoding="utf-8", errors="replace").read()
        langs = sorted(set(re.findall(r'depends_on\(\s*["\'](c|cxx|fortran)["\']', t)))
        g = lambda pat: (re.search(pat, t, re.M).group(1) if re.search(pat, t, re.M) else "")
        homepage = g(r'^\s+homepage\s*=\s*["\']([^"\']+)')
        git = g(r'^\s+git\s*=\s*["\']([^"\']+)')
        url = g(r'^\s+url\s*=\s*["\']([^"\']+)')
        base_cls = g(r'^class\s+\w+\(([^)]*)\)')
        mcs = ""
        m = re.search(r'cxxstd[^\n]*?values\s*=\s*\(([^)]*)\)', t)
        repo = norm_repo(git) or norm_repo(url) or norm_repo(homepage)
        out.append(row(source="spack", name=d.lstrip("_").replace("_", "-"), repo_url=repo, homepage=homepage,
                       pkg_type=base_cls, lang_signal="langs:" + ",".join(langs) if langs else "",
                       min_cppstd=("cxxstd-variant" if m else ""), domain_hint="hpc/scientific"))
    return out


# ---------------------------------------------------------------- Homebrew
def brew(data):
    js = json.load(open(os.path.join(data, "raw", "brew_formula.json"), encoding="utf-8"))
    out = []
    for f in js:
        u = (f.get("urls", {}).get("stable") or {}).get("url", "")
        h = (f.get("urls", {}).get("head") or {}).get("url", "") if f.get("urls", {}).get("head") else ""
        repo = norm_repo(u) or norm_repo(h) or norm_repo(f.get("homepage", ""))
        bdeps = f.get("build_dependencies", []) or []
        deps = f.get("dependencies", []) or []
        sig = []
        if any(x in ("rust",) for x in bdeps):
            sig.append("builds-with-rust")
        if any(x in ("go",) for x in bdeps):
            sig.append("builds-with-go")
        if any(x.startswith("qt") or x == "boost" for x in deps):
            sig.append("dep-qt-or-boost(C++)")
        out.append(row(source="homebrew", name=f["name"], version=(f.get("versions") or {}).get("stable", ""),
                       repo_url=repo, homepage=f.get("homepage", ""), pkg_type="formula",
                       lang_signal=";".join(sig), license=f.get("license") or "",
                       extra=("build:" + ",".join(bdeps))[:200]))
    return out


# ---------------------------------------------------------------- Arduino
def arduino(data):
    js = json.load(open(os.path.join(data, "raw", "arduino_library_index.json"), encoding="utf-8"))
    latest = {}
    for lib in js["libraries"]:
        latest[lib["name"]] = lib  # index lists versions in ascending order per library
    out = []
    for name in sorted(latest):
        lib = latest[name]
        out.append(row(source="arduino", name=name, version=lib.get("version", ""),
                       repo_url=norm_repo(lib.get("repository", "")) or lib.get("repository", ""),
                       homepage=lib.get("website", ""), pkg_type="library",
                       lang_signal="arduino(C++ dialect)", domain_hint="embedded:" + clean(lib.get("category", "")),
                       license="", extra=",".join(lib.get("architectures", []))[:100]))
    return out


# ---------------------------------------------------------------- ROS 2 (jazzy)
def ros(data):
    t = open(os.path.join(data, "raw", "ros_jazzy_distribution.yaml"), encoding="utf-8").read()
    out = []
    # minimal line-based parse: repositories: <name>: ... source: url: ...
    cur, sect = None, None
    rec = {}
    for line in t.splitlines():
        m = re.match(r"^  ([A-Za-z0-9_\-]+):\s*$", line)
        if m:
            if cur and rec.get("source"):
                out.append(row(source="ros2-jazzy", name=cur, version=rec.get("version", ""),
                               repo_url=norm_repo(rec["source"]) or rec["source"], pkg_type="ros-repo",
                               domain_hint="robotics"))
            cur, rec, sect = m.group(1), {}, None
            continue
        m = re.match(r"^    (doc|release|source|status):", line)
        if m:
            sect = m.group(1)
            continue
        m = re.match(r"^      (url|version):\s*(\S+)", line)
        if m and sect == "source":
            rec["source" if m.group(1) == "url" else "version"] = m.group(2)
    if cur and rec.get("source"):
        out.append(row(source="ros2-jazzy", name=cur, version=rec.get("version", ""),
                       repo_url=norm_repo(rec["source"]) or rec["source"], pkg_type="ros-repo", domain_hint="robotics"))
    return out


# ---------------------------------------------------------------- osgameclones
def games(data):
    gdir = os.path.join(data, "osgameclones", "games")
    out = []
    for fn in sorted(os.listdir(gdir)):
        if not fn.endswith(".yaml"):
            continue
        entries = open(os.path.join(gdir, fn), encoding="utf-8").read().split("\n- name: ")
        for e in entries:
            e = e if e.startswith("- name: ") else "- name: " + e
            name = re.search(r"^- name:\s*(.+)$", e, re.M)
            repo = re.search(r"^  repo:\s*'?([^'\n]+)", e, re.M)
            langs = re.search(r"^  langs:\s*\n((?:  - .+\n?)+)", e, re.M)
            typ = re.search(r"^  type:\s*(\S+)", e, re.M)
            dev = re.search(r"^  development:\s*(\S+)", e, re.M)
            if not name:
                continue
            ll = [x.strip()[2:] for x in langs.group(1).splitlines()] if langs else []
            if not any(l in ("C++", "C") for l in ll):
                continue
            r = repo.group(1).strip() if repo else ""
            out.append(row(source="osgameclones", name=name.group(1).strip().strip("'\""),
                           repo_url=norm_repo(r) or r, pkg_type="application:" + (typ.group(1) if typ else ""),
                           lang_signal="declared:" + ",".join(ll), domain_hint="games",
                           extra=("development:" + dev.group(1)) if dev else ""))
    return out


# ---------------------------------------------------------------- awesome-cpp (curated, expert-leaning)
def awesome(data):
    t = open(os.path.join(data, "raw", "awesome-cpp.md"), encoding="utf-8").read()
    out, seen, section = [], set(), ""
    for line in t.splitlines():
        if line.startswith("## "):
            section = line[3:].strip()
            continue
        for u in re.findall(r"\((https?://[^)\s]+)\)", line):
            r = norm_repo(u)
            if r and r.lower() not in seen and "fffaraz/awesome-cpp" not in r:
                seen.add(r.lower())
                out.append(row(source="awesome-cpp", name=r.split("/")[-1], repo_url=r,
                               domain_hint=section, pkg_type="curated"))
    return out


# ---------------------------------------------------------------- Debian
def debian(data):
    p = os.path.join(data, "raw", "debian_Sources.xz")
    t = lzma.open(p, "rt", encoding="utf-8", errors="replace").read()
    out = []
    for para in t.split("\n\n"):
        f = {}
        key = None
        for line in para.splitlines():
            if line[:1] in (" ", "\t") and key:
                f[key] += " " + line.strip()
            elif ":" in line:
                key, v = line.split(":", 1)
                f[key] = v.strip()
        if "Package" not in f:
            continue
        bd = f.get("Build-Depends", "") + " " + f.get("Build-Depends-Arch", "")
        sig = []
        if re.search(r"\b(qt6-base-dev|qtbase5-dev|libboost[\w.\-]*-dev|libkf[56]|extra-cmake-modules)\b", bd):
            sig.append("dep-qt/boost/kf(C++)")
        if re.search(r"\b(cargo|rustc|dh-cargo)\b", bd):
            sig.append("rust")
        if re.search(r"\bdh-python|python3-all|pybuild", bd):
            sig.append("python")
        if re.search(r"\b(golang-go|dh-golang)\b", bd):
            sig.append("go")
        hp = f.get("Homepage", "")
        out.append(row(source="debian-stable", name=f["Package"], version=f.get("Version", ""),
                       repo_url=norm_repo(hp), homepage=hp, pkg_type=f.get("Section", ""),
                       lang_signal=";".join(sig), extra=("vcs:" + f.get("Vcs-Git", ""))[:150]))
    return out


# ---------------------------------------------------------------- optional fetched JSONL sources
def jsonl_source(data, fname, source):
    p = os.path.join(data, "raw", fname)
    if not os.path.exists(p):
        return []
    out = []
    for line in open(p, encoding="utf-8"):
        try:
            r = json.loads(line)
        except Exception:
            continue
        r["source"] = source
        r["repo_url"] = norm_repo(r.get("repo_url", "")) or r.get("repo_url", "")
        out.append(row(**r))
    return out


def main():
    data, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    builders = {
        "vcpkg": vcpkg, "conan": conan, "spack": spack, "homebrew": brew, "arduino": arduino,
        "ros2-jazzy": ros, "osgameclones": games, "awesome-cpp": awesome, "debian-stable": debian,
        "platformio": lambda d: jsonl_source(d, "platformio_libs.jsonl", "platformio"),
        "joss": lambda d: jsonl_source(d, "joss_papers.jsonl", "joss"),
        "flathub": lambda d: jsonl_source(d, "flathub_frame.jsonl", "flathub"),
        "kde": lambda d: jsonl_source(d, "kde_frame.jsonl", "kde"),
    }
    summary = {}
    for src, fn in builders.items():
        try:
            rows = fn(data)
        except FileNotFoundError as e:
            print(f"skip {src}: {e}", file=sys.stderr)
            continue
        with open(os.path.join(outdir, src + ".tsv"), "w", encoding="utf-8") as fh:
            fh.write("\t".join(COLUMNS) + "\n")
            for r in rows:
                fh.write("\t".join(r) + "\n")
        n_repo = sum(1 for r in rows if r[3].startswith("https://"))
        n_gh = sum(1 for r in rows if r[3].startswith("https://github.com/"))
        summary[src] = {"entries": len(rows), "with_repo_url": n_repo, "github": n_gh}
        print(src, summary[src], file=sys.stderr)
    json.dump(summary, open(os.path.join(outdir, "summary.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
