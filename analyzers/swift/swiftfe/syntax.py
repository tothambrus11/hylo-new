"""P1/P2 front end for Swift: site facts (analyzers/common/ir.md, IR 1) from the tree-sitter
concrete syntax tree of one file at a time.

Level discipline (analyzers/README.md):
- every observation that needs only the syntax tree carries lvl P1 (anchors, names, receivers,
  argument shapes, loop structure, local data flow visible in the tree);
- declared types of parameters, locals and stored properties in the same file, literal and
  constructor types, element types inferred from them, imports, and the library return types of
  the table (spec/tables/swift.json `library_returns`) carry lvl P2;
- the front end never maps names to operations and never decides kinds, requirements or
  exclusions (ir.md section 1); it only uses the table's *name lists* to decide which chains are
  candidates (ir.md section 2: "a call or method chain whose names appear in the table").
"""
import json
import os
import re

from .expr import Builder, Expr, strip
from . import swtypes as T
from . import filefacts as FF

FRONT_END_NAME = "swift-syntax-fe"
FRONT_END_VERSION = "0.2.0"
HERE = os.path.dirname(os.path.abspath(__file__))
RESEARCH = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
TABLE_DIR = os.path.join(RESEARCH, "spec", "tables")
SWIFT_TABLE_ADD = os.path.join(RESEARCH, "spec", "tables", "swift.additions.json")

LOOP_TYPES = {"for_statement", "while_statement", "repeat_while_statement"}
FUNC_TYPES = {"function_declaration", "init_declaration", "deinit_declaration", "subscript_declaration"}
# mutating members observed syntactically as "calls on a source" inside loop bodies (ir.md 7.3)
MUTATING = {"append", "insert", "remove", "removeAll", "removeFirst", "removeLast", "removeSubrange",
            "replaceSubrange", "popLast", "popFirst", "swapAt", "sort", "reverse", "shuffle", "partition",
            "removeValue", "updateValue", "formUnion", "formIntersection", "subtract", "reserveCapacity"}
# argument roles visible from the spelling: these stages take sequences as arguments
SEQ_ARG_STAGES = {"zip", "elementsEqual", "starts", "lexicographicallyPrecedes", "+", "union", "intersection",
                  "subtracting", "symmetricDifference", "isSubset", "isSuperset", "isDisjoint", "formUnion",
                  "formIntersection", "subtract"}
SEQ_ARG_LABELS = {"contentsOf", "with"}
UNLABELED_POS_STAGES = {"removeSubrange", "replaceSubrange", "distance", "formIndex"}
TEXT_SEQ_ARG = {"firstRange", "ranges", "range", "contains", "hasPrefix", "hasSuffix", "starts", "firstIndex",
                "lastRange", "replacing", "split", "trimmingPrefix", "components"}
NUMERIC_CONVERSIONS = {"Double", "Float", "Int", "UInt", "CGFloat", "Int64", "Int32", "UInt64", "UInt32", "Float80",
                       "Int8", "Int16", "UInt8", "UInt16"}
GLOBAL_FUNCS = {"max", "min", "zip", "stride", "sequence", "repeatElement", "print", "debugPrint", "dump", "swap",
                "abs", "precondition", "assert", "fatalError", "type", "withExtendedLifetime", "readLine"}
CONTAINER_CTORS = {"Array", "ContiguousArray", "Set", "Dictionary", "ArraySlice", "Deque", "OrderedSet",
                   "OrderedDictionary", "String"}
ASSERT_MACROS = {"#expect", "#require", "#assert", "#precondition"}
ITERATION_PROTOCOLS = {"Sequence", "Collection", "BidirectionalCollection", "RandomAccessCollection",
                       "MutableCollection", "RangeReplaceableCollection", "LazySequenceProtocol",
                       "LazyCollectionProtocol", "StringProtocol", "AsyncSequence", "IteratorProtocol"}
SEQ_TYPES_FIRST_LAST = {"Array", "ContiguousArray", "ArraySlice", "Set", "Deque", "OrderedSet"}
# Swift standard library (and the toolchain's Foundation) types: `origin: std` (ir.md 16.2)
STD_TYPES = {
    "Array", "ContiguousArray", "ArraySlice", "Dictionary", "Set", "String", "Substring", "Character", "Optional",
    "Int", "Int8", "Int16", "Int32", "Int64", "UInt", "UInt8", "UInt16", "UInt32", "UInt64", "Double", "Float",
    "Float16", "Float80", "Bool", "Range", "ClosedRange", "PartialRangeFrom", "PartialRangeUpTo",
    "PartialRangeThrough", "StrideTo", "StrideThrough", "Slice", "AnySequence", "AnyCollection",
    "AnyBidirectionalCollection", "AnyRandomAccessCollection", "AnyIterator", "IndexingIterator",
    "EnumeratedSequence", "Zip2Sequence", "ReversedCollection", "LazySequence", "LazyMapSequence",
    "LazyFilterSequence", "LazyMapCollection", "LazyFilterCollection", "FlattenSequence", "JoinedSequence",
    "KeyValuePairs", "CollectionOfOne", "EmptyCollection", "Repeated", "UnfoldSequence", "DefaultIndices",
    "UnsafePointer", "UnsafeMutablePointer", "UnsafeBufferPointer", "UnsafeMutableBufferPointer",
    "UnsafeRawPointer", "UnsafeMutableRawPointer", "UnsafeRawBufferPointer", "UnsafeMutableRawBufferPointer",
    "StaticString", "Result", "Never", "Void", "AsyncStream", "AsyncThrowingStream", "InlineArray", "Span",
    "Data", "URL", "Date", "UUID", "CharacterSet", "IndexSet", "NSString", "NSArray", "NSDictionary",
    "NSSet", "NSNumber", "Decimal", "TimeInterval", "CGFloat",
}


def load_table():
    with open(os.path.join(TABLE_DIR, "swift.json")) as f:
        t = json.load(f)
    if os.path.exists(SWIFT_TABLE_ADD):
        with open(SWIFT_TABLE_ADD) as f:
            add = json.load(f)
        for key in ("operations", "collisions", "library_returns", "types"):
            t[key] = list(add.get(key, [])) + t.get(key, [])
    return t


class Ctx:
    """Use context of an expression (becomes ir.md section 11 `result`)."""

    def __init__(self, use, **kw):
        self.use = use
        self.kw = kw

    def __repr__(self):
        return f"Ctx({self.use})"


class Var:
    __slots__ = ("name", "id", "decl", "pos", "type_spelled", "init", "mutable", "type_lvl_via", "site_result",
                 "line", "generic_param", "assigns", "element_of", "is_closure_shorthand", "unwrap_init")

    def __init__(self, name, vid, decl, pos, line, type_spelled=None, init=None, mutable=False):
        self.name, self.id, self.decl, self.pos, self.line = name, vid, decl, pos, line
        self.type_spelled, self.init, self.mutable = type_spelled, init, mutable
        self.type_lvl_via = "declaration"
        self.site_result = None   # site id whose result initialises the variable
        self.generic_param = None
        self.assigns = []         # byte positions of later assignments
        self.element_of = None
        self.is_closure_shorthand = False
        self.unwrap_init = False


class Scope:
    def __init__(self, parent=None, fn=None):
        self.parent = parent
        self.vars = {}
        self.fn = fn

    def add(self, v):
        self.vars.setdefault(v.name, []).append(v)

    def lookup(self, name, pos=None):
        s = self
        while s is not None:
            lst = s.vars.get(name)
            if lst:
                cands = [v for v in lst if pos is None or v.pos <= pos]
                if cands:
                    return cands[-1]
                return lst[0]
            s = s.parent
        return None


class Values:
    """`values` of one site fact (ir.md 5.3)."""

    def __init__(self):
        self.items = []
        self.by_key = {}

    def get(self, key):
        return self.by_key.get(key)

    def add(self, key, obj):
        if key in self.by_key:
            return self.by_key[key]
        vid = f"v{len(self.items)}"
        obj = dict(obj)
        obj["vid"] = vid
        self.items.append(obj)
        self.by_key[key] = vid
        return vid

    def obj(self, vid):
        return self.items[int(vid[1:])]


class SiteB:
    """A site fact under construction."""

    def __init__(self, fe, sid, construct, anchor, fn):
        self.fe = fe
        self.id = sid
        self.construct = construct
        self.anchor = anchor
        self.fn = fn
        self.values = Values()
        self.body = {}
        self.result = None
        self.context = None
        self.extra = {}

    def fact(self):
        d = {"fact": "site", "id": self.id, "lvl": "P1" if self.construct != "x" else "P1",
             "anchor": self.anchor, "construct": self.construct}
        d.update(self.extra.get("top", {}))
        if self.fn is not None:
            d["function"] = self.fn
        if self.context:
            d["context"] = self.context
        if self.values.items:
            d["values"] = self.values.items
        d[self.construct] = self.body
        if self.result is not None:
            d["result"] = self.result
        for k, v in self.extra.items():
            if k != "top":
                d[k] = v
        return d


