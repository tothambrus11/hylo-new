#!/usr/bin/env python3
"""Covariate group 1: mechanical covariates read from the source-only checkouts.

Read-only on /home/user/research-work/main-units/<language>/<slug>/.
Writes /home/user/research-work/covariates-work/checkout.csv (repository-level).
Rules are documented in main-study/covariates.md section 2; summary in comments.
"""
import csv, os, re, sys, json

ROOT = "/home/user/research"
UNITS = os.path.join(ROOT, "main-study/units-final.csv")
CO = "/home/user/research-work/main-units"
OUT = "/home/user/research-work/covariates-work/checkout.csv"

# Directories never descended into (vendored, generated, build output, hidden).
SKIP_DIRS = {"third_party", "thirdparty", "third-party", "3rdparty", "3rd_party",
             "3rd-party", "vendor", "vendored", "external", "externals", "extern",
             "deps", "_deps", "node_modules", "pods", "carthage", "build",
             "subprojects", "contrib", "submodules", "dependencies"}
# Directories whose build files do not count for lib/app (tests, examples, ...).
AUX_DIRS = re.compile(r"(^|/)(tests?|testing|unittests?|examples?|samples?|demos?|"
                      r"bench(es|marks?)?|docs?|documentation|tools|scripts|fuzz\w*|"
                      r"playground\w*|tutorials?)(/|$)", re.I)

SRC_EXT = {"cpp": (".cpp", ".cc", ".cxx", ".c++", ".h", ".hpp", ".hh", ".hxx", ".ipp",
                   ".inl", ".mm", ".m", ".tpp"),
           "rust": (".rs",), "swift": (".swift", ".m", ".mm", ".h"), "julia": (".jl",)}

APPLE_FW = ("UIKit AppKit SwiftUI Cocoa CoreData CoreGraphics CoreImage CoreML "
            "CoreLocation MapKit WatchKit Combine StoreKit ARKit AVFoundation AVKit Metal "
            "MetalKit SpriteKit SceneKit QuartzCore Photos PhotosUI CloudKit HealthKit "
            "WidgetKit CoreBluetooth LocalAuthentication UserNotifications CoreMotion "
            "CoreText ImageIO AuthenticationServices GameKit GameplayKit MessageUI Contacts "
            "ContactsUI EventKit SafariServices WebKit Vision NaturalLanguage CryptoKit "
            "Network CoreMedia CoreVideo CoreAudio AudioToolbox IOKit Carbon OSLog "
            "Accelerate CoreServices AppIntents RealityKit SwiftData Intents IntentsUI "
            "PassKit HomeKit CallKit PushKit UniformTypeIdentifiers QuickLook "
            "BackgroundTasks DeviceCheck CoreHaptics CoreNFC Speech TVUIKit").split()
APPLE_SET = set(APPLE_FW)
RUST_APPLE_CRATES = {"objc", "objc2", "cocoa", "core-foundation", "core-graphics",
                     "objc-foundation", "block2", "icrate", "metal", "core-text"}

SWIFT_IMPORT = re.compile(r"^\s*(?:@\w+\s+)*import\s+(?:(?:class|struct|enum|protocol|func|var|let|typealias)\s+)?(\w+)", re.M)
OBJC_IMPORT = re.compile(r"^\s*#\s*(?:import|include)\s*<(\w+)/", re.M)
OSCOND = {
    "rust": re.compile(r"cfg!?\s*\([^)]*\b(target_os|windows|unix|target_family|target_vendor)\b"),
    "swift": re.compile(r"#if[^\n]*\bos\s*\(|#if[^\n]*canImport\s*\("),
    "julia": re.compile(r"Sys\.(iswindows|isapple|islinux|isunix|isbsd)|\bSys\.KERNEL\b"),
    "cpp": re.compile(r"#\s*(?:if|ifdef|ifndef|elif)[^\n]*\b(_WIN32|_WIN64|WIN32|_MSC_VER|__APPLE__|__linux__|__unix__|__ANDROID__|__FreeBSD__|TARGET_OS_\w+)"),
}
NONAPPLE_COND = re.compile(r"os\s*\(\s*(Linux|Windows|Android|FreeBSD|WASI)\s*\)|canImport\s*\(\s*(Glibc|Musl|WinSDK|Android|FoundationNetworking)|"
                           r"__linux__|_WIN32|target_os\s*=\s*\"(linux|windows|android)\"|Sys\.(iswindows|islinux)")

