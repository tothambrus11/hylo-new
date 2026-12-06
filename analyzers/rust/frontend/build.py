"""Driving the compiler for P3 and F: copies of the checkout, crate discovery, the rustc driver
under cargo (F) or with guessed flags (P3), Clippy's needless_range_loop baseline, and the
classification of build outcomes into the contract's closed list (analyzers/README.md).

Nothing here writes inside the analysed checkout: P3 and F work on a copy in the scratch
directory, with a separate cargo target directory that is deleted afterwards.
"""
import json
import os
import re
import shutil
import signal
import subprocess
import time

try:
    import tomllib
except ImportError:  # pragma: no cover
    tomllib = None

HERE = os.path.dirname(os.path.abspath(__file__))
RUST_DIR = os.path.dirname(HERE)


def sysroot():
    return subprocess.run(["rustc", "--print", "sysroot"], capture_output=True, text=True).stdout.strip()


def driver_path(work):
    return os.path.join(work, "driver-target", "release", "rsfacts-driver")


def ensure_driver(work, log):
    """Build rsfacts-driver (stable toolchain + rustc-dev, RUSTC_BOOTSTRAP=1 for rustc_private)."""
    exe = driver_path(work)
    src = os.path.join(RUST_DIR, "driver", "src", "main.rs")
    if os.path.exists(exe) and os.path.getmtime(exe) >= os.path.getmtime(src):
        return exe
    env = dict(os.environ, RUSTC_BOOTSTRAP="1", CARGO_TARGET_DIR=os.path.join(work, "driver-target"))
    r = subprocess.run(["cargo", "build", "--release", "-j", "2", "--manifest-path",
                        os.path.join(RUST_DIR, "driver", "Cargo.toml")], env=env, capture_output=True, text=True)
    log.append({"step": "build-driver", "rc": r.returncode, "stderr_tail": r.stderr[-2000:]})
    if r.returncode != 0:
        raise RuntimeError("cannot build rsfacts-driver: " + r.stderr[-500:])
    return exe


def copy_tree(src, dst):
    """Copy the checkout (with its .git, which build scripts may read, but without target
    directories) into the scratch directory; builds then happen in the copy."""
    def ignore(d, names):
        return [n for n in names if n == "target" or n.endswith((".rlib", ".rmeta"))]
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst, symlinks=True, ignore=ignore)
    return dst


def run_limited(cmd, env=None, cwd=None, timeout=None, stdout_path=None):
    """Run with a wall-clock limit in its own process group; kill the group on timeout."""
    t0 = time.time()
    out = open(stdout_path, "w") if stdout_path else subprocess.PIPE
    p = subprocess.Popen(cmd, env=env, cwd=cwd, stdout=out, stderr=subprocess.PIPE, text=True,
                         start_new_session=True)
    try:
        _, err = p.communicate(timeout=timeout)
        timed_out = False
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        _, err = p.communicate()
        timed_out = True
    if stdout_path:
        out.close()
    return {"rc": p.returncode, "stderr": err or "", "timed_out": timed_out, "seconds": round(time.time() - t0, 2)}


# ---------------------------------------------------------------------------------- manifests
def read_toml(path):
    if tomllib is None:
        return None
    try:
        with open(path, "rb") as f:
            return tomllib.load(f)
    except Exception:
        return None


MANIFEST_SKIP = {".git", "target", "node_modules", ".cargo", "vendor", "third_party", "third-party"}
MAX_MANIFEST_ROOTS = 8


def find_manifests(root):
    """Manifest rule (D-023, frozen): the `Cargo.toml` at the unit's root if there is one (cargo then finds the
    workspace as before); otherwise every `Cargo.toml` below the root that has no other `Cargo.toml` in an
    ancestor directory (the outermost manifest of each subtree: a workspace root, or a package not inside
    another package), skipping target/vendor/third-party/node_modules directories, in path order, at most
    MAX_MANIFEST_ROOTS (the rest recorded). Returns (dirs relative to root, number dropped by the cap)."""
    if os.path.isfile(os.path.join(root, "Cargo.toml")):
        return ["."], 0
    found = []
    for d, dirs, files in os.walk(root):
        rel = os.path.relpath(d, root).replace(os.sep, "/")
        dirs[:] = sorted(x for x in dirs if x not in MANIFEST_SKIP and not os.path.islink(os.path.join(d, x)))
        if "Cargo.toml" in files:
            found.append(rel)
            dirs[:] = []          # an outer manifest covers its subtree (workspace members or nested fixtures)
    found.sort(key=lambda r: (r.count("/"), r))
    return found[:MAX_MANIFEST_ROOTS], max(0, len(found) - MAX_MANIFEST_ROOTS)


