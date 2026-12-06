"""Driving the compiler for P3 (no project build) and F (the project's own build).

P3: the repository's Swift files are copied into a scratch directory (imports of modules that are
not available are blanked with spaces of the same length, so byte offsets and anchors do not
change), grouped into modules (SwiftPM target directories, otherwise app code / test code), and
type-checked with `swiftc -frontend -dump-ast -dump-ast-format json` against the standard library
and the toolchain's core libraries only.  Errors are tolerated and counted.

F: the repository is copied into a scratch directory and built with its own build system
(`swift build` for SwiftPM packages; `xcodebuild` for Apple-platform units on macOS).  The
compiler invocations of the build are read from the verbose build log and replayed with
`-dump-ast -dump-ast-format json` instead of code generation, so every type comes from the same
flags, dependencies and module search paths as the build.

Neither level writes inside the analysed checkout.
"""
import concurrent.futures as cf
import json
import os
import platform as pyplatform
import re
import shlex
import shutil
import subprocess
import time

from . import platform as plat
from . import compiler
from .platform import imports_of

TOOLCHAIN_LINUX_MODULES = {"Swift", "Foundation", "FoundationEssentials", "FoundationInternationalization",
                           "FoundationNetworking", "FoundationXML", "Dispatch", "Glibc", "Musl", "XCTest", "Testing",
                           "Observation", "RegexBuilder", "Synchronization", "Distributed", "_Concurrency",
                           "_StringProcessing", "_Differentiation", "Cxx", "CxxStdlib", "Android", "Bionic",
                           "_Volatile", "Runtime", "os", "SwiftOnoneSupport"}


def tool(name):
    tc = os.environ.get("SWIFT_TOOLCHAIN_BIN")
    if tc and os.path.exists(os.path.join(tc, name)):
        return os.path.join(tc, name)
    p = shutil.which(name)
    if p:
        return p
    if pyplatform.system() == "Darwin":
        try:
            return subprocess.run(["xcrun", "--find", name], capture_output=True, text=True, timeout=60).stdout.strip()
        except Exception:
            return name
    return name


def host_platform():
    return "macos" if pyplatform.system() == "Darwin" else "linux"


def toolchain_version():
    try:
        r = subprocess.run([tool("swiftc"), "--version"], capture_output=True, text=True, timeout=60)
        return (r.stdout or r.stderr).strip().splitlines()[0] if (r.stdout or r.stderr) else None
    except Exception as ex:
        return f"unavailable: {ex}"


# ============================================================================ module grouping (P3)
def guess_modules(repo, files):
    """SwiftPM target directories when a manifest exists, else app code and test code."""
    mods = {}
    manifest = os.path.exists(os.path.join(repo, "Package.swift"))
    test_re = re.compile(r"(^|/)(Tests?|tests?|UITests|[^/]*Tests)(/|$)")
    for f in files:
        if f.endswith("Package.swift") or "/Package@swift" in f or f.startswith("Package@swift"):
            continue
        parts = f.split("/")
        name = None
        if manifest and len(parts) >= 3 and parts[0] in ("Sources", "Tests", "Source", "Plugins", "Examples"):
            name = parts[1]
        if name is None:
            name = "AppTests" if test_re.search(f) else "App"
        base = f.split("/")[-1]
        if base in ("main.swift", "LinuxMain.swift") or ".playground/" in f or f.endswith(".swiftpm"):
            # files with top-level code are type-checked as their own script-mode module
            name = "Script_" + re.sub(r"[^A-Za-z0-9_]", "_", f)
        name = re.sub(r"[^A-Za-z0-9_]", "_", name) or "M"
        if name[0].isdigit():
            name = "M" + name
        mods.setdefault(name, []).append(f)
    return mods


def blank_imports(src, available):
    """Replace `import X` of unavailable modules with spaces (same byte length)."""
    out = bytearray(src)
    blanked = []
    for m in plat.IMPORT_RE.finditer(src):
        mod = m.group(1).decode()
        if mod not in available:
            s, e = m.start(), m.end()
            # blank the whole import declaration up to the end of the line
            le = src.find(b"\n", e)
            le = len(src) if le < 0 else le
            for i in range(s, le):
                if out[i] not in (10, 13):
                    out[i] = 32
            blanked.append(mod)
    return bytes(out), blanked


