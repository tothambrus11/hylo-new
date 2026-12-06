"""Compiler facts written by rsfacts-driver (driver/src/main.rs), indexed by source position.

Positions are (path relative to the repository, line 1-based, byte column 0-based). The
same position can be reported by several compilations of one file (lib and test targets,
two expansions of one macro); the first non-conflicting value is kept and conflicts are
recorded so that the front end can refuse to attach ambiguous types.
"""
import glob
import json
import os


class Oracle:
    def __init__(self, repo_root, fact_dir, level):
        self.level = level
        self.root = os.path.realpath(repo_root)
        self.exprs = {}        # (path, l0, c0, l1, c1) -> [facts]
        self.methods = {}      # (path, line, col of method name) -> [facts]
        self.locals = {}       # (path, line, col) -> [facts]
        self.insts = {}        # (path, line, col of generic fn name) -> [facts]
        self.fns = {}          # (path, line, col) -> fact
        self.crates = []
        self.files_by_crate = []
        kinds_path = os.path.join(fact_dir, "..", "target-kinds.json")
        self.kinds = {}
        if os.path.exists(kinds_path):
            with open(kinds_path) as f:
                self.kinds = json.load(f)
        for fn in sorted(glob.glob(os.path.join(fact_dir, "*.jsonl"))):
            with open(fn, encoding="utf-8") as f:
                crate = None
                for line in f:
                    try:
                        o = json.loads(line)
                    except ValueError:
                        continue
                    k = o.get("k")
                    if k == "crate":
                        crate = o
                        o["files"] = [self.rel(p) for p in o.get("files", [])]
                        root = self.rel(o.get("root"))
                        if root is not None and root in self.kinds:
                            o["x_target_kind"] = self.kinds[root]
                        self.crates.append(o)
                        continue
                    if k == "e":
                        p = self.rel(o["f"])
                        if p is None:
                            continue
                        key = (p,) + tuple(o["s"])
                        self.exprs.setdefault(key, []).append(o)
                        if o.get("ek") == "method" and o.get("ns"):
                            self.methods.setdefault((p, o["ns"][0], o["ns"][1]), []).append(o)
                    elif k == "l":
                        p = self.rel(o["f"])
                        if p is None:
                            continue
                        self.locals.setdefault((p, o["s"][0], o["s"][1]), []).append(o)
                    elif k == "inst":
                        p = self.rel(o["def"]["f"])
                        a = self.rel(o["at"]["f"])
                        if p is None or a is None:
                            continue
                        o["at_path"] = a
                        self.insts.setdefault((p, o["def"]["s"][0], o["def"]["s"][1]), []).append(o)
                    elif k == "fn":
                        p = self.rel(o["f"])
                        if p is not None:
                            self.fns[(p, o["s"][0], o["s"][1])] = o

    def rel(self, p):
        if not p:
            return None
        ap = p if os.path.isabs(p) else os.path.join(self.root, p)
        ap = os.path.realpath(ap)
        if not ap.startswith(self.root + os.sep):
            return None
        return os.path.relpath(ap, self.root).replace(os.sep, "/")

    @staticmethod
    def _one(facts, key):
        """The value of `key` if every fact agrees, else None (ambiguous across compilations)."""
        vals = {f.get(key) for f in facts if f.get(key) is not None}
        if len(vals) == 1:
            return vals.pop()
        return None

    def expr(self, path, node):
        (r0, c0), (r1, c1) = node.start_point, node.end_point
        return self.exprs.get((path, r0 + 1, c0, r1 + 1, c1), [])

    def expr_type(self, path, node, adjusted=False):
        fs = self.expr(path, node)
        if not fs:
            return None
        if adjusted:
            t = self._one(fs, "aty")
            if t:
                return t
        return self._one(fs, "ty")

    def expr_item(self, path, node):
        return self._one(self.expr(path, node), "item")

    def method(self, path, name_node):
        r, c = name_node.start_point
        return self.methods.get((path, r + 1, c), [])

    def local_type(self, path, ident_node):
        r, c = ident_node.start_point
        return self._one(self.locals.get((path, r + 1, c), []), "ty")

    def instantiations(self, path, name_node):
        r, c = name_node.start_point
        return self.insts.get((path, r + 1, c), [])

    def files(self):
        s = set()
        for c in self.crates:
            s.update(p for p in c.get("files", []) if p)
        return s

    def clean_files(self):
        """Files of crates the compiler type-checked without errors."""
        s = set()
        for c in self.crates:
            if not c.get("errors"):
                s.update(p for p in c.get("files", []) if p)
        return s

    def build_roles(self):
        """path -> role from the targets that loaded the file: a file loaded only by test,
        bench, example or build-script targets gets that role (cargo target kinds)."""
        roles = {}
        for c in self.crates:
            kind = c.get("x_target_kind")
            if not kind:
                continue
            for p in c.get("files", []):
                if p:
                    roles.setdefault(p, set()).add(kind)
        out = {}
        names = {"test": "test", "bench": "bench", "example": "example", "build": "build"}
        for p, ks in roles.items():
            if "lib" in ks or "bin" in ks or "src" in ks:
                continue
            if len(ks) == 1 and next(iter(ks)) in names:
                out[p] = names[next(iter(ks))]
        return out
