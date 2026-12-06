"""Driving the Clang front end: P3 (no build, guessed flags) and F (the project's own build).

P3 parses every C++ source of the checkout as a translation unit with a guessed standard and
include path (every repository directory that holds headers); headers that no source reaches
are parsed on their own. Missing headers and other errors are tolerated and recorded.

F builds the project with its own build system in a copy of the checkout (the checkout itself
is never written), obtains the real compile commands (CMake's export, or a compiler wrapper
that logs every invocation for Make and Autotools builds), and parses each translation unit
with its own command. Only files reached by a translation unit are analysed at F.
"""
import json
import os
import re
import shlex
import shutil
import subprocess
import time

from .clangsem import Semantics
from .repo import is_source, list_files

CPP_EXT = (".cpp", ".cc", ".cxx", ".c++", ".C", ".cp", ".ino")
HEADER_EXT = (".h", ".hpp", ".hh", ".hxx", ".h++", ".ipp", ".tpp", ".inl", ".tcc")
RESOURCE_DIR = None


def clang_resource_dir():
    global RESOURCE_DIR
    if RESOURCE_DIR is None:
        try:
            RESOURCE_DIR = subprocess.run(["clang", "-print-resource-dir"], capture_output=True, text=True,
                                          timeout=30).stdout.strip()
        except Exception:
            RESOURCE_DIR = ""
    return RESOURCE_DIR


def tool_version(cmd):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout
        return out.strip().splitlines()[0] if out.strip() else "unknown"
    except Exception:
        return "not found"


# ---------------------------------------------------------------------------- P3
def guess_standard(repo):
    """Lexical guess from build files (P3 may not run the build): CMAKE_CXX_STANDARD, cxx_std_NN, -std=c++NN."""
    pats = [r"CMAKE_CXX_STANDARD\s+(\d\d)", r"cxx_std_(\d\d)", r"-std=(?:c|gnu)\+\+(\d\w)", r"cpp_std\s*=\s*c\+\+(\d\d)"]
    found = []
    for root, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in (".git",) and not d.startswith(".")]
        depth = os.path.relpath(root, repo).count(os.sep)
        if depth > 2:
            continue
        for fn in files:
            if fn in ("CMakeLists.txt", "meson.build", "Makefile", "makefile", "configure.ac", "SConstruct",
                      "premake5.lua", "xmake.lua", "BUILD", "BUILD.bazel") or fn.endswith(".cmake") or fn.endswith(".pro"):
                try:
                    txt = open(os.path.join(root, fn), errors="replace").read(200_000)
                except OSError:
                    continue
                for p in pats:
                    for m in re.finditer(p, txt):
                        found.append(m.group(1))
    norm = {"0x": "11", "1y": "14", "1z": "17", "2a": "20", "2b": "23"}
    vals = []
    for v in found:
        v = norm.get(v, v)
        if v.isdigit():
            vals.append(int(v))
    if vals:
        best = max(vals)
        return f"c++{best}", "build files"
    return "c++23", "default"


def header_dirs(repo, files, cap=400):
    dirs = set([""])
    for f in files:
        if f.endswith(HEADER_EXT):
            d = os.path.dirname(f)
            dirs.add(d)
            # also the parent of an 'include'-style prefix (#include "lib/x.h")
            parts = d.split("/")
            for i in range(len(parts)):
                dirs.add("/".join(parts[:i]))
    ordered = sorted(dirs, key=lambda d: (d.count("/"), d))[:cap]
    return [os.path.join(repo, d) if d else repo for d in ordered]