def run_dump(cmd, primaries, all_files, cwd, timeout):
    """One frontend invocation; returns (asts, stderr, rc, seconds)."""
    args = list(cmd)
    for p in primaries:
        args += ["-primary-file", p]
    others = [f for f in all_files if f not in set(primaries)]
    args += others
    t0 = time.time()
    try:
        r = subprocess.run(args, cwd=cwd, capture_output=True, timeout=timeout)
        out = r.stdout.decode("utf-8", "replace")
        err = r.stderr.decode("utf-8", "replace")
        rc = r.returncode
    except subprocess.TimeoutExpired as ex:
        out = (ex.stdout or b"").decode("utf-8", "replace") if isinstance(ex.stdout, bytes) else ""
        err = "timeout"
        rc = -9
    asts = list(compiler.iter_json_stream(out))
    return asts, err, rc, time.time() - t0


def dump_module(base_cmd, files, cwd, jobs, timeout, batch=30):
    """Dump the typed AST of every file of a module in batches of primary files."""
    asts = {}
    errors = []
    batches = [files[i:i + batch] for i in range(0, len(files), batch)]
    with cf.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        futs = [ex.submit(run_dump, base_cmd, b, files, cwd, timeout) for b in batches]
        for fu in futs:
            a, err, rc, secs = fu.result()
            for sf in a:
                asts[sf.get("filename")] = sf
            if rc != 0:
                errors.append({"rc": rc, "errors": err.count(": error:"), "first": first_error(err)})
    return asts, errors


def first_error(err):
    for line in err.splitlines():
        if ": error:" in line or line.startswith("error:"):
            return line.strip()[:400]
    return err.strip().splitlines()[0][:400] if err.strip() else None


# ============================================================================ P3
def p3(repo, ffs, work, opts):
    files = sorted(ffs.keys())
    if os.path.exists(os.path.join(work, "build.log")):
        os.remove(os.path.join(work, "build.log"))
    src_dir = os.path.join(work, "p3src")
    if os.path.exists(src_dir):
        shutil.rmtree(src_dir)
    os.makedirs(src_dir)
    mods = guess_modules(repo, files)
    available = set(TOOLCHAIN_LINUX_MODULES)
    if host_platform() == "macos":
        available |= plat.APPLE_ONLY | {"Darwin", "ObjectiveC"}
    blanked = {}
    for f in files:
        with open(os.path.join(repo, f), "rb") as fh:
            src = fh.read()
        new, bl = blank_imports(src, available)
        for b in bl:
            blanked[b] = blanked.get(b, 0) + 1
        dst = os.path.join(src_dir, f)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "wb") as fh:
            fh.write(new)
    asts = {}
    errs = []
    t0 = time.time()
    # hard limit for the whole unit (D-023: 15 minutes for P3, syntax facts included), not per module
    unit_start = getattr(opts, "unit_start", t0)
    unit_limit = getattr(opts, "unit_time_limit", 900)
    timed_out = False
    skipped_mods = 0
    for name, mfiles in sorted(mods.items()):
        remaining = unit_limit - (time.time() - unit_start)
        if remaining <= 5:
            timed_out = True
            skipped_mods += 1
            continue
        cmd = [tool("swiftc"), "-frontend", "-dump-ast", "-dump-ast-format", "json", "-module-name", name]
        if not name.startswith("Script_"):
            cmd.append("-parse-as-library")
        if host_platform() == "macos":
            sdk = subprocess.run(["xcrun", "--show-sdk-path"], capture_output=True, text=True).stdout.strip()
            if sdk:
                cmd += ["-sdk", sdk]
        a, e = dump_module(cmd, mfiles, src_dir, opts.jobs, int(min(opts.timeout, 600, remaining)))
        if any(x.get("rc") == -9 for x in e) and unit_limit - (time.time() - unit_start) <= 5:
            timed_out = True
        with open(os.path.join(work, "build.log"), "a") as lf:
            lf.write(f"module {name}: {len(mfiles)} files, {len(a)} dumped\n")
            for x in e:
                lf.write(f"  rc={x['rc']} errors={x['errors']} first={x.get('first')}\n")
        asts.update(a)
        for x in e:
            x["module"] = name
        errs.extend(e)
    typed = sorted(p for p in asts if p in ffs)
    stats = {"compiler_seconds": round(time.time() - t0, 2), "modules": len(mods),
             "files_typechecked": len(typed), "typed_files": typed,
             "typed_share": round(len(typed) / len(files), 4) if files else 0.0,
             "unit_time_limit_seconds": unit_limit, "unit_timed_out": timed_out, "modules_skipped_time": skipped_mods,
             "imports_blanked": blanked,
             "compiler_errors": sum(x["errors"] for x in errs),
             "compiler_first_error": next((x["first"] for x in errs if x.get("first")), None),
             "network_used": False, "project_code_run": False}
    # outcome for P3: ok when every file was dumped without errors
    if timed_out and not asts:
        stats["build_outcome"] = "timeout"
    elif timed_out:
        stats["build_outcome"] = "partial"
    elif not asts:
        stats["build_outcome"] = "other"
    elif errs:
        stats["build_outcome"] = "partial"
    else:
        stats["build_outcome"] = "ok"
    return asts, stats, set(mods)