def cargo_metadata_all(copy, dirs, log):
    """cargo metadata --no-deps for each manifest directory, packages merged (P3 crate discovery)."""
    pk, seen = [], set()
    for d in dirs:
        m = cargo_metadata_no_deps(os.path.join(copy, d), log)
        for p in (m or {}).get("packages", []):
            if p["id"] not in seen:
                seen.add(p["id"])
                pk.append(p)
    return {"packages": pk} if pk or dirs else None


def cargo_metadata_no_deps(copy, log):
    """`cargo metadata --no-deps --offline`: reads manifests only (no resolution, no network)."""
    man = os.path.join(copy, "Cargo.toml")
    if not os.path.exists(man):
        return None
    r = subprocess.run(["cargo", "metadata", "--no-deps", "--offline", "--format-version", "1", "--manifest-path", man],
                       capture_output=True, text=True, cwd=copy)
    log.append({"step": "cargo-metadata-no-deps", "rc": r.returncode, "stderr_tail": r.stderr[-1000:]})
    if r.returncode != 0:
        return None
    try:
        return json.loads(r.stdout)
    except ValueError:
        return None


def _default_features(pkg):
    feats = pkg.get("features") or {}
    on, todo = set(), list(feats.get("default", []))
    while todo:
        f = todo.pop()
        if f in on or "/" in f or f.startswith("dep:"):
            continue
        on.add(f)
        todo.extend(feats.get(f, []))
    return sorted(x for x in on if x in feats)


def p3_targets(copy, meta):
    """Crate roots with guessed flags: cargo targets from the manifests (lib, bin, test, bench,
    example; also each lib again with --test), or, without a manifest, every .rs file that no
    other file declares as a module (edition 2021)."""
    out = []
    if meta is not None:
        for pkg in meta.get("packages", []):
            feats = _default_features(pkg)
            for t in pkg.get("targets", []):
                kinds = t.get("kind", [])
                if "custom-build" in kinds:
                    continue
                kind = "lib" if any(k in ("lib", "rlib", "proc-macro", "cdylib", "staticlib", "dylib") for k in kinds) \
                    else kinds[0] if kinds else "bin"
                base = {"root": t["src_path"], "name": re.sub(r"[^A-Za-z0-9_]", "_", t["name"]),
                        "edition": t.get("edition") or pkg.get("edition") or "2015", "features": feats,
                        "kind": kind, "proc_macro": "proc-macro" in kinds}
                if kind == "lib":
                    out.append(dict(base, crate_type="lib", test=False))
                    out.append(dict(base, crate_type="lib", test=True))
                elif kind in ("test", "bench"):
                    out.append(dict(base, crate_type="bin", test=True))
                else:
                    out.append(dict(base, crate_type="bin" if kind != "example" else "bin", test=False))
        return out
    from .files import rust_files
    files = rust_files(copy)
    declared = set()
    for p in files:
        try:
            with open(os.path.join(copy, p), encoding="utf-8", errors="replace") as f:
                src = f.read()
        except OSError:
            continue
        d = os.path.dirname(p)
        for m in re.finditer(r"^\s*(?:pub(?:\([^)]*\))?\s+)?mod\s+([A-Za-z_][A-Za-z0-9_]*)\s*;", src, re.M):
            n = m.group(1)
            stem = os.path.splitext(os.path.basename(p))[0]
            sub = d if stem in ("lib", "main", "mod") else os.path.join(d, stem)
            declared.add(os.path.normpath(os.path.join(sub, n + ".rs")))
            declared.add(os.path.normpath(os.path.join(sub, n, "mod.rs")))
    for p in files:
        if os.path.normpath(p) in declared:
            continue
        name = re.sub(r"[^A-Za-z0-9_]", "_", os.path.splitext(os.path.basename(p))[0])
        base = {"root": os.path.join(copy, p), "name": name, "edition": "2021", "features": [], "kind": "lib",
                "proc_macro": False}
        out.append(dict(base, crate_type="lib", test=False))
        out.append(dict(base, crate_type="lib", test=True))
    return out