def p3_semantics(repo, level_tag, log, time_budget=600, run_tidy=True, c_for_index=None):
    """Return (Semantics, stats). No project code is run; nothing is fetched."""
    files = list_files(repo)
    std, std_basis = guess_standard(repo)
    incs = header_dirs(repo, files)
    rd = clang_resource_dir()
    base = ["-x", "c++", f"-std={'gnu' + std[1:] if std.startswith('c++') else std}", "-ferror-limit=0", "-Wno-everything",
            "-fsyntax-only", "-D__cppfe_p3__"]
    if rd:
        base += ["-resource-dir", rd]
    args = base + [f"-I{d}" for d in incs]
    sem = Semantics(level_tag, [repo], files)
    t0 = time.time()
    stats = {"std": std, "std_basis": std_basis, "include_dirs": len(incs), "tus": 0, "tus_with_errors": 0,
             "tus_fatal": 0, "headers_parsed_alone": 0, "first_error": None, "tidy_runs": 0, "timed_out": False}
    sources = [f for f in files if is_source(f)]
    for rel in sources:
        if time.time() - t0 > time_budget:
            stats["timed_out"] = True
            break
        st = sem.add_tu(os.path.join(repo, rel), args)
        _count(stats, st)
        if run_tidy and c_for_index:
            _tidy(sem, os.path.join(repo, rel), rel, args, None, c_for_index, stats)
    for rel in files:
        if rel.endswith(HEADER_EXT) and rel not in sem.covered:
            if time.time() - t0 > time_budget:
                stats["timed_out"] = True
                break
            hargs = ["-x", "c++-header"] + [a for a in args if a not in ("-x", "c++")]
            st = sem.add_tu(os.path.join(repo, rel), hargs)
            stats["headers_parsed_alone"] += 1
            _count(stats, st)
            if run_tidy and c_for_index:
                _tidy(sem, os.path.join(repo, rel), rel, hargs, None, c_for_index, stats)
    stats["files_covered"] = len(sem.covered)
    return sem, stats


def _count(stats, st):
    stats["tus"] += 1
    if st["errors"]:
        stats["tus_with_errors"] += 1
        if stats["first_error"] is None:
            stats["first_error"] = st["first_error"]
    if st["fatal"]:
        stats["tus_fatal"] += 1


def _tidy(sem, path, rel, args, build_dir, c_for_index, stats, cwd=None):
    reach = {rel} | {r for r in sem.covered}
    locs = {r: c_for_index.get(r, []) for r in reach if c_for_index.get(r)}
    if not locs:
        return
    res = sem.run_loop_convert(path, args=args, build_dir=build_dir, cwd=cwd, c_for_lines=locs)
    stats["tidy_runs"] += 1
    if not res.get("ok"):
        stats.setdefault("tidy_errors", []).append(res.get("error"))


# ---------------------------------------------------------------------------- F
def detect_build_system(src):
    if os.path.exists(os.path.join(src, "CMakeLists.txt")):
        return "cmake"
    if os.path.exists(os.path.join(src, "meson.build")):
        return "meson"
    for m in ("GNUmakefile", "makefile", "Makefile"):
        if os.path.exists(os.path.join(src, m)):
            return "make"
    if os.path.exists(os.path.join(src, "configure")):
        return "autotools"
    if os.path.exists(os.path.join(src, "configure.ac")):
        return "autotools-unconfigured"
    if any(f.endswith(".pro") for f in os.listdir(src)):
        return "qmake"
    if os.path.exists(os.path.join(src, "platformio.ini")) or any(f.endswith(".ino") for f in os.listdir(src)):
        return "arduino"
    return None


def _run(cmd, cwd, log, timeout, env=None):
    t = time.time()
    with open(log, "a") as lf:
        lf.write(f"\n$ {' '.join(shlex.quote(c) for c in cmd)}  (cwd={cwd})\n")
        lf.flush()
        try:
            r = subprocess.run(cmd, cwd=cwd, stdout=lf, stderr=subprocess.STDOUT, timeout=max(1, timeout), env=env)
            return r.returncode, time.time() - t, False
        except subprocess.TimeoutExpired:
            lf.write("\n[cppfe] timeout\n")
            return -1, time.time() - t, True


