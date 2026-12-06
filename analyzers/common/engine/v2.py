"""Spec version 2 rules that are not tied to one site kind.

- index kinds (codebook R-ACCESS "Index kinds"; IR 2 §16.3), literal subscript keys (R-EXCL-1);
- access classes (R-ACCESS);
- site status (R-STATUS-1..5, codebook §6.2; IR 2 §16.2);
- language of a file (R-LANG-1..3) and `file` records (schema §3.5).
"""
import re

from .common import type_info
from .facts import RANK

# ---------------------------------------------------------------------------------------------- index kinds
_INT_RE = re.compile(r"^[+-]?(0[xX][0-9a-fA-F_]+|0[bB][01_]+|0[oO][0-7_]+|[0-9][0-9_]*)([uUlLzZ]*|_?[iu](8|16|32|64|128|size))?$")
KEY_TYPES_NOT_POSITION = ("string", "hash_map", "hash_set", "sorted_map", "sorted_set")


def literal_kind(text):
    """Kind of a literal's spelling: integer, string, char, symbol, regex, float, bool, other."""
    t = str(text or "").strip()
    if not t:
        return "other"
    if _INT_RE.match(t):
        return "integer"
    if t.startswith(("r\"", "r#\"", "/")) and len(t) > 1:
        return "regex"
    if t.startswith(('"', 'u8"', 'L"', 'u"', 'U"', 'R"', 'b"', '"""')):
        return "string"
    if t.startswith(("'", "b'")):
        return "char"
    if t.startswith(":") and len(t) > 1 and (t[1].isalpha() or t[1] == "_"):
        return "symbol"
    if t in ("true", "false"):
        return "bool"
    try:
        float(t.rstrip("fFdD"))
        return "float"
    except ValueError:
        return "other"


def index_from_literal(arg):
    """A subscript argument reported as `{"kind": "literal"}` -> index normal form (IR 2 §16.3 backstop)."""
    lk = arg.get("literal_kind") or literal_kind(arg.get("literal"))
    if lk == "integer":
        try:
            v = int(str(arg.get("literal")).replace("_", "").rstrip("uUlLzZ").split("i")[0].split("u")[0], 0)
        except ValueError:
            v = 0
        return {"terms": [], "const": v, "k": "literal", "_lvl": arg.get("_lvl", "P1")}
    if lk in ("string", "symbol", "char"):
        return {"key": lk, "_lvl": arg.get("_lvl", "P1")}
    return {"var": True, "_lvl": arg.get("_lvl", "P1")}


def index_kind(ix):
    """literal / constant / variable / None (unknown) for one index normal form."""
    if not isinstance(ix, dict):
        return None
    if ix.get("k") in ("literal", "constant", "variable"):
        return ix["k"]
    if ix.get("key"):
        return None
    if ix.get("unknown") or ix.get("indirect") or ix.get("midpoint"):
        return "variable"
    if ix.get("var"):
        return "constant" if ix.get("constant") else "variable"
    if ix.get("terms"):
        return "variable"
    if "const" in ix or ix.get("base"):
        return "literal"
    return None


def weakest_kind(kinds):
    """variable < constant < literal (swap_elements records the weaker of the two)."""
    order = ["variable", "constant", "literal"]
    ks = [k for k in kinds if k in order]
    if not ks:
        return None
    return min(ks, key=order.index)


def from_end(ix):
    return bool(isinstance(ix, dict) and ix.get("base") == "end")


def is_const_index(ix):
    return index_kind(ix) in ("literal", "constant")