STD_MAP = {"98": 98, "03": 3, "0x": 11, "11": 11, "1y": 14, "14": 14, "1z": 17, "17": 17,
           "2a": 20, "20": 20, "2b": 23, "23": 23, "2c": 26, "26": 26}
STD_ORDER = {98: 0, 3: 1, 11: 2, 14: 3, 17: 4, 20: 5, 23: 6, 26: 7}
STD_RES = [re.compile(r"CMAKE_CXX_STANDARD\s+\"?(98|11|14|17|20|23|26)\b"),
           re.compile(r"CXX_STANDARD\s+\"?(98|11|14|17|20|23|26)\b"),
           re.compile(r"cxx_std_(98|11|14|17|20|23|26)\b"),
           re.compile(r"-std\s*[=:]?\s*(?:c|gnu)\+\+(98|03|0x|11|1y|14|1z|17|2a|20|2b|23|2c|26)\b"),
           re.compile(r"/std:c\+\+(14|17|20|latest)\b"),
           re.compile(r"cpp_std\s*=\s*['\"]?(?:c|gnu|vc)\+\+(98|03|11|14|17|1z|20|2a|23|2b|26)\b"),
           re.compile(r"CONFIG\s*\+?=[^\n]*\bc\+\+(11|14|17|1z|20|2a|23|2b)\b"),
           re.compile(r"cppdialect\s*\"C\+\+(11|14|17|20|23)\"", re.I),
           re.compile(r"set_languages\s*\([^)]*c\+\+(11|14|17|20|23)", re.I)]

BUILD_FILES_CPP = re.compile(r"(^|/)(CMakeLists\.txt|[^/]+\.cmake|meson\.build|meson_options\.txt|"
                             r"(GNU)?[Mm]akefile(\.am|\.in)?|[^/]+\.mk|configure\.(ac|in)|[^/]+\.pro|[^/]+\.pri|"
                             r"BUILD(\.bazel)?|\.bazelrc|WORKSPACE(\.bazel)?|MODULE\.bazel|premake\d?\.lua|"
                             r"xmake\.lua|SConstruct|SConscript|conanfile\.(txt|py)|vcpkg\.json|"
                             r"[^/]+\.vcxproj|build\.zig|wscript|[^/]+\.podspec|Package\.swift|Cargo\.toml|"
                             r"[^/]+\.gyp|BUCK)$")


def walk(base):
    files, top_dirs = [], []
    for dp, dns, fns in os.walk(base):
        rel = os.path.relpath(dp, base)
        rel = "" if rel == "." else rel
        keep = []
        for d in dns:
            if d.startswith(".") or d.lower() in SKIP_DIRS:
                continue
            if d.endswith((".xcodeproj", ".xcworkspace")):
                files.append((rel + "/" if rel else "") + d + "/")
                # keep pbxproj for target types
                pbx = os.path.join(dp, d, "project.pbxproj")
                if os.path.exists(pbx):
                    files.append(((rel + "/") if rel else "") + d + "/project.pbxproj")
                continue
            keep.append(d)
        dns[:] = keep
        if rel == "":
            top_dirs = sorted(keep)
        for f in fns:
            files.append((rel + "/" if rel else "") + f)
    return files, top_dirs