def _first_error(log):
    try:
        txt = open(log, errors="replace").read()
    except OSError:
        return None
    for pat in (r"^.*CMake Error.*$\n?.*", r"^.*fatal error:.*$", r"^.*error:.*$", r"^.*Error \d+.*$", r"^.*No such file.*$",
                r"^.*not found.*$"):
        m = re.search(pat, txt, re.M)
        if m:
            return m.group(0).strip()[:300]
    return None


def classify_failure(log, stage):
    try:
        txt = open(log, errors="replace").read()
    except OSError:
        txt = ""
    if re.search(r"hunk no\.\d+ doesn't match source file|Patch .* failed|ConanException: .*patch", txt):
        return "build-script-failure"     # a registry recipe's patches do not apply to the pinned source
    if re.search(r"does not contain a CMakeLists.txt file|could not find TARGET g(test|mock)|"
                 r"Could NOT find|Could not find a package|No package '.*' found|find_package|"
                 r"fatal error: [^ ]+\.h(pp)?: No such file|fatal error: '[^']+' file not found|"
                 r"Package '.*', required by|pkg-config.*not found|Dependency .* not found|"
                 r"Failed to download|Could not resolve host|unable to access 'https", txt):
        return "dependency-failure"
    if re.search(r"CMake \d+\.\d+ or higher is required|Compatibility with CMake < [\d.]+ has been removed|"
                 r"unsupported compiler|requires (a )?C\+\+\d+|is not supported by this compiler|unknown argument: '-|"
                 r"error: unknown type name '__|-Werror", txt):
        return "toolchain-mismatch"
    if re.search(r"fatal error: '?(windows|Windows|winsock2|Cocoa/Cocoa|UIKit/UIKit|Arduino|avr/io)\.h'?|"
                 r"only supported on (Windows|macOS)|MSVC only|avr-g\+\+", txt):
        return "platform-unsupported"
    return "build-script-failure"


WRAPPER = r'''#!/usr/bin/env python3
import json, os, sys, subprocess
log = os.environ.get("CPPFE_CC_LOG")
real = os.environ.get("CPPFE_REAL_{KIND}", "{DEFAULT}")
if log:
    with open(log, "a") as f:
        f.write(json.dumps({{"directory": os.getcwd(), "arguments": [real] + sys.argv[1:]}}) + "\n")
os.execvp(real, [real] + sys.argv[1:])
'''


def write_wrappers(bindir):
    os.makedirs(bindir, exist_ok=True)
    for name, kind, default in (("cc", "CC", "clang"), ("c++", "CXX", "clang++")):
        p = os.path.join(bindir, name)
        with open(p, "w") as f:
            f.write(WRAPPER.format(KIND=kind, DEFAULT=default))
        os.chmod(p, 0o755)
    return os.path.join(bindir, "cc"), os.path.join(bindir, "c++")


def compile_db_from_log(logfile, out):
    entries = []
    if os.path.exists(logfile):
        for line in open(logfile):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            args = e["arguments"]
            srcs = [a for a in args[1:] if a.endswith(CPP_EXT) and not a.startswith("-")]
            if "-c" not in args and not srcs:
                continue
            for s in srcs:
                entries.append({"directory": e["directory"], "arguments": args, "file": s})
    with open(out, "w") as f:
        json.dump(entries, f)
    return entries


def network_hint(src):
    """Does the build declare dependency fetching? (CMake FetchContent/ExternalProject/CPM, Conan, vcpkg, git submodule)."""
    hints = set()
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for fn in files:
            if fn == "CMakeLists.txt" or fn.endswith(".cmake"):
                try:
                    t = open(os.path.join(root, fn), errors="replace").read(300_000)
                except OSError:
                    continue
                for h in ("FetchContent", "ExternalProject_Add", "CPMAddPackage", "conan_cmake", "vcpkg"):
                    if h in t:
                        hints.add(h)
            if fn in ("conanfile.txt", "conanfile.py", "vcpkg.json"):
                hints.add(fn)
    return sorted(hints)