# ============================================================================ F
DRIVER_KEEP_WITH_ARG = {"-module-name", "-I", "-F", "-target", "-sdk", "-swift-version", "-D", "-Xcc",
                        "-module-cache-path", "-package-name", "-enable-upcoming-feature",
                        "-enable-experimental-feature", "-plugin-path", "-load-plugin-executable",
                        "-load-plugin-library", "-external-plugin-path", "-Xfrontend", "-vfsoverlay",
                        "-resource-dir", "-Fsystem", "-Isystem", "-target-variant", "-default-isolation",
                        "-application-extension-library", "-in-process-plugin-server-path", "-Xllvm",
                        "-import-objc-header", "-strict-concurrency", "-swift-module-file", "-L", "-l"}
DRIVER_KEEP_FLAGS = {"-parse-as-library", "-enable-testing", "-application-extension", "-enable-bare-slash-regex",
                     "-enable-library-evolution", "-disable-implicit-concurrency-module-import",
                     "-disable-implicit-string-processing-module-import", "-static", "-warn-concurrency",
                     "-enable-actor-data-race-checks", "-Onone", "-O", "-Osize", "-Ounchecked",
                     "-disable-autolinking-runtime-compatibility-concurrency"}
DROP_ARG_PREFIX = ("-strict-concurrency=", "-swift-version=")


def driver_to_frontend(args, cwd):
    """A `swiftc` driver command line of the build -> (frontend base command, source files)."""
    out = [tool("swiftc"), "-frontend", "-dump-ast", "-dump-ast-format", "json"]
    sources = []
    i = 0
    mod = None
    while i < len(args):
        a = args[i]
        if a.startswith("@"):
            p = a[1:]
            p = p if os.path.isabs(p) else os.path.join(cwd, p)
            try:
                with open(p) as fh:
                    for line in fh:
                        line = line.strip().strip('"')
                        if line.endswith(".swift"):
                            sources.append(line)
                        elif line:
                            # response files may also carry flags
                            pass
            except OSError:
                pass
            i += 1
            continue
        if a.endswith(".swift") and not a.startswith("-"):
            sources.append(a)
            i += 1
            continue
        if a in DRIVER_KEEP_WITH_ARG and i + 1 < len(args):
            if a == "-Xfrontend":
                nxt = args[i + 1]
                if nxt in ("-experimental-skip-non-inlinable-function-bodies", "-emit-reference-dependencies",
                           "-serialize-debugging-options") or nxt.startswith("-experimental-skip"):
                    i += 2
                    continue
                out.append(nxt)
            else:
                out += [a, args[i + 1]]
            if a == "-module-name":
                mod = args[i + 1]
            i += 2
            continue
        if a in DRIVER_KEEP_FLAGS:
            out.append(a)
        elif a.startswith("-strict-concurrency=") or a.startswith("-enable-upcoming-feature=") or \
                a.startswith("-D") and len(a) > 2:
            out.append(a)
        i += 1
    sources = [s if os.path.isabs(s) else os.path.normpath(os.path.join(cwd, s)) for s in sources]
    return out, sources, mod