def read(base, rel, limit=2_000_000):
    try:
        p = os.path.join(base, rel)
        if os.path.getsize(p) > limit:
            return ""
        with open(p, "r", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def toml_load(text):
    try:
        import tomllib
        return tomllib.loads(text)
    except Exception:  # noqa
        return None


def build_systems(files):
    names = [f.rsplit("/", 1)[-1] for f in files]
    nameset = set(names)
    bs = []
    if "Cargo.toml" in nameset: bs.append("cargo")
    if "Package.swift" in nameset: bs.append("swiftpm")
    if any(f.endswith((".xcodeproj/", ".xcworkspace/")) for f in files): bs.append("xcode")
    if "Podfile" in nameset or any(n.endswith(".podspec") for n in names): bs.append("cocoapods")
    if "Project.toml" in nameset or "JuliaProject.toml" in nameset: bs.append("julia-project")
    if "CMakeLists.txt" in nameset: bs.append("cmake")
    if "meson.build" in nameset: bs.append("meson")
    if nameset & {"BUILD.bazel", "WORKSPACE", "WORKSPACE.bazel", "MODULE.bazel"} or \
            ("BUILD" in nameset and any(f.endswith(".bzl") for f in files)): bs.append("bazel")
    autot = bool(nameset & {"configure.ac", "configure.in", "Makefile.am"})
    if autot: bs.append("autotools")
    if nameset & {"Makefile", "makefile", "GNUmakefile"} and not autot: bs.append("make")
    other = []
    if any(n.endswith(".pro") for n in names): other.append("qmake")
    if any(re.match(r"premake\d?\.lua$", n) for n in names): other.append("premake")
    if "SConstruct" in nameset: other.append("scons")
    if "xmake.lua" in nameset: other.append("xmake")
    if "build.zig" in nameset: other.append("zig")
    if any(n.endswith((".sln", ".vcxproj", ".vcproj")) for n in names): other.append("msbuild")
    if any(n.endswith(".gyp") for n in names): other.append("gyp")
    if "BUCK" in nameset: other.append("buck")
    if "Cartfile" in nameset: other.append("carthage")
    if nameset & {"build.gradle", "build.gradle.kts"}: other.append("gradle")
    if "wscript" in nameset: other.append("waf")
    if "build.ninja" in nameset: other.append("ninja")
    if other:
        bs.append("other")
    return bs, other


def cargo_deps(manifest):
    """Dependency names of all dependency tables of one Cargo.toml dict."""
    out = set()
    def tabs(d):
        for k in ("dependencies", "dev-dependencies", "build-dependencies"):
            v = d.get(k)
            if isinstance(v, dict):
                for name, spec in v.items():
                    out.add(spec.get("package", name) if isinstance(spec, dict) else name)
    tabs(manifest)
    for t in (manifest.get("target") or {}).values():
        if isinstance(t, dict):
            tabs(t)
    ws = manifest.get("workspace") or {}
    if isinstance(ws.get("dependencies"), dict):
        for name, spec in ws["dependencies"].items():
            out.add(spec.get("package", name) if isinstance(spec, dict) else name)
    return out


def edition_of(m, ws_pkg):
    pkg = m.get("package") or {}
    e = pkg.get("edition")
    if isinstance(e, dict):  # edition.workspace = true
        e = ws_pkg.get("edition")
    if e is None and pkg:
        e = "2015"
    rv = pkg.get("rust-version")
    if isinstance(rv, dict):
        rv = ws_pkg.get("rust-version")
    return (str(e) if e else None), (str(rv) if rv else None)


def swift_era(v):
    try:
        maj, mnr = (int(x) for x in (v.split(".") + ["0"])[:2])
    except ValueError:
        return "unknown"
    if maj < 5: return "<5.0"
    if maj == 5 and mnr <= 4: return "5.0-5.4"
    if maj == 5 and mnr <= 8: return "5.5-5.8"
    if maj == 5: return "5.9-5.10"
    return "6.x"


def julia_lb(spec):
    """Lowest version admitted by a Pkg compat spec (semver caret default)."""
    best = None
    for part in re.split(r"\s*,\s*", spec.strip()):
        m = re.search(r"(\d+)(?:\.(\d+))?(?:\.(\d+))?", part)
        if not m:
            continue
        v = (int(m.group(1)), int(m.group(2) or 0))
        if part.strip().startswith(("<", "≤")):
            continue
        if best is None or v < best:
            best = v
    return best


def julia_era(v):
    if v is None: return "unknown"
    if v[0] < 1: return "0.x"
    if v[0] == 1 and v[1] <= 5: return "1.0-1.5"
    if v[0] == 1 and v[1] <= 9: return "1.6-1.9"
    return "1.10+"


def process(u):
    lang, slug = u["language"], u["slug"]
    base = os.path.join(CO, lang, slug)
    r = {"unit_key": u["unit_key"]}
    if not os.path.isdir(base):
        r["checkout_status"] = "missing"
        return r
    r["checkout_status"] = "ok"
    files, top_dirs = walk(base)
    bs, other = build_systems(files)
    r["build_systems"] = ";".join(bs) or "none"
    r["build_other"] = ";".join(other)
    names = {f: f.rsplit("/", 1)[-1] for f in files}
    fileset = set(files)

    # ---------------- manifests -----------------
    cargo = []
    for f in files:
        if names[f] == "Cargo.toml":
            m = toml_load(read(base, f))
            if m is not None:
                cargo.append((f, m))
    root_cargo = next((m for f, m in cargo if f == "Cargo.toml"), None)
    ws_pkg = ((root_cargo or {}).get("workspace") or {}).get("package") or {}
    swift_pkgs = [f for f in files if names[f] == "Package.swift"]
    projects = []
    for f in files:
        if names[f] in ("Project.toml", "JuliaProject.toml"):
            m = toml_load(read(base, f))
            if m is not None:
                projects.append((f, m))
    pbx = [f for f in files if f.endswith(".xcodeproj/project.pbxproj")]
    pbx_text = "\n".join(read(base, f) for f in pbx[:20])
    pbx_main_text = "\n".join(read(base, f) for f in pbx[:20] if not AUX_DIRS.search(f))
    pkg_swift_text = {f: read(base, f) for f in swift_pkgs}
    resolved = "\n".join(read(base, f) for f in files if names[f] == "Package.resolved")
    podfiles = "\n".join(read(base, f) for f in files if names[f] in ("Podfile", "Podfile.lock") or names[f].endswith(".podspec"))
    build_text = ""
    if lang == "cpp" or "cmake" in bs or "meson" in bs:
        parts = []
        for f in files:
            if BUILD_FILES_CPP.search(f) and not f.endswith((".podspec", "Package.swift", "Cargo.toml")):
                parts.append(read(base, f, 500_000))
            if len(parts) > 400:
                break
        build_text = "\n".join(parts)

    # ---------------- source scan -----------------
    exts = SRC_EXT[lang]
    src = [f for f in files if f.endswith(exts)]
    src_main = [f for f in src if not AUX_DIRS.search(f)]
    apple_files, oscond, nonapple, boost_inc, rv3_inc, absl_inc, main_fn = 0, 0, 0, 0, 0, 0, 0
    scan = src[:20000]
    for f in scan:
        t = read(base, f, 1_000_000)
        if not t:
            continue
        imps = set()
        if f.endswith(".swift"):
            imps = set(SWIFT_IMPORT.findall(t))
        if f.endswith((".m", ".mm", ".h", ".hpp", ".cpp", ".cc", ".cxx")):
            imps |= set(OBJC_IMPORT.findall(t))
        if imps & APPLE_SET:
            apple_files += 1
        if OSCOND[lang].search(t):
            oscond += 1
        if NONAPPLE_COND.search(t):
            nonapple += 1
        if lang == "cpp":
            if re.search(r"#\s*include\s*[<\"]boost/", t): boost_inc += 1
            if re.search(r"#\s*include\s*[<\"]range/v3/", t): rv3_inc += 1
            if re.search(r"#\s*include\s*[<\"]absl/", t): absl_inc += 1
            if not AUX_DIRS.search(f) and re.search(r"^\s*(?:int|auto|void)\s+(?:w|_t|Win|wWin)?[Mm]ain\s*\(", t, re.M):
                main_fn += 1
    # Rust apple crates
    rust_deps = set()
    for f, m in cargo:
        rust_deps |= cargo_deps(m)
    lock_pkgs = set()
    for f in files:
        if names[f] == "Cargo.lock":
            lock_pkgs |= set(re.findall(r'^name\s*=\s*"([^"]+)"', read(base, f), re.M))
    if lang == "rust" and rust_deps & RUST_APPLE_CRATES:
        apple_files += 1  # counts as Apple-framework use (crate-level)
    r["plat_apple_imports"] = apple_files
    r["plat_os_conditional"] = int(oscond > 0)
    winbuild = any(names[f].endswith((".sln", ".vcxproj", ".vcproj")) for f in files)
    r["plat_windows_build"] = int(winbuild)
    xplat = set(bs) & {"cmake", "meson", "bazel", "make", "autotools", "cargo", "swiftpm", "julia-project"} or \
        set(other) & {"qmake", "premake", "scons", "xmake", "zig", "gyp"}
    if winbuild and not xplat:
        pc = "windows-only"
    elif apple_files > 0 and nonapple == 0:
        pc = "apple-only"
    else:
        pc = "unspecific"
    r["platform_class"] = pc

    # ---------------- key dependencies -----------------
    def flag(direct, lock):
        return "direct" if direct else ("lock-only" if lock else "no")
    na = "na"
    if lang == "rust":
        r["dep_itertools"] = flag("itertools" in rust_deps, "itertools" in lock_pkgs)
        r["dep_rayon"] = flag("rayon" in rust_deps, "rayon" in lock_pkgs)
    else:
        r["dep_itertools"] = r["dep_rayon"] = na
    if lang == "swift":
        alltxt = "\n".join(pkg_swift_text.values()) + "\n" + pbx_text
        for col, name in (("dep_swift_algorithms", "swift-algorithms"), ("dep_swift_collections", "swift-collections")):
            pat = re.compile(r"/" + name + r"(\.git)?[\"/]", re.I)
            r[col] = flag(bool(pat.search(alltxt)), bool(pat.search(resolved) or re.search(r"\b" + name + r"\b", resolved, re.I)))
    else:
        r["dep_swift_algorithms"] = r["dep_swift_collections"] = na
    if lang == "julia":
        direct = any("Transducers" in ((m.get("deps") or {}) if isinstance(m.get("deps"), dict) else {})
                     or "Transducers" in ((m.get("extras") or {}) if isinstance(m.get("extras"), dict) else {})
                     or "Transducers" in ((m.get("weakdeps") or {}) if isinstance(m.get("weakdeps"), dict) else {})
                     for _, m in projects)
        lock = any(re.search(r"^\[\[(deps\.)?Transducers\]\]", read(base, f), re.M)
                   for f in files if names[f] in ("Manifest.toml", "JuliaManifest.toml"))
        r["dep_transducers"] = flag(direct, lock)
    else:
        r["dep_transducers"] = na
    if lang == "cpp":
        bt = build_text
        boost_b = bool(re.search(r"find_package\s*\(\s*Boost\b|Boost::|dependency\s*\(\s*['\"]boost['\"]|\"boost[-\w]*\"|-lboost_|\bboost/[\d.]+@|@boost\b|boost_\w+\s*=|BOOST_ROOT|\bboost-\w+\b", bt))
        rv3_b = bool(re.search(r"find_package\s*\(\s*range-v3|range-v3::|\"range-v3\"|range-v3/|rangev3|range_v3", bt, re.I))
        absl_b = bool(re.search(r"find_package\s*\(\s*absl\b|absl::|\"abseil\"|abseil/|com_google_absl|abseil-cpp|@abseil", bt))
        r["dep_boost"] = "direct" if boost_b else ("include-only" if boost_inc else "no")
        r["dep_rangev3"] = "direct" if rv3_b else ("include-only" if rv3_inc else "no")
        r["dep_abseil"] = "direct" if absl_b else ("include-only" if absl_inc else "no")
    else:
        r["dep_boost"] = r["dep_rangev3"] = r["dep_abseil"] = na

    # ---------------- era -----------------
    era_val, era_src = "", ""
    if lang == "rust":
        eds, rvs = [], []
        if root_cargo is not None and root_cargo.get("package"):
            e, rv = edition_of(root_cargo, ws_pkg); eds, rvs = [e], [rv]; era_src = "root-package"
        elif root_cargo is not None and ws_pkg.get("edition"):
            eds, rvs = [str(ws_pkg.get("edition"))], [str(ws_pkg.get("rust-version") or "") or None]; era_src = "workspace-package"
        else:
            for f, m in cargo:
                if m.get("package") and not AUX_DIRS.search(f):
                    e, rv = edition_of(m, ws_pkg); eds.append(e); rvs.append(rv)
            era_src = "member-mode" if eds else ""
        eds = [e for e in eds if e]
        if eds:
            from collections import Counter
            c = Counter(eds); top = max(c.values())
            era_val = max(e for e in c if c[e] == top)
        rvs = [x for x in rvs if x]
        r["rust_edition"] = era_val or "unknown"
        r["rust_version"] = (sorted(rvs)[0] if rvs else "none") if eds else "unknown"
        r["lang_era"] = era_val or "unknown"
    elif lang == "swift":
        tv = None
        cand = ["Package.swift"] if "Package.swift" in pkg_swift_text else sorted(pkg_swift_text, key=lambda x: (x.count("/"), x))
        for f in cand[:1]:
            m = re.search(r"swift-tools-version\s*:\s*(\d+(?:\.\d+)*)", pkg_swift_text[f][:400])
            if m: tv = m.group(1)
        r["swift_tools_version"] = tv or "unknown"
        # Fallback for projects without Package.swift: highest SWIFT_VERSION build
        # setting in non-auxiliary Xcode projects (language mode, not tools version).
        sv = None
        if not tv:
            vs = re.findall(r"SWIFT_VERSION\s*=\s*\"?(\d+(?:\.\d+)?)", pbx_main_text)
            if vs:
                sv = max(vs, key=lambda v: tuple(int(x) for x in v.split(".")))
        r["swift_xcode_version"] = sv or ""
        r["lang_era"] = swift_era(tv) if tv else (swift_era(sv) if sv else "unknown")
        r["lang_era_source"] = "Package.swift" if tv else ("xcode SWIFT_VERSION" if sv else "")
    elif lang == "julia":
        rootp = next((m for f, m in projects if f in ("Project.toml", "JuliaProject.toml")), None)
        if rootp is None and projects:
            rootp = sorted(projects, key=lambda x: (x[0].count("/"), x[0]))[0][1]
        spec = ((rootp or {}).get("compat") or {}).get("julia") if rootp else None
        lb = julia_lb(spec) if isinstance(spec, str) else None
        r["julia_compat_lb"] = ("%d.%d" % lb) if lb else "unknown"
        r["lang_era"] = julia_era(lb)
    else:
        found = set()
        for rx in STD_RES:
            for m in rx.findall(build_text):
                v = m if isinstance(m, str) else m[0]
                if v == "latest":
                    found.add(23)
                elif v in STD_MAP:
                    found.add(STD_MAP[v])
        if found:
            best = max(found, key=lambda s: STD_ORDER[s])
            r["cxx_standard"] = "98/03" if best in (98, 3) else str(best)
        else:
            r["cxx_standard"] = "unknown"
        r["lang_era"] = r["cxx_standard"]

    # ---------------- library vs application -----------------
    lib, app, research = False, False, False
    if lang == "rust":
        for f, m in cargo:
            if not m.get("package"):
                continue
            d = os.path.dirname(f)
            if AUX_DIRS.search(f):
                continue
            pre = (d + "/") if d else ""
            if m.get("lib") is not None or (pre + "src/lib.rs") in fileset:
                lib = True
            if m.get("bin") or (pre + "src/main.rs") in fileset or any(x.startswith(pre + "src/bin/") for x in files):
                app = True
    elif lang == "swift":
        t = "\n".join(pkg_swift_text.values())
        if re.search(r"\.library\s*\(", t): lib = True
        if re.search(r"\.executable\s*\(|\.executableTarget\s*\(", t): app = True
        if re.search(r"com\.apple\.product-type\.(application|app-extension|tool|application\.watchapp2)", pbx_main_text): app = True
        if re.search(r"com\.apple\.product-type\.(framework|library\.static|library\.dynamic)", pbx_main_text): lib = True
        if any(names[f].endswith(".podspec") for f in files): lib = True
    elif lang == "julia":
        for f, m in projects:
            if AUX_DIRS.search(f):
                continue
            nm = m.get("name")
            d = os.path.dirname(f); pre = (d + "/") if d else ""
            if nm and m.get("uuid") and (pre + "src/" + nm + ".jl") in fileset:
                lib = True
            if m.get("apps"):
                app = True
        if not lib and any(re.search(r"@main\b|function\s+\(@main\)", read(base, f, 300_000)) for f in src_main[:200]):
            app = True
        if not lib and not app and (any(f.endswith(".ipynb") for f in files) or any(d.lower() in ("notebooks", "paper", "analysis") for d in top_dirs)):
            research = True
    else:
        bt_main = []
        for f in files:
            if BUILD_FILES_CPP.search(f) and not AUX_DIRS.search(f) and names[f] in ("CMakeLists.txt", "meson.build", "BUILD", "BUILD.bazel") or (names[f].endswith(".pro") and not AUX_DIRS.search(f)):
                bt_main.append(read(base, f, 500_000))
        bm = "\n".join(bt_main)
        def targets(rx):
            return [n for n in re.findall(rx, bm) if not re.search(r"test|example|bench|demo|sample|fuzz", n, re.I)]
        if targets(r"add_library\s*\(\s*([\w${}.:-]+)") or targets(r"\b(?:static_|shared_|both_)?library\s*\(\s*['\"]([\w.-]+)") or \
                targets(r"cc_library\s*\(\s*name\s*=\s*\"([\w.-]+)") or re.search(r"TEMPLATE\s*=\s*lib", bm):
            lib = True
        if targets(r"add_executable\s*\(\s*([\w${}.:-]+)") or targets(r"\bexecutable\s*\(\s*['\"]([\w.-]+)") or \
                targets(r"cc_binary\s*\(\s*name\s*=\s*\"([\w.-]+)") or re.search(r"TEMPLATE\s*=\s*app", bm) or main_fn > 0:
            app = True
        if not lib and not app:
            hdr = [f for f in src_main if f.endswith((".h", ".hpp", ".hh", ".hxx"))]
            if hdr and len(hdr) == len([f for f in src_main if not f.endswith((".mm", ".m"))]):
                lib = True  # header-only, no main
    r["lib_app_manifest"] = ("mixed" if lib and app else "library" if lib else
                             "application" if app else "research" if research else "unknown")

    # ---------------- size class -----------------
    try:
        L = int(float(u["L_i"]))
        r["size_class"] = "S" if L < 2000 else "M" if L <= 20000 else "L" if L <= 200000 else "XL"
    except (ValueError, KeyError):
        r["size_class"] = "unknown"

    # ---------------- domain inputs (kept for domain.py) -----------------
    readme = next((f for f in sorted(files, key=lambda x: (len(x), x))
                   if "/" not in f and re.match(r"readme(\.(md|markdown|rst|txt|org|adoc))?$", f, re.I)), None)
    r["_readme"] = readme or ""
    r["_top_dirs"] = ";".join(top_dirs)
    return r


def main():
    units = list(csv.DictReader(open(UNITS)))
    if len(sys.argv) > 1:
        units = [u for u in units if u["slug"] in sys.argv[1:]]
    rows = []
    for i, u in enumerate(units):
        try:
            rows.append(process(u))
        except Exception as ex:  # noqa
            rows.append({"unit_key": u["unit_key"], "checkout_status": "error:" + type(ex).__name__ + ":" + str(ex)[:80]})
        if i % 50 == 0:
            print(i, file=sys.stderr, flush=True)
    cols = []
    for r in rows:
        for k in r:
            if k not in cols:
                cols.append(k)
    with open(OUT if len(sys.argv) == 1 else OUT + ".test", "w", newline="") as fo:
        w = csv.DictWriter(fo, cols, restval="")
        w.writeheader(); w.writerows(rows)


if __name__ == "__main__":
    main()