def f_build(repo, work, log, timeout=1200, jobs=2):
    """Copy the checkout, run its build, return dict(outcome, first_error, compile_db, src, build, ...)."""
    t0 = time.time()
    src = os.path.join(work, "src")
    build = os.path.join(work, "build")
    for d in (src, build):
        if os.path.exists(d):
            shutil.rmtree(d)
    has_subs = os.path.exists(os.path.join(repo, ".gitmodules"))
    # the copy keeps .git only when submodules must be fetched (git metadata is needed for that)
    shutil.copytree(repo, src, symlinks=True, ignore=None if has_subs else shutil.ignore_patterns(".git"))
    os.makedirs(build, exist_ok=True)
    info = {"system": detect_build_system(src), "src": src, "build": build, "commands": [], "network_declared": network_hint(src),
            "executed_project_code": False, "network_used": []}
    if has_subs:
        rc, dt, to = _run(["git", "-c", "protocol.file.allow=never", "submodule", "update", "--init", "--recursive",
                           "--depth", "1"], src, log, min(600, timeout), dict(os.environ, GIT_LFS_SKIP_SMUDGE="1"))
        info["commands"].append({"cmd": "git submodule update --init --recursive --depth 1 (in the copy)", "rc": rc,
                                 "seconds": round(dt, 1)})
        info["network_used"].append("git submodules fetched" if rc == 0 else "git submodule fetch attempted (failed)")
    env = dict(os.environ)
    env["CC"], env["CXX"] = "clang", "clang++"
    remaining = lambda: timeout - (time.time() - t0)
    system = info["system"]
    if system is None:
        info.update(outcome="other", first_error="no supported build system found (CMake, Meson, Make, Autotools)")
        return info
    if system == "cmake":
        cmd = ["cmake", "-S", src, "-B", build, "-G", "Ninja", "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON",
               "-DCMAKE_BUILD_TYPE=Debug", "-DCMAKE_C_COMPILER=clang", "-DCMAKE_CXX_COMPILER=clang++"]
        cmd += [x for x in os.environ.get("CPPFE_EXTRA_CMAKE", "").split(";") if x]
        info["executed_project_code"] = True
        rc, dt, to = _run(cmd, build, log, remaining(), env)
        info["commands"].append({"cmd": "cmake configure", "rc": rc, "seconds": round(dt, 1)})
        if to:
            info.update(outcome="timeout", first_error="cmake configure timed out")
            return info
        if rc != 0:
            info.update(outcome=classify_failure(log, "configure"), first_error=_first_error(log))
            return info
        rc, dt, to = _run(["cmake", "--build", build, "-j", str(jobs), "--", "-k", "0"], build, log, remaining(), env)
        info["commands"].append({"cmd": "cmake build", "rc": rc, "seconds": round(dt, 1)})
        info["compile_db"] = os.path.join(build, "compile_commands.json")
        if rc == 0 and not to and _cpp_entries(info["compile_db"]) == 0:
            # header-only default build: switch on the project's own test/example options and build again
            opts = project_options(src)
            if opts:
                info["options_enabled"] = opts
                rc, dt, to = _run(cmd + [f"-D{o}=ON" for o in opts], build, log, remaining(), env)
                info["commands"].append({"cmd": "cmake configure with " + " ".join(opts), "rc": rc, "seconds": round(dt, 1)})
                if rc != 0 and not to:
                    # nothing else compiles: the test/example targets are the only C++ units, and they cannot be configured
                    info.update(outcome=classify_failure(log, "configure"), first_error=_first_error(log))
                    info["seconds"] = round(time.time() - t0, 1)
                    return info
                if rc == 0 and not to:
                    rc, dt, to = _run(["cmake", "--build", build, "-j", str(jobs), "--", "-k", "0"], build, log,
                                      remaining(), env)
                    info["commands"].append({"cmd": "cmake build", "rc": rc, "seconds": round(dt, 1)})
    elif system == "meson":
        info["executed_project_code"] = True
        rc, dt, to = _run(["meson", "setup", build, src], work, log, remaining(), env)
        info["commands"].append({"cmd": "meson setup", "rc": rc, "seconds": round(dt, 1)})
        if rc != 0 or to:
            info.update(outcome="timeout" if to else classify_failure(log, "configure"), first_error=_first_error(log))
            return info
        rc, dt, to = _run(["ninja", "-C", build, "-j", str(jobs), "-k", "0"], work, log, remaining(), env)
        info["commands"].append({"cmd": "ninja", "rc": rc, "seconds": round(dt, 1)})
        info["compile_db"] = os.path.join(build, "compile_commands.json")
    elif system in ("make", "autotools"):
        info["executed_project_code"] = True
        cc, cxx = write_wrappers(os.path.join(work, "bin"))
        cclog = os.path.join(work, "cc-log.jsonl")
        env.update(CC=cc, CXX=cxx, CPPFE_CC_LOG=cclog, CPPFE_REAL_CC="clang", CPPFE_REAL_CXX="clang++")
        if system == "autotools":
            rc, dt, to = _run(["sh", "./configure", f"CC={cc}", f"CXX={cxx}"], src, log, remaining(), env)
            info["commands"].append({"cmd": "configure", "rc": rc, "seconds": round(dt, 1)})
            if rc != 0 or to:
                info.update(outcome="timeout" if to else classify_failure(log, "configure"), first_error=_first_error(log))
                return info
        rc, dt, to = _run(["make", "-k", f"-j{jobs}", f"CC={cc}", f"CXX={cxx}"], src, log, remaining(), env)
        info["commands"].append({"cmd": "make", "rc": rc, "seconds": round(dt, 1)})
        info["compile_db"] = os.path.join(build, "compile_commands.json")
        compile_db_from_log(cclog, info["compile_db"])
    else:
        info.update(outcome="other", first_error=f"build system '{system}' not supported by this driver")
        return info
    if to:
        info["outcome"] = "timeout"
        info["first_error"] = "build timed out"
    elif rc != 0:
        info["outcome"] = "partial"
        info["first_error"] = _first_error(log)
        info["failure_class_if_total"] = classify_failure(log, "build")
    else:
        info["outcome"] = "ok"
        info["first_error"] = None
    if not os.path.exists(info.get("compile_db", "")):
        info["outcome"] = "build-script-failure" if info["outcome"] == "ok" else info["outcome"]
        info["first_error"] = info.get("first_error") or "no compile commands produced"
    elif _cpp_entries(info["compile_db"]) == 0 and info["outcome"] in ("ok", "partial"):
        info["outcome"] = "other"
        info["first_error"] = ("the build compiles no C++ translation unit (header-only code; no test or example "
                               "option found or none built)")
    info["seconds"] = round(time.time() - t0, 1)
    return info