def keyed_subscript(stage, values, table):
    """R-EXCL-1 from the key: a string/symbol/char literal key, a String-typed (non-integer) key value, or a resolved
    declaration of a keyed subscript (Dictionary.subscript(Key), HashMap Index). Returns True / None."""
    if stage.get("syntax") != "subscript":
        return None
    for a in stage.get("args") or []:
        k = a.get("kind")
        ix = None
        if k == "index":
            ix = a.get("index") or {}
        elif k == "literal":
            ix = index_from_literal(a)
        elif k == "value" and a.get("value") in values:
            ix = {"value": a["value"]}
        if not isinstance(ix, dict):
            continue
        if ix.get("key"):
            return True
        vid = ix.get("value")
        if vid and vid in values and vid != stage.get("receiver"):
            v = values[vid]
            for t in v.get("types", []) or []:
                tt = t.get("canonical") or t.get("spelled")
                if not tt:
                    continue
                if table.is_scalar_type(tt) in ("integer",):
                    break
                ti = type_info({"types": [t]}, table)
                if ti.known and ti.cls in ("string",):
                    return True
    d = stage.get("decl") or {}
    owner = (d.get("owner") or d.get("qualified") or "")
    if owner and re.search(r"(Dictionary|HashMap|BTreeMap|IndexMap|DashMap|serde_json::(Map|Value)|QMap|QHash|"
                           r"std::(unordered_)?map|std::(unordered_)?multimap|\bDict\b|OrderedDict|HTTPHeaders)", owner):
        return True
    return None


# ---------------------------------------------------------------------------------------------- access classes
STRUCTURAL = {"append", "insert", "erase", "resize"}


def access_class(op, k):
    """R-ACCESS table (first matching row)."""
    if op in ("size", "is_empty"):
        return "size_query"
    if op == "raw_view":
        return "raw_view"
    if op in STRUCTURAL:
        return "structural"
    if op == "slice":
        return "slice"
    if op in ("front", "back"):
        return "const_index"
    if op in ("index_read", "index_write", "swap_elements", "nth"):
        if k in ("literal", "constant") and op != "nth":
            return "const_index"
        return "computed_index"
    return None


ACCESS_TABLE_OPS = {"size", "is_empty", "raw_view", "append", "insert", "erase", "resize", "slice", "index_read",
                    "index_write", "front", "back", "swap_elements", "nth"}

# ---------------------------------------------------------------------------------------------- language (R-LANG)
LANG_EXT = {}
for _e in (".cpp", ".cc", ".cxx", ".c++", ".cp", ".hpp", ".hh", ".hxx", ".h++", ".ipp", ".tpp", ".inl", ".ixx", ".cppm",
           ".ino"):
    LANG_EXT[_e] = "cpp"
LANG_EXT.update({".c": "c", ".m": "objc", ".mm": "objcpp", ".cu": "other", ".cuh": "other", ".rs": "rust",
                 ".swift": "swift", ".jl": "julia"})
POPULATION = {"cpp", "rust", "swift", "julia"}


def file_language(path, file_fact=None, repo_has_c_files=None):
    """(language, basis) by R-LANG-1/2; basis 'extension' or 'header_rule'."""
    p = (path or "").lower()
    if p.endswith(".swiftinterface"):
        return "other", "extension"
    ext = "." + p.rsplit(".", 1)[-1] if "." in p.rsplit("/", 1)[-1] else ""
    if ext == ".h":
        tok = (file_fact or {}).get("cpp_only_token")
        if isinstance(tok, dict) and tok.get("value"):
            return "cpp", "header_rule"
        if repo_has_c_files is False:
            return "cpp", "header_rule"
        if repo_has_c_files is True and isinstance(tok, dict) and tok.get("value") is False:
            return "c", "header_rule"
        # facts do not decide step 1 or 2: the front end treated it as C++ (it would not have parsed it otherwise)
        fl = (file_fact or {}).get("language")
        if fl in ("cpp", "c"):
            return fl, "header_rule"
        return "cpp", "header_rule"
    return LANG_EXT.get(ext, "other"), "extension"


def file_record(eng, path, ff, lang, basis):
    rec = {"schema_version": "2", "record_type": "file", "repo": eng.repo, "commit": eng.commit,
           "analyzer": {"name": eng.name, "version": eng.version, "level": eng.level}, "path": path,
           "language": lang, "language_basis": basis}
    analysed = (ff or {}).get("analysed", True) is not False
    reason = (ff or {}).get("reason") or (ff or {}).get("not_analysed_reason")
    if lang not in POPULATION:
        analysed, reason = False, "outside_population"
    rec["analysed"] = bool(analysed)
    if not analysed:
        rec["reason"] = reason if reason in ("outside_population", "size_cap", "time_limit", "parse_failure",
                                             "not_in_build", "generated_excluded") else "parse_failure"
    return rec