def parse_build_log(log, default_cwd):
    """swiftc driver invocations in a verbose SwiftPM or xcodebuild log -> [(args, cwd)]."""
    cmds = []
    cwd = default_cwd
    for line in log.splitlines():
        s = line.strip()
        if s.startswith("cd "):
            cwd = s[3:].strip().strip('"')
            continue
        if "builtin-SwiftDriver -- " in s:
            s = s.split("builtin-SwiftDriver -- ", 1)[1]
        if not re.search(r"(^|/)swiftc(\s|$)", s.split(" ")[0] if s else ""):
            continue
        if "-module-name" not in s or "-dump-ast" in s:
            continue
        try:
            args = shlex.split(s)
        except ValueError:
            continue
        cmds.append((args[1:], cwd))
    # one command per module (the last one wins)
    by_mod = {}
    for args, c in cmds:
        try:
            m = args[args.index("-module-name") + 1]
        except (ValueError, IndexError):
            continue
        by_mod[m] = (args, c)
    return by_mod


def copy_repo(repo, dst):
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(repo, dst, symlinks=True, ignore=shutil.ignore_patterns(".git", ".build", "DerivedData"))


def run_logged(cmd, cwd, timeout, log_path, env=None):
    t0 = time.time()
    with open(log_path, "ab") as lf:
        lf.write(("\n$ " + " ".join(shlex.quote(c) for c in cmd) + "\n").encode())
        lf.flush()
        try:
            r = subprocess.run(cmd, cwd=cwd, stdout=lf, stderr=subprocess.STDOUT, timeout=timeout, env=env)
            rc = r.returncode
        except subprocess.TimeoutExpired:
            rc = -9
        except FileNotFoundError as ex:
            lf.write(f"command not found: {ex}\n".encode())
            rc = 127
    return rc, time.time() - t0


def classify_failure(log):
    errs = [x for x in log.splitlines() if re.search(r"\berror\b:", x)]
    # decide by the first error first; the whole log only as a fallback
    for l in errs[:3] + [log]:
        c = _classify(l)
        if c != "other":
            return c
    return "other"


def _classify(log):
    l = log
    if re.search(r"(could not find a branch named|couldn't find remote ref|Failed to resolve dependencies|"
                 r"fatal: (repository|unable to access)|revision .* does not exist)", l, re.I):
        return "dependency-failure"
    if re.search(r"SWIFT_VERSION '[^']*' is unsupported", l):
        return "toolchain-mismatch"
    if re.search(r"error: (the package at|failed to clone|Failed to clone|could not resolve|"
                 r"package resolution failed|Dependencies could not be resolved|unable to access)", l, re.I) or \
            "Could not resolve package dependencies" in l or "failed downloading" in l:
        return "dependency-failure"
    if re.search(r"(package '.*' is using Swift tools version .* but the installed version is|"
                 r"requires a minimum Swift tools version|compiled with Swift .* cannot be imported|"
                 r"is not supported by this toolchain|Unable to find a destination matching|"
                 r"requires a newer version of|SDK .* cannot be located)", l, re.I):
        return "toolchain-mismatch"
    if re.search(r"no such module '(UIKit|AppKit|SwiftUI|Cocoa|WatchKit)'", l):
        return "platform-unsupported"
    if re.search(r"(error: .*\.swift:\d+:\d+: error:|\.swift:\d+:\d+: error:|Compiling .* failed|"
                 r"\*\* BUILD FAILED \*\*|error: emit-module command failed|Command SwiftCompile failed|"
                 r"Build input files? cannot be found|PhaseScriptExecution|No such file or directory)", l):
        return "build-script-failure"
    return "other"