def _cpp_entries(path, within=None):
    """C++ entries of a compile database (only those whose file lies under `within`, if given; CMake's own
    compiler checks under CMakeFiles never count)."""
    try:
        db = json.load(open(path))
    except (OSError, ValueError):
        return 0
    n = 0
    w = os.path.realpath(within) + "/" if within else None
    for e in db:
        f = str(e.get("file", ""))
        if not f.endswith(CPP_EXT) or "/CMakeFiles/" in f:
            continue
        full = os.path.realpath(f if os.path.isabs(f) else os.path.join(e.get("directory", "."), f))
        if w and not full.startswith(w):
            continue
        n += 1
    return n


def project_options(src):
    """CMake options of the project itself that build tests, examples or samples (option(NAME ...))."""
    opts = []
    try:
        txt = open(os.path.join(src, "CMakeLists.txt"), errors="replace").read()
    except OSError:
        return opts
    for m in re.finditer(r"option\s*\(\s*([A-Za-z0-9_]+)", txt):
        name = m.group(1)
        if re.search(r"(TEST|EXAMPLE|SAMPLE|DEMO)", name.upper()) and not re.search(r"(COVERAGE|SANITI|INSTALL|DOC)", name.upper()):
            opts.append(name)
    return sorted(set(opts))


CCI = os.environ.get("CPPFE_CCI", "/home/user/research-work/sampling-cpp/data/cci/recipes")
VCPKG_SRC = os.environ.get("CPPFE_VCPKG_SRC", "/home/user/research-work/sampling-cpp/data/vcpkg")
TOOLS = os.environ.get("CPPFE_TOOLS", "/home/user/research-work/analyzers-cpp/tools")


