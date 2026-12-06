"""Read-only access to spec/tables/julia.json (+ julia.additions.json) for the front ends.

The front ends use the table only for what ir.md allows them to: deciding which names are
*candidates* (section 2: names in `operations` and `collisions`), whether a nested candidate
produces a sequence that flows into its parent (the table's `form`: a `terminal` operation
yields a scalar, a position or nothing; every other form yields a sequence), which argument
of a mutating call holds a position (`position_arg`), and, at P2, the fixed list of library
return types (`library_returns`). They never map names to operations.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
TABLE = os.path.join(ROOT, "spec", "tables", "julia.json")
ADDITIONS = os.path.join(ROOT, "spec", "tables", "julia.additions.json")


class JTable:
    def __init__(self):
        with open(TABLE) as f:
            self.t = json.load(f)
        self.add = {}
        if os.path.exists(ADDITIONS):
            with open(ADDITIONS) as f:
                self.add = json.load(f)
        self.ops = list(self.t.get("operations", [])) + list(self.add.get("operations", []))
        self.colls = list(self.t.get("collisions", [])) + list(self.add.get("collisions", []))
        self.lib_returns = list(self.t.get("library_returns", [])) + list(self.add.get("library_returns", []))
        self.by_name = {}
        for e in self.ops:
            for n in e["names"]:
                self.by_name.setdefault(n, []).append(e)
                self.by_name.setdefault(n.split(".")[-1], []).append(e)
        self.coll_names = set()
        for c in self.colls:
            for n in c["names"]:
                self.coll_names.add(n)
        self.ret_by_callee = {}
        for r in self.lib_returns:
            self.ret_by_callee.setdefault(r["callee"], []).append(r)

    def is_candidate(self, name, spelled=None):
        if name is None:
            return False
        return name in self.by_name or name in self.coll_names or (spelled is not None and spelled in self.by_name)

    def entries(self, name, spelled=None):
        if spelled and spelled in self.by_name:
            return self.by_name[spelled]
        return self.by_name.get(name, [])

    def yields_sequence(self, name, spelled=None):
        """True if some table entry for the name has a non-terminal form (it produces a sequence)."""
        es = self.entries(name, spelled)
        if not es:
            return False
        return any(e.get("form") != "terminal" for e in es)

    def position_arg(self, name):
        for e in self.by_name.get(name, []):
            if "position_arg" in e:
                return e["position_arg"]
        return None

    def library_return(self, spelled, arity):
        """Return type fact dict for a call `spelled(...)` with `arity` positional args, or None."""
        for key in (spelled, spelled.split(".")[-1]):
            for r in self.ret_by_callee.get(key, []):
                if "arity" in r and r["arity"] != arity:
                    continue
                return dict(r["returns"])
        return None

    def range_return(self, kind):
        """'$colon_range' (a:b) or '$step_range' (a:s:b)."""
        for r in self.ret_by_callee.get(kind, []):
            return dict(r["returns"])
        return None

    @property
    def scalar_names(self):
        st = self.t.get("scalar_types", {})
        return {n for v in st.values() for n in v}