# ============================================================================ file front end
class FileFE:
    def __init__(self, fe, relpath, src, fileno, repo_root=None):
        self.fe = fe
        self.path = relpath
        self.src = src
        self.fileno = fileno
        self.repo_root = repo_root
        self.b = Builder(src)
        self.tree = fe.parser.parse(src)
        self.lex = FF.scan_lexical(src)
        self.top_nodes, self._trees, self.parse_error_regions = FF.recover_top_nodes(fe.parser, src, self.tree)
        self.top = FF.TopNode(self.top_nodes)
        self.sites = []
        self.site_by_id = {}
        self.nsite = 0
        self.type_decls = {}    # name -> {"props": {name: spelled}, "super": [...], "generic": [...], "kind": ...}
        self.file_funcs = set()
        self.file_func_decl = {}   # top-level function name -> line of its declaration
        self.global_scope = Scope()
        self.suppress = set()   # expression starts absorbed by a recursion site
        self.failed_functions = 0
        self.imports = []
        self.expr_types = {}    # (start,end) -> canonical, from compiler (filled by P3/F enrichment)
        self.chain_exprs = {}   # site id -> top Expr (for compiler enrichment)
        self.value_exprs = {}   # (site id, vid) -> Expr
        self.stage_exprs = {}   # (site id, stage index) -> (Expr, name token start)

    # ------------------------------------------------------------------ basics
    def text(self, n):
        return self.src[n.start_byte:n.end_byte].decode("utf-8", "replace")

    def etext(self, e):
        return self.src[e.start:e.end].decode("utf-8", "replace")

    def pos_of(self, byte):
        line = self.src.count(b"\n", 0, byte) + 1
        ls = self.src.rfind(b"\n", 0, byte) + 1
        return line, byte - ls + 1

    def anchor(self, byte, token):
        line, col = self.pos_of(byte)
        return {"path": self.path, "line": line, "col": col, "token": token}

    def tok_text(self, byte):
        m = re.match(rb"[A-Za-z_$][A-Za-z0-9_$]*|\.\.\.|\.\.<|[^\sA-Za-z0-9_]", self.src[byte:byte + 64])
        return m.group(0).decode("utf-8", "replace") if m else ""

    def new_site(self, construct, byte, token, fn):
        self.nsite += 1
        sid = f"f{self.fileno}-{self.nsite}"
        s = SiteB(self, sid, construct, self.anchor(byte, token), fn)
        s.anchor_byte = byte
        return s

    def commit(self, s):
        if FF.in_regions(getattr(s, "anchor_byte", -1), self.lex["cond_regions"]):
            # F7 (ir.md 16.6): inside a branch of conditional compilation; at P1 every branch is reported
            ctx = dict(s.context or {"lvl": "P1"})
            ctx["conditional"] = True
            s.context = ctx
        self.sites.append(s)
        self.site_by_id[s.id] = s
        return s

    # ------------------------------------------------------------------ file facts
    def file_fact(self):
        d = {"fact": "file", "path": self.path, "language": "swift", "lvl": "P0",
             "head_comments": self.lex["head_comments"], "analysed": True,
             "code_lines_rle": FF.rle_first_count(self.lex["code_lines"]), "line_count": self.lex["line_count"],
             "size_bytes": len(self.src)}
        if self.parse_error_regions:
            d["x_parse_error_regions"] = self.parse_error_regions
        if self.repo_root:
            d["is_submodule"] = self.fe.is_submodule(self.repo_root, self.path)
            stem = os.path.join(self.repo_root, self.path)
            sib = [p for p in (stem + ".gyb",) if os.path.exists(p)]
            d["sibling_templates"] = [os.path.relpath(p, self.repo_root) for p in sib]
        if self.imports:
            d["imports"] = {"value": sorted(set(self.imports)), "lvl": "P2"}
        return d

    # ------------------------------------------------------------------ driver
    def run(self):
        root = self.top
        self.collect_decls(root, None)
        self.walk_decls(root, None, [])
        try:
            self.functions = FF.function_facts(self, root)
        except RecursionError:
            self.functions = []
        facts = [self.file_fact()]
        facts.extend(self.functions)
        for s in self.sites:
            facts.append(s.fact())
        return facts

    def collect_decls(self, node, outer):
        for c in node.children:
            t = c.type
            if t == "import_declaration":
                m = re.match(r"import\s+(?:\w+\s+)?([\w.]+)", self.text(c))
                if m:
                    self.imports.append(m.group(1).split(".")[0])
            elif t == "class_declaration":
                info = self.type_info_of(c)
                key = info["name"]
                old = self.type_decls.get(key)
                if old is None:
                    self.type_decls[key] = info
                else:
                    # merge extensions and the definition seen in the same file
                    old["props"].update(info["props"])
                    old["methods"].update(info["methods"])
                    old["super"] = old["super"] + [x for x in info["super"] if x not in old["super"]]
                    old["int_subscript"] = old["int_subscript"] or info["int_subscript"]
                    old["consts"].update(info["consts"])
                    if info["kind"] != "extension" and not old.get("defined"):
                        for k in ("kind", "line", "generic", "node", "defined"):
                            old[k] = info[k]
                body = c.child_by_field_name("body")
                if body is not None:
                    self.collect_decls(body, info)
            elif t in FUNC_TYPES:
                nm = c.child_by_field_name("name")
                if nm is not None:
                    self.file_funcs.add(self.text(nm))
                    if outer is None and c.type == "function_declaration":
                        self.file_func_decl.setdefault(self.text(nm), c.start_point[0] + 1)
            elif t == "property_declaration" and outer is None:
                mutable = "var" in self.text(c).split("=")[0].split()
                for name, spelled, init in self.pdecl_names(c):
                    v = Var(name, f"{self.path}:<global>#{name}", "global", c.start_byte, c.start_point[0] + 1,
                            spelled, init, mutable)
                    self.global_scope.add(v)
            elif t == "protocol_declaration":
                pass

    def type_info_of(self, c):
        kind = None
        for ch in c.children:
            if not ch.is_named and self.text(ch) in ("class", "struct", "enum", "extension", "actor"):
                kind = self.text(ch)
                break
        nm = c.child_by_field_name("name")
        name = self.text(nm) if nm is not None else "?"
        name = re.sub(r"<.*", "", name)
        sup = []
        for ch in c.children:
            if ch.type == "inheritance_specifier":
                sup.append(self.text(ch).strip())
        generic = []
        for ch in c.children:
            if ch.type == "type_parameters":
                generic += self.type_params(ch)
            if ch.type == "type_constraints":
                generic += self.where_constraints(ch)
        props = {}
        methods = {}
        consts = {}
        int_sub = False
        body = c.child_by_field_name("body")
        if body is not None:
            for p in body.children:
                if p.type == "property_declaration":
                    head = self.text(p).split("=")[0]
                    is_static_let = bool(re.search(r"\b(static|class)\b", head)) and "let" in head.split()
                    for pn, sp, init in self.pdecl_names(p):
                        props[pn] = (sp, init, p.start_point[0] + 1)
                        if is_static_let and init is not None and init.type == "integer_literal":
                            consts[pn] = self.text(init)
                elif p.type == "function_declaration":
                    nm = p.child_by_field_name("name")
                    if nm is not None:
                        methods.setdefault(self.text(nm), {"line": p.start_point[0] + 1,
                                                           "mutating": "mutating" in self.text(p).split("func")[0]})
                elif p.type == "subscript_declaration":
                    params = [ch for ch in p.children if ch.type == "parameter"]
                    if params and re.search(r":\s*Int\b", self.text(params[0])):
                        int_sub = True
        kind = kind or "class"
        return {"name": name, "kind": kind, "super": sup, "generic": generic, "props": props, "methods": methods,
                "consts": consts, "int_subscript": int_sub, "node": c, "line": c.start_point[0] + 1,
                "defined": kind != "extension"}

    def type_params(self, tp):
        out = []
        for p in tp.children:
            if p.type == "type_parameter":
                kids = [k for k in p.children if k.is_named]
                if not kids:
                    continue
                nm = self.text(kids[0])
                cons = [self.text(k) for k in kids[1:] if k.type in ("user_type", "protocol_composition_type")]
                out.append({"name": nm, "constraint": " & ".join(cons) if cons else "unconstrained", "kind": "type"})
        return out

    def where_constraints(self, tc):
        out = []
        for c in tc.children:
            if c.type == "type_constraint":
                for k in c.children:
                    if k.type == "inheritance_constraint":
                        ct = k.child_by_field_name("constrained_type")
                        nm = k.child_by_field_name("name")
                        if ct is not None and nm is not None:
                            out.append({"name": self.text(ct), "constraint": self.text(nm), "kind": "type",
                                        "_where": True})
        return out

    def pdecl_names(self, p):
        """property_declaration -> [(name, spelled type or None, init node or None)]"""
        out = []
        names = []
        cur_type = None
        cur_init = None
        for i, ch in enumerate(p.children):
            f = p.field_name_for_child(i)
            if f == "name" and ch.type == "pattern":
                if names:
                    out.append((names[-1], cur_type, cur_init))
                    cur_type, cur_init = None, None
                bi = ch.child_by_field_name("bound_identifier")
                names.append(self.text(bi) if bi is not None else self.text(ch))
            elif ch.type == "type_annotation":
                tn = ch.child_by_field_name("name")
                cur_type = self.text(tn) if tn is not None else self.text(ch).lstrip(":").strip()
            elif f == "value":
                cur_init = ch
        if names:
            out.append((names[-1], cur_type, cur_init))
        return out

    # ------------------------------------------------------------------ declarations walk
    def walk_decls(self, node, tctx, attrs):
        top_stmts = []
        for c in node.children:
            t = c.type
            if t == "class_declaration":
                info = self.type_info_of(c)
                body = c.child_by_field_name("body")
                if body is not None:
                    self.walk_decls(body, info, attrs + self.attrs_of(c))
            elif t in FUNC_TYPES:
                self.safe_function(c, tctx, attrs)
            elif t == "property_declaration":
                if tctx is not None or node.type != "source_file" or \
                        any(ch.type in ("computed_property", "willset_didset_block") for ch in c.children):
                    self.safe_property(c, tctx, attrs)
                else:
                    top_stmts.append(c)
            elif t in ("protocol_declaration", "import_declaration", "typealias_declaration", "comment",
                       "multiline_comment", "operator_declaration", "precedence_group_declaration",
                       "associatedtype_declaration", "macro_declaration"):
                continue
            elif t in ("enum_class_body", "class_body"):
                self.walk_decls(c, tctx, attrs)
            elif node.type == "source_file" and c.is_named:
                top_stmts.append(c)
        if top_stmts:
            self.safe_toplevel(top_stmts)

    def attrs_of(self, decl):
        out = []
        for ch in decl.children:
            if ch.type == "modifiers":
                for m in ch.children:
                    if m.type == "attribute":
                        out.append(self.text(m).lstrip("@").split("(")[0])
            if ch.type == "attribute":
                out.append(self.text(ch).lstrip("@").split("(")[0])
        if decl.type == "class_declaration":
            for ch in decl.children:
                if ch.type == "inheritance_specifier" and self.text(ch).strip() in ("XCTestCase",):
                    out.append("XCTestCase")
        return out

    def safe_function(self, c, tctx, attrs):
        try:
            self.function(c, tctx, attrs)
        except RecursionError:
            self.failed_functions += 1
        except Exception:
            if os.environ.get("SWIFTFE_DEBUG"):
                raise
            self.failed_functions += 1

    def safe_property(self, c, tctx, attrs):
        try:
            self.property(c, tctx, attrs)
        except Exception:
            if os.environ.get("SWIFTFE_DEBUG"):
                raise
            self.failed_functions += 1

    def safe_toplevel(self, stmts):
        try:
            fn = {"id": f"{self.path}:<toplevel>", "name": "<toplevel>", "kind": "toplevel", "lvl": "P1"}
            scope = Scope(self.global_scope)
            fctx = FnCtx(self, fn, scope, None, [], None)
            for st in stmts:
                fctx.stmt(st)
            fctx.finish()
        except Exception:
            if os.environ.get("SWIFTFE_DEBUG"):
                raise
            self.failed_functions += 1

    def function(self, c, tctx, attrs):
        nm = c.child_by_field_name("name")
        if c.type == "init_declaration":
            name = "init"
        elif c.type == "deinit_declaration":
            name = "deinit"
        elif c.type == "subscript_declaration":
            name = "subscript"
        else:
            name = self.text(nm) if nm is not None else "?"
        qual = f"{tctx['name']}.{name}" if tctx else name
        fn = {"id": f"{self.path}:{qual}#{c.start_point[0] + 1}", "name": name, "qualified": qual,
              "kind": "accessor" if c.type == "subscript_declaration" else ("method" if tctx else "function"),
              "lvl": "P1"}
        gps = []
        if tctx:
            gps += [dict(g) for g in tctx.get("generic", [])]
            if tctx.get("kind") == "extension":
                base = tctx["name"]
                if base in self.fe.protocol_names:
                    gps.append({"name": "Self", "constraint": base, "kind": "type"})
        for ch in c.children:
            if ch.type == "type_parameters":
                gps += self.type_params(ch)
            elif ch.type == "type_constraints":
                for w in self.where_constraints(ch):
                    for g in gps:
                        if g["name"] == w["name"]:
                            g["constraint"] = w["constraint"] if g["constraint"] == "unconstrained" else \
                                g["constraint"] + " & " + w["constraint"]
                            break
        scope = Scope(self.global_scope)
        params = []
        for ch in c.children:
            if ch.type == "parameter":
                pname, ptype = self.param_info(ch)
                if pname is None:
                    continue
                v = Var(pname, f"{fn['id']}#{pname}", "param", ch.start_byte, ch.start_point[0] + 1, ptype)
                v.mutable = ptype is not None and "inout" in self.text(ch)
                if ptype:
                    pt = re.sub(r"^(inout|borrowing|consuming)\s+", "", ptype.strip())
                    if pt.startswith("some ") or pt.startswith("any "):
                        k = pt.split()[0]
                        gps.append({"name": pname, "constraint": pt[len(k) + 1:], "kind": k})
                        v.generic_param = pname
                    else:
                        for g in gps:
                            if g["kind"] == "type" and re.search(r"(?<![\w.])" + re.escape(g["name"]) + r"(?![\w])", pt):
                                v.generic_param = g["name"]
                                break
                scope.add(v)
                params.append(v)
        gps = [{k: v for k, v in g.items() if not k.startswith("_")} for g in gps]
        if gps:
            fn["generic_params"] = gps
        body = c.child_by_field_name("body")
        if body is None:
            for ch in c.children:
                if ch.type in ("function_body", "computed_property"):
                    body = ch
        if body is None:
            return
        ret_type = None
        for i, ch in enumerate(c.children):
            if c.field_name_for_child(i) == "return_type" or (ch.type in ("user_type", "array_type", "optional_type",
                                                                         "tuple_type", "dictionary_type")
                                                                 and i > 0 and c.children[i - 1].type == "->"):
                ret_type = self.text(ch)
        fctx = FnCtx(self, fn, scope, tctx, attrs + self.attrs_of(c), c)
        fctx.has_return_type = ret_type is not None or "->" in self.text(c)[: (body.start_byte - c.start_byte)]
        fctx.params = params
        fctx.fn_name = name
        stmts = [x for x in body.children if x.type == "statements"]
        fctx.detect_recursion(stmts[0] if stmts else body)
        for st in stmts:
            fctx.block(st, implicit_return=True)
        fctx.finish()

    def property(self, c, tctx, attrs):
        has_body = any(ch.type in ("computed_property", "willset_didset_block") for ch in c.children)
        for pn, sp, init in self.pdecl_names(c):
            qual = f"{tctx['name']}.{pn}" if tctx else pn
            # a computed property or one with observers is an accessor (a function fact with this id, ir.md
            # 16.5); a stored property's initialiser is top-level code of the type (a block region)
            fn = {"id": f"{self.path}:{qual}#{c.start_point[0] + 1}", "name": pn, "qualified": qual,
                  "kind": "accessor" if has_body else "toplevel", "lvl": "P1"}
            if tctx and tctx.get("generic"):
                fn["generic_params"] = [{k: v for k, v in g.items() if not k.startswith("_")} for g in tctx["generic"]]
            scope = Scope(self.global_scope)
            fctx = FnCtx(self, fn, scope, tctx, attrs + self.attrs_of(c), c)
            fctx.has_return_type = True
            if init is not None:
                e = self.b.build(init)
                fctx.expr(e, Ctx("stored"))
            comp = None
            for ch in c.children:
                if ch.type == "computed_property" or (ch.type == "computed_value"):
                    comp = ch
            for i, ch in enumerate(c.children):
                if c.field_name_for_child(i) == "computed_value":
                    comp = ch
            if comp is not None:
                for st in comp.children:
                    if st.type == "statements":
                        fctx.block(st, implicit_return=True)
                    elif st.type in ("computed_getter", "computed_setter", "computed_modify", "willset_didset_block"):
                        for s2 in st.children:
                            if s2.type == "statements":
                                fctx.block(s2, implicit_return=st.type == "computed_getter")
                            elif s2.type in ("willset_clause", "didset_clause"):
                                for s3 in s2.children:
                                    if s3.type == "statements":
                                        fctx.block(s3)
            for ch in c.children:
                if ch.type == "willset_didset_block":
                    for s2 in ch.children:
                        for s3 in s2.children:
                            if s3.type == "statements":
                                fctx.block(s3)
            fctx.finish()

    def param_info(self, p):
        name = p.child_by_field_name("name")
        names = [ch for i, ch in enumerate(p.children) if p.field_name_for_child(i) == "name"]
        pname = None
        ptype = None
        for ch in names:
            if ch.type == "simple_identifier" and pname is None:
                pname = self.text(ch)
            elif ch.type != "simple_identifier":
                ptype = self.text(ch)
        if ptype is not None and any(ch.type == "parameter_modifiers" for ch in p.children):
            mods = " ".join(self.text(ch) for ch in p.children if ch.type == "parameter_modifiers")
            ptype = mods + " " + ptype
        if pname is None and name is not None:
            pname = self.text(name)
        return pname, ptype