def _latest_cci_version(recipe):
    """First (newest) entry of config.yml: (version, folder)."""
    try:
        txt = open(os.path.join(recipe, "config.yml")).read()
    except OSError:
        return None, None
    m = re.search(r'versions:\s*\n\s*"?([^":\n]+)"?:\s*\n\s*folder:\s*(\S+)', txt)
    return (m.group(1).strip(), m.group(2).strip().strip('"')) if m else (None, None)


def registry_build(repo, work, log, registry, packages, timeout=1200, jobs=2):
    """Build with the registry's recipe for the package (Conan Center recipe or vcpkg port).

    Conan: the newest recipe version's conanfile is placed next to a copy of the pinned checkout (as
    the recipe's `src` folder) and `conan build` resolves the dependencies (built from source when no
    binary exists), applies the recipe's patches and runs its build(); a compiler wrapper logs every
    compile command. vcpkg: the port's direct dependencies (not the unit's own sub-ports, not vcpkg
    helper ports) are installed with vcpkg, then the ordinary CMake sequence runs with vcpkg's
    toolchain file. Returns None when the registry has no recipe for any of the package names."""
    t0 = time.time()
    names = [n.strip() for n in packages.split(";") if n.strip()]
    if registry == "conan":
        name = next((n for n in names if os.path.isdir(os.path.join(CCI, n))), None)
        if name is None:
            return None
        version, folder = _latest_cci_version(os.path.join(CCI, name))
        if version is None:
            return None
        if os.path.exists(work):
            shutil.rmtree(work)
        os.makedirs(work)
        root = os.path.join(work, "recipe")
        shutil.copytree(os.path.join(CCI, name, folder), root)
        src = os.path.join(root, "src")
        if os.path.exists(src):
            shutil.rmtree(src)
        shutil.copytree(repo, src, symlinks=True, ignore=shutil.ignore_patterns(".git"))
        build = os.path.join(root, "build")
        cc, cxx = write_wrappers(os.path.join(work, "bin"))
        cclog = os.path.join(work, "cc-log.jsonl")
        env = dict(os.environ, CONAN_HOME=os.path.join(TOOLS, "conan-home"), CC="clang", CXX="clang++",
                   CPPFE_CC_LOG=cclog, CPPFE_REAL_CC="clang", CPPFE_REAL_CXX="clang++")
        info = {"system": f"conan recipe {name}/{version}", "recipe": f"conan-center-index recipes/{name}/{folder} {version}",
                "src": src, "build": build, "commands": [], "network_declared": ["Conan Center (recipe dependencies)"],
                "network_used": ["Conan Center (recipe dependencies)"], "executed_project_code": True}
        if not os.path.exists(os.path.join(env["CONAN_HOME"], "profiles", "default")):
            _run(["conan", "profile", "detect", "--force"], work, log, 120, env)
        cmd = ["conan", "build", root, "--version", version, "--build=missing", "-s", "build_type=Release",
               "-c", "tools.build:jobs=%d" % jobs,
               "-c", "tools.build:compiler_executables={'c': '%s', 'cpp': '%s'}" % (cc, cxx),
               "-c", "tools.cmake.cmaketoolchain:extra_variables={'CMAKE_EXPORT_COMPILE_COMMANDS': 'ON'}"]
        rc, dt, to = _run(cmd, root, log, timeout, env)
        info["commands"].append({"cmd": f"conan build (recipe {name}/{version}, --build=missing)", "rc": rc,
                                 "seconds": round(dt, 1)})
        info["compile_db"] = os.path.join(work, "compile_commands.json")
        compile_db_from_log(cclog, info["compile_db"])
        info["seconds"] = round(time.time() - t0, 1)
        if to:
            info.update(outcome="timeout", first_error="conan build timed out")
        elif rc != 0:
            info.update(outcome=classify_failure(log, "build"), first_error=_first_error(log))
        elif _cpp_entries(info["compile_db"], within=src) == 0:
            info.update(outcome="other", first_error="the recipe compiled no C++ translation unit of the checkout")
        else:
            info.update(outcome="ok", first_error=None)
        return info
    if registry == "vcpkg":
        name = next((n for n in names if os.path.isdir(os.path.join(VCPKG_SRC, "ports", n))), None)
        if name is None:
            return None
        vroot = os.path.join(TOOLS, "vcpkg")
        vexe = os.path.join(vroot, "vcpkg")
        if not os.path.exists(vexe):
            if not os.path.exists(vroot):
                shutil.copytree(VCPKG_SRC, vroot, symlinks=True, ignore=shutil.ignore_patterns(".git"))
            _run(["sh", os.path.join(vroot, "bootstrap-vcpkg.sh"), "-disableMetrics"], vroot, log, 600, dict(os.environ))
        info = {"system": f"vcpkg port {name}", "recipe": f"vcpkg ports/{name}", "commands": [],
                "network_declared": ["vcpkg (port dependencies)"], "network_used": [], "executed_project_code": True,
                "src": os.path.join(work, "src"), "build": os.path.join(work, "build")}
        if not os.path.exists(vexe):
            info.update(outcome="other", first_error="vcpkg could not be bootstrapped", seconds=round(time.time() - t0, 1))
            return info
        try:
            man = json.load(open(os.path.join(vroot, "ports", name, "vcpkg.json")))
        except (OSError, ValueError):
            man = {}
        prefix = name.split("-")[0]
        deps = []
        for d in man.get("dependencies", []):
            dn = d if isinstance(d, str) else d.get("name")
            if not dn or dn.startswith("vcpkg-") or dn == prefix or dn.startswith(prefix + "-") and prefix != "boost":
                continue
            if isinstance(d, dict) and d.get("host"):
                continue
            deps.append(dn)
        inst = os.path.join(TOOLS, "vcpkg-installed")
        if deps:
            rc, dt, to = _run([vexe, "install", "--x-install-root=" + inst, "--triplet", "x64-linux"] + deps, vroot, log,
                              timeout, dict(os.environ, VCPKG_MAX_CONCURRENCY=str(jobs), VCPKG_DISABLE_METRICS="1"))
            info["commands"].append({"cmd": "vcpkg install " + " ".join(deps), "rc": rc, "seconds": round(dt, 1)})
            info["network_used"].append("vcpkg: sources of the port's dependencies")
            if rc != 0 or to:
                info.update(outcome="timeout" if to else classify_failure(log, "build"), first_error=_first_error(log),
                            seconds=round(time.time() - t0, 1))
                return info
        rest = max(60, timeout - int(time.time() - t0))
        os.environ["CPPFE_EXTRA_CMAKE"] = (f"-DCMAKE_TOOLCHAIN_FILE={vroot}/scripts/buildsystems/vcpkg.cmake;"
                                           f"-DVCPKG_INSTALLED_DIR={inst};-DVCPKG_MANIFEST_MODE=OFF")
        try:
            sub = f_build(repo, work, log, timeout=rest, jobs=jobs)
        finally:
            os.environ.pop("CPPFE_EXTRA_CMAKE", None)
        sub["commands"] = info["commands"] + sub.get("commands", [])
        sub["system"] = f"vcpkg port {name} dependencies + {sub.get('system')}"
        sub["recipe"] = info["recipe"]
        sub["network_used"] = info["network_used"] + sub.get("network_used", [])
        sub["seconds"] = round(time.time() - t0, 1)
        return sub
    return None