# ---------------------------------------------------------------------------------------------- site status
SEQ_CONSTRAINT_HINT = re.compile(r"range|Range|Iterator|IntoIterator|Sequence|Collection|AbstractArray|AbstractVector|"
                                 r"AbstractMatrix|AbstractString|AbstractDict|AbstractSet|AsRef<\[|Deref<Target\s*=\s*\[|"
                                 r"container|Container|iterable|Iterable")


def _type_origin(value):
    out = set()
    for t in (value or {}).get("types", []) or []:
        if t.get("origin"):
            out.add(t["origin"])
    return out


class StatusDecider:
    """R-STATUS-1..4 for one engine run. `evidence` maps (function id, binding id) -> set of use kinds found in the
    candidate facts of the run (for-each iteration, integer subscripts, sequence-only calls): the engine's own
    reading of R-STATUS-1.2 from the facts it has, added to the front end's `sequence_uses`."""

    def __init__(self, eng):
        self.eng = eng
        self.evidence = {}
        self.seq_only = set(eng.table.t.get("sequence_only_calls", []))

    # -- collect same-value uses across candidate facts
    def collect(self, sites):
        from .common import values_by_vid, binding_id
        for s in sites:
            fid = (s.get("function") or {}).get("id") or "<file>:" + str((s.get("anchor") or {}).get("path"))
            vals = values_by_vid(s)

            def mark(vid, kind):
                v = vals.get(vid)
                b = binding_id(v)
                if not b or ((v.get("binding") or {}).get("reassigned")):
                    return
                self.evidence.setdefault((fid, b), set()).add(kind)

            c = s.get("construct")
            if c == "loop":
                lp = s.get("loop") or {}
                stack = [lp]
                while stack:
                    x = stack.pop()
                    if x.get("iterates") in vals:
                        mark(x["iterates"], "foreach")
                    for st in ((x.get("header") or {}).get("stages") or []):
                        r = st.get("receiver")
                        if r in vals and st.get("syntax") in ("method", "property") and \
                                self.eng.table.op_candidates(st):
                            pass
                    for a in x.get("accesses", []) or []:
                        ix = a.get("index") or {}
                        if ix.get("terms") or ix.get("midpoint") or (not ix.get("key") and "const" in ix):
                            mark(a.get("value"), "int_subscript")
                    stack += x.get("loops", []) or []
            elif c == "comprehension":
                for g in (s.get("comprehension") or {}).get("generators", []) or []:
                    if g.get("iterates") in vals:
                        mark(g["iterates"], "foreach")
            elif c == "chain":
                for st in (s.get("chain") or {}).get("stages", []) or []:
                    if st.get("syntax") == "subscript":
                        for a in st.get("args") or []:
                            ix = a.get("index") if a.get("kind") == "index" else (
                                index_from_literal(a) if a.get("kind") == "literal" else None)
                            if isinstance(ix, dict) and not ix.get("key") and index_kind(ix) in ("literal",) and \
                                    st.get("receiver") in vals:
                                mark(st["receiver"], "int_subscript")
                    name = st.get("name")
                    q = st.get("qualifier")
                    full = f"{q}::{name}" if q else name
                    if st.get("syntax") in ("call", "pipe") and (full in self.seq_only or f"{q}.{name}" in self.seq_only
                                                                 or (q and q.split("::")[0] == "std" and
                                                                     any(a.get("kind") == "iter" for a in st.get("args") or []))):
                        for a in st.get("args") or []:
                            if a.get("kind") in ("value", "iter", "range") and a.get("value") in vals:
                                mark(a["value"], "seq_call")
            for v in s.get("values", []) or []:
                for u in v.get("sequence_uses", []) or []:
                    mark(v.get("vid"), u.get("kind") or "use")

    def uses_of(self, site, value):
        from .common import binding_id
        fid = (site.get("function") or {}).get("id") or "<file>:" + str((site.get("anchor") or {}).get("path"))
        b = binding_id(value)
        ev = set(self.evidence.get((fid, b), set())) if b else set()
        for u in (value or {}).get("sequence_uses", []) or []:
            ev.add(u.get("kind") or "use")
        return ev

    # -- decide one unit
    def decide(self, u):
        """-> (status, basis, checked, rule). status in site / not_site / undetermined."""
        eng = self.eng
        site = u.site
        level = eng.level
        checked = {"tables"}
        m = ((site.get("context") or {}).get("macro") or {})
        if m.get("role") == "argument" and m.get("name") in eng.table.t.get("non_evaluating_macros", []):
            return "not_site", None, sorted(checked), "R-CTX-MACRO"
        cands = []
        for key in u.order:
            src = u.sources[key]
            if src.flags.get("pattern"):
                continue
            cands.append(src)
        if not cands:
            return "undetermined", self._basis_none(), sorted(checked), None
        # self-evidence of the construct (R-STATUS-1.2 (a), (c))
        own = self.self_evidence(u)
        verdicts = []
        for src in cands:
            v = src.value or {}
            for x in v.get("searched", []) or []:
                checked.add(x)
            verdicts.append(self.one(u, src, own))
        # the principal (first source in order of appearance: the receiver, or the first sequence argument) shown not to
        # be a sequence -> not_site; any sequence operand shown to be a sequence -> site; else undetermined
        st, basis = verdicts[0]
        if st == "not_site":
            return st, None, sorted(checked), None
        if any(vd[0] == "site" for vd in verdicts):
            return "site", None, sorted(checked), None
        nb = [vd for vd in verdicts if vd[0] == "undetermined"]
        if st != "undetermined" and nb:
            st, basis = nb[0]
        if basis == "declaration_not_read" and RANK[level] >= RANK["P3"]:
            basis = "external_value" if (src_value_from_call(cands[0])) else "external_type"
        return "undetermined", basis, sorted(checked), None

    def self_evidence(self, u):
        """Kinds of use that the candidate itself shows for its principal source."""
        site = u.site
        ev = set()
        c = site.get("construct")
        if c in ("comprehension",):
            ev.add("foreach")
        if c == "loop":
            if u.kind == "foreach_loop":
                ev.add("foreach")
            if u.kind in ("index_loop", "cursor_loop") and any(st.op == "for_each" for st in u.stages):
                ev.add("int_subscript")
        if c == "broadcast":
            ev.add("broadcast")
        if c == "recursion":
            ev.add("recursion")
        for st in u.stages:
            raw = st.raw or {}
            if raw.get("syntax") == "subscript":
                ixs = st.flags.get("index") or []
                vals = {v.get("vid"): v for v in site.get("values", []) or []}
                for ix in ixs:
                    if ix.get("key"):
                        continue
                    if index_kind(ix) == "literal" or ix.get("terms") or ix.get("midpoint"):
                        ev.add("int_subscript")
                    elif ix.get("value") in vals and any(self.eng.table.is_scalar_type(t.get("canonical") or t.get("spelled"))
                                                         == "integer" for t in vals[ix["value"]].get("types", []) or []):
                        ev.add("int_subscript")
                    elif site["id"] in getattr(self.eng, "size_exact_for", {}):
                        ev.add("int_subscript")      # c[c.size() / 2]: an index computed from the size (integer)
            q = raw.get("qualifier")
            name = raw.get("name")
            full = f"{q}::{name}" if q else name
            if raw.get("syntax") in ("call", "pipe") and (full in self.seq_only or f"{q}.{name}" in self.seq_only or
                                                         (q and q.split("::")[0] == "std" and
                                                          any(a.get("kind") == "iter" for a in raw.get("args") or []))):
                ev.add("seq_call")
            if st.implicit and st.op in ("drop", "drop_last", "slice", "step", "reverse"):
                ev.add("seq_call")
        return ev

    def one(self, u, src, own):
        eng = self.eng
        v = src.value or {}
        ti = src.ti
        gp = getattr(src, "generic", None)
        # (1) type known
        if v.get("_pipeline") or (src.key == "?" and not v):
            return ("site", None) if v.get("_pipeline") else self._from_uses(u, src, own)
        if ti.known:
            if ti.cls == "not_a_sequence":
                return "not_site", None
            if ti.entry and ti.entry.get("module") and ti.entry.get("non_sequence"):
                return "not_site", None
            return "site", None
        for t in v.get("types", []) or []:
            d = t.get("defines")
            if isinstance(d, list) and t.get("origin") == "repo":
                return ("site", None) if d else ("not_site", None)
            tup = t.get("tuple")
            if isinstance(tup, dict):
                els = tup.get("elements") or []
                if tup.get("vararg") or not els:
                    return "undetermined", "tuple_homogeneity"
                if len(set(els)) > 1:
                    return "not_site", None
                return "site", None
        # generic parameter
        gpname = None
        for t in v.get("types", []) or []:
            if t.get("generic_param"):
                gpname = t["generic_param"]
        if gp is not None or gpname:
            cons = (gp or {}).get("constraint") if gp else None
            if cons is None:
                for g in (u.function or {}).get("generic_params") or []:
                    if g.get("name") == gpname:
                        cons = g.get("constraint")
            if cons and cons != "unconstrained":
                axes, matched = eng.table.protocol_axes(cons)
                if matched or SEQ_CONSTRAINT_HINT.search(cons):
                    return "site", None
            r = self._from_uses(u, src, own)
            if r[0] == "site":
                return r
            return "undetermined", "generic_unconstrained"
        return self._from_uses(u, src, own, typed=bool(v.get("types")))

    def _from_uses(self, u, src, own, typed=False):
        v = src.value or {}
        ev = self.uses_of(u.site, v) | own if v else set(own)
        if ev & {"foreach", "int_subscript", "seq_call", "broadcast", "recursion", "use"}:
            return "site", None
        b = (v.get("binding") or {})
        origins = _type_origin(v)
        m = ((u.site.get("context") or {}).get("macro") or {})
        if self.eng.lang == "julia" and m.get("role") == "argument" and m.get("defined_in_repo") is False and \
                m.get("name") not in self.eng.table.t.get("evaluating_macros", []):
            return "undetermined", "external_macro"
        if "third_party" in origins or "dependency" in origins:
            return "undetermined", "external_type"
        fc = v.get("from_call") or {}
        if fc and fc.get("origin") in ("third_party", "dependency"):
            return "undetermined", "external_value"
        if RANK[self.eng.level] < RANK["P3"]:
            return "undetermined", "declaration_not_read"
        if fc:
            return "undetermined", "external_value"
        return "undetermined", "external_type"

    def _basis_none(self):
        return "declaration_not_read" if RANK[self.eng.level] < RANK["P3"] else "external_type"


def src_value_from_call(src):
    return bool(((src.value or {}).get("from_call")))


# ---------------------------------------------------------------------------------------------- R-LOOP-4.2
def norm_tokens(text):
    """Creation-length comparison: whitespace and redundant parentheses removed, integer literals folded."""
    if text is None:
        return None
    t = re.sub(r"\s+", "", str(text))
    while t.startswith("(") and t.endswith(")"):
        d = 0
        ok = True
        for i, ch in enumerate(t):
            d += ch == "("
            d -= ch == ")"
            if d == 0 and i < len(t) - 1:
                ok = False
                break
        if not ok:
            break
        t = t[1:-1]
    t = re.sub(r"\b0[xX][0-9a-fA-F]+\b", lambda m: str(int(m.group(0), 16)), t)
    t = re.sub(r"\b(\d+)(?:[uUlLzZ]+|_?[iu](?:8|16|32|64|128|size))\b", r"\1", t)
    try:
        if re.fullmatch(r"[0-9+\-*/() ]+", t):
            t = str(int(eval(t, {"__builtins__": {}}, {})))   # noqa: S307 (digits and operators only)
    except Exception:
        pass
    return t