# ============================================================================ per-function context
class FnCtx:
    def __init__(self, ff, fn, scope, tctx, attrs, node):
        self.ff = ff
        self.fn = fn
        self.scope = scope
        self.tctx = tctx
        self.attrs = attrs
        self.node = node
        self.has_return_type = False
        self.params = []
        self.fn_name = fn.get("name")
        self.refs = {}          # var id -> list of use dicts
        self.bound_sites = []   # (site, var)
        self.recursion = None
        self.loop_stack = []    # LoopB objects being built (outermost first)
        self.closure_depth = 0
        self.cur_loop = None
        self.pending_stage_names = {}
        self.seq_uses = {}      # var id -> (Var, [use dicts]) for IR 2 `value.sequence_uses` (R-STATUS-1.2)

    def note_seq_use(self, var, kind, byte, token, name=None, lvl="P1"):
        if var is None:
            return
        d = {"kind": kind, "anchor": self.ff.anchor(byte, token), "lvl": lvl}
        if name:
            d["name"] = name
        self.seq_uses.setdefault(var.id, (var, []))[1].append(d)

    def var_of_expr(self, e):
        e = strip(e)
        if e is None:
            return None
        if e.kind == "name":
            return self.lookup(e.name, e.start)
        if e.kind == "member" and e.target is not None and strip(e.target) is not None \
                and strip(e.target).kind == "name" and strip(e.target).name == "self":
            return self.lookup(e.name, None)
        return None

    # ------------------------------------------------------------------ context object
    def context(self, extra_macro=None):
        d = {}
        attrs = [a for a in self.attrs]
        if attrs:
            d["enclosing_attrs"] = attrs
        if extra_macro:
            d["macro"] = {"role": "argument", "name": extra_macro, "defined_in_repo": False}
        if d:
            d["lvl"] = "P1"
            return d
        return None

    # ------------------------------------------------------------------ variables
    def declare(self, name, decl, node_or_pos, line, spelled=None, init=None, mutable=False):
        pos = node_or_pos if isinstance(node_or_pos, int) else node_or_pos.start_byte
        v = Var(name, f"{self.fn['id']}#{name}@{line}", decl, pos, line, spelled, init, mutable)
        self.scope.add(v)
        return v

    def lookup(self, name, pos=None):
        v = self.scope.lookup(name, pos)
        if v is not None:
            return v
        if self.tctx is not None:
            return self.member_var(self.tctx["name"], name, self.tctx)
        return None

    def member_var(self, tname, name, tctx=None):
        """A stored or static property `name` of the same-file type `tname` (any extension in this file)."""
        p = tctx["props"].get(name) if tctx is not None else None
        if p is None:
            info = self.ff.type_decls.get(tname)
            if info and name in info["props"]:
                p = info["props"][name]
                tctx = tctx or info
        if p is None:
            return None
        v = Var(name, f"{self.ff.path}:{tname}.{name}", "field", 0, p[2] if len(p) > 2 else 0, p[0], p[1])
        v.mutable = True
        for g in (tctx or {}).get("generic", []):
            if p[0] and re.search(r"(?<![\w.])" + re.escape(g["name"]) + r"(?!\w)", p[0]):
                v.generic_param = g["name"]
        return v

    def unresolved_binding(self, name):
        """FE-no-binding-member: a bare name (or `self.name`) with no declaration in this file is declared in
        another file (Swift requires a declaration): give it a binding id so that uses of the same member
        in one function can be matched (R-PASS-2), with `declared_in: other_file` (ir.md 16.2)."""
        if not name or name[:1].isupper() or name in ("self", "super", "_") or name.startswith("$"):
            return None
        if self.tctx is not None:
            return {"name": name, "id": f"{self.tctx['name']}.{name}", "decl": "field", "declared_in": "other_file"}
        return {"name": name, "id": f"<global>#{name}", "decl": "global", "declared_in": "other_file"}

    def add_ref(self, var, use):
        if var is None:
            return
        self.refs.setdefault(var.id, []).append(use)

    # ------------------------------------------------------------------ statements
    def block(self, stmts_node, implicit_return=False):
        kids = [c for c in stmts_node.children if c.is_named and c.type not in ("comment", "multiline_comment")]
        for i, st in enumerate(kids):
            ir_ = implicit_return and len(kids) == 1 and self.has_return_type
            self.stmt(st, implicit_return=ir_)

    def stmt(self, st, implicit_return=False):
        t = st.type
        ff = self.ff
        if t in LOOP_TYPES:
            if self.loop_stack:
                return   # handled by the enclosing loop builder
            LoopB(self, st).build()
            return
        if t == "statements":
            self.block(st)
            return
        if t == "property_declaration":
            mutable = "var" in self.ff.text(st).split("=")[0].split()
            for name, spelled, init in ff.pdecl_names(st):
                v = self.declare(name, "local", st, st.start_point[0] + 1, spelled, init, mutable)
                if init is not None:
                    e = ff.b.build(init)
                    s = self.expr(e, Ctx("bound", var=v))
                    if s is not None and isinstance(s, SiteB):
                        v.site_result = s.id
            # computed local properties / observers
            for ch in st.children:
                if ch.type == "computed_property":
                    for s2 in ch.children:
                        if s2.type == "statements":
                            self.block(s2)
            return
        if t == "assignment":
            self.assignment(st)
            return
        if t in ("if_statement", "guard_statement", "while_statement"):
            self.conditional(st)
            return
        if t == "switch_statement":
            for ch in st.children:
                if ch.type == "switch_entry":
                    for s2 in ch.children:
                        if s2.type == "statements":
                            self.block(s2)
                elif ch.is_named and ch.type not in ("comment",):
                    if ch.type != "switch_entry":
                        self.expr(ff.b.build(ch), Ctx("condition"))
            return
        if t == "control_transfer_statement":
            res = st.child_by_field_name("result")
            kw = ff.text(st).split()[0] if ff.text(st).split() else ""
            if res is not None:
                e = ff.b.build(res)
                self.expr(e, Ctx("returned") if kw == "return" else Ctx("unknown"))
            return
        if t == "do_statement" or t == "catch_block":
            for ch in st.children:
                if ch.type == "statements":
                    self.block(ch)
                elif ch.type == "catch_block":
                    self.stmt(ch)
            return
        if t in FUNC_TYPES:
            ff.safe_function(st, self.tctx, self.attrs)
            return
        if t == "class_declaration":
            info = ff.type_info_of(st)
            body = st.child_by_field_name("body")
            if body is not None:
                ff.walk_decls(body, info, self.attrs)
            return
        if t in ("comment", "multiline_comment", "import_declaration", "typealias_declaration", "statement_label"):
            return
        if t == "repeat_while_statement":
            return
        # expression statement
        e = ff.b.build(st)
        self.expr(e, Ctx("returned") if implicit_return else Ctx("discarded"))

    def conditional(self, st):
        ff = self.ff
        kids = list(st.children)
        i = 0
        pending_bind = None
        while i < len(kids):
            ch = kids[i]
            f = st.field_name_for_child(i)
            if not ch.is_named:
                i += 1
                continue
            if ch.type == "value_binding_pattern" and f == "condition":
                pending_bind = []
            elif ch.type == "simple_identifier" and st.field_name_for_child(i) == "bound_identifier":
                pending_bind = [ch]
            elif f == "condition":
                e = ff.b.build(ch)
                if pending_bind:
                    nm = ff.text(pending_bind[0])
                    v = self.declare(nm, "local", pending_bind[0], pending_bind[0].start_point[0] + 1, None, ch)
                    v.unwrap_init = True     # FE-optional-binding-type: `if let x = opt` binds the unwrapped value
                    s = self.expr(e, Ctx("bound", var=v))
                    if isinstance(s, SiteB):
                        v.site_result = s.id
                    pending_bind = None
                elif pending_bind is not None:
                    self.expr(e, Ctx("condition"))
                    pending_bind = None
                else:
                    self.expr(e, Ctx("condition"))
            elif ch.type == "statements":
                self.block(ch)
            elif ch.type in ("if_statement",):
                self.conditional(ch)
            elif ch.type == "else":
                pass
            i += 1

    def assignment(self, st):
        ff = self.ff
        tgt = st.child_by_field_name("target")
        res = st.child_by_field_name("result")
        op = None
        for c in st.children:
            if not c.is_named and ff.text(c).endswith("="):
                op = ff.text(c)
        te = ff.b.build(tgt) if tgt is not None else None
        re_ = ff.b.build(res) if res is not None else None
        te0 = strip(te)
        if te0 is not None and te0.kind == "name":
            if te0.name == "_":
                self.expr(re_, Ctx("discarded"))
                return
            v = self.lookup(te0.name, st.start_byte)
            if op == "+=" and self.compound_append(st, te0, re_, op):
                return
            if v is not None:
                v.assigns.append(st.start_byte)
            if v is not None and v.decl in ("local",):
                s = self.expr(re_, Ctx("bound", var=v) if op == "=" else Ctx("operand"))
                return
            self.expr(re_, Ctx("stored") if op == "=" else Ctx("operand"))
            return
        if te0 is not None and te0.kind == "subscript":
            # single positional write outside loops: a candidate subscript site
            self.expr(te0, Ctx("discarded"), write_mode="write" if op == "=" else "readwrite")
            self.expr(re_, Ctx("operand"))
            return
        if te0 is not None and te0.kind == "member":
            self.expr(te0.target, Ctx("operand")) if te0.target is not None and te0.target.kind not in ("name",) else None
            self.expr(re_, Ctx("stored"))
            return
        if te0 is not None and te0.kind == "tuple":
            # (a[i], a[j]) = (a[j], a[i]) : visit both sides
            for el in te0.elems:
                self.expr(el, Ctx("discarded"), write_mode="write")
            self.expr(re_, Ctx("operand"))
            return
        self.expr(re_, Ctx("unknown"))

    def compound_append(self, st, te0, re_, op):
        """`s += t` on a string or array (R-CANON-20 appending): a candidate with an operator stage `+=`
        whose receiver is the target; a sequence shown by a literal operand (P1) or a declared type (P2)."""
        ff = self.ff
        tt = self.expr_type(te0)
        rt = self.expr_type(re_)
        seqt = lambda t: t is not None and t.get("canonical", "").split("<")[0] in (
            "Array", "ContiguousArray", "ArraySlice", "String", "Substring")
        r0 = strip(re_)
        lit = r0 is not None and (r0.kind == "array" or (r0.kind == "literal" and r0.lit == "string"))
        if not (seqt(tt) or lit):
            return False
        opb = None
        for c in st.children:
            if not c.is_named and ff.text(c) == op:
                opb = c.start_byte
        if opb is None:
            return False
        s = ff.new_site("chain", opb, op, self.fn)
        recv = self.value_for_expr(s, te0)
        self.root_ref(te0, s)
        arg = {"kind": "value", "value": self.value_for_expr(s, re_)}
        if r0 is not None and r0.kind == "name":
            self.root_ref(r0, s)
        stage = {"name": op, "spelled": op, "syntax": "operator", "anchor": ff.anchor(opb, op), "receiver": recv,
                 "args": [arg], "arity": 1, "mode": "readwrite", "lvl": "P1"}
        s.body = {"stages": [stage]}
        if not lit:
            s.extra["top"] = {"lvl": "P2"}
        s.result = {"use": "discarded", "lvl": "P1"}
        s.context = self.context()
        ff.chain_exprs[s.id] = te0
        ff.stage_exprs[(s.id, 0)] = (te0, opb)
        ff.commit(s)
        if r0 is not None and r0.kind not in ("name", "literal", "array"):
            self.expr(re_, Ctx("operand"))
        return True

    # ------------------------------------------------------------------ recursion (R-REC observations)
    def detect_recursion(self, body):
        if not self.params or self.fn_name in (None, "init", "deinit", "subscript"):
            return
        ff = self.ff
        name = self.fn_name
        calls = []

        def visit(n):
            if n.type == "call_expression":
                kids = [k for k in n.children if k.is_named]
                if kids and kids[0].type == "simple_identifier" and ff.text(kids[0]) == name:
                    calls.append(n)
                elif kids and kids[0].type in ("additive_expression", "multiplicative_expression"):
                    # mis-parsed `x + f(y)`: the callee is the right-most operand
                    e = ff.b.build(n)
                    for sub in e.walk():
                        if sub.kind == "call" and sub.callee is not None and sub.callee.kind == "name" \
                                and sub.callee.name == name:
                            calls.append(sub)
            for k in n.children:
                if k.type not in ("lambda_literal",) + tuple(FUNC_TYPES):
                    visit(k)
        visit(body)
        if not calls:
            return
        recs = []
        params = []
        for c in calls:
            e = c if isinstance(c, Expr) else ff.b.build(c)
            if e.kind != "call":
                continue
            first = None
            for _, a in e.args:
                deriv = self.derivation(strip(a))
                if deriv is not None:
                    if first is None:
                        first = deriv
                    if deriv[0] not in params:
                        params.append(deriv[0])
            if first is not None:
                recs.append((e, first))
        if not recs:
            return
        recs.sort(key=lambda x: x[0].callee.tok)
        param = recs[0][1][0]
        self.recursion = {"param": param, "calls": recs, "params": params}

    def derivation(self, a):
        """argument derived from a parameter -> (param Var, derivation dict, copies, absorbed exprs)"""
        if a is None:
            return None
        copies = False
        if a.kind == "call" and a.callee is not None and a.callee.kind in ("name", "type") \
                and (a.callee.name or "") in ("Array", "ContiguousArray") and len(a.args) == 1:
            copies = True
            a = strip(a.args[0][1])
        if a.kind == "call" and a.callee is not None and a.callee.kind == "member" and a.callee.target is not None \
                and strip(a.callee.target).kind == "name":
            p = self.param_named(strip(a.callee.target).name)
            if p is None:
                return None
            k = 1
            if a.args and a.args[0][1].kind == "literal":
                try:
                    k = int(a.args[0][1].name)
                except ValueError:
                    k = 1
            if a.callee.name == "dropFirst":
                return p, {"kind": "drop_front", "k": k}, copies, a
            if a.callee.name == "dropLast":
                return p, {"kind": "drop_back", "k": k}, copies, a
            if a.callee.name in ("prefix", "suffix"):
                return p, {"kind": "split_first" if a.callee.name == "prefix" else "split_second", "at": "var"}, copies, a
            return None
        if a.kind == "subscript" and a.target is not None and strip(a.target).kind == "name" and a.args:
            p = self.param_named(strip(a.target).name)
            if p is None:
                return None
            r = strip(a.args[0][1])
            if r.kind == "range":
                at = "var"
                if r.lhs is None and r.rhs is not None:
                    at = self.mid_kind(r.rhs, p)
                    return p, {"kind": "split_first", "at": at}, copies, a
                if r.rhs is None and r.lhs is not None:
                    lo = strip(r.lhs)
                    off = self.const_offset_from_start(lo, p)
                    if off is not None:
                        return p, {"kind": "drop_front", "k": off}, copies, a
                    return p, {"kind": "split_second", "at": self.mid_kind(lo, p)}, copies, a
            return None
        return None

    def param_named(self, nm):
        for p in self.params:
            if p.name == nm:
                return p
        return None

    def mid_kind(self, e, p):
        e = strip(e)
        if e.kind == "name":
            v = self.scope.lookup(e.name)
            if v is not None and v.init is not None:
                t = self.ff.text(v.init)
                if re.search(r"\.count\s*/\s*2|\(\s*\w+\s*\+\s*\w+\s*\)\s*/\s*2|/\s*2", t):
                    return "midpoint"
        t = self.ff.etext(e)
        if "/ 2" in t or "/2" in t:
            return "midpoint"
        return "var"

    def const_offset_from_start(self, e, p):
        if e.kind == "literal" and e.lit == "int":
            try:
                return int(e.name)
            except ValueError:
                return None
        t = self.ff.etext(e).replace(" ", "")
        m = re.match(re.escape(p.name) + r"\.startIndex\+(\d+)$", t)
        if m:
            return int(m.group(1))
        m = re.match(re.escape(p.name) + r"\.index\(after:" + re.escape(p.name) + r"\.startIndex\)$", t)
        if m:
            return 1
        return None

    def emit_recursion(self):
        r = self.recursion
        ff = self.ff
        p = r["param"]
        first_call = r["calls"][0][0]
        s = ff.new_site("recursion", first_call.callee.tok, first_call.callee.name, self.fn)
        vid = self.value_for_var(s, p, p.name)
        calls = []
        for e, (pp, deriv, copies, absorbed) in r["calls"]:
            calls.append({"anchor": ff.anchor(e.callee.tok, e.callee.name), "derivation": deriv, "copies": copies})
        body = {"param": vid, "calls": calls, "lvl": "P1"}
        ps = r.get("params") or []
        if len(ps) > 1:
            # ir.md 16.6: every sequence parameter derived in the recursive call (lockstep comparison)
            body["params"] = [self.value_for_var(s, x, x.name) for x in ps]
        ex = self.recursion_exits(ps or [p])
        if ex:
            body["exits"] = ex
        s.result = {"use": "operand", "lvl": "P1"}
        base = self.base_case(p)
        if base:
            body["base_case"] = base
        comb = self.combine([e for e, _ in r["calls"]])
        if comb:
            body["combine"] = comb
        s.body = body
        s.context = self.context()
        ff.commit(s)
        return s

    def recursion_exits(self, params):
        """Early returns of a recursive function whose condition reads an element of a sequence parameter
        (`p.first != s.first`, `s[0] == x`): ir.md 16.6 recursion `exits` (R-REC, R-IDIOM)."""
        ff = self.ff
        out = []
        names = [re.escape(p.name) for p in params]
        if not names:
            return out
        elem_re = re.compile(r"(?<![\w.])(" + "|".join(names) + r")\s*(\.(first|last)\b|\[)")

        def visit(n):
            if n.type in ("if_statement", "guard_statement"):
                cond = [ch for i, ch in enumerate(n.children) if n.field_name_for_child(i) == "condition"]
                ctext = " ".join(ff.text(c) for c in cond)
                if cond and elem_re.search(ctext):
                    for ch in n.children:
                        if ch.type == "statements":
                            for st in ch.children:
                                if st.type == "control_transfer_statement" and ff.text(st).startswith("return"):
                                    res = st.child_by_field_name("result")
                                    rv = "none" if res is None else ("const" if res.type in (
                                        "boolean_literal", "integer_literal", "nil_literal", "real_literal")
                                        else "other")
                                    out.append({"kind": "return", "depends": ["element"], "returns": rv,
                                                "conditional": True})
            for k in n.children:
                if k.type not in ("lambda_literal",) + tuple(FUNC_TYPES):
                    visit(k)
        if self.node is not None:
            visit(self.node)
        return out

    def base_case(self, p):
        t = self.ff.text(self.node)
        n = re.escape(p.name)
        if re.search(n + r"\.isEmpty", t):
            return "empty"
        if re.search(n + r"\.count\s*(==\s*1|<=\s*1|<\s*2)", t):
            return "size_le_1"
        if re.search(n + r"\.count\s*==\s*0", t):
            return "empty"
        return "other"

    def combine(self, calls):
        ff = self.ff
        # the smallest binary or call expression containing two recursive calls, or a recursive call and a head read
        body = self.node.child_by_field_name("body")
        if body is None:
            return None
        whole = ff.b.build(body) if False else None
        texts = ff.text(self.node)
        name = re.escape(self.fn_name)
        m = re.search(r"\b(max|min)\(\s*" + name + r"\(", texts)
        if m:
            return {"shape": {"kind": "binop", "op": m.group(1)}}
        m = re.search(r"([+*])\s*" + name + r"\(", texts)
        if m:
            return {"shape": {"kind": "binop", "op": m.group(1)}}
        m = re.search(name + r"\([^\n]*\)\s*([+*])", texts)
        if m:
            return {"shape": {"kind": "binop", "op": m.group(1)}}
        return {"shape": {"kind": "other"}}

    def absorbed_by_recursion(self, e):
        """Size tests, head reads and derivations of the recursion parameter need no separate facts (ir.md 10)."""
        if self.recursion is None:
            return False
        p = self.recursion["param"]
        # FE-recursion-derivation-not-absorbed: `f(Array(s.dropFirst()))` - the copy wraps the derivation
        while e is not None and e.kind == "call" and e.callee is not None and strip(e.callee).kind in ("name", "type") \
                and (strip(e.callee).name or "") in ("Array", "ContiguousArray") and len(e.args) == 1:
            e = strip(e.args[0][1])
        if e is None:
            return False
        root = e
        while root is not None and root.kind in ("member", "call", "subscript", "postfix"):
            nxt = root.target if root.kind in ("member", "subscript", "postfix") else root.callee
            if nxt is None:
                break
            root = strip(nxt)
        if root is None or root.kind != "name" or root.name != p.name:
            return False
        txt = self.ff.etext(e).replace(" ", "")
        n = p.name
        if re.match(re.escape(n) + r"(\.(isEmpty|count|first|last|startIndex|endIndex)!?|\[.*\])$", txt):
            return True
        if re.match(re.escape(n) + r"\.(dropFirst|dropLast|prefix|suffix)\(", txt):
            return True
        if re.match(re.escape(n) + r"\.index\(", txt):
            return True
        return False

    # ------------------------------------------------------------------ finish: binding uses
    def finish(self):
        if self.recursion is not None:
            self.emit_recursion()
        self.attach_sequence_uses()
        for s, v in self.bound_sites:
            uses = []
            seen = set()
            for u in self.refs.get(v.id, []):
                if u.get("_pos", 0) < v.pos:
                    continue
                key = json.dumps({k: x for k, x in u.items() if not k.startswith("_")}, sort_keys=True)
                if key in seen:
                    continue
                seen.add(key)
                uses.append({k: x for k, x in u.items() if not k.startswith("_")})
            s.result["binding"]["uses"] = uses
            s.result["binding"]["reassigned"] = any(p > v.pos for p in v.assigns)

    def attach_sequence_uses(self):
        """IR 2 16.2: every value of this function's sites whose variable has R-STATUS-1.2 uses gets them
        (only for variables never reassigned in the function: `same value`)."""
        if not self.seq_uses:
            return
        for s in self.ff.sites:
            if s.fn is not self.fn:
                continue
            for obj in s.values.items:
                b = obj.get("binding")
                if not b or b.get("id") not in self.seq_uses:
                    continue
                var, uses = self.seq_uses[b["id"]]
                if var.assigns:
                    continue
                seen = set()
                out = []
                for u in uses:
                    k = (u["kind"], u["anchor"]["line"], u["anchor"]["col"])
                    if k in seen:
                        continue
                    seen.add(k)
                    out.append(u)
                obj["sequence_uses"] = out

    # ------------------------------------------------------------------ values
    def var_types(self, v, site):
        """P2 type facts of a variable."""
        if v is None:
            return []
        busy = self.__dict__.setdefault("_typing", set())
        key = (v.id, v.pos)
        if key in busy:     # `if let x = x`, `x = x.next()`: the initialiser names the variable itself
            return []
        busy.add(key)
        try:
            return self._var_types(v, site)
        finally:
            busy.discard(key)

    def _var_types(self, v, site):
        out = []
        if v.type_spelled:
            sp = v.type_spelled.strip()
            can = T.canonical(sp)
            t = {"spelled": sp, "canonical": can, "via": "declaration", "lvl": "P2"}
            el = T.element(can)
            if el:
                t["element"] = el
            if v.generic_param:
                t["generic_param"] = v.generic_param
            out.append(t)
            return out
        if v.init is not None and v.decl in ("local", "global", "field"):
            t = self.init_type(v.init)
            if t and getattr(v, "unwrap_init", False):
                t = self.unwrap_optional(t)
            if t:
                out.append(t)
        return out

    def unwrap_optional(self, t):
        can = t.get("canonical") or ""
        if can.startswith("Optional<") and can.endswith(">"):
            inner = can[len("Optional<"):-1]
            d = {"canonical": inner, "via": "inference", "lvl": "P2"}
            if T.element(inner):
                d["element"] = T.element(inner)
            return d
        return t

    def type_of_spelled(self, sp, via="declaration"):
        can = T.canonical(sp)
        d = {"spelled": sp, "canonical": can, "via": via, "lvl": "P2"}
        if T.element(can):
            d["element"] = T.element(can)
        return d

    def annotate_types(self, ts):
        """IR 2 (ir.md 16.2) type facts: origin, decl_at and defines for same-file repository types, tuple
        elements, element_is_reference for elements of a same-file class.  Only what the file shows."""
        for t in ts or []:
            can = t.get("canonical") or ""
            base = re.sub(r"<.*", "", can).split(".")[-1].strip()
            info = self.ff.type_decls.get(base)
            if can.startswith("("):
                if "->" not in can:
                    t["origin"] = "builtin"
                    t["tuple"] = {"elements": [re.sub(r"^\w+\s*:\s*", "", x) for x in T.split_args(can[1:-1])],
                                  "vararg": False}
            elif info is not None and info.get("defined") and not t.get("generic_param"):
                t["origin"] = "repo"
                t["decl_at"] = {"path": self.ff.path, "line": info["line"]}
                d = []
                if any(re.sub(r"<.*", "", x).strip() in ITERATION_PROTOCOLS for x in info["super"]) or \
                        "makeIterator" in info["methods"] or "next" in info["methods"] and \
                        any("IteratorProtocol" in x for x in info["super"]):
                    d.append("iteration_protocol")
                if info.get("int_subscript"):
                    d.append("int_subscript")
                t["defines"] = d
            elif base in STD_TYPES:
                t["origin"] = "std"
            el = t.get("element")
            if el:
                eb = re.sub(r"<.*", "", T.canonical(el) or "").strip()
                einfo = self.ff.type_decls.get(eb)
                if einfo is not None and einfo.get("defined") and einfo.get("kind") in ("class", "actor"):
                    t["element_is_reference"] = True
        return ts

    def init_type(self, init_node):
        ff = self.ff
        e = strip(ff.b.build(init_node))
        return self.expr_type(e)

    def expr_type(self, e, depth=0):
        """P2 type of an expression from literals, constructors, declared variables and the
        library_returns table."""
        if e is None or depth > 6:
            return None
        e = strip(e)
        ff = self.ff
        if e.kind == "literal":
            m = {"int": "Int", "float": "Double", "string": "String", "bool": "Bool"}.get(e.lit)
            if m:
                return {"canonical": m, "via": "literal", "lvl": "P2"}
            return None
        if e.kind == "dict":
            if len(e.elems) >= 2:
                kt = self.expr_type(e.elems[0], depth + 1)
                vt = self.expr_type(e.elems[1], depth + 1)
                k = kt["canonical"] if kt else "_"
                v = vt["canonical"] if vt else "_"
                return {"canonical": f"Dictionary<{k}, {v}>", "element": f"(key: {k}, value: {v})",
                        "via": "literal", "lvl": "P2"}
            return None
        if e.kind == "cast" and e.name:
            t = self.type_of_spelled(e.name, "inference")
            if e.op == "as?":
                return {"canonical": f"Optional<{t['canonical']}>", "via": "inference", "lvl": "P2"}
            return t
        if e.kind == "try" and e.target is not None:
            return self.expr_type(e.target, depth + 1)
        if e.kind == "array":
            el = None
            for x in e.elems:
                tx = self.expr_type(x, depth + 1)
                if tx:
                    el = tx["canonical"]
                    break
            if el:
                return {"canonical": f"Array<{el}>", "element": el, "via": "literal", "lvl": "P2"}
            return None
        if e.kind == "call" and e.callee is not None:
            c = strip(e.callee)
            if c.kind == "type":
                can = T.canonical(c.name)
                return {"spelled": c.name, "canonical": can, "element": T.element(can), "via": "constructor",
                        "lvl": "P2"} if T.element(can) else {"spelled": c.name, "canonical": can,
                                                              "via": "constructor", "lvl": "P2"}
            if c.kind == "name" and c.name and c.name[:1].isupper() and c.name not in NUMERIC_CONVERSIONS \
                    and c.name in CONTAINER_CTORS | {"String"}:
                can = c.name
                if c.name in ("Array", "Set", "ContiguousArray") and e.args and not e.args[0][0]:
                    at = self.expr_type(e.args[0][1], depth + 1)
                    if at and at.get("element"):
                        can = f"{c.name}<{at['element']}>"
                    elif at is None:
                        return None
                return {"canonical": can, "via": "constructor", "lvl": "P2"}
            if c.kind == "name":
                lr = self.library_return(c.name, [l for l, _ in e.args])
                if lr:
                    return lr
                if c.name in NUMERIC_CONVERSIONS:
                    return {"canonical": c.name, "via": "constructor", "lvl": "P2"}
                if c.name in ("XCTUnwrap",) and e.args:
                    at = self.expr_type(e.args[0][1], depth + 1)
                    return self.unwrap_optional(at) if at else None
                info = self.ff.type_decls.get(c.name)
                if info is not None and info.get("defined"):
                    return {"spelled": c.name, "canonical": c.name, "via": "constructor", "lvl": "P2"}
            if c.kind == "member" and c.name == "init" and c.target is not None and strip(c.target) is not None \
                    and strip(c.target).kind in ("name", "type") and (strip(c.target).name or "")[:1].isupper():
                # `String.init(contentsOfFile:)`, `[Int].init(...)`
                return {"spelled": strip(c.target).name, "canonical": T.canonical(strip(c.target).name),
                        "via": "constructor", "lvl": "P2"}
        if e.kind == "member" and e.name == "indices" and e.target is not None:
            rt = self.expr_type(e.target, depth + 1)
            if rt and rt.get("canonical", "").split("<")[0] in ("Array", "ContiguousArray", "ArraySlice"):
                return {"canonical": "Range<Int>", "element": "Int", "via": "library_return", "lvl": "P2"}
            return None
        if e.kind == "member" and e.name == "count":
            rt = self.expr_type(e.target, depth + 1) if e.target is not None else None
            if rt:
                return {"canonical": "Int", "via": "inference", "lvl": "P2"}
        if e.kind == "member" and e.target is not None:
            tg = strip(e.target)
            # self.x, Self.x, T.x: stored or static property of a same-file type
            tname = None
            if tg is not None and tg.kind == "name" and tg.name in ("self", "Self") and self.tctx is not None:
                tname = self.tctx["name"]
            elif tg is not None and tg.kind in ("name", "type") and tg.name in self.ff.type_decls:
                tname = tg.name
            if tname is not None:
                v = self.member_var(tname, e.name, self.tctx if self.tctx and self.tctx["name"] == tname else None)
                if v is not None:
                    ts = self.var_types(v, None)
                    return dict(ts[0]) if ts else None
                return None
            rt = self.expr_type(tg, depth + 1)
            if rt:
                can = rt.get("canonical") or ""
                base = re.sub(r"<.*", "", can)
                if e.name in ("first", "last") and rt.get("element") and base in SEQ_TYPES_FIRST_LAST:
                    el = rt["element"]
                    return {"canonical": f"Optional<{T.canonical(el)}>", "via": "inference", "lvl": "P2"}
                if base in self.ff.type_decls:
                    v = self.member_var(base, e.name)
                    if v is not None:
                        ts = self.var_types(v, None)
                        if ts:
                            d = dict(ts[0])
                            d["via"] = "inference"
                            return d
        if e.kind == "range":
            el = None
            for side in (e.lhs, e.rhs):
                st = self.expr_type(side, depth + 1) if side is not None else None
                if st and st.get("canonical") in T.INT_TYPES:
                    el = st["canonical"]
            if e.rhs is None and e.lhs is not None:
                base = "PartialRangeFrom"
            elif e.lhs is None:
                return None
            else:
                base = "Range" if e.op == "..<" else "ClosedRange"
            if el is None:
                return None
            return {"canonical": f"{base}<{el}>", "element": el, "via": "library_return", "lvl": "P2"}
        if e.kind == "name":
            v = self.lookup(e.name, e.start)
            if v is None:
                return None
            ts = self.var_types(v, None)
            return dict(ts[0]) if ts else None
        if e.kind == "subscript" and e.target is not None:
            rt = self.expr_type(e.target, depth + 1)
            if rt and rt.get("element") and e.args and strip(e.args[0][1]).kind != "range":
                el = rt["element"]
                can = T.canonical(el)
                d = {"canonical": can, "via": "inference", "lvl": "P2"}
                if T.element(can):
                    d["element"] = T.element(can)
                return d
            if rt and e.args and strip(e.args[0][1]).kind == "range":
                base = rt.get("canonical", "").split("<")[0]
                if base in ("Array", "ContiguousArray", "ArraySlice"):
                    return {"canonical": f"ArraySlice<{rt.get('element')}>", "element": rt.get("element"),
                            "via": "inference", "lvl": "P2"}
                if base in ("String", "Substring"):
                    return {"canonical": "Substring", "element": "Character", "via": "inference", "lvl": "P2"}
        if e.kind == "postfix" and e.op in ("!", "?") and e.target is not None:
            rt = self.expr_type(e.target, depth + 1)
            if rt and rt.get("canonical", "").startswith("Optional<"):
                return self.unwrap_optional(rt)
        return None

    def library_return(self, callee, labels):
        for r in self.ff.fe.table["library_returns"]:
            if r["callee"] != callee:
                continue
            want = r.get("labels")
            if want and [l for l in labels if l] != want:
                continue
            can = r["returns"]["canonical"].replace("$T", "Int")
            can = re.sub(r"(?<=[<, ])\$\w+", "_", can)
            d = {"canonical": can, "via": "library_return", "lvl": "P2"}
            el = T.element(can)
            if el and el != "_":
                d["element"] = el
            return d
        return None

    def value_for_var(self, s, v, expr_text, expr=None):
        key = ("var", v.id)
        if s.values.get(key):
            return s.values.get(key)
        b = {"name": v.name, "id": v.id, "decl": v.decl}
        if v.decl in ("local", "global") and v.init is not None:
            init = self.binding_init(v)
            if init:
                b["init"] = init
        if v.decl in ("local", "param", "field", "global"):
            b["reassigned"] = bool(v.assigns)
        # IR 2 (16.2): the declaration was found in this file
        b["declared_in"] = "same_file"
        if v.line:
            b["decl_at"] = {"path": self.ff.path, "line": v.line}
        obj = {"expr": expr_text, "lvl": "P1", "binding": b, "searched": ["declaration", "uses"]}
        ts = self.annotate_types(self.var_types(v, s))
        if ts:
            obj["types"] = ts
        fc = self.from_call_of(v)
        if fc:
            obj["from_call"] = fc
        if isinstance(v.element_of, dict):      # "loop-element" is an internal marker, not a fact
            obj["element_of"] = v.element_of
        vid = s.values.add(key, obj)
        if expr is not None:
            self.ff.value_exprs[(s.id, vid)] = expr
        return vid

    def call_desc(self, e):
        """IR 2 `value.from_call`: the value is the result of a call (or a member of one)."""
        e = strip(e)
        while e is not None and e.kind in ("member", "postfix") and e.target is not None:
            e = strip(e.target)
        if e is None or e.kind != "call" or e.callee is None:
            return None
        c = strip(e.callee)
        if c is None:
            return None
        name = c.name if c.kind in ("name", "member", "type") else None
        if not name:
            return None
        d = {"name": name, "lvl": "P1"}
        if c.kind == "member" and c.target is not None:
            d["qualified"] = self.ff.etext(c)[:120]
        if c.kind == "name" and name in self.ff.file_func_decl:
            d["origin"] = "repo"
        return d

    def from_call_of(self, v):
        if v.decl not in ("local", "global") or v.init is None or v.site_result:
            return None
        try:
            return self.call_desc(self.ff.b.build(v.init))
        except Exception:
            return None

    def binding_init(self, v):
        ff = self.ff
        e = strip(ff.b.build(v.init))
        if e is None:
            return None
        if v.site_result:
            return {"kind": "site_result", "site": v.site_result}
        if e.kind in ("literal", "array", "dict"):
            return {"kind": "literal"}
        if e.kind == "name":
            return {"kind": "copy"}
        if e.kind == "call":
            c = strip(e.callee)
            if c is not None and (c.kind == "type" or (c.kind == "name" and c.name in CONTAINER_CTORS)):
                if any(l in ("repeating", "count", "minimumCapacity") for l, _ in e.args):
                    return {"kind": "sized"}
                if e.args and not e.args[0][0]:
                    return {"kind": "convert"}
                return {"kind": "other"}
            return {"kind": "call"}
        return {"kind": "other"}

    def value_for_expr(self, s, e, key_extra=None):
        """A value object for an arbitrary expression (root of a chain, iterated value, ...)."""
        ff = self.ff
        e0 = strip(e)
        if e0 is None:
            return None
        txt = ff.etext(e0)
        if e0.kind == "name":
            if e0.name in ("self",):
                key = ("self",)
                obj = {"expr": "self", "lvl": "P1"}
                st = self.self_type()
                if st:
                    obj["types"] = [st]
                vid = s.values.add(key, obj)
                ff.value_exprs[(s.id, vid)] = e0
                return vid
            v = self.lookup(e0.name, e0.start)
            if v is not None:
                vid = self.value_for_var(s, v, txt, e0)
                return vid
            obj = {"expr": txt, "lvl": "P1"}
            ub = self.unresolved_binding(e0.name)
            if ub is not None:
                obj["binding"] = ub
                obj["searched"] = ["declaration", "uses"]
            vid = s.values.add(("expr", txt), obj)
            ff.value_exprs[(s.id, vid)] = e0
            return vid
        if e0.kind == "member" and e0.target is not None and strip(e0.target).kind in ("name", "type") \
                and strip(e0.target).name in ("self", "Self") or (
                e0.kind == "member" and e0.target is not None and strip(e0.target).kind in ("name", "type")
                and strip(e0.target).name in self.ff.type_decls):
            tg = strip(e0.target).name
            if tg in ("self", "Self"):
                v = self.lookup(e0.name, None) if self.tctx is not None else None
            else:
                v = self.member_var(tg, e0.name)
            if v is not None and v.decl == "field":
                vid = self.value_for_var(s, v, txt, e0)
                return vid
            if tg in ("self", "Self"):
                ub = self.unresolved_binding(e0.name)
                if ub is not None:
                    obj = {"expr": txt, "lvl": "P1", "binding": ub, "searched": ["declaration", "uses"]}
                    vid = s.values.add(("expr", txt), obj)
                    ff.value_exprs[(s.id, vid)] = e0
                    return vid
        if e0.kind == "member" and e0.optional is False and e0.target is not None and e0.name not in ("lazy",):
            # field of a value: p.items
            base = strip(e0.target)
            if base is not None and base.kind == "name":
                obj = {"expr": txt, "lvl": "P1"}
                vid = s.values.add(("expr", txt), obj)
                ff.value_exprs[(s.id, vid)] = e0
                return vid
        if e0.kind == "array":
            members = []
            for el in e0.elems:
                mv = self.value_for_expr(s, el)
                if mv:
                    members.append(mv)
            obj = {"expr": txt, "lvl": "P1", "literal_list": members}
            t = self.expr_type(e0)
            if t:
                t = dict(t)
                t["extent"] = len(e0.elems)
                obj["types"] = self.annotate_types([t])
            vid = s.values.add(("expr", txt), obj)
            ff.value_exprs[(s.id, vid)] = e0
            return vid
        if e0.kind == "subscript" and e0.target is not None:
            # m[i] used as a value (derived)
            from_v = self.value_for_expr(s, e0.target)
            idx = None
            if e0.args:
                idx = self.index_nf(e0.args[0][1], set())
            obj = {"expr": txt, "lvl": "P1", "derived": {"from": from_v, "how": "index", "index": idx or {"unknown": True}}}
            t = self.expr_type(e0)
            if t:
                obj["types"] = [t]
            vid = s.values.add(("expr", txt), obj)
            ff.value_exprs[(s.id, vid)] = e0
            return vid
        if e0.kind == "postfix" and e0.op == "?" and e0.target is not None:
            return self.value_for_expr(s, e0.target)
        obj = {"expr": txt, "lvl": "P1"}
        t = self.expr_type(e0)
        if t:
            obj["types"] = self.annotate_types([dict(t)])
        if e0.kind == "literal" and e0.lit in ("int", "float", "bool"):
            obj["is_scalar"] = True
        if e0.kind == "call":
            fc = self.call_desc(e0)
            if fc:
                obj["from_call"] = fc
        vid = s.values.add(("expr", txt), obj)
        ff.value_exprs[(s.id, vid)] = e0
        return vid

    def self_type(self):
        if self.tctx is None:
            return None
        name = self.tctx["name"]
        gen = [g["name"] for g in self.tctx.get("generic", []) if not g.get("_where")]
        if self.tctx.get("kind") == "extension":
            if name in self.ff.fe.protocol_names:
                return {"spelled": "Self", "generic_param": "Self", "via": "declaration", "lvl": "P2"}
            if name in ("Array", "ContiguousArray", "ArraySlice", "Set"):
                return {"spelled": name, "canonical": f"{name}<Element>", "element": "Element",
                        "via": "declaration", "lvl": "P2"}
            if name in ("String", "Substring"):
                return {"spelled": name, "canonical": name, "via": "declaration", "lvl": "P2"}
            if name == "Dictionary":
                return {"spelled": name, "canonical": "Dictionary<Key, Value>", "via": "declaration", "lvl": "P2"}
        spelled = name + (f"<{', '.join(gen)}>" if gen else "")
        return {"spelled": spelled, "canonical": spelled, "via": "declaration", "lvl": "P2"}

    # ------------------------------------------------------------------ chains
    def is_op_name(self, name):
        return name in self.ff.fe.op_names

    def decompose(self, e):
        """-> (root Expr or None, [stage dicts]) in data-flow order."""
        e = strip(e)
        if e is None:
            return None, []
        if e.kind == "call":
            c = strip(e.callee)
            if c is not None and c.kind == "member" and c.target is not None:
                root, st = self.decompose(c.target)
                st.append({"name": c.name, "syntax": "method", "tok": c.tok, "args": e.args, "trailing": e.trailing,
                           "optional": c.optional or (c.target is not None and c.target.kind == "postfix"
                                                      and c.target.op == "?"), "expr": e})
                return root, st
            if c is not None and c.kind == "name":
                nm = c.name
                syn = "constructor" if nm[:1].isupper() else "call"
                if syn == "call" and self.implicit_self_call(nm, e.args):
                    return Expr("name", None, start=c.start, end=c.start, name="self"), [
                        {"name": nm, "syntax": "method", "tok": c.tok, "args": e.args, "trailing": e.trailing,
                         "implicit_self": True, "expr": e}]
                return None, [{"name": nm, "syntax": syn, "tok": c.tok, "args": e.args, "trailing": e.trailing,
                               "expr": e}]
            if c is not None and c.kind == "type":
                return None, [{"name": c.name, "syntax": "constructor", "tok": c.start, "args": e.args,
                               "trailing": e.trailing, "expr": e}]
            if c is not None and c.kind == "member" and c.target is None:
                return None, [{"name": c.name, "syntax": "call", "tok": c.tok, "args": e.args,
                               "trailing": e.trailing, "expr": e, "implicit_member": True}]
            return e, []
        if e.kind == "member":
            if e.target is None:
                return e, []
            root, st = self.decompose(e.target)
            st.append({"name": e.name, "syntax": "property", "tok": e.tok, "args": [], "trailing": [],
                       "optional": e.optional, "expr": e})
            return root, st
        if e.kind == "subscript":
            root, st = self.decompose(e.target)
            st.append({"name": "[", "syntax": "subscript", "tok": e.tok, "args": e.args, "trailing": [], "expr": e})
            return root, st
        if e.kind == "postfix" and e.op in ("!", "?") and e.target is not None:
            root, st = self.decompose(e.target)
            if st:
                st[-1]["unwrap"] = e.op
                return root, st
            return e, []
        if e.kind == "binary" and e.op == "+" and e.lhs is not None and e.rhs is not None and \
                (strip(e.lhs).kind == "array" or strip(e.rhs).kind == "array"):
            # FE-receiver-operator-not-split: `(a + [b]).joined()` - the concatenation is a stage of the chain
            return None, [{"name": "+", "syntax": "operator", "tok": e.tok, "args": [(None, e.lhs), (None, e.rhs)],
                           "trailing": [], "expr": e, "concat": True}]
        return e, []

    def container_ctor_name(self, nm):
        """Constructor spellings that may build a container from a sequence (name shape only)."""
        base = nm.split("<")[0].strip()
        if nm.startswith("["):
            return True
        if base in NUMERIC_CONVERSIONS or base in ("Character", "Bool", "URL", "Data", "UUID", "Date"):
            return False
        if base in CONTAINER_CTORS:
            return True
        return bool(re.search(r"(Array|Set|List|Dictionary|Deque|Queue|Stack|Heap|Sequence|Collection|Slice)$", base))

    def implicit_self_call(self, nm, args=None):
        if self.tctx is None or nm in self.ff.file_funcs:
            return False
        if not self.is_op_name(nm):
            return False
        # FE-free-func-as-method: global functions of the standard library (`max(a, b)`, `zip(a, b)`)
        if nm in GLOBAL_FUNCS:
            unl = [a for l, a in (args or []) if l is None]
            if nm not in ("max", "min") or len(unl) >= 2:
                return False
        base = self.tctx["name"]
        return self.tctx.get("kind") == "extension" or base in self.ff.fe.protocol_names or \
            any(s in self.ff.fe.protocol_names for s in self.tctx.get("super", []))

    def is_op_stage(self, st):
        if st["syntax"] == "subscript" or st.get("concat"):
            return True
        if st["syntax"] == "constructor":
            unl = [a for l, a in st["args"] if l is None]
            if st["name"] == "String" and st["args"] and st["args"][0][0] in ("decoding", "contentsOf"):
                return True     # `String(decoding: bytes, as: UTF8.self)`: decoding is collect (R-EXCL-3 boundary)
            return bool(unl) and not st.get("trailing") and self.container_ctor_name(st["name"])
        return self.is_op_name(st["name"])

    def chain_split(self, e):
        """Is `e` the top of a candidate chain?  -> (root, stages) or None."""
        root, st = self.decompose(e)
        if not st:
            return None
        if not self.is_op_stage(st[-1]):
            return None
        # stages before the first op stage that are plain properties belong to the root (self.items)
        first = None
        for i, s in enumerate(st):
            if self.is_op_stage(s):
                first = i
                break
        if first is None:
            return None
        # a non-op stage after the first op stage ends an inner chain: the chain is the part after it
        last_nonop = None
        for i in range(first, len(st)):
            if not self.is_op_stage(st[i]):
                last_nonop = i
        if last_nonop is not None:
            first = last_nonop + 1
        if first > 0:
            root = st[first - 1]["expr"]
        return root, st[first:]

    # ------------------------------------------------------------------ expression visitor
    def expr(self, e, ctx, write_mode=None, inloop=None):
        """Visit an expression: emit candidate chain sites, record references. Returns the SiteB if `e`
        itself is a chain site."""
        if e is None:
            return None
        e0 = strip(e)
        if e0 is None:
            return None
        if self.absorbed_by_recursion(e0):
            return None
        L = getattr(self, "cur_loop", None)
        if L is not None and self.loop_stack:
            if e0.kind == "subscript" and strip(e0.target) is not None and \
                    strip(e0.target).kind in ("name", "member", "subscript"):
                L.access(e0, write_mode or "read")
                return None
            if e0.kind == "call" and L.mutating_call(e0, False):
                return None
        split = self.chain_split(e0)
        if split is not None:
            return self.emit_chain(e0, split, ctx, write_mode)
        k = e0.kind
        if k == "literal":
            if e0.extra.get("interp"):
                self.visit_interp(e0)
            return None
        if k == "name":
            self.record_name(e0, ctx)
            return None
        if k == "binary":
            op = e0.op
            if op in ("<", ">", "<=", ">=", "==", "!=") and (self.is_zero(e0.lhs) or self.is_zero(e0.rhs)):
                # R-CANON-14 (ir.md 16.6 `result.zero_test`): a size compared with zero
                self.expr(e0.lhs, Ctx("compared_order" if op not in ("==", "!=") else "operand", zero_test=True))
                self.expr(e0.rhs, Ctx("compared_order" if op not in ("==", "!=") else "operand", zero_test=True))
                return None
            if op in ("<", ">", "<=", ">="):
                c2 = Ctx("compared_order", other=e0)
                self.expr(e0.lhs, c2)
                self.expr(e0.rhs, c2)
                return None
            if op in ("!=", "==", "!==", "===") and (self.is_nil(e0.rhs) or self.is_nil(e0.lhs)):
                self.expr(e0.lhs, Ctx("absence_test"))
                self.expr(e0.rhs, Ctx("absence_test"))
                return None
            if op == "+" and self.maybe_concat(e0, ctx):
                return None
            if op in ("&&", "||"):
                self.expr(e0.lhs, Ctx("condition"))
                self.expr(e0.rhs, Ctx("condition"))
                return None
            self.expr(e0.lhs, Ctx("operand"))
            self.expr(e0.rhs, Ctx("operand"))
            return None
        if k == "ternary":
            self.expr(e0.cond, Ctx("condition"))
            self.expr(e0.lhs, ctx)
            self.expr(e0.rhs, ctx)
            return None
        if k == "call":
            c = strip(e0.callee)
            cname = None
            if c is not None and c.kind == "name":
                cname = c.name
            elif c is not None and c.kind == "member":
                cname = c.name
                if c.target is not None:
                    self.expr(c.target, Ctx("operand"))
            elif c is not None:
                self.expr(c, Ctx("operand"))
            if cname in NUMERIC_CONVERSIONS:
                sub = Ctx("operand")
            else:
                sub = Ctx("passed", callee={"name": cname or "?"})
            for lab, a in e0.args:
                if c is not None and c.kind == "type":
                    self.expr(a, Ctx("collected_into") if lab else sub)
                else:
                    self.expr(a, sub)
            for cl in e0.trailing:
                self.closure(cl)
            return None
        if k == "closure":
            self.closure(e0)
            return None
        if k == "member":
            if e0.target is not None:
                self.expr(e0.target, Ctx("operand", member=e0.name, parent_ctx=ctx))
            return None
        if k == "subscript":
            # non-candidate subscript (target not a value) - visit parts
            self.expr(e0.target, Ctx("operand"))
            for _, a in e0.args:
                self.expr(a, Ctx("operand"))
            return None
        if k in ("prefix", "postfix", "cast", "paren", "try", "await"):
            sub = ctx
            if k == "prefix" and e0.op == "!":
                sub = Ctx("condition")
            if k == "prefix" and e0.op == "&":
                sub = Ctx("passed", callee={"name": "inout"})
            self.expr(e0.target, sub)
            return None
        if k in ("tuple", "array", "dict"):
            for el in e0.elems:
                self.expr(el, Ctx(ctx.use) if ctx.use in ("returned", "stored") else Ctx("operand"))
            return None
        if k == "range":
            self.expr(e0.lhs, Ctx("operand"))
            self.expr(e0.rhs, Ctx("operand"))
            return None
        if k == "macro":
            return None
        if k == "other" and e0.node is not None:
            # string interpolation, macros, etc.: look for nested expressions
            for ch in e0.node.children:
                if ch.is_named and ch.type not in ("comment",):
                    if ch.type == "interpolated_expression":
                        for cc in ch.children:
                            if cc.is_named:
                                self.expr(self.ff.b.build(cc), Ctx("passed", callee={"name": "String"}))
                    elif ch.type in ("value_arguments",):
                        for va in ch.children:
                            if va.type == "value_argument":
                                for cc in va.children:
                                    if cc.is_named and cc.type != "value_argument_label":
                                        self.expr(self.ff.b.build(cc), Ctx("passed", callee={"name": "?"}))
                    elif ch.type in ("statements",):
                        self.block(ch)
                    elif ch.type.endswith("_expression") or ch.type in ("simple_identifier",):
                        self.expr(self.ff.b.build(ch), Ctx("operand"))
            # macro invocations like #expect(...)
            if e0.node.type == "macro_invocation":
                pass
        return None

    def is_zero(self, e):
        e = strip(e)
        return e is not None and e.kind == "literal" and e.lit == "int" and e.name.strip() == "0"

    def is_nil(self, e):
        e = strip(e)
        return e is not None and e.kind == "literal" and e.lit == "nil"

    def maybe_concat(self, e0, ctx):
        """`a + b` on arrays is a candidate only when a type shows a sequence (P2): the fact gets lvl P2."""
        lt = self.expr_type(e0.lhs)
        rt = self.expr_type(e0.rhs)
        # arrays and (v2, R-CANON-20) strings: a string literal operand shows a string at P1
        seq = lambda t: t is not None and t.get("via") != "literal" and t.get("canonical", "").split("<")[0] in (
            "Array", "ContiguousArray", "ArraySlice", "String", "Substring")
        lit = lambda x: strip(x) is not None and (strip(x).kind == "array" or (strip(x).kind == "literal"
                                                                                and strip(x).lit == "string"))
        if not (seq(lt) or seq(rt) or lit(e0.lhs) or lit(e0.rhs)):
            return False
        lvl = "P1" if (lit(e0.lhs) or lit(e0.rhs)) else "P2"
        ff = self.ff
        s = ff.new_site("chain", e0.tok, "+", self.fn)
        va = self.value_for_expr(s, e0.lhs)
        vb = self.value_for_expr(s, e0.rhs)
        st = {"name": "+", "spelled": "+", "syntax": "operator", "anchor": ff.anchor(e0.tok, "+"),
              "receiver": None, "args": [{"kind": "value", "value": va}, {"kind": "value", "value": vb}], "arity": 2}
        s.body = {"stages": [st]}
        s.extra["top"] = {"lvl": lvl}
        s.result = self.result_obj(ctx, s)
        s.context = self.context()
        ff.chain_exprs[s.id] = e0
        ff.stage_exprs[(s.id, 0)] = (e0, e0.tok)
        ff.commit(s)
        return True

    def record_name(self, e0, ctx):
        v = self.lookup(e0.name, e0.start)
        if v is None:
            return
        u = self.use_of_ctx(ctx)
        if u is not None:
            u["_pos"] = e0.start
            self.add_ref(v, u)

    def use_of_ctx(self, ctx):
        use = ctx.use
        if use == "returned":
            return {"kind": "returned"}
        if use == "stored":
            return {"kind": "stored"}
        if use == "passed":
            cal = dict(ctx.kw.get("callee") or {})
            cal.setdefault("lvl", "P1")
            return {"kind": "passed", "callee": cal}
        if use == "absence_test":
            return {"kind": "absence_test"}
        if use == "compared_order":
            other = ctx.kw.get("other")
            d = {"kind": "compared_order"}
            sid = self.site_of_compared(other)
            if sid:
                d["site"] = sid
            return d
        if use == "source_of":
            return {"kind": "source_of", "site": ctx.kw["site"]}
        if use == "position_arg":
            return {"kind": "position_arg", "site": ctx.kw["site"]}
        if use == "loop_bound":
            return {"kind": "loop_bound", "site": ctx.kw["site"]}
        if use == "ivar_init":
            return {"kind": "ivar_init", "site": ctx.kw["site"]}
        if use == "index_expr":
            return {"kind": "index_expr", "site": ctx.kw["site"]}
        if use in ("operand", "condition"):
            pc = ctx.kw.get("parent_ctx")
            if pc is not None and ctx.kw.get("member") in ("lowerBound", "upperBound", "startIndex", "endIndex"):
                return self.use_of_ctx(pc)
            return {"kind": "number" if use == "operand" else "operand"}
        return None

    def site_of_compared(self, cmp_expr):
        """In `r1.lowerBound < r2.lowerBound`: the site whose result initialised the other side."""
        if cmp_expr is None:
            return None
        sids = []
        for side in (cmp_expr.lhs, cmp_expr.rhs):
            s = strip(side)
            while s is not None and s.kind == "member" and s.target is not None:
                s = strip(s.target)
            if s is not None and s.kind == "name":
                v = self.lookup(s.name, s.start)
                if v is not None and v.site_result:
                    sids.append(v.site_result)
        return sids[-1] if sids else None

    def result_obj(self, ctx, s):
        use = ctx.use
        r = {"use": use, "lvl": "P1"}
        if use == "bound":
            v = ctx.kw["var"]
            r["binding"] = {"name": v.name, "id": v.id, "reassigned": False, "uses": []}
            self.bound_sites.append((s, v))
        elif use == "passed":
            cal = dict(ctx.kw.get("callee") or {"name": "?"})
            if cal.get("name") in self.ff.file_funcs and cal.get("name") != "?":
                cal["origin"] = "repo"
                cal["known_library"] = False
            elif cal.get("name") in ("print", "debugPrint", "assert", "precondition", "dump", "Array", "Set",
                                     "String", "max", "min", "zip"):
                cal["known_library"] = True
            cal["lvl"] = "P1"
            r["callee"] = cal
        elif use == "compared_order":
            sid = self.site_of_compared(ctx.kw.get("other"))
            if sid:
                r["compared_with"] = sid
        elif use in ("loop_bound", "ivar_init", "index_expr", "arg_with_raw_view", "iterated"):
            if ctx.kw.get("site"):
                r["site"] = ctx.kw["site"]
        elif use == "condition" and ctx.kw.get("negated"):
            pass
        if use in ("unknown",):
            r = {"use": "unknown", "lvl": "P1"}
        if ctx.kw.get("zero_test") and s.construct == "chain" and s.body.get("stages") and \
                s.body["stages"][-1]["name"] in ("count", "endIndex", "underestimatedCount"):
            r["zero_test"] = True
        return r

    def closure(self, cl, element_of=None):
        """Visit a closure body as a nested scope; returns ids of candidate sites inside."""
        if cl is None or cl.body is None:
            return []
        before = len(self.ff.sites)
        saved = self.scope
        self.scope = Scope(saved)
        for p in cl.params:
            v = self.declare(p, "closure_param", cl.start, self.ff.pos_of(cl.start)[0])
            if element_of:
                v.element_of = element_of
        n = cl.extra.get("shorthand", 0)
        for i in range(n):
            v = self.declare(f"${i}", "closure_param", cl.start, self.ff.pos_of(cl.start)[0])
            if element_of:
                v.element_of = element_of
        saved_loops = self.loop_stack
        self.loop_stack = []
        saved_cur = getattr(self, "cur_loop", None)
        self.cur_loop = None
        saved_rt = self.has_return_type
        self.has_return_type = False
        kids = [c for c in cl.body.children if c.is_named and c.type not in ("comment", "multiline_comment")]
        for st in kids:
            if len(kids) == 1 and st.type not in LOOP_TYPES and st.type not in ("property_declaration", "assignment",
                                                                                "control_transfer_statement",
                                                                                "if_statement", "guard_statement"):
                e = self.ff.b.build(st)
                self.expr(e, Ctx("unknown"))
            else:
                self.stmt(st)
        self.has_return_type = saved_rt
        self.loop_stack = saved_loops
        self.cur_loop = saved_cur
        self.scope = saved
        return [s.id for s in self.ff.sites[before:]]

    def closure_shape(self, cl):
        """ir.md 6.3 shape of the closure body as written."""
        if cl.body is None:
            return {"kind": "other"}
        kids = [c for c in cl.body.children if c.is_named and c.type not in ("comment",)]
        params = cl.params or [f"${i}" for i in range(cl.extra.get("shorthand", 0))]
        if len(kids) != 1:
            return {"kind": "other"}
        st = kids[0]
        if st.type == "control_transfer_statement":
            r = st.child_by_field_name("result")
            if r is None:
                return {"kind": "other"}
            st = r
        e = strip(self.ff.b.build(st))
        if e is None:
            return {"kind": "other"}
        names = lambda x: strip(x) is not None and strip(x).kind == "name"
        if e.kind == "name" and params and e.name == params[0]:
            return {"kind": "identity"}
        if e.kind == "binary" and len(params) == 2 and names(e.lhs) and names(e.rhs) \
                and strip(e.lhs).name == params[0] and strip(e.rhs).name == params[1]:
            if e.op in ("<", ">", "<=", ">="):
                return {"kind": "predicate"}
            return {"kind": "binop", "op": e.op}
        if e.kind == "binary" and len(params) == 2 and e.op in ("<", ">", "<=", ">="):
            l, r = strip(e.lhs), strip(e.rhs)
            if l is not None and r is not None and l.kind == "member" and r.kind == "member" and l.name == r.name:
                return {"kind": "key_compare"}
        if e.kind == "call" and len(params) == 2 and strip(e.callee) is not None and strip(e.callee).kind == "name" \
                and strip(e.callee).name in ("max", "min") and len(e.args) == 2:
            return {"kind": "binop", "op": strip(e.callee).name}
        if e.kind == "member" and params and names(e.target) and strip(e.target).name == params[0]:
            return {"kind": "projection"}
        if e.kind == "binary" and e.op in ("<", ">", "<=", ">=", "==", "!=", "&&", "||") and len(params) <= 1:
            if e.op in ("!=", "==") and (self.is_nil(e.rhs) or self.is_nil(e.lhs)):
                return {"kind": "has_value"}
            return {"kind": "predicate"}
        if e.kind == "prefix" and e.op == "!":
            return {"kind": "predicate"}
        if e.kind == "postfix" and e.op == "!" and names(e.target):
            return {"kind": "deref"}
        if e.kind == "literal" and e.lit == "bool":
            return {"kind": "predicate"}
        return {"kind": "other"}

    def captures_mutable(self, cl):
        if cl.body is None:
            return False
        local = set(cl.params) | {f"${i}" for i in range(cl.extra.get("shorthand", 0))}
        found = False

        def visit(n):
            nonlocal found
            if n.type == "assignment":
                t = n.child_by_field_name("target")
                if t is not None:
                    nm = self.ff.text(t).split("[")[0].split(".")[0].strip()
                    if nm not in local:
                        found = True
            if n.type == "property_declaration":
                for nm, _, _ in self.ff.pdecl_names(n):
                    local.add(nm)
            for c in n.children:
                visit(c)
        visit(cl.body)
        return found

    def emit_chain(self, e0, split, ctx, write_mode=None, header_of=None):
        ff = self.ff
        root, stages = split
        last = stages[-1]
        tok_name = last["name"] if last["syntax"] != "subscript" else "["
        tok_txt = ff.tok_text(last["tok"]) if last["syntax"] != "subscript" else "["
        if last["syntax"] == "constructor":
            tok_txt = ff.tok_text(last["tok"])
        s = ff.new_site("chain", last["tok"], tok_txt, self.fn)
        recv = None
        if root is not None:
            r0 = strip(root)
            if r0 is not None and not (r0.kind == "name" and r0.name == "self" and stages[0].get("implicit_self")
                                       and False):
                recv = self.value_for_expr(s, r0)
                if stages[0].get("optional") and r0 is not None:
                    self.optional_receiver(s, recv, r0)
                self.root_ref(r0, s)
        out_stages = self.build_stages(s, stages, recv, e0)
        s.body = {"stages": out_stages}
        if ctx is not None:
            if write_mode and last["syntax"] == "subscript":
                out_stages[-1]["mode"] = write_mode
            s.result = self.result_obj(ctx, s)
            rv = self.raw_view_param(root)
            if rv and ctx.use in ("passed", "operand", "index_expr"):
                s.result = {"use": "arg_with_raw_view", "site": rv, "lvl": "P1"}
            if last["syntax"] == "constructor":
                into = self.ctor_type(last["name"])
                if into:
                    s.result["into"] = into
        s.context = self.context()
        ff.chain_exprs[s.id] = e0
        ff.commit(s)
        L = getattr(self, "cur_loop", None)
        if L is not None and self.loop_stack and s.id not in L.L["body_sites"]:
            L.L["body_sites"].append(s.id)
        return s

    def ctor_type(self, name):
        """Type of a materialising constructor as spelled (`Array(x)`, `[Int](x)`, `Set<T>(x)`): P2 type fact."""
        can = T.canonical(name)
        if can and "<" not in can and can in ("Array", "ContiguousArray", "Set", "ArraySlice", "Deque", "OrderedSet"):
            can = can + "<_>"
        if not can:
            return None
        d = {"spelled": name, "canonical": can, "via": "constructor", "lvl": "P2"}
        return d

    def raw_view_param(self, root):
        """Is the chain's root the buffer parameter of a `withUnsafe…BufferPointer` closure? -> that site"""
        r0 = strip(root) if root is not None else None
        if r0 is None or r0.kind != "name":
            return None
        v = self.lookup(r0.name, r0.start)
        if v is None or not isinstance(v.element_of, dict):
            return None
        src = self.ff.site_by_id.get(v.element_of.get("site"))
        if src is None:
            # the producing site is still under construction: look up the pending stage name
            nm = self.pending_stage_names.get(v.element_of.get("site"), {}).get(v.element_of.get("stage"))
        else:
            sts = src.body.get("stages", [])
            k = v.element_of.get("stage", 0)
            nm = sts[k]["name"] if k < len(sts) else None
        if nm and (nm.startswith("withUnsafe") or nm == "withContiguousStorageIfAvailable"):
            return v.element_of["site"]
        return None

    def optional_receiver(self, s, vid, r0):
        """`o?.map {}`: the stage runs on the unwrapped value; give the unwrapped declared type (P2)."""
        obj = s.values.obj(vid)
        ts = obj.get("types") or []
        new = []
        for t in ts:
            can = t.get("canonical") or ""
            if can.startswith("Optional<") and can.endswith(">"):
                inner = can[len("Optional<"):-1]
                nt = {"spelled": t.get("spelled", can) + " (unwrapped by ?.)", "canonical": inner,
                      "via": "inference", "lvl": "P2"}
                if T.element(inner):
                    nt["element"] = T.element(inner)
                new.append(nt)
            else:
                new.append(t)
        if new:
            obj["types"] = new
        obj["x_optional_chain"] = True

    def root_ref(self, r0, s):
        r0 = strip(r0)
        while r0 is not None and r0.kind == "member" and r0.target is not None and strip(r0.target).kind == "name" \
                and strip(r0.target).name == "self":
            v = self.lookup(r0.name, None)
            if v is not None:
                self.add_ref(v, {"kind": "source_of", "site": s.id, "_pos": r0.start})
            return
        if r0 is not None and r0.kind == "name":
            v = self.lookup(r0.name, r0.start)
            if v is not None:
                self.add_ref(v, {"kind": "source_of", "site": s.id, "_pos": r0.start})
        elif r0 is not None and r0.kind == "array":
            for el in r0.elems:
                self.root_ref(el, s)

    def build_stages(self, s, stages, recv, e0):
        ff = self.ff
        out = []
        prev = recv
        nested_prefix = []
        for i, st in enumerate(stages):
            self.pending_stage_names.setdefault(s.id, {})[len(out)] = st["name"]
            args_out = []
            for lab, a in st["args"]:
                ao = self.arg(s, st, lab, a, out)
                args_out.append(ao)
            for cl in st.get("trailing", []):
                ao = self.closure_arg(s, cl, len(out))
                args_out.append(ao)
            d = {"name": st["name"], "spelled": st["name"], "syntax": st["syntax"],
                 "anchor": ff.anchor(st["tok"], ff.tok_text(st["tok"]) if st["syntax"] != "subscript" else "["),
                 "lvl": "P1"}
            if st["syntax"] in ("method", "property", "subscript"):
                d["receiver"] = (f"stage:{len(out) - 1}" if out else prev)
            else:
                d["receiver"] = None
            if args_out:
                d["args"] = args_out
            d["arity"] = len(st["args"]) + len(st.get("trailing", []))
            if st.get("trailing"):
                d["trailing_closure"] = True
            if st.get("optional"):
                d["optional_chain"] = True
            if st.get("implicit_self"):
                d["implicit_self"] = True
            if st.get("unwrap"):
                d["x_unwrap"] = st["unwrap"]
            dec = self.same_file_decl(s, st, d.get("receiver"))
            if dec:
                d["decl"] = dec
            ff.stage_exprs[(s.id, len(out))] = (st["expr"], st["tok"])
            out.append(d)
        return out

    def same_file_decl(self, s, st, recv):
        """IR 2 (16.2, F6) `stage.decl` for callees declared in this file: a top-level function (P1), a method of
        the enclosing type called on implicit self (P1), a constructor of a same-file type (P1), or a method
        of the receiver's declared same-file type (P2)."""
        ff = self.ff
        nm = st["name"]
        if st["syntax"] == "call" and not st.get("implicit_member"):
            if nm in ff.file_func_decl:
                return {"qualified": nm, "origin": "repo", "path": ff.path, "line": ff.file_func_decl[nm],
                        "kind": "function", "lvl": "P1"}
            if self.tctx is not None:
                info = ff.type_decls.get(self.tctx["name"]) or {}
                m = (info.get("methods") or {}).get(nm)
                if m:
                    return {"qualified": f"{self.tctx['name']}.{nm}", "origin": "repo", "path": ff.path,
                            "line": m["line"], "kind": "method", "owner": self.tctx["name"],
                            "mutating": m["mutating"], "lvl": "P1"}
            return None
        if st["syntax"] == "constructor":
            base = re.sub(r"<.*", "", nm).strip()
            info = ff.type_decls.get(base)
            if info is not None and info.get("defined"):
                return {"qualified": f"{base}.init", "origin": "repo", "path": ff.path, "line": info["line"],
                        "kind": "constructor", "owner": base, "lvl": "P1"}
            return None
        if st["syntax"] == "method" and st.get("implicit_self") and self.tctx is not None:
            info = ff.type_decls.get(self.tctx["name"]) or {}
            m = (info.get("methods") or {}).get(nm)
            if m:
                return {"qualified": f"{self.tctx['name']}.{nm}", "origin": "repo", "path": ff.path,
                        "line": m["line"], "kind": "method", "owner": self.tctx["name"], "mutating": m["mutating"],
                        "lvl": "P1"}
            return None
        if st["syntax"] in ("method", "property") and isinstance(recv, str) and recv.startswith("v"):
            try:
                obj = s.values.obj(recv)
            except (IndexError, ValueError):
                return None
            for t in obj.get("types") or []:
                base = re.sub(r"<.*", "", t.get("canonical") or "").strip()
                info = ff.type_decls.get(base)
                if info is not None and info.get("defined"):
                    m = info["methods"].get(nm)
                    if m:
                        return {"qualified": f"{base}.{nm}", "origin": "repo", "path": ff.path, "line": m["line"],
                                "kind": "method", "owner": base, "mutating": m["mutating"], "lvl": "P2"}
                    if st["syntax"] == "property" and nm in info["props"]:
                        p = info["props"][nm]
                        return {"qualified": f"{base}.{nm}", "origin": "repo", "path": ff.path,
                                "line": p[2] if len(p) > 2 else info["line"], "kind": "method", "owner": base,
                                "lvl": "P2"}
        return None

    def closure_arg(self, s, cl, stage_index):
        ids = self.closure(cl, element_of={"site": s.id, "stage": stage_index, "lvl": "P1"})
        c = {"params": len(cl.params) or cl.extra.get("shorthand", 0), "shape": self.closure_shape(cl), "lvl": "P1"}
        if ids:
            c["body_sites"] = ids
        if self.captures_mutable(cl):
            c["captures_mutable"] = True
        callees = self.closure_unknown_callees(cl)
        if callees:
            c["passes_param_to"] = callees
        return {"kind": "closure", "closure": c}

    def closure_unknown_callees(self, cl):
        """Callees defined in this file that receive a closure parameter (or a member of it):
        observation for R-SCOPE (`passed_unknown`); see ir-requests.md."""
        if cl.body is None:
            return []
        params = set(cl.params) | {f"${i}" for i in range(cl.extra.get("shorthand", 0))}
        out = []
        e = None
        for st in cl.body.children:
            if not st.is_named:
                continue
            e = self.ff.b.build(st)
            for sub in e.walk():
                if sub.kind == "call" and sub.callee is not None and strip(sub.callee).kind == "name":
                    nm = strip(sub.callee).name
                    for _, a in sub.args:
                        root = strip(a)
                        while root is not None and root.kind in ("member", "postfix") and root.target is not None:
                            root = strip(root.target)
                        if root is not None and root.kind == "name" and root.name in params:
                            out.append({"name": nm, "origin": "repo" if nm in self.ff.file_funcs else "unknown", "known_library": False})
                            break
        return out

    def arg(self, s, st, lab, a, out_so_far):
        ff = self.ff
        a0 = strip(a)
        d = None
        is_sub = st["syntax"] == "subscript"
        pos_label = lab in ("at", "before", "after") or (st["name"] == "swapAt" and st["syntax"] == "method")
        int_lit = a0 is not None and (a0.kind == "literal" and a0.lit == "int" or (
            a0.kind == "prefix" and a0.op == "-" and strip(a0.target) is not None
            and strip(a0.target).kind == "literal" and strip(a0.target).lit == "int"))
        if a0 is None:
            d = {"kind": "other", "text": ""}
        elif a0.kind == "closure":
            d = self.closure_arg(s, a0, len(out_so_far))
        elif (is_sub or pos_label) and int_lit:
            # FE-literal-subscript: `a[0]`, `insert(x, at: 0)` in the index normal form (ir.md 7.4, 16.3)
            d = {"kind": "index", "index": self.index_nf(a0, set(), s)}
            if is_sub:
                self.note_int_subscript(s, st, a0)
        elif is_sub and a0.kind == "literal":
            # a literal key (`d["k"]`): R-EXCL-1 input, never reduced to {var: true} (ir.md 16.3)
            d = {"kind": "index", "index": {"key": {"string": "string"}.get(a0.lit, "other")}}
        elif a0.kind == "literal" and a0.lit == "string" and (st["name"] in SEQ_ARG_STAGES or st["name"] in TEXT_SEQ_ARG):
            # a string literal searched for or compared with is itself a sequence (`firstRange(of: "ab")`)
            d = {"kind": "value", "value": self.value_for_expr(s, a0)}
            if a0.extra.get("interp"):
                self.visit_interp(a0)
        elif a0.kind == "literal":
            d = {"kind": "literal", "literal": a0.name,
                 "literal_kind": {"int": "integer", "float": "float", "bool": "bool", "string": "string",
                                  "regex": "regex"}.get(a0.lit, "other")}
            if a0.extra.get("interp"):
                self.visit_interp(a0)
        elif a0.kind == "opref":
            d = {"kind": "function", "name": a0.name}
        elif a0.kind == "keypath":
            d = {"kind": "projection", "name": a0.name}
        elif st["syntax"] == "subscript":
            if a0.kind == "range":
                d = self.range_arg(s, a0, st)
            else:
                pos_site = self.position_site_of(a0)
                if pos_site:
                    d = {"kind": "position", "site": pos_site[0], "value": pos_site[1].name}
                    self.add_ref(pos_site[1], {"kind": "position_arg", "site": s.id, "_pos": a0.start})
                else:
                    # inside a loop (a nested loop's header `for x in m[i]`), indices are relative to the
                    # enclosing loops' induction variables (R-UNIT-3h)
                    L = getattr(self, "cur_loop", None)
                    ivs = (set(L.ivset) | set(L.counters)) if L is not None and self.loop_stack and \
                        hasattr(L, "ivset") else set()
                    d = {"kind": "index", "index": self.index_nf(a0, ivs, s)}
                    if a0.kind in ("name", "member") and "value" not in d["index"] and self.expr_type(a0):
                        # the index expression's type tells a key (String) from a position (Int) (ir.md 16.3)
                        d["index"]["value"] = self.value_for_expr(s, a0)
                    if "terms" in d["index"] or (a0.kind == "name" and (self.expr_type(a0) or {}).get(
                            "canonical") in T.INT_TYPES):
                        self.note_int_subscript(s, st, a0, lvl="P1" if "terms" in d["index"] else "P2")
                self.visit_index_expr(a0, s)
        elif a0.kind == "name":
            v = self.lookup(a0.name, a0.start)
            if v is not None and v.site_result and (pos_label or (lab is None and st["name"] in UNLABELED_POS_STAGES)):
                d = {"kind": "position", "site": v.site_result, "value": a0.name}
                self.add_ref(v, {"kind": "position_arg", "site": s.id, "_pos": a0.start})
            elif st["name"] in SEQ_ARG_STAGES or lab in SEQ_ARG_LABELS or st["syntax"] == "constructor":
                vid = self.value_for_expr(s, a0)
                d = {"kind": "value", "value": vid}
                if v is not None:
                    self.add_ref(v, {"kind": "source_of", "site": s.id, "_pos": a0.start})
                    if st["name"] in SEQ_ARG_STAGES or lab in SEQ_ARG_LABELS:
                        self.note_seq_use(v, "seq_call", st["tok"], ff.tok_text(st["tok"]),
                                          name=st["name"] + (f"({lab}:)" if lab else ""))
            elif pos_label:
                d = {"kind": "index", "index": self.index_nf(a0, set(), s)}
                if v is not None:
                    self.add_ref(v, {"kind": "index_expr", "site": s.id, "_pos": a0.start})
            else:
                d = {"kind": "variable", "name": a0.name}
                if v is not None:
                    d["constant"] = (v.decl in ("local", "global") and not v.mutable) or v.decl == "param"
                    self.add_ref(v, {"kind": "index_expr", "site": s.id, "_pos": a0.start})
        elif a0.kind == "range":
            vid = self.value_for_expr(s, a0)
            d = {"kind": "value", "value": vid}
        elif a0.kind in ("member", "array", "subscript") and (st["name"] in SEQ_ARG_STAGES or lab in SEQ_ARG_LABELS) \
                and self.chain_split(a0) is None:
            # FE-seq-arg-not-value: `starts(with: stack.items)`, `starts(with: ["copy", "of"])`
            d = {"kind": "value", "value": self.value_for_expr(s, a0)}
            self.root_ref(a0, s)
            self.expr(a0, Ctx("operand")) if a0.kind == "array" else None
        else:
            split = self.chain_split(a0)
            if split is not None and (st["name"] in SEQ_ARG_STAGES or lab in SEQ_ARG_LABELS
                                      or st["syntax"] == "constructor") and \
                    not (len(split[1]) == 1 and split[1][0]["name"] in ("count", "isEmpty")):
                # nested data flow: the argument's pipeline feeds this stage (R-UNIT-1)
                r0 = strip(split[0]) if split[0] is not None else None
                rv = self.value_for_expr(s, r0) if r0 is not None else None
                if r0 is not None:
                    self.root_ref(r0, s)
                sub = self.build_stages(s, split[1], rv, a0)
                base = len(out_so_far)
                for j, x in enumerate(sub):
                    if isinstance(x.get("receiver"), str) and x["receiver"].startswith("stage:"):
                        x["receiver"] = f"stage:{int(x['receiver'][6:]) + base}"
                    for aa in x.get("args", []):
                        if aa.get("kind") == "stage":
                            aa["stage"] = f"stage:{int(aa['stage'][6:]) + base}"
                    # re-key stage expressions
                    ex = ff.stage_exprs.pop((s.id, j), None)
                    if ex is not None:
                        ff.stage_exprs[(s.id, base + j)] = ex
                out_so_far.extend(sub)
                d = {"kind": "stage", "stage": f"stage:{len(out_so_far) - 1}"}
            else:
                pos_site = self.position_site_of(a0) if lab in ("at", "before", "after") else None
                if lab in ("at",) and pos_site is None:
                    d = {"kind": "index", "index": self.index_nf(a0, set(), s)}
                else:
                    d = {"kind": "other", "text": ff.etext(a0)[:80]}
                self.expr(a0, Ctx("index_expr", site=s.id))
        if lab:
            d["label"] = lab
        return d

    def note_int_subscript(self, s, st, a0, lvl="P1"):
        """The subscripted value (the stage's receiver) is subscripted by an integer position: an R-STATUS-1.2(c) use."""
        e = st.get("expr")
        tgt = e.target if e is not None and e.kind == "subscript" else None
        v = self.var_of_expr(tgt)
        if v is not None:
            self.note_seq_use(v, "int_subscript", st["tok"], "[", lvl=lvl)

    def visit_interp(self, lit):
        """FE-interpolation-missing: candidates inside interpolated string segments (`"\\(a.joined())"`)."""
        for node in lit.extra.get("interp", []):
            for cc in node.children:
                if cc.is_named and cc.type not in ("comment",):
                    self.expr(self.ff.b.build(cc), Ctx("passed", callee={"name": "String"}))

    def position_site_of(self, a0):
        a0 = strip(a0)
        if a0 is not None and a0.kind == "name":
            v = self.lookup(a0.name, a0.start)
            if v is not None and v.site_result:
                return v.site_result, v
        return None

    def visit_index_expr(self, a0, s):
        """Nested candidates inside an index expression (`c[c.index(c.startIndex, offsetBy: c.count / 2)]`):
        `X.index(X.startIndex, offsetBy: k)` is normalised into the index; size queries inside are
        separate candidates whose result is `index_expr` of this site."""
        a0 = strip(a0)
        if a0 is None:
            return
        if a0.kind == "call" and a0.callee is not None and strip(a0.callee).kind == "member" \
                and strip(a0.callee).name in ("index", "formIndex"):
            for _, x in a0.args:
                self.visit_index_expr(x, s)
            return
        if a0.kind == "member" and a0.name in ("startIndex", "endIndex"):
            return
        if a0.kind == "name":
            v = self.lookup(a0.name, a0.start)
            if v is not None:
                self.add_ref(v, {"kind": "index_expr", "site": s.id, "_pos": a0.start})
            return
        split = self.chain_split(a0)
        if split is not None:
            self.emit_chain(a0, split, Ctx("index_expr", site=s.id))
            return
        for c in a0.children():
            self.visit_index_expr(c, s)

    def ref_bound_expr(self, e, s):
        """FE-result-use-member: `s[r.upperBound...]` uses the position `r` (a site result) through its bound."""
        for sub in e.walk():
            if sub.kind == "member" and sub.name in ("lowerBound", "upperBound") and strip(sub.target) is not None \
                    and strip(sub.target).kind == "name":
                v = self.lookup(strip(sub.target).name, sub.start)
                if v is not None and v.site_result:
                    self.add_ref(v, {"kind": "position_arg", "site": s.id, "_pos": sub.start})
            elif sub.kind == "name":
                v = self.lookup(sub.name, sub.start)
                if v is not None and not v.site_result:
                    self.add_ref(v, {"kind": "index_expr", "site": s.id, "_pos": sub.start})

    def range_arg(self, s, r, st):
        def spec(e, is_hi):
            if e is None:
                return {"base": "absent", "lvl": "P1"}
            e = strip(e)
            self.ref_bound_expr(e, s)
            nf = self.linear(e, set(), s)
            if nf is None:
                return {"base": "var", "k": "variable", "lvl": "P1"}
            if nf.get("special"):
                return {"base": "var", "k": "variable", "lvl": "P1"}
            if nf["terms"] or nf.get("vars"):
                return {"base": "var", "k": "variable", "lvl": "P1"}
            d = {"base": nf.get("base", "start"), "offset": nf["const"], "k": "literal", "lvl": "P1"}
            return d
        lo = spec(r.lhs, False)
        hi = spec(r.rhs, True)
        if r.op == "..." and r.rhs is not None and hi.get("base") in ("start", "end") and "offset" in hi:
            hi["offset"] += 1
        tvid = None
        return {"kind": "range", "lo": lo, "hi": hi}

    # ------------------------------------------------------------------ index normal form
    def linear(self, e, ivars, s=None, depth=0):
        """Linear form over induction variables: {"terms": {name: coef}, "const": int, "base": start|end,
        "vars": bool (loop-invariant names), "special": ...}."""
        e = strip(e)
        if e is None or depth > 12:
            return None
        if e.kind == "literal" and e.lit == "int":
            try:
                return {"terms": {}, "const": int(e.name.replace("_", ""), 0), "base": "start"}
            except ValueError:
                return None
        if e.kind == "name":
            if e.name in ivars:
                return {"terms": {e.name: 1}, "const": 0, "base": "start"}
            v = self.lookup(e.name, e.start)
            if v is not None and v.init is not None and not v.assigns and v.decl == "local":
                ie = strip(self.ff.b.build(v.init))
                if ie is not None and ie.kind == "member" and ie.name in ("count", "endIndex"):
                    return {"terms": {}, "const": 0, "base": "end", "of": ie.target}
                # R-UNIT-3b (F4): a single-assignment local defined from induction variables
                # (`let k = r * cols + c; a[k]`) is substituted by its defining expression
                if ivars and ie is not None and depth < 8 and not v.mutable:
                    sub = self.linear(ie, ivars, s, depth + 1)
                    if sub is not None and not sub.get("special") and sub.get("terms"):
                        return sub
            return {"terms": {}, "const": 0, "base": "start", "vars": True, "var_names": [e.name]}
        if e.kind == "member":
            if e.name in ("count", "endIndex"):
                return {"terms": {}, "const": 0, "base": "end", "of": e.target}
            if e.name == "startIndex":
                return {"terms": {}, "const": 0, "base": "start", "of": e.target}
            return {"terms": {}, "const": 0, "base": "start", "vars": True, "var_names": [self.ff.etext(e)]}
        if e.kind == "call" and e.callee is not None and strip(e.callee).kind == "member" \
                and strip(e.callee).name == "index":
            labs = [l for l, _ in e.args]
            if labs == [None, "offsetBy"]:
                b = self.linear(e.args[0][1], ivars, s, depth + 1)
                o = self.linear(e.args[1][1], ivars, s, depth + 1)
                return self.lin_add(b, o, 1)
            if labs == ["after"]:
                b = self.linear(e.args[0][1], ivars, s, depth + 1)
                return self.lin_add(b, {"terms": {}, "const": 1, "base": "start"}, 1)
            if labs == ["before"]:
                b = self.linear(e.args[0][1], ivars, s, depth + 1)
                return self.lin_add(b, {"terms": {}, "const": 1, "base": "start"}, -1)
            return None
        if e.kind == "binary" and e.op in ("+", "-", "&+", "&-"):
            a = self.linear(e.lhs, ivars, s, depth + 1)
            b = self.linear(e.rhs, ivars, s, depth + 1)
            return self.lin_add(a, b, 1 if e.op in ("+", "&+") else -1)
        if e.kind == "binary" and e.op in ("*", "&*"):
            a = self.linear(e.lhs, ivars, s, depth + 1)
            b = self.linear(e.rhs, ivars, s, depth + 1)
            if a is None or b is None:
                return None
            if a.get("base") == "end" or b.get("base") == "end":
                return {"special": "unknown"}
            if not a["terms"] and not a.get("vars"):
                k = a["const"]
                return {"terms": {n: (c * k if isinstance(c, int) else c) for n, c in b["terms"].items()},
                        "const": b["const"] * k, "base": "start", "vars": b.get("vars"), "var_names": b.get("var_names")}
            if not b["terms"] and not b.get("vars"):
                k = b["const"]
                return {"terms": {n: (c * k if isinstance(c, int) else c) for n, c in a["terms"].items()},
                        "const": a["const"] * k, "base": "start", "vars": a.get("vars"), "var_names": a.get("var_names")}
            # ivar * invariant
            if a["terms"] and not b["terms"]:
                return {"terms": {n: "var" for n in a["terms"]}, "const": 0, "base": "start", "vars": True}
            if b["terms"] and not a["terms"]:
                return {"terms": {n: "var" for n in b["terms"]}, "const": 0, "base": "start", "vars": True}
            if not a["terms"] and not b["terms"]:
                return {"terms": {}, "const": 0, "base": "start", "vars": True}
            return {"special": "unknown"}
        if e.kind == "binary" and e.op in ("/", ">>"):
            a = self.linear(e.lhs, ivars, s, depth + 1)
            if a is not None and not a.get("terms") and (a.get("base") == "end" or a.get("vars")):
                return {"terms": {}, "const": 0, "base": "start", "vars": True, "sized": a.get("base") == "end"}
            return {"special": "unknown"}
        if e.kind == "subscript":
            return {"special": "indirect"}
        if e.kind == "call":
            return {"special": "unknown"}
        return None

    def lin_add(self, a, b, sign):
        if a is None or b is None:
            return None
        if a.get("special") or b.get("special"):
            return {"special": a.get("special") or b.get("special")}
        terms = dict(a["terms"])
        for n, c in b["terms"].items():
            if n in terms and isinstance(terms[n], int) and isinstance(c, int):
                terms[n] += sign * c
            elif n in terms:
                terms[n] = "var"
            else:
                terms[n] = sign * c if isinstance(c, int) else c
        terms = {n: c for n, c in terms.items() if c != 0}
        base = "start"
        of = a.get("of") or b.get("of")
        if a.get("base") == "end" and b.get("base") != "end":
            base = "end"      # `a.count - 1`, `a.count + k`: counted from the end
        elif b.get("base") == "end" and sign == 1 and a.get("base") != "end":
            base = "end"
        elif a.get("base") == "end" and b.get("base") == "end":
            return {"special": "unknown"}
        elif b.get("base") == "end" and sign == -1:
            # k - a.count: unusual
            return {"special": "unknown"}
        return {"terms": terms, "const": a["const"] + sign * b["const"], "base": base, "of": of,
                "vars": a.get("vars") or b.get("vars"), "var_names": (a.get("var_names") or []) + (b.get("var_names") or [])}

    def index_nf(self, e, ivars, s=None, derived=None):
        """ir.md 7.4 normal form, with the IR 2 index kind `k` (16.3)."""
        d = self._index_nf(e, ivars, s, derived)
        if "terms" in d and not d["terms"]:
            d["k"] = "literal"
        elif d.get("var"):
            names = self.constant_names(e)
            if names:
                d["constant"] = True
                d["names"] = names
                d["k"] = "constant"
            else:
                d["k"] = "variable"
        return d

    def constant_names(self, e):
        """Names in an index expression, if every one is a compile-time constant visible in the repository's
        file: a `let` global or a `static let` with an integer-literal initialiser (R-ACCESS); else None."""
        e = strip(e)
        if e is None:
            return None
        names = []
        for sub in e.walk():
            if sub.kind == "name":
                if sub.name in ("Self", "self"):
                    continue
                v = self.lookup(sub.name, sub.start)
                if v is not None and v.decl == "global" and not v.mutable and v.init is not None \
                        and v.init.type == "integer_literal":
                    names.append(sub.name)
                    continue
                if v is not None and v.decl == "field" and self.tctx is not None and \
                        sub.name in (self.ff.type_decls.get(self.tctx["name"]) or {}).get("consts", {}):
                    names.append(sub.name)
                    continue
                if sub.name[:1].isupper() and sub.name in self.ff.type_decls:
                    continue
                return None
            elif sub.kind == "member":
                tg = strip(sub.target)
                if tg is not None and tg.kind in ("name", "type"):
                    tn = self.tctx["name"] if tg.name in ("Self", "self") and self.tctx else tg.name
                    if sub.name in (self.ff.type_decls.get(tn) or {}).get("consts", {}):
                        names.append(f"{tg.name}.{sub.name}")
                        continue
                return None
            elif sub.kind in ("literal", "binary", "paren", "prefix"):
                continue
            else:
                return None
        return names or None

    def _index_nf(self, e, ivars, s=None, derived=None):
        e0 = strip(e)
        if e0 is not None and e0.kind == "name" and derived and e0.name in derived:
            return {"midpoint": derived[e0.name]}
        if e0 is not None and e0.kind == "subscript":
            return {"indirect": True}
        lf = self.linear(e0, ivars, s)
        if lf is None:
            return {"unknown": True}
        if lf.get("special") == "indirect":
            return {"indirect": True}
        if lf.get("special"):
            return {"unknown": True}
        if not lf["terms"]:
            if lf.get("vars"):
                return {"var": True}
            d = {"terms": [], "const": lf["const"]}
            if lf.get("base") == "end":
                d["base"] = "end"
            return d
        if lf.get("vars") and all(isinstance(c, int) for c in lf["terms"].values()):
            return {"unknown": True}
        d = {"terms": [{"ivar": n, "coef": c} for n, c in lf["terms"].items()], "const": lf["const"]}
        if lf.get("base") == "end":
            d["base"] = "end"
        return d