def synth_manifest(copy, log):
    """A directory of loose .rs files (the conformance corpus) has no manifest: write a workspace
    into the copy with one library package per root file (edition 2021), so that cargo builds each
    root as a library (and its unit tests with --all-targets)."""
    targets = p3_targets(copy, None)
    roots = sorted({t["root"] for t in targets})
    members = []
    for i, r in enumerate(roots):
        rel = os.path.relpath(r, copy)
        name = re.sub(r"[^A-Za-z0-9_]", "_", os.path.splitext(rel)[0]).strip("_").lower() or "root%d" % i
        d = os.path.join(copy, "_rsfacts_synth", "p%d" % i)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "Cargo.toml"), "w") as f:
            f.write("\n".join(['[package]', 'name = "rsfs_%s"' % name, 'version = "0.0.0"', 'edition = "2021"',
                               'publish = false', '', '[lib]', 'path = "%s"' % os.path.relpath(r, d), '']))
        members.append("_rsfacts_synth/p%d" % i)
    with open(os.path.join(copy, "Cargo.toml"), "w") as f:
        f.write('[workspace]\nresolver = "2"\nmembers = [%s]\n' % ", ".join('"%s"' % m for m in members))
    log.append({"step": "synthetic-manifest", "roots": [os.path.relpath(r, copy) for r in roots]})


# ---------------------------------------------------------------------------------- outcomes
def classify(messages, stderr, timed_out, members):
    """Closed list of analyzers/README.md: ok, partial, dependency-failure, toolchain-mismatch,
    platform-unsupported, build-script-failure, timeout, other; with the first error message."""
    first = None
    member_err = set()
    dep_err = False
    script_fail = False
    for m in messages:
        r = m.get("reason")
        if r == "compiler-message":
            msg = m.get("message") or {}
            if msg.get("level") in ("error", "error: internal compiler error"):
                pkg = m.get("package_id", "")
                txt = msg.get("rendered") or msg.get("message") or ""
                if first is None:
                    first = txt.strip().splitlines()[0] if txt.strip() else txt
                if any(pkg.startswith(mm) or ("/" + mm.split()[0] + "#") in pkg or mm in pkg for mm in members):
                    member_err.add(pkg)
                else:
                    dep_err = True
        elif r == "build-script-executed":
            pass
    errs = [l for l in stderr.splitlines() if l.startswith("error") or "error:" in l[:40]]
    if first is None and errs:
        first = errs[0]
    low = stderr.lower()
    if timed_out:
        return "timeout", first or "wall-clock limit reached"
    if "failed to run custom build command" in low:
        script_fail = True
    if re.search(r"(may not be used on the stable release channel|requires rustc \d|is not supported by|"
                 r"package `[^`]+` cannot be built because it requires rustc|feature .* is unstable|use of unstable (library )?feature|"
                 r"edition \d+ is unstable|unknown edition)", stderr + " " + (first or ""), re.I):
        return "toolchain-mismatch", first or errs[0] if errs else first
    if script_fail:
        line = next((l for l in stderr.splitlines() if "failed to run custom build command" in l), first)
        return "build-script-failure", line
    if re.search(r"(failed to (get|select|load|download|fetch)|no matching package|failed to parse lock file|"
                 r"could not find .* in registry|unable to update|failed to resolve patches|"
                 r"failed to load source for dependency)", low):
        line = next((l for l in stderr.splitlines() if l.startswith("error")), first)
        return "dependency-failure", line
    if re.search(r"(only (supported|available) on|unsupported (platform|target|os)|target_os|"
                 r"windows-only|macos only|not supported on this platform)", (first or "").lower()):
        return "platform-unsupported", first
    if dep_err and not member_err:
        return "dependency-failure", first
    if member_err or dep_err:
        return "partial", first
    if errs:
        return "other", first
    return "ok", None


def parse_messages(path):
    out = []
    if not path or not os.path.exists(path):
        return out
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if line.startswith("{"):
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    return out


def clippy_hits(messages, copy_root):
    """(relative path, line, 0-based col) of the range of each `for` loop flagged by
    clippy::needless_range_loop, and the set of files Clippy analysed without a fatal error."""
    hits = set()
    for m in messages:
        msg = m.get("message", m) if m.get("reason") == "compiler-message" else m
        code = (msg.get("code") or {}).get("code") if isinstance(msg, dict) else None
        if code != "clippy::needless_range_loop":
            continue
        for sp in msg.get("spans", []):
            if sp.get("is_primary"):
                p = sp["file_name"]
                ap = p if os.path.isabs(p) else os.path.join(copy_root, p)
                rel = os.path.relpath(os.path.realpath(ap), os.path.realpath(copy_root))
                hits.add((rel.replace(os.sep, "/"), sp["line_start"], sp["column_start"] - 1))
    return hits
