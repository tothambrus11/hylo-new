"""Read-only access to the C++ mapping table (spec/tables/cpp.json plus analyzers' additions).

The front end uses the table only to choose *candidates* (ir.md section 2: names that appear
in `operations` or `collisions`), to recognise test macros, to resolve `library_returns`
(a P2 fact) and to know which unqualified template names are standard containers (for
alias resolution after `using namespace std;`, also P2). It never maps a name to an
operation: that is the engine's job.
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
TABLE = os.path.join(ROOT, "spec", "tables", "cpp.json")
ADDITIONS = os.path.join(ROOT, "spec", "tables", "cpp.additions.json")


class CppTable:
    def __init__(self, path=TABLE, additions=ADDITIONS):
        with open(path) as f:
            t = json.load(f)
        if additions and os.path.exists(additions):
            with open(additions) as f:
                add = json.load(f)
            for key in ("operations", "types", "library_returns", "collisions"):
                t.setdefault(key, [])
                t[key] = t[key] + add.get(key, [])
            for key in ("test_attrs", "bench_attrs"):
                t[key] = list(t.get(key, [])) + add.get(key, [])
        self.t = t
        self.op_names = set()          # every name of an operation row, any syntax
        self.method_names = set()      # names allowed with method syntax (row has no syntax filter or 'method')
        self.call_names = set()
        self.pipe_names = set()        # std::views adaptors (pipe or call)
        for row in t.get("operations", []):
            names = row.get("names") or ([row["name"]] if row.get("name") else [])
            syn = row.get("syntax") or []
            quals = row.get("qualifiers") or []
            for n in names:
                if n == "$container":
                    continue
                self.op_names.add(n)
                if not syn or "method" in syn:
                    self.method_names.add(n)
                if not syn or "call" in syn:
                    self.call_names.add(n)
                if any(q.endswith("views") for q in quals):
                    self.pipe_names.add(n)
        self.collision_names = set()
        for row in t.get("collisions", []):
            self.collision_names.update(row.get("names", []))
        self.candidate_names = self.op_names | self.collision_names
        self.test_attrs = set(t.get("test_attrs", []))
        self.bench_attrs = set(t.get("bench_attrs", []))
        self.library_returns = t.get("library_returns", [])
        # unqualified names of standard templates/types named in the type patterns
        self.std_type_names = set()
        for row in t.get("types", []):
            for p in row.get("pattern", []):
                m = re.match(r"^std::(?:ranges::|pmr::)?([A-Za-z_][A-Za-z0-9_]*)", p)
                if m:
                    self.std_type_names.add(m.group(1))
        self.std_type_names.update({"size_t", "ptrdiff_t", "vector", "string", "array", "span", "string_view"})

    def is_candidate_name(self, name):
        return name in self.candidate_names

    def library_return(self, qualified, arity):
        """Return the `returns` object of a library_returns row for a spelled qualified callee."""
        best = None
        for row in self.library_returns:
            if row.get("callee") != qualified:
                continue
            if row.get("arity") is not None and row["arity"] != arity:
                continue
            best = row
            if row.get("arity") == arity:
                break
        return best


_TABLE = None


def table():
    global _TABLE
    if _TABLE is None:
        _TABLE = CppTable()
    return _TABLE