def load_compile_db(path):
    try:
        with open(path) as f:
            db = json.load(f)
    except (OSError, ValueError):
        return []
    out = []
    for e in db:
        args = e.get("arguments") or shlex.split(e.get("command", ""))
        out.append({"directory": e.get("directory", "."), "file": e.get("file"), "arguments": args})
    return out


def clang_args_from_command(args, file):
    """Drop the compiler, output and compile-only flags; keep everything that changes the parse."""
    out = []
    skip = False
    for i, a in enumerate(args[1:], 1):
        if skip:
            skip = False
            continue
        if a in ("-o", "-MF", "-MT", "-MQ"):
            skip = True
            continue
        if a in ("-c", "-MD", "-MMD", "-M", "-MM", "-MP") or a.startswith("-o") and len(a) > 2 and not a.startswith("-o-"):
            continue
        if a == file or os.path.basename(a) == os.path.basename(file) and a.endswith(CPP_EXT):
            continue
        if a.startswith("-W") and not a.startswith("-Wl,") or a.startswith("-fdiagnostics") or a == "-Werror":
            continue
        out.append(a)
    rd = clang_resource_dir()
    if rd and "-resource-dir" not in out:
        out += ["-resource-dir", rd]
    return out + ["-Wno-everything", "-ferror-limit=0"]