def first_log_error(log):
    lines = log.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("The following build commands failed:") and i + 1 < len(lines):
            # xcodebuild's summary names the failing step when no compiler error line exists
            first = next((l for l in lines if re.search(r"\berror\b[:]", l) and "warning" not in l), None)
            return (first or lines[i + 1]).strip()[:400]
    for line in lines:
        if re.search(r"\berror\b[:]", line) and "warning" not in line:
            return line.strip()[:400]
    return None


def swiftpm_build(pkg, work, opts, log_path):
    scratch = os.path.join(work, "scratch")
    base = [tool("swift"), "build", "--package-path", pkg, "--scratch-path", scratch, "-j", str(opts.jobs), "-v"]
    rc, secs = run_logged(base + ["--build-tests"], pkg, opts.timeout, log_path)
    tests = rc == 0
    if rc != 0 and rc != -9:
        rc2, secs2 = run_logged(base, pkg, max(60, opts.timeout - int(secs)), log_path)
        secs += secs2
        rc = rc2
    return rc, secs, tests


def find_container(pkg):
    """Top-most workspace (not a project's own) or project in the checkout copy."""
    for kind, suffix in (("-workspace", ".xcworkspace"), ("-project", ".xcodeproj")):
        best = None
        for root, dirs, files in os.walk(pkg):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("Pods", "Carthage", "DerivedData", "build")]
            for d in sorted(dirs):
                if d.endswith(suffix) and not d.endswith("project.xcworkspace"):
                    p = os.path.join(root, d)
                    depth = p.count(os.sep)
                    if best is None or depth < best[0]:
                        best = (depth, p)
        if best:
            return (kind, best[1])
    return None


def guess_destination(scheme, imps):
    n = (scheme or "").lower()
    if "macos" in n or "osx" in n or n.endswith("mac"):
        return "generic/platform=macOS"
    if "tvos" in n:
        return "generic/platform=tvOS Simulator"
    if "watchos" in n or "watch" in n:
        return "generic/platform=watchOS Simulator"
    ios_only = {"UIKit", "WatchKit", "MessageUI", "CarPlay", "ARKit", "SafariServices"}
    mac_only = {"AppKit", "Cocoa", "ServiceManagement", "IOKit", "ScreenCaptureKit"}
    if imps & mac_only and not imps & ios_only:
        return "generic/platform=macOS"
    return "generic/platform=iOS Simulator"


def own_module_built(log_path, pkg_real, start=0):
    """Did the build (log from byte `start` on) compile a Swift module whose sources lie in the copy?"""
    try:
        with open(log_path, "rb") as fh:
            fh.seek(start)
            log = fh.read().decode("utf-8", "replace")
    except OSError:
        return False
    for mod, (args, cwd) in parse_build_log(log, pkg_real).items():
        _, sources, _ = driver_to_frontend(args, cwd)
        if any(os.path.realpath(x).startswith(pkg_real + os.sep) for x in sources):
            return True
    return False


