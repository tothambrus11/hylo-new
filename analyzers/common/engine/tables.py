"""Access to spec/tables/<lang>.json: type patterns, protocols, adaptors, operations, collisions."""
import copy
import json
import os
import re

from .caps import AXES, U, unknown_vec

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
TABLE_DIR = os.path.join(ROOT, "spec", "tables")

_OPEN = "<[({"
_CLOSE = ">])}"


def _norm(t):
    t = re.sub(r"\s+", " ", t.strip())
    t = re.sub(r"\s*([<>\[\]{}(),:;*&?])\s*", r"\1", t)
    t = t.replace(",", ", ")
    return t


def _balanced(s):
    d = 0
    for ch in s:
        if ch in _OPEN:
            d += 1
        elif ch in _CLOSE:
            d -= 1
            if d < 0:
                return False
    return d == 0


def _tokenize_pattern(p):
    # variables: $... or $ + one capital letter and at most one more character ($T, $K, $A1); longer $Names
    # (e.g. the Swift team's pseudo type $StandardInputLines) are literal type names
    parts = re.split(r"(\$\.\.\.|\$[A-Z][A-Za-z0-9]?(?![A-Za-z0-9]))", _norm(p))
    return [x for x in parts if x != ""]


def match_pattern(pattern, text):
    """Return dict of bindings if `text` matches `pattern`, else None ($X: balanced; $...: anything)."""
    toks = _tokenize_pattern(pattern)
    text = _norm(text)

    def rec(i, pos, env):
        if i == len(toks):
            return env if pos == len(text) else None
        t = toks[i]
        if t == "$..." or re.fullmatch(r"\$[A-Z][A-Za-z0-9]?", t):
            # try every end position
            for end in range(len(text), pos, -1):
                cand = text[pos:end]
                if t != "$..." and not _balanced(cand):
                    continue
                if t != "$..." and t in env and env[t] != cand:
                    continue
                r = rec(i + 1, end, dict(env, **({t: cand} if t != "$..." else {})))
                if r is not None:
                    return r
            return None
        if text.startswith(t, pos):
            return rec(i + 1, pos + len(t), env)
        return None

    return rec(0, 0, {})