def f_semantics(repo, work, log, timeout=1200, jobs=2, run_tidy=True, c_for_index=None, keep_build=False,
                registry=None, packages=None, extract_budget=600):
    """Build, then parse every C++ translation unit of the compile database with its own command."""
    files = list_files(repo)
    info = None
    if registry in ("conan", "vcpkg") and packages:
        info = registry_build(repo, work, log, registry, packages, timeout=timeout, jobs=jobs)
        if info is not None and info.get("outcome") not in ("ok", "partial"):
            # the recipe did not build: the ordinary sequence, within the remaining time
            first = info
            rest = max(60, timeout - int(first.get("seconds") or 0))
            log2 = log + ".sequence"
            open(log2, "w").close()
            info = f_build(repo, work, log2, timeout=rest, jobs=jobs)
            with open(log, "a") as lf, open(log2, errors="replace") as l2:
                lf.write("\n[cppfe] registry recipe did not build; the project's own build follows\n")
                lf.write(l2.read())
            info["registry_attempt"] = {k: first.get(k) for k in ("outcome", "first_error", "system", "commands", "recipe")}
    if info is None:
        info = f_build(repo, work, log, timeout=timeout, jobs=jobs)
    sem = Semantics("F", [info["src"]], files)
    stats = {"tus": 0, "tus_with_errors": 0, "tus_fatal": 0, "first_error": None, "tidy_runs": 0, "compile_entries": 0}
    db = load_compile_db(info.get("compile_db", "")) if info.get("compile_db") else []
    seen = set()
    src_real = os.path.realpath(info["src"]) + "/"
    t_parse = time.time()
    stats["timed_out"] = False
    for e in db:
        if time.time() - t_parse > extract_budget:
            stats["timed_out"] = True
            break
        f = e["file"]
        full = f if os.path.isabs(f) else os.path.join(e["directory"], f)
        full = os.path.realpath(full)
        if not full.endswith(CPP_EXT) or not full.startswith(src_real):
            continue
        if full in seen:
            continue     # one parse per source (the first configuration in the database)
        if sem.rel(full) is None:
            continue     # a fetched dependency (e.g. a submodule): not part of the analysed checkout
        seen.add(full)
        stats["compile_entries"] += 1
        args = clang_args_from_command(e["arguments"], f)
        st = sem.add_tu(full, args, cwd=e["directory"] if os.path.isdir(e["directory"]) else None)
        _count(stats, st)
        if run_tidy and c_for_index:
            rel = sem.rel(full)
            _tidy(sem, full, rel, None, info["build"], c_for_index, stats, cwd=e["directory"])
    stats["files_covered"] = len(sem.covered)
    if not keep_build:
        for d in (info["build"], info["src"]):
            shutil.rmtree(d, ignore_errors=True)
        info["build_tree_deleted"] = True
    return sem, stats, info