def xcode_build(pkg, work, opts, log_path, scan, container, budget):
    """xcodebuild for Apple-platform units (macOS runners only).  container None = package mode."""
    dd = os.path.join(work, "DerivedData")
    info = {"container": os.path.relpath(container[1], pkg) if container else "Package.swift"}
    lst_cmd = ["xcodebuild", "-list", "-json"] + (list(container) if container else [])
    try:
        r = subprocess.run(lst_cmd, cwd=pkg, capture_output=True, text=True, timeout=300)
        j = json.loads(r.stdout[r.stdout.find("{"):]) if "{" in r.stdout else {}
    except Exception as ex:
        j = {}
        info["list_error"] = str(ex)[:200]
    schemes = (j.get("workspace") or j.get("project") or {}).get("schemes") or []
    info["schemes"] = schemes[:20]
    imps = set(scan.get("apple_imports", []))
    common = ["CODE_SIGNING_ALLOWED=NO", "CODE_SIGNING_REQUIRED=NO", "CODE_SIGN_IDENTITY=",
              "COMPILER_INDEX_STORE_ENABLE=NO", "SWIFT_COMPILATION_MODE=singlefile"]
    rc, secs, tried = 1, 0, []
    # prefer schemes of the project's own targets (package dependencies also appear as schemes),
    # then library/app schemes over demo and test schemes
    targets = set((j.get("project") or {}).get("targets") or [])
    cname = os.path.splitext(os.path.basename(container[1]))[0] if container else None
    own = lambda x: x in targets or x == cname
    order = sorted(schemes, key=lambda x: (0 if x == cname else (1 if own(x) else 2),
                                           ("test" in x.lower()) * 2 + ("demo" in x.lower() or "example" in x.lower()), x))
    pkg_real = os.path.realpath(pkg)
    for sch in (order[:3] if order else [None]):
        dest = guess_destination(sch, imps)
        if sch:
            cmd = ["xcodebuild"] + (list(container) if container else []) + ["-scheme", sch, "-destination", dest,
                   "-derivedDataPath", dd, "-skipPackagePluginValidation", "-skipMacroValidation", "build"] + common
        else:
            cmd = ["xcodebuild"] + (list(container) if container else []) + ["-alltargets", "-sdk",
                   "iphonesimulator" if "iOS" in dest else "macosx", "build", "SYMROOT=" + os.path.join(work, "sym")] + common
        start = os.path.getsize(log_path) if os.path.exists(log_path) else 0
        rc, s2 = run_logged(cmd, pkg, max(60, budget - int(secs)), log_path)
        secs += s2
        tried.append({"scheme": sch, "destination": dest, "rc": rc})
        if rc == 0 and not own_module_built(log_path, pkg_real, start):
            tried[-1]["note"] = "built no module of the checkout"
            rc = 1
            continue
        if rc == 0 or rc == -9 or secs > budget:
            break
    info["attempts"] = tried
    if rc == 0 and tried and tried[0]["rc"] != 0:
        info["preferred_scheme_failed"] = True     # outcome `partial` (build-env.md)
    return rc, secs, info