class Table:
    def __init__(self, lang):
        path = os.path.join(TABLE_DIR, lang + ".json")
        with open(path) as f:
            self.t = json.load(f)
        self.lang = lang
        self.additions_log = []
        add_path = os.path.join(TABLE_DIR, lang + ".additions.json")
        if os.path.exists(add_path):
            with open(add_path) as f:
                self._merge_additions(json.load(f), add_path)
        self.norm_res = [re.compile(r) for r in self.t.get("normalize", [])]
        self.ops_by_name = {}
        for e in self.t["operations"]:
            for n in e["names"]:
                self.ops_by_name.setdefault(n, []).append(e)
        self.coll_by_name = {}
        for c in self.t["collisions"]:
            for n in c["names"]:
                self.coll_by_name.setdefault(n, []).append(c)
        sc = self.t["scalar_types"]
        self.scalar_kind = {}
        for k in ("integer", "boolean", "float"):
            for n in sc.get(k, []):
                self.scalar_kind[n] = k

    def _merge_additions(self, add, path):
        """<lang>.additions.json (written by front-end teams): its entries are placed before the base
        entries, so they win on conflict; every conflict is logged (self.additions_log, and stderr)."""
        import sys
        for key in ("types", "protocols", "adaptors", "operations", "collisions", "library_returns"):
            new = add.get(key, [])
            if not new:
                continue
            base = self.t.get(key, [])
            for e in new:
                names = set(e.get("pattern", e.get("names", [e.get("name") or e.get("op") or e.get("callee")])))
                if isinstance(e.get("pattern"), str):
                    names = {e["pattern"]}
                for b in base:
                    bn = set(b.get("pattern", b.get("names", [b.get("name") or b.get("op") or b.get("callee")])))
                    if names & bn:
                        msg = f"{os.path.basename(path)}: {key} entry {sorted(names & bn)} overrides the base table"
                        self.additions_log.append(msg)
                        print("engine: " + msg, file=sys.stderr)
            self.t[key] = list(new) + base
        for key in ("scalar_types",):
            for k, v in (add.get(key) or {}).items():
                self.t[key].setdefault(k, [])
                self.t[key][k] = list(v) + self.t[key][k]
        for key in ("optional_patterns", "parallel_markers", "async_markers", "test_attrs", "bench_attrs"):
            if add.get(key):
                self.t[key] = list(add[key]) + self.t.get(key, [])

    # ------------------------------------------------------------------ types
    def normalize(self, t):
        for r in self.norm_res:
            t = r.sub("", t)
        return t.strip()

    def match_type(self, type_fact):
        """Type fact -> (entry, bindings) or (None, None)."""
        cands = []
        for key in ("canonical", "spelled"):
            if type_fact.get(key):
                cands.append(type_fact[key])
                n = self.normalize(type_fact[key])
                if n != type_fact[key]:
                    cands.append(n)
        for text in cands:
            for e in self.t["types"]:
                if any(match_pattern(n, text) is not None for n in e.get("not", [])):
                    continue
                for p in e["pattern"]:
                    env = match_pattern(p, text)
                    if env is None:
                        continue
                    wp = e.get("when_param")
                    if wp and any(env.get("$" + k) not in vs for k, vs in wp.items()):
                        continue
                    return e, env
        return None, None

    def is_scalar_type(self, text):
        if not text:
            return None
        t = self.normalize(text).strip()
        return self.scalar_kind.get(t)

    def is_optional_type(self, text):
        if not text:
            return None
        for p in self.t.get("optional_patterns", []):
            if match_pattern(p, text) is not None:
                return True
        return False

    def protocol_axes(self, constraint):
        """Spelled constraint -> (partial axes dict, matched?)."""
        axes, matched = {}, False
        names = [c.strip() for c in re.split(r"[,+&]| and ", constraint) if c.strip()]
        seen = set()

        def add(pname):
            nonlocal matched
            for p in self.t["protocols"]:
                pats = [p["name"]] + p.get("aliases", [])
                if any(pname == x or match_pattern(x, pname) is not None for x in pats):
                    if p["name"] in seen:
                        return True
                    seen.add(p["name"])
                    matched = True
                    for imp in p.get("implies", []):
                        add(imp)
                    for ax, v in p["axes"].items():
                        if ax == "mutation":
                            axes[ax] = sorted(set(axes.get(ax, [])) | set(v), key=["swap", "assign", "append", "structural"].index)
                        elif ax not in axes:
                            axes[ax] = v
                        else:
                            from .caps import ORDER
                            o = ORDER.get(ax)
                            if o and v in o and axes[ax] in o and o.index(v) > o.index(axes[ax]):
                                axes[ax] = v
                    return True
            return False

        for n in names:
            n2 = re.sub(r"^\w+(::\w+)*\s*:(?!:)\s*", "", n)   # "C: RandomAccessCollection", "I::IntoIter: ExactSizeIterator"
            n2 = re.sub(r"<.*>$", "", n2) if re.match(r"^\w+<", n2) and not any(
                p["name"] == n2 for p in self.t["protocols"]) else n2
            n2 = re.sub(r"\s+\w+$", "", n2) if re.match(r"^[\w:]+\s+\w+$", n2) else n2   # "std::ranges::random_access_range R"
            n2 = re.sub(r"^\w+\s*::\s*(?=Abstract)", "", n2)   # Julia "xs::AbstractVector"
            add(n2.strip())
        return axes, matched

    def adaptor(self, op):
        for a in self.t["adaptors"]:
            if a["op"] == op:
                return a
        return None

    def library_return(self, callee, arity=None):
        for r in self.t["library_returns"]:
            if r["callee"] == callee and (r.get("arity") is None or arity is None or r["arity"] == arity):
                return r
        return None

    # ------------------------------------------------------------------ operations
    def op_candidates(self, stage):
        name = stage.get("name")
        q = stage.get("qualifier")
        keys = []
        if q:
            keys.append(f"{q}.{name}")
            keys.append(f"{q.split('.')[-1]}.{name}")
        keys.append(name)
        if stage.get("syntax") == "constructor":
            keys.append("$container")
        out = []
        for k in keys:
            for e in self.ops_by_name.get(k, []):
                if e not in out:
                    out.append(e)
        return out

    def listed_third_party(self, decl, stage=None):
        """A resolved third-party declaration is a site candidate only when the tables list its module or owner type
        (R-EXCL-11)."""
        mods = self.t.get("third_party_modules", [])
        texts = [decl.get("module") or "", decl.get("qualified") or "", decl.get("owner") or ""]
        for t in texts:
            if not t:
                continue
            for m in mods:
                if t == m or t.startswith(m + "::") or t.startswith(m + ".") or t.startswith(m + "<") or \
                        re.match(r"^" + re.escape(m).replace(r"\*", ".*") + r"$", t):
                    return True
        owner = decl.get("owner")
        if owner:
            e, _ = self.match_type({"canonical": owner})
            if e is not None:
                return True
        return False

    def collisions(self, stage):
        return self.coll_by_name.get(stage.get("name"), [])

    def default_basis(self):
        return copy.deepcopy(self.t.get("default_basis", {a: U for a in AXES}))


def provided_from_entry(entry, view=None):
    """(provided, basis, traits, class, unit, std) from a type entry."""
    prov = copy.deepcopy(entry["provided"]) if entry.get("provided") else unknown_vec()
    unit = entry.get("element_unit")
    if view and entry.get("views", {}).get(view):
        ve = entry["views"][view]
        if "provided" in ve:
            prov = copy.deepcopy(ve["provided"])
        unit = ve.get("element_unit", unit)
    return prov, entry.get("provided_basis"), entry.get("provided_traits"), entry["class"], unit, entry.get("std", True)