from .loops import LoopB  # noqa: E402  (circular: loops uses FnCtx helpers)


class SyntaxFE:
    """Front end for one repository (P1/P2 facts)."""

    def __init__(self):
        import tree_sitter_swift as tss
        from tree_sitter import Language, Parser
        self.parser = Parser(Language(tss.language()))
        self.table = load_table()
        names = set()
        for e in self.table["operations"]:
            names.update(n for n in e["names"] if not n.startswith("$"))
        for c in self.table["collisions"]:
            names.update(c["names"])
        self.op_names = names
        self.protocol_names = {"Sequence", "Collection", "BidirectionalCollection", "RandomAccessCollection",
                               "MutableCollection", "RangeReplaceableCollection", "LazySequenceProtocol",
                               "LazyCollectionProtocol", "StringProtocol", "IteratorProtocol", "AsyncSequence"}
        self._submodules = {}

    def is_submodule(self, root, path):
        if root not in self._submodules:
            subs = []
            gm = os.path.join(root, ".gitmodules")
            if os.path.exists(gm):
                with open(gm, errors="replace") as f:
                    for line in f:
                        m = re.match(r"\s*path\s*=\s*(.+)", line)
                        if m:
                            subs.append(m.group(1).strip().rstrip("/") + "/")
            self._submodules[root] = subs
        return any(path.startswith(s) for s in self._submodules[root])

    def analyze_file(self, relpath, src, fileno, repo_root=None):
        ff = FileFE(self, relpath, src, fileno, repo_root)
        facts = ff.run()
        return ff, facts