def full(repo, ffs, work, opts):
    scan = plat.scan(repo)
    host = host_platform()
    stats = {"platform_scan": scan, "host_platform": host, "network_used": False, "project_code_run": False}
    if scan["needs_apple_platform"] and host != "macos":
        stats["build_outcome"] = "platform-unsupported"
        stats["first_error"] = f"needs an Apple platform (imports: {', '.join(scan['apple_imports'][:8]) or 'Xcode project only'}); run on macOS (ci/swift)"
        return {}, stats, set()
    pkg = os.path.join(work, "pkg")
    copy_repo(repo, pkg)
    log_path = os.path.join(work, "build.log")
    if os.path.exists(log_path):
        os.remove(log_path)
    has_manifest = os.path.exists(os.path.join(pkg, "Package.swift"))
    if not has_manifest and scan.get("manifests"):
        # D-023: a manifest below the repository root (the shallowest one) is the package to build
        sub = os.path.dirname(scan["manifests"][0])
        if sub:
            pkg = os.path.join(pkg, sub)
            has_manifest = True
            stats["manifest"] = scan["manifests"][0]
    if not has_manifest and not scan["xcode_projects"] and getattr(opts, "synth_package", False):
        # a directory of loose Swift files (the conformance corpus): build it as one SwiftPM target
        with open(os.path.join(pkg, "Package.swift"), "w") as fh:
            fh.write('// swift-tools-version:5.9\nimport PackageDescription\n'
                     'let package = Package(name: "Unit", targets: [.target(name: "Unit", path: ".", '
                     'exclude: ["Package.swift"])])\n')
        has_manifest = True
        stats["synthesized_manifest"] = True
    t0 = time.time()
    stats["project_code_run"] = True   # build scripts, plugins and macros of the project run during the build
    builds = []
    ios_like = bool(set(scan.get("apple_imports", [])) & {"UIKit", "WatchKit", "MessageUI", "CarPlay", "ARKit",
                                                          "SafariServices", "WidgetKit"})
    if has_manifest:
        stats["build_system"] = "swiftpm"
        with open(os.path.join(pkg, "Package.swift"), errors="replace") as fh:
            stats["network_used"] = ".package(" in fh.read()
        if host == "macos" and ios_like:
            # an iOS package: `swift build` would build it for macOS, where UIKit code is often compiled out
            rc, secs, tests = 1, 0.0, False
        else:
            rc, secs, tests = swiftpm_build(pkg, work, opts, log_path)
            builds.append({"system": "swiftpm", "rc": rc})
        stats["built_tests"] = tests
        if rc != 0 and host == "macos" and rc != -9:
            # Apple-platform package: build it through xcodebuild in package mode (a root .xcodeproj in the
            # scratch copy would otherwise take precedence, so it is moved aside there)
            for d in os.listdir(pkg):
                if d.endswith(".xcodeproj") or (d.endswith(".xcworkspace")):
                    os.rename(os.path.join(pkg, d), os.path.join(pkg, d + ".aside"))
            stats["build_system"] = "xcodebuild (package)"
            rc, s2, info = xcode_build(pkg, work, opts, log_path, scan, None, max(60, opts.timeout - int(secs)))
            stats["xcodebuild"] = info
            builds.append({"system": "xcodebuild-package", "rc": rc})
    elif host == "macos":
        stats["build_system"] = "xcodebuild"
        stats["network_used"] = True   # xcodebuild resolves package dependencies if the project has any
        container = find_container(pkg)
        rc, secs, info = xcode_build(pkg, work, opts, log_path, scan, container, opts.timeout)
        stats["xcodebuild"] = info
        builds.append({"system": "xcodebuild", "rc": rc})
    else:
        stats["build_outcome"] = "other"
        stats["first_error"] = "no Package.swift and not on macOS"
        return {}, stats, set()
    if host == "macos" and has_manifest and rc != -9:
        # example or demo apps of a package live in their own Xcode projects: build them too
        nested = None
        for root, dirs, files in os.walk(pkg):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("Pods", "Carthage", "DerivedData")]
            if root == pkg:
                continue
            projs = sorted(d for d in dirs if d.endswith(".xcodeproj"))
            if projs:
                nested = ("-project", os.path.join(root, projs[0]))
                break
        spent = time.time() - t0
        if nested and spent < opts.timeout * 0.6:
            rc2, s2, info2 = xcode_build(pkg, work, opts, log_path, scan, nested, int(opts.timeout - spent))
            stats["xcodebuild_nested"] = info2
            builds.append({"system": "xcodebuild-nested", "rc": rc2})
    stats["builds"] = builds
    stats["build_seconds"] = round(time.time() - t0, 2)
    with open(log_path, errors="replace") as fh:
        log = fh.read()
    by_mod = parse_build_log(log, pkg)
    stats["build_modules"] = sorted(by_mod)
    if "command not found:" in log and not by_mod:
        stats["build_outcome"] = "other"
        stats["first_error"] = next(l for l in log.splitlines() if "command not found:" in l)[:300]
        return {}, stats, set()
    if rc == -9:
        stats["build_outcome"] = "timeout"
    elif rc == 0:
        # partial: the SwiftPM build of the test targets failed and only the library targets built
        partial = stats.get("build_system") == "swiftpm" and not stats.get("built_tests", True)
        failed_extra = any(b.get("rc") not in (0, None) for b in builds if b.get("system") == "xcodebuild-nested") \
            or any((stats.get(k) or {}).get("preferred_scheme_failed") for k in ("xcodebuild", "xcodebuild_nested"))
        stats["build_outcome"] = "partial" if (partial or failed_extra) else "ok"
    else:
        stats["build_outcome"] = "partial" if by_mod and "BUILD SUCCEEDED" in log else classify_failure(log)
    stats["first_error"] = first_log_error(log) if rc != 0 else None
    managers = [m for m in ("Podfile", "Cartfile") if os.path.exists(os.path.join(pkg, m))]
    if managers:
        stats["dependency_managers"] = managers
        if rc != 0 and stats["build_outcome"] in ("build-script-failure", "other", "partial"):
            # CocoaPods and Carthage are not run by the generic procedure (build-env.md)
            stats["build_outcome"] = "dependency-failure"
            stats["first_error"] = f"{'/'.join(managers)} dependencies are not installed by the generic procedure; " \
                                   + (stats.get("first_error") or "")
    # replay every module's compiler invocation with -dump-ast
    asts = {}
    errs = []
    repo_mods = set()
    pkg_real = os.path.realpath(pkg)
    t1 = time.time()
    for mod, (args, cwd) in sorted(by_mod.items()):
        base, sources, m = driver_to_frontend(args, cwd)
        mine = []
        for s in sources:
            rs = os.path.realpath(s)
            if rs.startswith(pkg_real + os.sep):
                mine.append(rs)
        if not mine:
            continue   # a dependency's module (checked out under the scratch path)
        repo_mods.add(mod)
        if "-module-cache-path" not in base:
            base += ["-module-cache-path", os.path.join(work, "module-cache")]
        a, e = dump_module(base, sources, cwd, opts.jobs, 600)
        for fn, sf in a.items():
            rf = os.path.realpath(fn if os.path.isabs(fn) else os.path.join(cwd, fn))
            if rf.startswith(pkg_real + os.sep):
                asts[os.path.relpath(rf, pkg_real).replace(os.sep, "/")] = sf
        for x in e:
            x["module"] = mod
        errs.extend(e)
    stats["dump_seconds"] = round(time.time() - t1, 2)
    typed = sorted(p for p in asts if p in ffs)
    stats["files_typechecked"] = len(typed)
    stats["typed_files"] = typed
    stats["typed_share"] = round(len(typed) / len(ffs), 4) if ffs else 0.0
    # FE-f-dump-coverage: the share of the unit's files the build actually type-checked; the analysis
    # conditions on it (a build that typed under half of the files is not counted as reaching the unit)
    stats["reach"] = "full" if stats["typed_share"] >= 0.999 else ("majority" if stats["typed_share"] >= 0.5
                                                                    else ("minority" if typed else "none"))
    stats["dump_errors"] = sum(x["errors"] for x in errs)
    stats["dump_first_error"] = next((x["first"] for x in errs if x.get("first")), None)
    if stats["build_outcome"] in ("ok", "partial") and not typed:
        # the build ran but no file of the unit was type-checked: F has not reached the unit
        stats["first_error"] = stats.get("first_error") or "build finished but no compiler invocation of the unit's files could be replayed"
        stats["build_outcome_raw"] = stats["build_outcome"]
        stats["build_outcome"] = "other"
    return asts, stats, repo_mods


def compiler_facts(level, repo, ffs, facts, opts):
    work = os.path.abspath(opts.work or os.path.join(os.environ.get("TMPDIR", "/tmp"), "swiftfe-work"))
    if os.path.realpath(work).startswith(os.path.realpath(repo) + os.sep):
        raise SystemExit("the work directory must not be inside the analysed checkout")
    os.makedirs(work, exist_ok=True)
    if level == "P3":
        asts, stats, mods = p3(repo, ffs, work, opts)
        asts = {k: v for k, v in asts.items()}
    else:
        asts, stats, mods = full(repo, ffs, work, opts)
        stats.setdefault("typed_files", [])
        stats.setdefault("files_typechecked", 0)
        stats.setdefault("typed_share", 0.0)
    stats["toolchain"] = toolchain_version()
    if asts:
        st = compiler.enrich(level, ffs, asts, tool("swift-demangle"), mods)
        stats["enrichment"] = st
    if not getattr(opts, "keep_work", False):
        for d in ("pkg", "scratch", "DerivedData", "p3src", "sym", "module-cache"):
            p = os.path.join(work, d)
            if os.path.exists(p):
                shutil.rmtree(p, ignore_errors=True)
    return stats
