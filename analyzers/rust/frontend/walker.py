"""Syntax-tree front end for Rust (levels P1 and P2), with compiler facts merged at P3 and F.

The walker reads one file's concrete syntax tree (tree-sitter-rust) and emits the site facts
of analyzers/common/ir.md: one `file` fact and one `site` fact per candidate (loops, method
chains and calls whose names appear in the table, subscripts, structural recursion).

Levels (ir.md section 3): everything read off the tree of one file is P1 (anchors, stage
names, receivers, argument shapes, loop structure, induction variables, local bindings and
their uses). P2 adds, in their own objects: declared types of parameters, locals and fields
of the same file, `use` aliases, literal and constructor types, and the library return types
of the table (rust.json + rust.additions.json `library_returns`). P3/F add compiler facts from
the driver (types after inference, resolved method declarations, receivers that implement
`Iterator`, instantiations of generic definitions). The walker never maps names to
operations or decides anything the codebook decides; it reports what it sees.
"""
import json
import os
import re

from . import rtypes
from .scope import FnInfo, collect_assigns, collect_decls, pattern_idents, resolve
from .ts import (MacroArgs, anchor, field, has_error, macro_name, macro_rule_bodies, named_children, parse, text,
                 unparen, walk)

LEVELS = ["P0", "P1", "P2", "P3", "F"]
RANK = {l: i for i, l in enumerate(LEVELS)}

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))

# Names from which a chain is a candidate: every name of the table's operations and collisions
# (rust.json and rust.additions.json), read at start-up.


def _load_table_names():
    names, returns = set(), []
    for fn in ("rust.json", "rust.additions.json"):
        p = os.path.join(REPO, "spec", "tables", fn)
        if not os.path.exists(p):
            continue
        with open(p) as f:
            t = json.load(f)
        for e in t.get("operations", []) + t.get("collisions", []):
            names.update(e.get("names", []))
        returns.extend(t.get("library_returns", []))
    return names, returns


TABLE_NAMES, LIB_RETURNS = _load_table_names()

# Free functions that start an iterator chain (`std::iter::repeat(x).take(n)`): reported as a
# stage of syntax `call` when they are the base of a chain.
FREE_SEQ_FNS = {"repeat", "repeat_with", "once", "once_with", "empty", "from_fn", "successors", "zip",
                "from_utf8_lossy", "from_utf8", "from_utf16", "from_utf16_lossy"}

# Methods whose call on a plain receiver inside a loop body is reported as a loop `call`
# (ir.md 7.3) rather than as a chain of its own; this is a syntactic filter (table names).
STD_COLLECTION_HEADS = {"Vec", "VecDeque", "LinkedList", "HashMap", "HashSet", "BTreeMap", "BTreeSet", "BinaryHeap",
                        "String", "&str", "str", "[;]", "&[]", "[]", "Range", "RangeInclusive", "RangeFrom", "SmallVec"}

COMPARISONS = {"<", "<=", ">", ">=", "==", "!="}
STD_MACROS = {"assert", "assert_eq", "assert_ne", "debug_assert", "debug_assert_eq", "debug_assert_ne", "println",
              "print", "eprintln", "eprint", "format", "write", "writeln", "panic", "vec", "dbg", "todo", "unreachable",
              "format_args", "unimplemented"}


def lvl_le(a, b):
    return RANK[a] <= RANK[b]


class Ctx:
    """Context of an expression: enclosing function object, macro role, attributes."""

    def __init__(self, fn, attrs, macro=None, closure=None):
        self.fn, self.attrs, self.macro, self.closure = fn, attrs, macro, closure


class FileWalker:
    def __init__(self, repo_root, path, level, oracle=None, stats=None, is_submodule=False, clippy=None):
        self.root = repo_root
        self.path = path
        self.level = level
        self.oracle = oracle if level in ("P3", "F") else None
        self.olvl = level if level in ("P3", "F") else None
        with open(os.path.join(repo_root, path), "rb") as f:
            self.src = f.read()
        self.tree = parse(self.src)
        self.stats = stats if stats is not None else {}
        self.is_submodule = is_submodule
        self.clippy = clippy if self.oracle is not None else None
        self.facts = []
        self.nid = 0
        self.uses_map = {}        # use aliases: local name -> full path
        self.structs = {}         # struct name -> {field: type node}
        self.methods = {}         # (impl self type, method name) -> function_item node
        self.consts = {}          # const item name -> value node (same file)
        self.statics = {}         # static item name -> item node
        self.enums = set()
        self.type_nodes = {}      # struct/enum name -> item node
        self.type_defines = {}    # type name -> {"iteration_protocol", "int_subscript"} from same-file trait impls
        self.aliases = {}         # type alias name -> type node
        self.fn_names = set()     # free functions defined in this file
        self.macro_defs = set()   # macro_rules! names defined in this file
        self.consumed = set()     # node ids reported as part of a loop
        self.site_of_node = {}    # chain top node id -> fact id
        self.pending_bindings = []  # (fact, decl, fn) for result.binding uses linking
        self.macro_args = None
        self.fact_spans = {}      # (start, end) of a chain top / loop node -> fact id
        self.fact_by_id = {}

    # ------------------------------------------------------------------ helpers
    def want(self, lvl):
        return lvl_le(lvl, self.level)

    def new_id(self):
        self.nid += 1
        return "%s:%d" % (self.path, self.nid)

    def a(self, n, tok=None):
        return anchor(self.path, n, tok)

    # ------------------------------------------------------------------ file
    def run(self):
        root = self.tree.root_node
        heads = []
        for n in root.children:
            if n.type in ("line_comment", "block_comment") and n.start_point[0] < 20:
                heads.append(text(n))
            elif n.start_point[0] >= 20:
                break
        # comments that start within the first 20 lines anywhere (nested in items too)
        heads = [text(n) for n in walk(root) if n.type in ("line_comment", "block_comment") and n.start_point[0] < 20]
        ff = {"fact": "file", "path": self.path, "language": "rust", "lvl": "P0", "head_comments": heads,
              "is_submodule": self.is_submodule, "analysed": True, "code_lines_rle": code_lines(root),
              "line_count": self.src.count(b"\n") + (0 if self.src.endswith(b"\n") or not self.src else 1),
              "size_bytes": len(self.src)}
        if self.oracle is not None:
            role = self.oracle.build_roles().get(self.path)
            if role:
                ff["build_role"] = {"value": role, "lvl": self.olvl}
        self.facts.append(ff)
        self.stats["parse_errors"] = self.stats.get("parse_errors", 0) + (1 if root.has_error else 0)
        self._collect_file_decls(root)
        self.macro_args = MacroArgs(self.src, self.tree, stats=self.stats)
        self.all_fns = []           # (FnInfo, parent fid or None, kind for the function fact)
        fns = self._functions(root)
        fns += self._nested_functions(root, {fn.node.id for fn, _ in fns if fn.node is not None}, fns)
        for fn, ctx in fns:
            if fn.kind in ("function", "method"):
                self.all_fns.append((fn, getattr(fn, "parent_fid", None), fn.kind))
            self._function(fn, ctx)
        macro_defs = {}
        for name, blk, metas, t in macro_rule_bodies(self.src, self.tree, self.stats):
            d = blk.parent
            while d is not None and d.type != "macro_definition":
                d = d.parent
            # one id per macro definition (the region frame's `function` fact), shared by its rule bodies
            line = (d.start_point[0] if d is not None else blk.start_point[0]) + 1
            fn = FnInfo(blk, "%s:macro:%s@%d" % (self.path, name, line), name, "macro", macro_name=name + "!")
            fn.body = blk
            fn.metas = metas
            ctx = Ctx(fn, [], macro={"role": "body", "name": name + "!", "defined_in_repo": True})
            self._function(fn, ctx)
        for d in walk(root):
            if d.type == "macro_definition" and field(d, "name") is not None:
                name = text(field(d, "name"))
                fid = "%s:macro:%s@%d" % (self.path, name, d.start_point[0] + 1)
                fn = FnInfo(d, fid, name, "macro", macro_name=name + "!")
                self.all_fns.append((fn, self._enclosing_fid(d), "macro"))
        if self.want("P1"):
            self._function_facts()
        return self.facts

    def _enclosing_fid(self, n):
        """Id of the function item that lexically encloses node n (None at item level)."""
        p = n.parent
        while p is not None:
            if p.type == "function_item":
                return self._fid_by_node.get(p.id)
            p = p.parent
        return None

    def _nested_functions(self, root, seen, fns):
        """Function items the item-level walk does not reach: functions (and impl methods) declared inside
        function bodies or blocks. Their sites were lost before (the parent's walk skips nested items)."""
        self._fid_by_node = {fn.node.id: fn.fid for fn, _ in fns if fn.node is not None}
        attrs_of = {fn.node.id: ctx.attrs for fn, ctx in fns if fn.node is not None}
        qual_of = {fn.node.id: fn.qualified for fn, _ in fns if fn.node is not None}
        out = []
        for n in walk(root):
            if n.type != "function_item" or n.id in seen:
                continue
            par, impl = None, None
            p = n.parent
            while p is not None:
                if p.type in ("impl_item", "trait_item") and impl is None and par is None:
                    impl = p
                if p.type == "function_item":
                    par = p
                    break
                p = p.parent
            if par is None or par.id not in self._fid_by_node:
                continue
            name = text(field(n, "name"))
            prefix = qual_of[par.id] + "::"
            if impl is not None:
                ty = field(impl, "type") if impl.type == "impl_item" else field(impl, "name")
                prefix += rtypes.clean(text(ty)) + "::"
            fid = "%s:%s%s@%d" % (self.path, prefix, name, n.start_point[0] + 1)
            fn = FnInfo(n, fid, name, "method" if impl is not None and impl.type == "impl_item" else "function",
                        prefix + name, impl if impl is not None and impl.type == "impl_item" else None)
            a = list(attrs_of.get(par.id, [])) + self._attrs_of(n)
            fn.attrs = a
            fn.parent_fid = self._fid_by_node[par.id]
            self._generics(fn, n, fn.impl)
            self._fid_by_node[n.id] = fid
            attrs_of[n.id] = a
            qual_of[n.id] = prefix + name
            seen.add(n.id)
            out.append((fn, Ctx(fn, a)))
        return out

    def _function_facts(self):
        """One `function` fact per function-like definition (IR 2 section 16.5; region frame section 2):
        function and method items with a body, closures, `macro_rules!` definitions."""
        def pos(pt, end=False):
            return {"line": pt[0] + 1, "col": pt[1] if end else pt[1] + 1}
        seen = set()
        for fn, parent, kind in self.all_fns:
            if fn.fid in seen or fn.node is None:
                continue
            if kind in ("function", "method") and field(fn.node, "body") is None:
                continue
            seen.add(fn.fid)
            f = {"fact": "function", "id": fn.fid, "path": self.path, "kind": kind, "name": fn.name,
                 "qualified": fn.qualified, "start": pos(fn.node.start_point), "end": pos(fn.node.end_point, True),
                 "parent": parent, "outermost": parent is None, "lvl": "P1"}
            if fn.impl is not None:
                f["parent_type"] = rtypes.clean(text(field(fn.impl, "type")))
            if fn.generic_params:
                f["generic_params"] = fn.generic_params
            self.facts.append(f)

    def _collect_file_decls(self, root):
        for n in walk(root):
            t = n.type
            if t == "use_declaration":
                arg = field(n, "argument")
                self._use(arg, "")
            elif t == "struct_item":
                name = text(field(n, "name"))
                self.type_nodes.setdefault(name, n)
                body = field(n, "body")
                fields = {}
                if body is not None and body.type == "field_declaration_list":
                    for fd in named_children(body):
                        if fd.type == "field_declaration":
                            fields[text(field(fd, "name"))] = field(fd, "type")
                elif body is not None and body.type == "ordered_field_declaration_list":
                    # tuple struct: fields `0`, `1`, ... (defect F-TUPLEFIELD)
                    k = 0
                    for fd in named_children(body):
                        if fd.type in ("visibility_modifier", "attribute_item", "line_comment", "block_comment"):
                            continue
                        fields[str(k)] = fd
                        k += 1
                self.structs[name] = fields
            elif t == "enum_item":
                self.enums.add(text(field(n, "name")))
                self.type_nodes.setdefault(text(field(n, "name")), n)
            elif t == "static_item":
                if field(n, "value") is not None:
                    self.statics[text(field(n, "name"))] = n
            elif t == "impl_item" and field(n, "trait") is not None:
                tr = re.sub(r"<.*", "", text(field(n, "trait"))).split("::")[-1]
                ty = re.sub(r"<.*", "", rtypes.strip_refs(rtypes.clean(text(field(n, "type")))) or "").strip()
                kind = {"Iterator": "iteration_protocol", "IntoIterator": "iteration_protocol",
                        "DoubleEndedIterator": "iteration_protocol",
                        "Index": "int_subscript" if re.search(r"Index<\s*(usize|u32|u64|i32|i64|isize)\s*>",
                                                              text(field(n, "trait"))) else None,
                        "IndexMut": None}.get(tr)
                if kind:
                    self.type_defines.setdefault(ty, set()).add(kind)
            elif t == "const_item":
                # compile-time constants of this file (codebook R-ACCESS `constant`; F-CONSTRANGE)
                if field(n, "value") is not None:
                    self.consts[text(field(n, "name"))] = field(n, "value")
            elif t == "macro_definition":
                self.macro_defs.add(text(field(n, "name")))
            elif t == "type_item":
                self.aliases[text(field(n, "name"))] = field(n, "type")
            elif t == "function_item":
                self.fn_names.add(text(field(n, "name")))
                if not hasattr(self, "_fn_items"):
                    self._fn_items = {}
                # methods of same-file impl blocks: (self type, name) -> item (defect F-SAMEFILE)
                par = n.parent.parent if n.parent is not None and n.parent.type == "declaration_list" else None
                if par is not None and par.type == "impl_item":
                    st = re.sub(r"<.*", "", rtypes.clean(text(field(par, "type"))))
                    self.methods.setdefault((st, text(field(n, "name"))), n)
                if n.parent is not None and n.parent.type in ("source_file", "declaration_list") and \
                        (n.parent.parent is None or n.parent.parent.type == "mod_item" or n.parent.type == "source_file"):
                    self._fn_items.setdefault(text(field(n, "name")), n)

    def _use(self, arg, prefix):
        if arg is None:
            return
        t = arg.type
        if t in ("scoped_identifier", "identifier"):
            full = prefix + text(arg)
            self.uses_map[full.split("::")[-1]] = full
        elif t == "use_as_clause":
            full = prefix + text(field(arg, "path"))
            self.uses_map[text(field(arg, "alias"))] = full
        elif t == "scoped_use_list":
            p = field(arg, "path")
            pre = prefix + (text(p) + "::" if p is not None else "")
            self._use(field(arg, "list"), pre)
        elif t == "use_list":
            for c in named_children(arg):
                self._use(c, prefix)

    def _attrs_of(self, item):
        """Attributes written directly before an item, spelled without `#[`/`]`."""
        out = []
        p = item.prev_named_sibling
        while p is not None and p.type in ("attribute_item", "line_comment", "block_comment"):
            if p.type == "attribute_item":
                at = named_children(p)
                if at:
                    out.insert(0, re.sub(r"\s+", "", text(at[0])))
            p = p.prev_named_sibling
        return out

    def _functions(self, root):
        """(FnInfo, Ctx) for every function item, with enclosing attributes."""
        out = []

        def rec(n, attrs, impl, prefix):
            for c in n.children:
                t = c.type
                if t in ("mod_item", "impl_item", "trait_item"):
                    a = attrs + self._attrs_of(c)
                    body = field(c, "body")
                    if body is None:
                        continue
                    if t == "mod_item":
                        rec(body, a, None, prefix + text(field(c, "name")) + "::")
                    else:
                        ty = field(c, "type") if t == "impl_item" else field(c, "name")
                        rec(body, a, c, prefix + rtypes.clean(text(ty)) + "::")
                elif t == "function_item":
                    a = attrs + self._attrs_of(c)
                    name = text(field(c, "name"))
                    fid = "%s:%s%s@%d" % (self.path, prefix, name, c.start_point[0] + 1)
                    fn = FnInfo(c, fid, name, "method" if impl is not None else "function", prefix + name, impl)
                    fn.attrs = a
                    self._generics(fn, c, impl)
                    out.append((fn, Ctx(fn, a)))
                elif t in ("const_item", "static_item"):
                    val = field(c, "value")
                    if val is not None:
                        name = text(field(c, "name"))
                        fn = FnInfo(c, "%s:%s%s@%d" % (self.path, prefix, name, c.start_point[0] + 1), "<toplevel>",
                                    "toplevel")
                        fn.body = val
                        out.append((fn, Ctx(fn, attrs + self._attrs_of(c))))
                elif t in ("declaration_list", "source_file"):
                    rec(c, attrs, impl, prefix)

        rec(root, [], None, "")
        return out

    def _generics(self, fn, node, impl):
        def add_tp(tps, where):
            for tp in named_children(tps) if tps is not None else []:
                if tp.type in ("type_parameter", "constrained_type_parameter", "optional_type_parameter"):
                    nm = field(tp, "name") or (named_children(tp)[0] if named_children(tp) else None)
                    if nm is None:
                        continue
                    bounds = field(tp, "bounds")
                    cons = text(bounds).lstrip(":").strip() if bounds is not None else ""
                    fn.generic_params.append({"name": text(nm), "constraint": cons or "unconstrained", "kind": "type"})
                    fn.generic_names.add(text(nm))
            if where is not None:
                for wp in named_children(where):
                    left = field(wp, "left")
                    b = field(wp, "bounds")
                    if left is None or b is None:
                        continue
                    for g in fn.generic_params:
                        if g["name"] == text(left):
                            extra = text(b).lstrip(":").strip()
                            g["constraint"] = extra if g["constraint"] == "unconstrained" else g["constraint"] + " + " + extra

        if impl is not None:
            add_tp(field(impl, "type_parameters"), field(impl, "where_clause") if hasattr(impl, "child_by_field_name") else None)
        add_tp(field(node, "type_parameters"), next((c for c in node.children if c.type == "where_clause"), None))
        params = field(node, "parameters")
        for prm in named_children(params) if params is not None else []:
            if prm.type != "parameter":
                continue
            ty = field(prm, "type")
            if ty is None:
                continue
            core = ty
            while core is not None and core.type in ("reference_type",):
                core = field(core, "type")
            if core is not None and core.type == "abstract_type":
                fn.generic_params.append({"name": text(field(prm, "pattern")), "kind": "impl_trait",
                                          "constraint": text(core)[len("impl"):].strip()})
            elif core is not None and core.type == "dynamic_type":
                fn.generic_params.append({"name": text(field(prm, "pattern")), "kind": "dyn",
                                          "constraint": text(core)[len("dyn"):].strip()})

    # ------------------------------------------------------------------ per function
    def _function(self, fn, ctx):
        root = fn.body
        if root is None:
            return
        fn.decls = collect_decls(fn, root)
        fn.assigns = collect_assigns(fn, root, fn.decls)
        self.fn = fn
        self.ctx0 = ctx
        self._closure_fns = {}
        # 1. loops (outermost per function or closure)
        self.loop_facts = []
        for n, c in self._iter_exprs(root, ctx):
            if n.type in ("for_expression", "while_expression", "loop_expression") and not self._in_loop(n, root, c):
                self._loop_site(n, c)
        # 2. chains and subscripts not consumed by loops
        for n, c in self._iter_exprs(root, ctx):
            if n.id in self.consumed:
                continue
            if n.type in ("match_expression", "let_declaration"):
                self._destructure_site(n, c)          # spec v2 R-UNIT-11 (slice patterns)
            if n.id in self.consumed:
                continue
            if n.type == "call_expression" and self._is_chain_top(n):
                self._chain_site(n, c)
            elif n.type == "index_expression" and self._is_free_subscript(n):
                self._chain_site(n, c)
            elif n.type in ("binary_expression", "compound_assignment_expr") and self._is_string_concat(n, c):
                self._concat_site(n, c)               # spec v2 R-CANON-20 (string `+`, `+=`)
        # 3. recursion
        if fn.kind in ("function", "method"):
            self._recursion(fn, ctx)
        self._link_bindings(fn)

    def _in_loop(self, n, root, ctx):
        """Is `n` inside another loop of the same function body (not crossing a closure)?"""
        p = n.parent
        while p is not None and p.id != root.id:
            if p.type in ("closure_expression",):
                return False
            if p.type in ("for_expression", "while_expression", "loop_expression"):
                body = field(p, "body")
                if body is not None and body.start_byte <= n.start_byte < body.end_byte:
                    return True
                return True   # loop header (e.g. a loop in a for-header block): count as inside
            p = p.parent
        return False

    def _iter_exprs(self, root, ctx):
        """Yield (node, ctx) for every node of the body, descending into re-parsed macro arguments
        and giving closures their own function object (kind lambda)."""
        stack = [(root, ctx)]
        while stack:
            n, c = stack.pop()
            yield n, c
            if n.type == "macro_invocation":
                reg = self.macro_args.regions.get(n.start_byte) if self.macro_args else None
                if reg is not None:
                    delim, exprs, mname = reg
                    m = {"role": "argument", "name": mname + "!"}
                    if mname.split("::")[-1] in self.macro_defs:
                        m["defined_in_repo"] = True
                    elif mname.split("::")[-1] in STD_MACROS:
                        m["defined_in_repo"] = False
                    mc = Ctx(c.fn, c.attrs, macro=m, closure=c.closure)
                    for x in reversed(exprs):
                        stack.append((x, mc))
                continue
            if n.type in ("function_item", "macro_definition"):
                if n.id != root.id:
                    continue
            if n.type == "closure_expression":
                cf = self._closure_fn(n, c)
                cc = Ctx(cf, c.attrs, macro=c.macro, closure=n)
                for ch in reversed(n.children):
                    stack.append((ch, cc))
                continue
            for ch in reversed(n.children):
                stack.append((ch, c))

    def _closure_fn(self, n, c):
        key = n.id
        if key not in self._closure_fns:
            f = FnInfo(n, "%s/closure@%d:%d" % (c.fn.fid, n.start_point[0] + 1, n.start_point[1] + 1), "<closure>",
                       "lambda")
            f.decls, f.assigns = c.fn.decls, c.fn.assigns
            f.generic_params, f.generic_names = c.fn.generic_params, c.fn.generic_names
            f.parent = c.fn
            self._closure_fns[key] = f
            par = c.fn.fid if c.fn.kind != "toplevel" else None
            self.all_fns.append((f, par, "closure"))
        return self._closure_fns[key]

    def function_obj(self, fn):
        o = {"id": fn.fid, "name": fn.name, "qualified": fn.qualified, "kind": fn.kind, "lvl": "P1"}
        if fn.kind == "macro":
            o["macro_name"] = fn.macro_name
        if fn.generic_params:
            o["generic_params"] = fn.generic_params
        return o

    def context_obj(self, ctx):
        o = {"lvl": "P0", "in_doc_comment": False}
        attrs = list(ctx.attrs)
        if attrs:
            o["enclosing_attrs"] = attrs
            if any(a.startswith("cfg(") for a in attrs):
                o["conditional"] = True          # IR 2 §16.6 (F7): inside an item under #[cfg(...)]
        if ctx.macro:
            o["macro"] = dict(ctx.macro)
        else:
            o["macro"] = {"role": "none"}
        return o

    # ------------------------------------------------------------------ values
    def new_site(self, construct, anchor_node, ctx, tok=None):
        f = {"fact": "site", "id": self.new_id(), "lvl": "P0", "anchor": self.a(anchor_node, tok), "construct": construct,
             "function": self.function_obj(ctx.fn), "context": self.context_obj(ctx), "values": []}
        f["_vals"] = {}
        f["_ctx"] = ctx
        return f

    def is_meta(self, node, ctx):
        """Identifier that is a `macro_rules!` metavariable (`$x` re-spelled `_x`)."""
        fn = ctx.fn
        metas = getattr(fn, "metas", None) or getattr(getattr(fn, "parent", None), "metas", None)
        if not metas or node.type != "identifier":
            return False
        t = text(node)
        return t.startswith("_") and t[1:] in metas

    def vid(self, site, node, ctx):
        """Value id for an expression node (deduplicated by spelling within the site)."""
        node = unparen(node)
        if node is None:
            return None
        while node.type in ("reference_expression",) and named_children(node):
            node = named_children(node)[-1]
        key = re.sub(r"\s+", " ", text(node))
        key = re.sub(r"\s*\.\s*", ".", key) if "\n" in text(node) else key
        # Values are deduplicated by spelling within a site, but two variables spelled alike (sibling
        # `let s` in two match arms of one loop, a `let x = x.iter()` that shadows a parameter) are different
        # values: the key carries the declaration the leftmost identifier resolves to (defect F-BINDID).
        spelled = key
        dk = self._decl_key(node, ctx)
        if dk:
            key = key + "\u0000" + dk
        if key in site["_vals"]:
            return site["_vals"][key]
        vid = "v%d" % len(site["values"])
        site["_vals"][key] = vid
        v = {"vid": vid, "expr": ("$" + spelled[1:]) if self.is_meta(node, ctx) else spelled, "lvl": "P1"}
        site["values"].append(v)
        self._fill_value(site, v, node, ctx)
        if v.get("types"):
            uniq = []
            for t in v["types"]:
                if t not in uniq:
                    uniq.append(t)
            v["types"] = uniq
        try:
            self._status_facts(site, v, node, ctx)
        except Exception:          # status facts are optional (IR 2 §16.2): never lose the site for them
            pass
        return vid

    def _decl_key(self, node, ctx):
        r = node
        while r is not None and r.type in ("field_expression", "index_expression", "call_expression",
                                           "reference_expression", "parenthesized_expression", "try_expression",
                                           "unary_expression"):
            if r.type == "field_expression":
                r = field(r, "value")
            elif r.type == "call_expression":
                r = field(r, "function")
            else:
                cs = named_children(r)
                r = cs[-1] if r.type in ("reference_expression", "unary_expression") and cs else (cs[0] if cs else None)
        if r is None or r.type != "identifier":
            return None
        d = resolve(ctx.fn.decls, text(r), r.start_byte)
        return d.id if d is not None else None

    def _fill_value(self, site, v, node, ctx):
        fn = ctx.fn
        meta = self.is_meta(node, ctx)
        if node.type == "identifier" and not meta:
            d = resolve(fn.decls, text(node), node.start_byte)
            if d is not None:
                v["_decl_start"] = d.node.start_byte
                b = {"name": d.name, "id": d.id, "decl": d.kind, "lvl": "P1",
                     "reassigned": self._reassigned(fn, d, node.start_byte)}
                init = self._init_of(site, d, node, ctx)
                if init:
                    b["init"] = init
                v["binding"] = b
                types = self._decl_types(d, ctx)
                if types:
                    v["types"] = types
            elif text(node) in ("self",):
                pass
            else:
                # not a local: a static, const or a name from elsewhere (P1 sees nothing more)
                v["binding"] = {"name": text(node), "id": "%s#%s" % (self.path, text(node)), "decl": "global",
                                "lvl": "P1"}
        elif node.type == "self":
            v["binding"] = {"name": "self", "id": fn.fid + "#self", "decl": "param", "lvl": "P1"}
        elif node.type == "field_expression":
            base = unparen(field(node, "value"))
            fname = text(field(node, "field"))
            root = base
            while root is not None and root.type == "field_expression":
                root = unparen(field(root, "value"))
            if root is not None and root.type in ("self", "identifier"):
                nm = re.sub(r"\s+", "", text(node))
                v["binding"] = {"name": nm, "id": "%s#%s" % (fn.fid, nm), "decl": "field", "lvl": "P1",
                                "reassigned": False}
            if self.want("P2"):
                st = self._struct_of(site, base, ctx)
                fty = self.structs.get(st, {}).get(fname) if st else None
                if fty is not None:
                    v.setdefault("types", []).append(self._type_from_node(fty, "declaration", ctx))
        elif node.type == "index_expression":
            cs = named_children(node)
            if len(cs) == 2:
                bv = self.vid(site, cs[0], ctx)
                v["derived"] = {"from": bv, "how": "index", "index": self.index_nf(cs[1], set(), {}, ctx)}
                base = next((x for x in site["values"] if x["vid"] == bv), None)
                if self.want("P2") and unparen(cs[1]) is not None and unparen(cs[1]).type != "range_expression":
                    for tf in (base or {}).get("types", []):
                        if tf.get("lvl") == "P2" and tf.get("element"):
                            v.setdefault("types", []).append(rtypes.type_fact(tf["element"], "inference", "P2"))
                            break
        elif node.type in ("array_expression",):
            if self.want("P2"):
                cs = named_children(node)
                el = None
                if cs:
                    el = rtypes.literal_type(text(cs[0])) if cs[0].type.endswith("literal") else None
                n = len(cs)
                semi = b";" in node.text
                if semi and len(cs) == 2:
                    sp = "[%s; %s]" % (el or "_", text(cs[1]))
                else:
                    sp = "[%s; %d]" % (el or "_", n)
                v["types"] = [rtypes.type_fact(sp, "literal", "P2")]
        elif node.type in ("string_literal", "raw_string_literal"):
            if self.want("P2"):
                v["types"] = [rtypes.type_fact("&str", "literal", "P2")]
        elif node.type == "range_expression":
            if self.want("P2"):
                cs = named_children(node)
                op = "..=" if b"..=" in node.text else ".."
                lit = None
                for c in cs:
                    if c.type == "integer_literal":
                        lit = rtypes.literal_type(text(c))
                    elif c.type == "type_cast_expression":
                        lit = text(field(c, "type"))
                t = lit or "{integer}"
                if len(cs) == 1 and node.text.rstrip().endswith(b".."):
                    sp = "RangeFrom<%s>" % t
                elif op == "..=":
                    sp = "RangeInclusive<%s>" % t
                else:
                    sp = "Range<%s>" % t
                v["types"] = [rtypes.type_fact(sp, "library_return", "P2")]
        if node.type == "call_expression" and self.want("P2"):
            rt = self._same_file_return(node, ctx)
            if rt is None:
                rt = self._init_type(node, ctx)      # `a.clone()`, `s.to_owned()`, constructors, library returns
                if rt is None:
                    f, _ = self._method_parts(node)
                    if f is not None and f.type == "field_expression" and text(field(f, "field")) in \
                            ("to_owned", "to_string") and not named_children(field(node, "arguments")):
                        r = unparen(field(f, "value"))
                        if r is not None and r.type == "identifier":
                            d = resolve(ctx.fn.decls, text(r), r.start_byte)
                            if d is not None and any(rtypes.strip_refs(t.get("canonical") or "") in ("&str", "str", "String")
                                                     for t in self._decl_types(d, ctx) if t.get("lvl") == "P2"):
                                rt = rtypes.type_fact("String", "library_return", "P2")
            if rt is not None:
                v.setdefault("types", []).append(rt)
        if node.type in ("integer_literal", "float_literal", "boolean_literal", "char_literal"):
            v["is_scalar"] = True
        elif self._scalar_expr(node):
            v["is_scalar"] = True          # `(u32::MAX / x).min(n)` (defect F-SCALAREXPR)
        # compiler type (P3/F); not for metavariables or nodes inside macro bodies
        if self.oracle is not None and not meta and ctx.macro is None or (self.oracle is not None and ctx.macro and
                                                                           ctx.macro.get("role") == "argument"):
            t = self.oracle.expr_type(self.path, node)
            if t and "{type error}" not in t:
                gp = None
                core = rtypes.strip_refs(t)
                if core in fn.generic_names:
                    gp = core
                tf = rtypes.type_fact(t, "compiler", self.olvl, generic_param=gp)
                item = self.oracle.expr_item(self.path, node)
                if item and "{type error}" not in item:
                    tf["element"] = rtypes.clean(item)
                v.setdefault("types", []).append(tf)

    STD_HEADS = {"Vec", "VecDeque", "LinkedList", "HashMap", "HashSet", "BTreeMap", "BTreeSet", "BinaryHeap",
                 "String", "str", "Option", "Result", "Box", "Rc", "Arc", "RefCell", "Cell", "Mutex", "RwLock", "Cow",
                 "Range", "RangeInclusive", "RangeFrom", "Lines", "Chars", "Bytes", "PathBuf", "Path", "OsString",
                 "OsStr", "CString", "CStr", "Incoming", "TcpListener", "TcpStream", "File", "Receiver", "Sender",
                 "Duration", "Instant", "Ordering", "Iter", "IterMut", "IntoIter"}
    STD_CRATES = {"std", "core", "alloc"}

    def _type_origin(self, can):
        """(origin, extra) of a canonical type spelling from what this file shows (IR 2 §16.2)."""
        c = rtypes.strip_refs(can or "") or ""
        if not c or c.startswith("{") or c == "_":
            return None, {}
        if c.startswith("[") or c.startswith("(") or c.startswith("*") or c.startswith("&[") or c in self.PRIMS or \
                c in ("&str",) or c.startswith("fn("):
            return "builtin", {}
        head = re.sub(r"<.*", "", c).strip()
        if head in self.structs or head in self.enums:
            node = self.type_nodes.get(head)
            ex = {}
            if node is not None:
                ex["decl_at"] = {"path": self.path, "line": node.start_point[0] + 1}
                ex["defines"] = sorted(self.type_defines.get(head, set()))
            return "repo", ex
        full = self.uses_map.get(head)
        if full:
            krate = full.split("::")[0]
            if krate in self.STD_CRATES:
                return "std", {}
            if krate in ("crate", "self", "super"):
                return "repo", {}
            return "third_party", {"module": krate}
        if head in self.STD_HEADS:
            return "std", {}
        return None, {}

    def _seq_uses(self, fn):
        """decl id -> uses that R-STATUS-1.2 accepts, visible in the tree: iterated by a for-each loop (`for x in
        v`, `for x in &v`), subscripted by an integer literal or by the variable of a `for i in a..b` loop."""
        cache = getattr(fn, "_sequses", None)
        if cache is not None:
            return cache
        cache = {}
        body = fn.body
        if body is not None:
            for n in walk(body):
                if n.type != "identifier":
                    continue
                d = resolve(fn.decls, text(n), n.start_byte)
                if d is None or d.node.id == n.id:
                    continue
                p = n.parent
                while p is not None and p.type in ("reference_expression", "parenthesized_expression"):
                    p = p.parent
                if p is None:
                    continue
                if p.type == "for_expression" and field(p, "value") is not None and \
                        n.start_byte >= field(p, "value").start_byte and n.end_byte <= field(p, "value").end_byte and \
                        unparen(field(p, "value")) is not None and \
                        (unparen(field(p, "value")).id == n.id or (unparen(field(p, "value")).type == "reference_expression"
                                                                   and named_children(unparen(field(p, "value")))[-1].id == n.id)):
                    cache.setdefault(d.id, []).append({"kind": "foreach", "anchor": self.a(p.children[0]), "lvl": "P1"})
                elif p.type == "index_expression" and named_children(p) and named_children(p)[0].id == n.id and \
                        len(named_children(p)) == 2:
                    ix = unparen(named_children(p)[1])
                    ok = ix is not None and ix.type == "integer_literal"
                    if ix is not None and ix.type == "identifier":
                        di = resolve(fn.decls, text(ix), ix.start_byte)
                        if di is not None and di.kind == "loop_var" and di.init is not None and \
                                unparen(di.init) is not None and unparen(di.init).type == "range_expression":
                            ok = True
                    if ok:
                        cache.setdefault(d.id, []).append({"kind": "int_subscript", "anchor": self.a(self._bracket(p), "["),
                                                           "lvl": "P1"})
        fn._sequses = cache
        return cache

    def _status_facts(self, site, v, node, ctx):
        """Facts behind the three-valued site status (IR 2 §16.2): where the binding is declared, where the
        types come from, whether the value is a call result, the R-STATUS-1.2 uses of the same value, and what
        the front end searched. Observations only; the engine decides the status."""
        fn = ctx.fn
        b = v.get("binding")
        searched = ["declaration", "uses"]
        if b is not None:
            if node.type == "identifier":
                d = resolve(fn.decls, text(node), node.start_byte)
                if d is not None:
                    b["declared_in"] = "same_file"
                    b["decl_at"] = {"path": self.path, "line": d.node.start_point[0] + 1}
                    uses = [u for u in self._seq_uses(fn).get(d.id, []) if u["anchor"] != site["anchor"]]
                    if uses:
                        v["sequence_uses"] = uses
                elif text(node) in self.consts or text(node) in self.statics:
                    nd = self.consts.get(text(node)) or self.statics.get(text(node))
                    b["declared_in"] = "same_file"
                    b["decl_at"] = {"path": self.path, "line": nd.start_point[0] + 1}
                else:
                    b["declared_in"] = "other_file" if text(node) in self.uses_map else "not_found"
            elif node.type in ("field_expression",):
                st = self._struct_of(site, field(node, "value"), ctx) if self.want("P2") else None
                fname = text(field(node, "field"))
                if st and fname in self.structs.get(st, {}):
                    b["declared_in"] = "same_file"
                    b["decl_at"] = {"path": self.path, "line": self.structs[st][fname].start_point[0] + 1}
                elif st is None and self.want("P2"):
                    b["declared_in"] = "other_file"
        for tf in v.get("types", []) or []:
            if tf.get("lvl") != "P2" or "origin" in tf:
                continue
            o, ex = self._tf_origin(tf)
            if o:
                tf["origin"] = o
                tf.update(ex)

        # value produced by a call (`let x = serde_json::from_str(..)?`, `foo().bar`)
        call = unparen(node)
        if call is not None and call.type == "identifier" and b is not None:
            d = resolve(fn.decls, text(call), call.start_byte)
            call = unparen(d.init) if d is not None and d.init is not None and d.kind == "local" else None
        while call is not None and call.type in ("try_expression", "field_expression", "await_expression"):
            call = unparen(named_children(call)[0]) if call.type != "field_expression" else unparen(field(call, "value"))
        if call is not None and call.type == "call_expression":
            fc = self._from_call(call, ctx)
            if fc and not self.want("P2") and fc.get("origin") not in (None, "repo"):
                fc.pop("origin", None)        # std/third-party origin comes from imports and tables (P2)
                fc.pop("module", None)
            if fc:
                v["from_call"] = fc
        v["searched"] = searched + (["repository"] if self.oracle is not None and any(
            t.get("via") == "compiler" for t in v.get("types", []) or []) else [])


    def _tf_origin(self, tf):
        if True:
            o, ex = self._type_origin(tf.get("canonical") or tf.get("spelled"))
            sp = re.sub(r"^(&\s*(mut\s+)?|'\w+\s+)*", "", (tf.get("spelled") or "").strip())
            m = re.match(r"^(?:::)?([A-Za-z_]\w*)::", sp)
            if m and (o is None or o == "std"):
                # a path-qualified spelling names its crate (`tokio_postgres::Row`, `std::path::PathBuf`)
                k = m.group(1)
                if k in self.STD_CRATES:
                    o, ex = "std", {}
                elif k in ("crate", "self", "super", "Self"):
                    o, ex = "repo", {}
                elif k in self.uses_map and self.uses_map[k].split("::")[0] in self.STD_CRATES:
                    o, ex = "std", {}
                elif o is None:
                    o, ex = "third_party", {"module": self.uses_map.get(k, k).split("::")[0]}
            return o, ex

    def _external_module(self, e, ctx, depth=0):
        """Crate name when the syntax and same-file declarations show `e` to be a value of a third-party type:
        a local or parameter declared with such a type, a field of a same-file struct declared with one, or a
        local initialised from a call on such a value (`let client = self.pool.get().await?`)."""
        e = unparen(e)
        while e is not None and e.type in ("reference_expression", "try_expression", "await_expression") and \
                named_children(e):
            e = unparen(named_children(e)[-1] if e.type == "reference_expression" else named_children(e)[0])
        if e is None or depth > 4:
            return None
        tfs = []
        if e.type == "identifier":
            d = resolve(ctx.fn.decls, text(e), e.start_byte)
            if d is None:
                return None
            tfs = [t for t in self._decl_types(d, ctx) if t.get("lvl") == "P2"]
            if not tfs and d.kind == "local" and d.init is not None:
                i = unparen(d.init)
                while i is not None and i.type in ("try_expression", "await_expression") and named_children(i):
                    i = unparen(named_children(i)[0])
                if i is not None and i.type == "call_expression":
                    fc = self._from_call(i, ctx, depth + 1)
                    if fc and fc.get("origin") == "third_party":
                        return fc.get("module")
        elif e.type == "field_expression":
            st = self._struct_of(None, field(e, "value"), ctx)
            tn = self.structs.get(st, {}).get(text(field(e, "field"))) if st else None
            if tn is not None:
                tfs = [self._type_from_node(tn, "declaration", ctx)]
        elif e.type == "call_expression":
            fc = self._from_call(e, ctx, depth + 1)
            if fc and fc.get("origin") == "third_party":
                return fc.get("module")
        for tf in tfs:
            org, ex = self._tf_origin(tf)
            if org == "third_party":
                return ex.get("module") or "unknown"
        return None

    def _from_call(self, call, ctx, depth=0):
        f, _ = self._method_parts(call)
        while f is not None and f.type == "generic_function":
            f = field(f, "function")
        if f is None:
            return None
        if f.type == "field_expression":
            nm = text(field(f, "field"))
            if nm in ("unwrap", "expect", "clone", "to_owned", "unwrap_or_default"):
                inner = unparen(field(f, "value"))
                if inner is not None and inner.type == "call_expression":
                    return self._from_call(inner, ctx, depth + 1)
            o = {"name": nm, "lvl": "P1"}
            d = self._same_file_decl(call, ctx)
            if d is not None:
                o["origin"] = "repo"
            elif self.want("P2"):
                # a method of a receiver whose declared type is third-party (`client.query(..)` with
                # `client: &tokio_postgres::Client`): the result is an external value
                mod = self._external_module(field(f, "value"), ctx, depth)
                if mod:
                    o["origin"], o["module"] = "third_party", mod
            return o
        if f.type in ("identifier", "scoped_identifier"):
            sp = re.sub(r"\s+", "", text(f))
            o = {"name": sp.split("::")[-1], "qualified": sp, "lvl": "P1"}
            first = sp.split("::")[0]
            if f.type == "identifier" and sp in getattr(self, "_fn_items", {}):
                o["origin"] = "repo"
            elif first in self.STD_CRATES or first in self.STD_HEADS:
                o["origin"] = "std"
            elif first in ("crate", "self", "super", "Self"):
                o["origin"] = "repo"
            elif first in self.structs or first in self.enums:
                o["origin"] = "repo"
            elif first in self.uses_map:
                k = self.uses_map[first].split("::")[0]
                if k in self.STD_CRATES:
                    o["origin"] = "std"
                elif k in ("crate", "self", "super"):
                    o["origin"] = "repo"
                else:
                    o["origin"] = "third_party"
                    o["module"] = k
            return o
        return None

    PRIMS = {"u8", "u16", "u32", "u64", "u128", "usize", "i8", "i16", "i32", "i64", "i128", "isize", "f32", "f64",
             "char", "bool"}

    def _scalar_expr(self, node, depth=0):
        """The syntax shows a number: a cast to a primitive, a primitive's associated constant (`u32::MAX`), or
        arithmetic whose operator or operand is numeric (`/`, `*`, `%`, shifts; an operand that is a literal,
        a cast or such a constant). `+`, `-`, `|`, `&`, `^` alone are not enough (String and set operators)."""
        n = unparen(node)
        if n is None or depth > 6:
            return False
        t = n.type
        if t in ("integer_literal", "float_literal"):
            return True
        if t == "type_cast_expression":
            return text(field(n, "type")) in self.PRIMS
        if t == "scoped_identifier":
            return text(field(n, "path")) in self.PRIMS
        if t == "unary_expression" and text(n).startswith("-"):
            return self._scalar_expr(named_children(n)[0], depth + 1) if named_children(n) else False
        if t == "binary_expression":
            op = text(n.child_by_field_name("operator"))
            if op in ("/", "*", "%", "<<", ">>"):
                return True
            if op in ("+", "-"):
                return self._scalar_expr(field(n, "left"), depth + 1) or self._scalar_expr(field(n, "right"), depth + 1)
        return False

    def _reassigned(self, fn, d, pos):
        for a in fn.assigns.get(d.id, []):
            if d.start <= a.start_byte < pos:
                return True
        return False

    def _type_from_node(self, tnode, via, ctx, depth=0):
        sp = text(tnode)
        fn = ctx.fn
        core = tnode
        while core is not None and core.type == "reference_type":
            core = field(core, "type")
        gp = None
        if core is not None:
            ct = text(core)
            if ct in fn.generic_names:
                gp = ct
            elif core.type == "abstract_type":
                gp = None
            # same-file type alias
            if ct in self.aliases and depth < 3:
                inner = self._type_from_node(self.aliases[ct], via, ctx, depth + 1)
                inner["spelled"] = sp
                return inner
            head = re.sub(r"<.*", "", ct)
            if head in self.uses_map and "::" not in head:
                full = self.uses_map[head]
                if full.split("::")[-1] != head:          # `use x::HashMap as Map`
                    sp = sp.replace(head, full.split("::")[-1], 1)
        return rtypes.type_fact(sp, via, "P2", generic_param=gp)

    def _decl_types(self, d, ctx):
        """P2 types of a declaration (declared, literal, constructor) and P3/F compiler type."""
        out = []
        fn = ctx.fn
        if self.want("P2"):
            if d.type_node is not None and d.tuple_index in ((), None):
                out.append(self._type_from_node(d.type_node, "declaration", ctx))
            elif d.type_node is not None and d.type_node.type == "tuple_type" and d.tuple_index:
                tn = named_children(d.type_node)
                if d.tuple_index[0] < len(tn):
                    out.append(self._type_from_node(tn[d.tuple_index[0]], "declaration", ctx))
            elif d.init is not None:
                init = unparen(d.init)
                if d.tuple_index and init is not None and init.type == "tuple_expression":
                    cs = named_children(init)
                    init = cs[d.tuple_index[0]] if d.tuple_index[0] < len(cs) else None
                t = self._init_type(init, ctx) if init is not None and not d.tuple_index or (
                    init is not None and d.tuple_index and init.type != "tuple_expression") else None
                if t:
                    out.append(t)
        if self.want("P2") and d.kind == "closure_param" and not d.tuple_index:
            t = self._closure_param_p2(d, ctx)
            if t is not None:
                out.append(t)
        if self.oracle is not None and not (ctx.macro and ctx.macro.get("role") == "body"):
            t = self.oracle.local_type(self.path, d.node)
            if t and "{type error}" not in t:
                core = rtypes.strip_refs(t)
                out.append(rtypes.type_fact(t, "compiler", self.olvl,
                                            generic_param=core if core in fn.generic_names else None))
        return out

    def _closure_param_p2(self, d, ctx):
        """`v.chunks(k).map(|c| ..)`, `v.windows(k).map(|w| ..)`: the closure parameter is a slice
        `&[T]` of the receiver's element type (library return of the table, local inference)."""
        cl = d.node
        while cl is not None and cl.type != "closure_expression":
            cl = cl.parent
        if cl is None:
            return None
        args = cl.parent
        call = args.parent if args is not None and args.type == "arguments" else None
        if call is None or call.type != "call_expression":
            return None
        f, _ = self._method_parts(call)
        if f is None or f.type != "field_expression":
            return None
        prev = unparen(field(f, "value"))
        if prev is None or prev.type != "call_expression":
            return None
        g, _ = self._method_parts(prev)
        if g is None or g.type != "field_expression" or text(field(g, "field")) not in ("chunks", "chunks_exact",
                                                                                         "windows", "rchunks"):
            return None
        base = unparen(field(g, "value"))
        if base is None or base.type != "identifier":
            return None
        bd = resolve(ctx.fn.decls, text(base), base.start_byte)
        if bd is None or bd.kind == "closure_param":
            return None
        for tf in self._decl_types(bd, ctx):
            if tf.get("lvl") == "P2" and tf.get("element"):
                h, _ = rtypes.head_and_args(tf.get("canonical") or "")
                if h in ("Vec", "[;]", "&[]", "[]", "&mut [", "SmallVec") or h.startswith("&"):
                    return rtypes.type_fact("&[%s]" % tf["element"], "inference", "P2")
        return None

    def _init_type(self, init, ctx):
        """Type of an initialiser visible in the file: literal, constructor, library return (P2)."""
        if init is None:
            return None
        # `TcpListener::bind(a).unwrap()`, `File::open(p)?`, `.expect("..")`: the Ok/Some type of a typed call
        # (library return of the table or a same-file declaration); defect F-LOOPSRC
        inner = None
        if init.type == "try_expression" and named_children(init):
            inner = unparen(named_children(init)[0])
        elif init.type == "call_expression":
            f, _ = self._method_parts(init)
            if f is not None and f.type == "field_expression" and text(field(f, "field")) in ("unwrap", "expect") and \
                    len(named_children(field(init, "arguments"))) <= 1:
                inner = unparen(field(f, "value"))
        if inner is not None:
            it = self._init_type(inner, ctx)
            can = (it or {}).get("canonical") or ""
            m = re.match(r"^(?:(?:std::)?io::)?(Result|Option)<(.+)>$", can)
            if m:
                body = m.group(2)
                depth, cut = 0, len(body)
                for i, ch in enumerate(body):
                    if ch in "<([":
                        depth += 1
                    elif ch in ">)]":
                        depth -= 1
                    elif ch == "," and depth == 0:
                        cut = i
                        break
                return rtypes.type_fact(body[:cut].strip(), "library_return" if it.get("via") == "library_return"
                                        else it.get("via", "inference"), "P2")
            return None
        t = init.type
        if t.endswith("_literal") or t == "boolean_literal":
            lt = rtypes.literal_type(text(init))
            if lt:
                return rtypes.type_fact(lt, "literal", "P2")
        if t == "macro_invocation" and macro_name(init).split("::")[-1] == "vec":
            reg = self.macro_args.regions.get(init.start_byte) if self.macro_args else None
            el = "_"
            if reg:
                arr = reg[1][0] if reg[1] else None
                cs = named_children(arr) if arr is not None else []
                if cs and cs[0].type.endswith("literal"):
                    el = rtypes.literal_type(text(cs[0])) or "_"
            return rtypes.type_fact("Vec<%s>" % el, "constructor", "P2")
        if t == "array_expression":
            cs = named_children(init)
            el = rtypes.literal_type(text(cs[0])) if cs and cs[0].type.endswith("literal") else "_"
            semi = b";" in init.text
            n = text(cs[1]) if semi and len(cs) == 2 else str(len(cs))
            return rtypes.type_fact("[%s; %s]" % (el or "_", n), "literal", "P2")
        if t == "call_expression":
            fnode = field(init, "function")
            if fnode is not None and fnode.type in ("scoped_identifier", "generic_function"):
                ft = text(fnode)
                m = re.match(r"^(?:[A-Za-z_][\w:]*::)?([A-Z]\w*)(<[^:]*>)?::(new|with_capacity|default|from|from_iter|"
                             r"with_hasher|new_in)$", re.sub(r"\s+", "", ft))
                if m:
                    head = m.group(1)
                    targs = m.group(2) or ""
                    if head in ("Vec", "VecDeque", "LinkedList", "HashMap", "HashSet", "BTreeMap", "BTreeSet",
                                "BinaryHeap", "String", "SmallVec"):
                        if not targs:
                            targs = "" if head == "String" else ("<_, _>" if head in ("HashMap", "BTreeMap") else "<_>")
                        return rtypes.type_fact(head + targs, "constructor", "P2")
                    if head in self.structs:
                        return rtypes.type_fact(head + targs, "constructor", "P2")
                # library returns of the table (callee name)
                last = ft.split("::")[-1]
                for e in LIB_RETURNS:
                    c = e.get("callee", "")
                    if c.startswith("$"):
                        continue
                    if c == ft or c.split("::")[-1] == last and ("::" in ft):
                        can = e.get("returns", {}).get("canonical")
                        if can:
                            return {"canonical": can.replace("$F", "_").replace("$T", "_").replace("$B", "_"),
                                    "via": "library_return", "lvl": "P2"}
        if t == "call_expression":
            fnode = field(init, "function")
            if fnode is not None and fnode.type == "field_expression" and \
                    text(field(fnode, "field")) in ("clone", "to_vec", "to_owned") and \
                    not named_children(field(init, "arguments")):
                recv = unparen(field(fnode, "value"))
                if recv is not None and recv.type == "identifier":
                    d = resolve(ctx.fn.decls, text(recv), recv.start_byte)
                    if d is not None:
                        for tf in self._decl_types(d, ctx):
                            if tf.get("lvl") == "P2" and tf.get("canonical"):
                                can = tf["canonical"]
                                if text(field(fnode, "field")) == "to_vec":
                                    el = tf.get("element")
                                    if not el:
                                        break
                                    can = "Vec<%s>" % el
                                return {"canonical": can, "via": "inference", "lvl": "P2",
                                        **({"element": rtypes.element_of(can)} if rtypes.element_of(can) else {})}
            rt = self._same_file_return(init, ctx)
            if rt is not None:
                return rt
        if t == "range_expression":
            cs = named_children(init)
            lit = next((rtypes.literal_type(text(c)) for c in cs if c.type == "integer_literal"), None) or "{integer}"
            if len(cs) == 1 and init.text.rstrip().endswith(b".."):
                return rtypes.type_fact("RangeFrom<%s>" % lit, "library_return", "P2")
            return rtypes.type_fact(("RangeInclusive<%s>" if b"..=" in init.text else "Range<%s>") % lit,
                                    "library_return", "P2")
        if t == "struct_expression":
            nm = text(field(init, "name"))
            return rtypes.type_fact(nm, "constructor", "P2")
        # `None`, `Some(x)`, `Ok(x)`, `Err(e)` (defect F-TEMPTYPE): constructors of the prelude's Option/Result
        if t == "identifier" and text(init) == "None":
            return rtypes.type_fact("Option<_>", "constructor", "P2")
        if t == "call_expression" and field(init, "function") is not None and \
                text(field(init, "function")) in ("Some", "Ok", "Err"):
            return rtypes.type_fact("Option<_>" if text(field(init, "function")) == "Some" else "Result<_, _>",
                                    "constructor", "P2")
        if t == "type_cast_expression":
            return rtypes.type_fact(text(field(init, "type")), "declaration", "P2")
        return None

    def _struct_of(self, site, base, ctx, depth=0):
        """Name of the same-file struct that `base` (an expression) has, from P2 facts: `self` in an impl of
        a same-file struct, a local or parameter declared with that type, a field of such a value
        (defect F-SAMEFILE: fields of non-self values)."""
        base = unparen(base)
        while base is not None and base.type in ("reference_expression", "unary_expression") and named_children(base):
            base = unparen(named_children(base)[-1])
        if base is None or depth > 4:
            return None
        if base.type == "self":
            if ctx.fn.impl is None and getattr(ctx.fn, "parent", None) is not None:
                impl = getattr(ctx.fn.parent, "impl", None)
            else:
                impl = ctx.fn.impl
            if impl is None:
                return None
            st = re.sub(r"<.*", "", rtypes.clean(text(field(impl, "type"))))
            return st if st in self.structs else None
        cands = []
        if base.type == "identifier":
            d = resolve(ctx.fn.decls, text(base), base.start_byte)
            if d is None:
                return None
            for tf in self._decl_types(d, ctx):
                if tf.get("lvl") == "P2":
                    cands.append(tf.get("canonical") or tf.get("spelled") or "")
        elif base.type == "field_expression":
            st = self._struct_of(site, field(base, "value"), ctx, depth + 1)
            tn = self.structs.get(st, {}).get(text(field(base, "field"))) if st else None
            if tn is not None:
                cands.append(text(tn))
        for c in cands:
            h = re.sub(r"<.*", "", rtypes.strip_refs(c)).strip()
            if h in self.aliases:
                h = text(self.aliases[h])
            h = re.sub(r"<.*", "", rtypes.strip_refs(h or "")).strip()
            if h in self.structs:
                return h
        return None

    def _same_file_decl(self, call, ctx):
        """Resolution fact (v2 front-end fact F6) for a callee defined in this file: a free function called by
        name (P1: the tree shows the definition), a method on `self` inside an impl of a same-file type (P1),
        or a method on a value whose same-file struct type is declared (P2). origin `repo`, with the line."""
        fnode = field(call, "function")
        if fnode is not None and fnode.type == "generic_function":
            fnode = field(fnode, "function")
        if fnode is None:
            return None
        if fnode.type == "identifier":
            item = getattr(self, "_fn_items", {}).get(text(fnode))
            if item is None or resolve(ctx.fn.decls, text(fnode), fnode.start_byte) is not None:
                return None
            return {"qualified": text(fnode), "origin": "repo", "lvl": "P1", "kind": "function",
                    "path": self.path, "line": item.start_point[0] + 1}
        if fnode.type == "field_expression":
            base = unparen(field(fnode, "value"))
            st = self._struct_of(None, base, ctx) if self.want("P2") or (base is not None and base.type == "self") \
                else None
            if not st and base is not None and base.type == "self":
                impl = ctx.fn.impl or getattr(getattr(ctx.fn, "parent", None), "impl", None)
                st = re.sub(r"<.*", "", rtypes.clean(text(field(impl, "type")))) if impl is not None else None
            mname = text(field(fnode, "field"))
            item = self.methods.get((st, mname)) if st else None
            if item is None:
                return None
            lvl = "P1" if base is not None and base.type == "self" else "P2"
            if not self.want(lvl):
                return None
            prm = field(item, "parameters")
            sp = next((c for c in named_children(prm) if c.type == "self_parameter"), None) if prm is not None else None
            o = {"qualified": "%s::%s" % (st, mname), "origin": "repo", "lvl": lvl, "kind": "method",
                 "path": self.path, "line": item.start_point[0] + 1, "owner": st}
            if sp is not None:
                o["mutating"] = b"mut" in sp.text
            return o
        return None

    def _same_file_return(self, call, ctx):
        """Declared return type of a non-generic function or method defined in this file (P2): free
        functions, `Type::f(..)`, and `x.m(..)` where `x` has a same-file struct type (`self.entries()`;
        defect F-SAMEFILE)."""
        fnode = field(call, "function")
        if fnode is not None and fnode.type in ("field_expression", "scoped_identifier"):
            if fnode.type == "field_expression":
                st = self._struct_of(None, field(fnode, "value"), ctx)
                mname = text(field(fnode, "field"))
            else:
                st = text(field(fnode, "path")) if field(fnode, "path") is not None else None
                st = "" if st is None else re.sub(r"<.*", "", st)
                if st == "Self" and ctx.fn.impl is not None:
                    st = re.sub(r"<.*", "", rtypes.clean(text(field(ctx.fn.impl, "type"))))
                mname = text(field(fnode, "name"))
            item = self.methods.get((st, mname)) if st else None
            if item is None or field(item, "type_parameters") is not None:
                return None
            rt = field(item, "return_type")
            if rt is None or "Self" in text(rt) or "impl " in text(rt):
                return None
            return self._type_from_node(rt, "declaration", ctx)
        if fnode is None or fnode.type != "identifier":
            return None
        nm = text(fnode)
        item = self._fn_items.get(nm) if hasattr(self, "_fn_items") else None
        if item is None or field(item, "type_parameters") is not None:
            return None
        rt = field(item, "return_type")
        if rt is None:
            return None
        return self._type_from_node(rt, "declaration", ctx)

    def _init_of(self, site, d, use_node, ctx):
        """binding.init (ir.md 5.3) for a local initialised in the same function."""
        if d.kind != "local" or d.init is None:
            return None
        init = unparen(d.init)
        if d.tuple_index:
            if init is not None and init.type == "tuple_expression":
                cs = named_children(init)
                init = cs[d.tuple_index[0]] if d.tuple_index[0] < len(cs) else None
            else:
                return {"kind": "other", "lvl": "P1"}
        if init is None:
            return None
        while init.type == "try_expression":
            init = unparen(named_children(init)[0])
        o = {"lvl": "P1"}
        top = self._chain_top_of(init)
        if top is not None and top.id in self.site_of_node:
            o["kind"] = "site_result"
            o["site"] = self.site_of_node[top.id]
        if init.type == "call_expression":
            fnode, _ = self._method_parts(init)      # `x.iter().collect::<Vec<_>>()`: through the turbofish
            if fnode is not None and fnode.type == "field_expression":
                m = text(field(fnode, "field"))
                recv = field(fnode, "value")
                kinds = {"clone": "clone", "to_vec": "to_vec", "collect": "collect", "to_owned": "clone"}
                if m in kinds:
                    o["kind"] = kinds[m]
                    if m in ("clone", "to_vec", "to_owned"):
                        o["of"] = self.vid(site, recv, ctx)
                    elif m == "collect":
                        b = unparen(recv)       # the collected value: base of the pipeline (`files.iter().collect()`)
                        while b is not None and b.type == "call_expression":
                            bf, _ = self._method_parts(b)
                            if bf is None or bf.type != "field_expression":
                                break
                            b = unparen(field(bf, "value"))
                        if b is not None and b.type in ("identifier", "field_expression", "self"):
                            o["of"] = self.vid(site, b, ctx)
                    o["first_use_is_this_site"] = self._first_use(ctx.fn, d, use_node)
                    if top is not None and top.id in self.site_of_node:
                        o["site"] = self.site_of_node[top.id]
                elif "kind" not in o:
                    o["kind"] = "call"
            elif "kind" not in o:
                o["kind"] = "call"
        elif init.type in ("integer_literal", "float_literal", "string_literal", "boolean_literal"):
            o["kind"] = "literal"
        elif init.type == "identifier":
            o["kind"] = "copy"
            o["of"] = self.vid(site, init, ctx)
            o["first_use_is_this_site"] = self._first_use(ctx.fn, d, use_node)
        elif init.type == "macro_invocation" and macro_name(init).split("::")[-1] == "vec":
            o["kind"] = "literal" if b";" not in init.text else "sized"
        elif "kind" not in o:
            o["kind"] = "other"
        return o

    def _first_use(self, fn, d, use_node):
        """Is `use_node` the first use of `d` after its declaration?"""
        root = fn.body
        first = None
        for n in walk(root):
            if n.type == "identifier" and text(n) == d.name and n.start_byte >= d.start and n.id != d.node.id:
                if resolve(fn.decls, d.name, n.start_byte) is d:
                    if first is None or n.start_byte < first.start_byte:
                        first = n
        return first is not None and first.start_byte == use_node.start_byte

    # ------------------------------------------------------------------ chains
    def _chain_top_of(self, n):
        """The top node of the maximal chain whose base or result is `n` (n itself if a chain top)."""
        n = unparen(n)
        if n is None:
            return None
        if n.type in ("call_expression", "index_expression"):
            return n
        if n.type == "try_expression":
            return self._chain_top_of(named_children(n)[0])
        return None

    def _is_chain_top(self, n):
        """A call that is not the receiver of a further method call (maximal chain)."""
        p = n.parent
        while p is not None and p.type in ("parenthesized_expression", "try_expression"):
            n, p = p, p.parent
        if p is not None and p.type == "field_expression" and field(p, "value") is not None and \
                field(p, "value").id == n.id:
            gp = p.parent
            if gp is not None and gp.type == "generic_function":
                gp = gp.parent
            if gp is not None and gp.type == "call_expression":
                return False
        return True

    def _is_free_subscript(self, n):
        """A subscript that is a site of its own (not a chain base, not inside another subscript base)."""
        p = n.parent
        while p is not None and p.type in ("parenthesized_expression",):
            p = p.parent
        if p is not None and p.type == "field_expression" and field(p, "value") is not None:
            gp = p.parent
            if gp is not None and gp.type in ("call_expression", "generic_function"):
                # `m[i].len()`, `v[1..].iter()`: base of a method chain, which is the candidate; but when no
                # stage of that chain is a table name the chain is no candidate and the subscript would be
                # lost (`ciphertexts[0].as_ref()`, defect F-SUBSCRECV)
                cs = named_children(n)
                if len(cs) == 2 and unparen(cs[1]) is not None and unparen(cs[1]).type != "range_expression":
                    top = gp if gp.type == "call_expression" else gp.parent
                    while top is not None and not self._is_chain_top(top):
                        q = top.parent
                        while q is not None and q.type in ("parenthesized_expression", "try_expression",
                                                           "field_expression", "generic_function"):
                            q = q.parent
                        if q is None or q.type != "call_expression":
                            break
                        top = q
                    names = set()
                    x = top
                    while x is not None and x.type in ("call_expression", "try_expression", "parenthesized_expression"):
                        if x.type == "call_expression":
                            f, _ = self._method_parts(x)
                            if f is None or f.type != "field_expression":
                                break
                            names.add(text(field(f, "field")))
                            x = unparen(field(f, "value"))
                        else:
                            x = named_children(x)[0] if named_children(x) else None
                    if not (names & TABLE_NAMES):
                        return True
                return False
        if p is not None and p.type == "index_expression" and named_children(p) and named_children(p)[0].id == n.id:
            return False       # `m[i][j]`: the outer subscript is the site (value m[i] derived)
        if p is not None and p.type == "reference_expression":
            pp = p.parent
            if pp is not None and pp.type == "field_expression":
                return False
        return True

    def _stages(self, site, top, ctx):
        """Stages of the chain rooted at `top`, in data-flow order (argument pipelines first)."""
        stages = []
        base_vid = self._collect(site, top, ctx, stages)
        return stages, base_vid

    def _method_parts(self, call):
        f = field(call, "function")
        targs = None
        if f is not None and f.type == "generic_function":
            targs = field(f, "type_arguments")
            f = field(f, "function")
        return f, targs

    def _collect(self, site, n, ctx, stages):
        """Append stages for expression n; return the receiver reference ('stage:k' or a vid)."""
        n = unparen(n)
        while n is not None and n.type == "try_expression":
            n = unparen(named_children(n)[0])
        if n is None:
            return None
        if n.type == "call_expression":
            f, targs = self._method_parts(n)
            if f is not None and f.type == "field_expression":
                recv = self._collect(site, field(f, "value"), ctx, stages)
                name_node = field(f, "field")
                st = {"name": text(name_node), "spelled": text(name_node), "syntax": "method",
                      "anchor": self.a(name_node), "receiver": recv, "lvl": "P1"}
                args = field(n, "arguments")
                st["args"] = self._args(site, args, ctx, stages)
                st["arity"] = len([c for c in named_children(args) if c.type not in ("line_comment", "block_comment")]) \
                    if args is not None else 0
                if targs is not None:
                    st["x_turbofish"] = text(targs)
                self._stage_types(st, name_node, n, stages, recv, site, ctx)
                stages.append(st)
                return "stage:%d" % (len(stages) - 1)
            if f is not None and f.type in ("scoped_identifier", "identifier"):
                last = text(field(f, "name")) if f.type == "scoped_identifier" else text(f)
                if last in FREE_SEQ_FNS and last in TABLE_NAMES | FREE_SEQ_FNS:
                    name_node = field(f, "name") if f.type == "scoped_identifier" else f
                    st = {"name": last, "spelled": text(f), "syntax": "call", "anchor": self.a(name_node),
                          "lvl": "P1"}
                    q = text(field(f, "path")) if f.type == "scoped_identifier" and field(f, "path") is not None else None
                    if q:
                        st["qualifier"] = q
                    args = field(n, "arguments")
                    st["args"] = self._args(site, args, ctx, stages)
                    st["arity"] = len(named_children(args)) if args is not None else 0
                    self._call_decl(st, n)
                    stages.append(st)
                    return "stage:%d" % (len(stages) - 1)
            return self.vid(site, n, ctx)
        if n.type == "index_expression":
            cs = named_children(n)
            rng, via_const = self._range_index(cs[1], ctx) if len(cs) == 2 else (None, False)
            if rng is not None:
                recv = self._collect(site, cs[0], ctx, stages)
                lb = self._bracket(n)
                ra = self._range_arg(site, recv, rng, cs[0], ctx)
                if via_const:
                    for side in ("lo", "hi"):
                        if ra[side].get("k") == "literal":
                            ra[side]["k"] = "constant"
                    ra["x_named_constant"] = text(unparen(cs[1]))
                st = {"name": "[", "spelled": "[", "syntax": "subscript", "anchor": self.a(lb, "["),
                      "receiver": recv, "lvl": "P1", "args": [ra]}
                stages.append(st)
                return "stage:%d" % (len(stages) - 1)
            return self.vid(site, n, ctx)
        return self.vid(site, n, ctx)

    STRINGY_CALLS = {"to_string", "to_owned", "clone", "into_owned", "to_uppercase", "to_lowercase", "trim",
                     "repeat", "replace"}

    def _stringy(self, e, ctx, depth=0):
        """The syntax (P1) or the same-file declaration (P2) shows a string operand."""
        e = unparen(e)
        if e is None or depth > 4:
            return False
        if e.type in ("string_literal", "raw_string_literal"):
            return True
        if e.type == "macro_invocation" and macro_name(e).split("::")[-1] == "format":
            return True
        if e.type == "reference_expression" and named_children(e):
            return self._stringy(named_children(e)[-1], ctx, depth + 1)
        if e.type == "call_expression":
            f, _ = self._method_parts(e)
            if f is not None and f.type == "scoped_identifier" and text(f) in ("String::from", "String::new"):
                return True
            if f is not None and f.type == "field_expression" and text(field(f, "field")) in ("to_string",):
                return True
        if e.type == "binary_expression" and text(e.child_by_field_name("operator")) == "+":
            return self._stringy(field(e, "left"), ctx, depth + 1)
        if self.want("P2"):
            base = e
            if base.type == "call_expression":
                f, _ = self._method_parts(base)
                if f is not None and f.type == "field_expression" and text(field(f, "field")) in self.STRINGY_CALLS:
                    base = unparen(field(f, "value"))
            if base is not None and base.type == "identifier":
                d = resolve(ctx.fn.decls, text(base), base.start_byte)
                if d is not None:
                    for tf in self._decl_types(d, ctx):
                        c = rtypes.strip_refs(tf.get("canonical") or "") or ""
                        if tf.get("lvl") == "P2" and c in ("String", "&str", "str", "Cow<str>"):
                            return True
        return False

    def _is_string_concat(self, n, ctx):
        op = text(n.child_by_field_name("operator"))
        if op not in ("+", "+="):
            return False
        if n.type == "binary_expression":
            p = n.parent
            while p is not None and p.type == "parenthesized_expression":
                p = p.parent
            if p is not None and p.type == "binary_expression" and text(p.child_by_field_name("operator")) == "+" and \
                    unparen(field(p, "left")) is not None and unparen(field(p, "left")).id == n.id:
                return False          # inner `+` of `a + b + c`: part of the outer site
        return self._stringy(field(n, "left"), ctx) or self._stringy(field(n, "right"), ctx)

    def _concat_site(self, n, ctx):
        """`a.clone() + b`, `s.to_owned() + ".txt"`, `s += t` on strings: one operator stage per `+` in
        data-flow order (inner first), anchored on the outermost operator token."""
        spine = []
        x = n
        while x is not None and x.type in ("binary_expression", "compound_assignment_expr") and \
                text(x.child_by_field_name("operator")) in ("+", "+="):
            spine.append(x)
            if x.type == "compound_assignment_expr":
                break
            l = unparen(field(x, "left"))
            if l is None or l.type != "binary_expression" or text(l.child_by_field_name("operator")) != "+":
                break
            x = l
        spine.reverse()
        opn = n.child_by_field_name("operator")
        site = self.new_site("chain", opn, ctx)
        recv = self.vid(site, field(spine[0], "left"), ctx)
        stages = []
        for k, b in enumerate(spine):
            o = b.child_by_field_name("operator")
            st = {"name": text(o), "spelled": text(o), "syntax": "operator", "anchor": self.a(o),
                  "receiver": recv if k == 0 else "stage:%d" % (k - 1), "lvl": "P1",
                  "args": [self._arg(site, field(b, "right"), ctx, stages)], "arity": 1}
            a0 = st["args"][0]
            if a0.get("kind") == "literal" and a0.get("literal", "").startswith(("\"", "r\"", "r#")):
                a0["literal_kind"] = "string"
            stages.append(st)
        site["chain"] = {"stages": stages, "lvl": "P1"}
        self.site_of_node[n.id] = site["id"]
        site["result"] = self._result(site, n, ctx) if n.type == "binary_expression" else {"use": "discarded",
                                                                                           "lvl": "P1"}
        self._emit(site, n)

    def _destructure_site(self, n, ctx):
        """Slice patterns (`match v.as_slice() { [a, b] => .. }`, `let [a, b] = v[..]`): one access site per
        destructured value, stage syntax `pattern` (IR 2 §16.6), anchored on the first token of the
        destructured expression (schema R-ANCHOR-9)."""
        if n.type == "let_declaration":
            pats = [field(n, "pattern")]
            val = field(n, "value")
        else:
            val = field(n, "value")
            body = field(n, "body")
            pats = []
            for arm in named_children(body) if body is not None else []:
                if arm.type == "match_arm":
                    mp = field(arm, "pattern")
                    pats.extend(named_children(mp) if mp is not None and mp.type == "match_pattern" else [mp])
        sl = [p for p in pats if p is not None and p.type == "slice_pattern"]
        if not sl or val is None:
            return
        names = [c for c in named_children(sl[0]) if c.type not in ("remaining_field_pattern",) and text(c) != ".."]
        first = val
        while first.child_count and first.type != "identifier":
            first = first.children[0]
        site = self.new_site("chain", first, ctx)
        stages = []
        recv = self._collect(site, val, ctx, stages)
        st = {"name": "=", "spelled": "=", "syntax": "pattern", "anchor": self.a(first), "receiver": recv,
              "arity": len(names), "lvl": "P1",
              "args": [{"kind": "index", "index": {"terms": [], "const": 0, "k": "literal"}, "lvl": "P1"}]}
        stages.append(st)
        site["chain"] = {"stages": stages, "lvl": "P1"}
        site["result"] = {"use": "bound", "lvl": "P1", "x_pattern": text(sl[0])}
        if n.type == "match_expression":
            site["result"]["x_length_tested"] = True
        top = unparen(val)
        if top is not None:
            self.consumed.add(top.id)
            self.site_of_node[top.id] = site["id"]
        self._emit(site, val)

    def _const_of(self, e, ctx):
        """Value node of a same-file `const` named by identifier `e` (not shadowed by a local)."""
        e = unparen(e)
        if e is None or e.type not in ("identifier", "scoped_identifier"):
            return None
        nm = text(e) if e.type == "identifier" else text(field(e, "name"))
        if e.type == "scoped_identifier" and not re.match(r"^(Self|self|crate|super)?(::)?\w*$", text(field(e, "path")) or ""):
            return None
        if e.type == "identifier" and resolve(ctx.fn.decls, nm, e.start_byte) is not None:
            return None
        return self.consts.get(nm)

    def _range_index(self, e, ctx):
        """(range node, via_constant) when a subscript's index is a range: written in place, or a same-file
        `const R: Range<usize> = 22..27` named in the subscript (defect F-CONSTRANGE)."""
        u = unparen(e)
        if u is None:
            return None, False
        if u.type == "range_expression":
            return u, False
        v = unparen(self._const_of(u, ctx))
        if v is not None and v.type == "range_expression":
            return v, True
        return None, False

    def index_kind(self, e, ctx):
        """Index kind fact (codebook R-ACCESS, v2): (k, from_end). `literal`: an integer literal, also after the
        end-relative forms (`v[v.len() - 1]`); `constant`: built from same-file `const` items and literals;
        `variable`: anything else (locals, parameters, fields, calls). `from_end`: counted from `len()`."""
        e = unparen(e)
        if e is None:
            return "variable", False
        has_const, from_end = False, False
        for x in walk(e):
            if x.type in ("identifier", "scoped_identifier"):
                if x.parent is not None and x.parent.type == "scoped_identifier":
                    continue
                if x.parent is not None and x.parent.type == "field_expression" and x.parent.child_by_field_name("field") is x:
                    continue
                if self._const_of(x, ctx) is not None:
                    has_const = True
                    continue
                if x.type == "identifier" and text(x) in (getattr(self, "_sizes_tmp", None) or {}):
                    from_end = True
                    continue
                if x.type == "identifier" and x.parent is not None and x.parent.type == "field_expression":
                    # receiver of `.len()`: end-relative form
                    fe = x.parent
                    call = fe.parent
                    if call is not None and call.type == "call_expression" and text(field(fe, "field")) == "len":
                        from_end = True
                        continue
                return "variable", from_end
            elif x.type in ("call_expression",):
                f = field(x, "function")
                if not (f is not None and f.type == "field_expression" and text(field(f, "field")) == "len"):
                    return "variable", from_end
            elif x.type in ("field_expression",):
                if not (x.parent is not None and x.parent.type == "call_expression" and
                        text(field(x, "field")) == "len"):
                    return "variable", from_end
            elif x.type in ("index_expression", "macro_invocation", "self"):
                if x.type == "self" and x.parent is not None and x.parent.type == "field_expression":
                    continue
                return "variable", from_end
        return ("constant" if has_const else "literal"), from_end

    def _bracket(self, idx):
        for c in idx.children:
            if c.type == "[":
                return c
        return idx

    def _range_arg(self, site, recv, rng, base_node, ctx):
        cs = [c for c in rng.children if c.is_named]
        txt = rng.text
        dots = b"..=" if b"..=" in txt else b".."
        # which side is present
        lo = hi = None
        pos_dots = None
        for c in rng.children:
            if c.type in ("..", "..="):
                pos_dots = c.start_byte
        for c in cs:
            if pos_dots is not None and c.end_byte <= pos_dots:
                lo = c
            elif pos_dots is not None and c.start_byte >= pos_dots:
                hi = c
        src_txt = text(unparen(base_node))
        arg = {"kind": "range", "lvl": "P1"}
        if isinstance(recv, str) and not recv.startswith("stage:"):
            arg["value"] = recv
        arg["lo"] = self._bound_spec(lo, src_txt, 0)
        arg["hi"] = self._bound_spec(hi, src_txt, 1 if dots == b"..=" else 0)
        return arg

    def _bound_spec(self, e, src_txt, add):
        if e is None:
            return {"base": "absent"}
        lin = self.linear(e, set(), {})
        if lin is None:
            return {"base": "var", "k": "variable"}
        terms, const, base, of = lin
        if terms:
            return {"base": "var", "k": "variable"}
        if base == "end" and of == src_txt:
            return {"base": "end", "offset": const + add, "k": "literal"}
        if base == "end":
            return {"base": "var", "k": "variable"}
        if of is not None and (of == "var" or of.startswith("var:")):
            return {"base": "var", "k": "variable"}
        return {"base": "start", "offset": const + add, "k": "literal"}

    def _args(self, site, args, ctx, stages):
        out = []
        if args is None:
            return out
        for c in named_children(args):
            if c.type in ("line_comment", "block_comment", "attribute_item"):
                continue
            out.append(self._arg(site, c, ctx, stages))
        return out

    def _arg(self, site, c, ctx, stages):
        u = unparen(c)
        if u is None:
            return {"kind": "other", "text": text(c), "lvl": "P1"}
        t = u.type
        if t == "closure_expression":
            return {"kind": "closure", "closure": self._closure(site, u, ctx), "lvl": "P1"}
        if t.endswith("_literal") or t == "boolean_literal":
            o = {"kind": "literal", "literal": text(u), "lvl": "P1"}
            if t == "integer_literal":
                o["x_k"] = "literal"
            return o
        inner = u
        while inner.type in ("reference_expression",) and named_children(inner):
            inner = named_children(inner)[-1]
        inner = unparen(inner)
        if inner.type == "call_expression" and self._looks_like_pipeline(inner):
            ref = self._collect(site, inner, ctx, stages)
            self.consumed.add(inner.id)
            if isinstance(ref, str) and ref.startswith("stage:"):
                return {"kind": "stage", "stage": ref, "lvl": "P1"}
            return {"kind": "value", "value": ref, "lvl": "P1"}
        if inner.type == "identifier" and not self.is_meta(inner, ctx):
            d = resolve(ctx.fn.decls, text(inner), inner.start_byte)
            prod = self._producer_site(d)
            if prod is not None:
                return {"kind": "position", "site": prod, "value": self.vid(site, inner, ctx), "lvl": "P1"}
            if d is None and self._const_of(inner, ctx) is not None:
                return {"kind": "variable", "name": text(inner), "constant": True, "x_k": "constant", "lvl": "P1"}
            if d is None and text(inner)[:1].isupper():
                # a SCREAMING_CASE name declared in another file: its constness is not visible at P1/P2
                return {"kind": "variable", "name": text(inner), "constant": True, "lvl": "P1",
                        "x_k_basis": "declaration_not_read"}
            if d is not None and d.kind == "local" and not d.mutable and d.init is not None and \
                    unparen(d.init) is not None and unparen(d.init).type == "integer_literal":
                return {"kind": "variable", "name": text(inner), "constant": True, "x_k": "variable", "lvl": "P1"}
        if inner.type in ("identifier", "field_expression", "index_expression", "self", "array_expression",
                          "range_expression", "macro_invocation", "call_expression", "tuple_expression",
                          "string_literal"):
            if inner.type == "identifier" or inner.type == "field_expression":
                # an integer variable is still a value; the engine decides by type
                return {"kind": "value", "value": self.vid(site, inner, ctx), "lvl": "P1"}
            return {"kind": "value", "value": self.vid(site, inner, ctx), "lvl": "P1"}
        if t in ("scoped_identifier",):
            return {"kind": "function", "name": text(u), "lvl": "P1"}
        return {"kind": "other", "text": text(u)[:80], "lvl": "P1"}

    def _producer_site(self, d):
        """Id of the candidate site whose result initialises local d (`let i = v.iter().position(..)`,
        `if let Some(i) = v.binary_search(..)`)."""
        if d is None or d.kind != "local" or d.init is None or d.tuple_index:
            return None
        top = self._chain_top_of(unparen(d.init))
        if top is None:
            return None
        return self.site_of_node.get(top.id)

    def _looks_like_pipeline(self, call):
        """A call argument that is itself a method chain with a table name (inlined as stages)."""
        names = []
        n = call
        while n is not None and n.type == "call_expression":
            f, _ = self._method_parts(n)
            if f is None or f.type != "field_expression":
                if f is not None and f.type in ("scoped_identifier", "identifier"):
                    last = text(field(f, "name")) if f.type == "scoped_identifier" else text(f)
                    if last in FREE_SEQ_FNS:
                        names.append(last)
                break
            names.append(text(field(f, "field")))
            n = unparen(field(f, "value"))
        return any(x in TABLE_NAMES for x in names)

    def _closure(self, site, cl, ctx):
        ps = field(cl, "parameters")
        params = [c for c in named_children(ps)] if ps is not None else []
        body = unparen(field(cl, "body"))
        o = {"params": len(params), "lvl": "P1"}
        names = []
        for p in params:
            pat = field(p, "pattern") if p.type == "parameter" else p
            ids = pattern_idents(pat)
            names.append([text(i[0]) for i in ids])
        shape = {"kind": "other"}
        b = body
        if b is not None and b.type == "block":
            cs = [c for c in named_children(b) if c.type not in ("line_comment", "block_comment")]
            if len(cs) == 1 and cs[0].type == "expression_statement" and not b.text.rstrip(b"}").rstrip().endswith(b";"):
                b = unparen(named_children(cs[0])[0])
            elif len(cs) == 1 and cs[0].type != "expression_statement" and cs[0].type.endswith("expression"):
                b = unparen(cs[0])
        flat = [n for g in names for n in g]
        if b is not None:
            bt = b.type
            single = [g[0] for g in names if len(g) == 1]
            if bt == "binary_expression":
                op = text(b.child_by_field_name("operator"))
                l, r = unparen(field(b, "left")), unparen(field(b, "right"))
                if op in COMPARISONS or op in ("&&", "||"):
                    if len(params) == 2 and l is not None and r is not None and l.type == "field_expression" and \
                            r.type == "field_expression" and text(field(l, "field")) == text(field(r, "field")):
                        shape = {"kind": "key_compare"}
                    else:
                        shape = {"kind": "predicate"}
                elif len(params) == 2 and len(single) == 2 and l is not None and r is not None and \
                        self._strip_deref(l) == single[0] and self._strip_deref(r) == single[1]:
                    shape = {"kind": "binop", "op": op}
            elif bt == "unary_expression" and text(b).startswith("!"):
                shape = {"kind": "predicate"}
            elif bt == "identifier" and len(flat) == 1 and text(b) == flat[0]:
                shape = {"kind": "identity"}
            elif bt == "unary_expression" and text(b).startswith("*") and len(flat) == 1:
                shape = {"kind": "deref"}
            elif bt == "field_expression" and len(flat) == 1 and text(unparen(field(b, "value"))) in flat:
                shape = {"kind": "projection"}
            elif bt == "call_expression":
                f = field(b, "function")
                if f is not None and f.type == "field_expression" and text(unparen(field(f, "value"))) in flat:
                    m = text(field(f, "field"))
                    if m in ("is_some", "is_ok"):
                        shape = {"kind": "has_value"}
                    elif len(params) == 2 and m in ("max", "min") and len(single) == 2:
                        shape = {"kind": "binop", "op": m}
                    elif m.startswith("is_") or m in ("contains", "starts_with", "ends_with", "eq", "ne"):
                        shape = {"kind": "predicate"}
                    elif len(params) == 1 and not named_children(field(b, "arguments")):
                        shape = {"kind": "projection"}
                elif f is not None and text(f).split("::")[-1] in ("max", "min") and len(params) == 2:
                    shape = {"kind": "binop", "op": text(f).split("::")[-1]}
            elif bt == "macro_invocation" and macro_name(b) == "matches":
                shape = {"kind": "predicate"}
            elif bt == "boolean_literal":
                shape = {"kind": "predicate"}
        o["shape"] = shape
        o["_closure_node"] = cl
        return o

    @staticmethod
    def _strip_deref(n):
        n = unparen(n)
        while n is not None and n.type in ("unary_expression", "reference_expression") and named_children(n):
            n = unparen(named_children(n)[-1])
        return text(n) if n is not None else None

    def _stage_types(self, st, name_node, call, stages, recv, site, ctx):
        """P2 library returns of the table; P3/F compiler resolution of the method."""
        nm = st["name"]
        # P2: receiver is an iterator when the previous stage is a table iterator-producing
        # method over a value of known std type (library_returns of the additions table)
        if self.want("P2") and isinstance(recv, str):
            info = self._p2_receiver(recv, stages, site)
            if info is not None:
                st["receiver_is_iterator"] = {"value": info, "lvl": "P2"}
            rt = self._p2_return(nm, recv, stages, site)
            if rt is not None:
                st["result_type"] = rt
            if nm == "flatten" and not named_children(field(call, "arguments")):
                el = self._p2_chain_element(recv, stages, site)
                m = re.match(r"^&?(?:Option|Result)<(.+?)(?:, .*)?>$", el or "")
                if m:
                    # flattening items of type Option<T> (Result<T, E>) yields T (library return, R-CANON-11)
                    st["result_type"] = {"canonical": "Flatten<_>", "element": m.group(1), "via": "library_return",
                                         "lvl": "P2"}
            if nm == "lines" and not recv.startswith("stage:") and self._bufread_value(recv, site, ctx):
                st["result_type"] = {"canonical": "Lines<_>", "via": "library_return", "lvl": "P2"}
            if "result_type" not in st and call is not None and call.type == "call_expression":
                rt = self._same_file_return(call, ctx)       # `self.entries()` (defect F-SAMEFILE)
                if rt is not None:
                    st["result_type"] = rt
        if call is not None and call.type == "call_expression" and "decl" not in st:
            d = self._same_file_decl(call, ctx)
            if d is not None:
                st["decl"] = d
        if self.oracle is not None and not (ctx.macro and ctx.macro.get("role") == "body"):
            fs = self.oracle.method(self.path, name_node)
            if fs:
                def one(k):
                    return self.oracle._one(fs, k)
                d = one("def")
                if d:
                    origin = {"std": "std", "local": "repo", "dep": "dependency"}.get(one("origin"), "unknown")
                    st["decl"] = {"qualified": d, "origin": origin, "lvl": self.olvl, "kind": "method"}
                    if one("trait"):
                        st["decl"]["trait"] = one("trait")
                    if origin == "dependency":
                        st["decl"]["origin"] = "third_party"          # IR 2 §16.2 (same as dependency)
                        st["decl"]["module"] = re.sub(r"^<", "", d).split("::")[0]
                    q = re.sub(r"<[^<>]*>", "", re.sub(r"<[^<>]*>", "", d)).split("::")
                    if len(q) >= 2:
                        st["decl"]["owner"] = q[-2]
                ty = one("ty")
                if ty and "{type error}" not in ty:
                    st["result_type"] = rtypes.type_fact(ty, "compiler", self.olvl)
                    item = one("item")
                    if item and "{type error}" not in item:
                        st["result_type"]["element"] = rtypes.clean(item)
                ri = one("riter")
                if ri is not None:
                    st["receiver_is_iterator"] = {"value": bool(ri), "lvl": self.olvl}
                rty = one("rty")
                if rty:
                    st["x_receiver_type"] = {"spelled": rty, "canonical": rtypes.strip_refs(rty), "lvl": self.olvl}

    def _p2_chain_element(self, recv, stages, site):
        """Element type of the chain's base value (P2) when every stage up to `recv` is an identity
        adaptor (`iter`, `into_iter`, `copied`, `cloned`)."""
        r = recv
        while isinstance(r, str) and r.startswith("stage:"):
            s0 = stages[int(r.split(":")[1])]
            if s0["name"] not in ("iter", "into_iter", "iter_mut", "copied", "cloned"):
                return None
            r = s0.get("receiver")
        v = next((x for x in site["values"] if x["vid"] == r), None)
        for t in (v or {}).get("types", []):
            if t.get("lvl") == "P2" and t.get("element"):
                return t["element"]
        return None

    def _bufread_value(self, vid, site, ctx):
        """A value whose declared type is a generic parameter bounded by `BufRead`, or a known
        `BufRead` type (`BufReader`, `StdinLock`): `lines` then returns `io::Lines` (table)."""
        v = next((x for x in site["values"] if x["vid"] == vid), None)
        for t in (v or {}).get("types", []):
            if t.get("lvl") != "P2":
                continue
            gp = t.get("generic_param")
            if gp:
                for g in ctx.fn.generic_params:
                    if g["name"] == gp and "BufRead" in g.get("constraint", ""):
                        return True
            h, _ = rtypes.head_and_args(t.get("canonical") or "")
            if h in ("BufReader", "StdinLock"):
                return True
        return False

    def _call_decl(self, st, call):
        if self.oracle is None:
            return
        fs = self.oracle.expr(self.path, call)
        d = self.oracle._one(fs, "def")
        if d:
            origin = {"std": "std", "local": "repo", "dep": "dependency"}.get(self.oracle._one(fs, "origin"), "unknown")
            st["decl"] = {"qualified": d, "origin": origin, "lvl": self.olvl}

    def _known_seq_type(self, vid, site):
        v = next((x for x in site["values"] if x["vid"] == vid), None)
        if v is None:
            return False
        for t in v.get("types", []):
            if t.get("lvl") != "P2":
                continue
            h, _ = rtypes.head_and_args(t.get("canonical") or "")
            if h in STD_COLLECTION_HEADS:
                return True
        return False

    def _p2_receiver(self, recv, stages, site):
        if not recv.startswith("stage:"):
            v = next((x for x in site["values"] if x["vid"] == recv), None)
            for t in (v or {}).get("types", []):
                if t.get("lvl") == "P2":
                    h, _ = rtypes.head_and_args(t.get("canonical") or "")
                    if h in ("Range", "RangeInclusive", "RangeFrom", "Lines", "FromFn", "Successors"):
                        return True
            return None
        k0 = int(recv.split(":")[1])
        rt0 = stages[k0].get("result_type") or {}
        if rt0.get("via") == "library_return" and rtypes.head_and_args(rt0.get("canonical") or "")[0] == "Lines":
            return True
        k = int(recv.split(":")[1])
        prev = stages[k]
        # walk back to the chain base through stages known to yield iterators
        j = k
        while True:
            s = stages[j]
            if s["name"] in ITER_RETURNING and s.get("syntax") == "method":
                r = s.get("receiver")
                if isinstance(r, str) and r.startswith("stage:"):
                    j = int(r.split(":")[1])
                    if stages[j]["name"] in OPTION_RETURNING:
                        return None
                    continue
                if isinstance(r, str) and self._known_seq_type(r, site):
                    return True
                return None
            if s["name"] in OPTION_RETURNING and j == k:
                r = s.get("receiver")
                base_ok = False
                jj = j
                while isinstance(r, str):
                    if r.startswith("stage:"):
                        jj = int(r.split(":")[1])
                        r = stages[jj].get("receiver")
                        continue
                    base_ok = self._known_seq_type(r, site)
                    break
                return False if base_ok else None
            return None

    def _p2_return(self, nm, recv, stages, site):
        # table library returns with a concrete receiver type (`TcpListener::incoming`)
        if isinstance(recv, str) and not recv.startswith("stage:"):
            v = next((x for x in site["values"] if x["vid"] == recv), None)
            heads = {re.sub(r"<.*", "", rtypes.strip_refs(tf.get("canonical") or "")).split("::")[-1]
                     for tf in (v or {}).get("types", []) if tf.get("lvl") == "P2"}
            for e in LIB_RETURNS:
                if e.get("callee") == nm and e.get("receiver") in heads and e.get("receiver") not in ("Iterator",):
                    can = e.get("returns", {}).get("canonical")
                    if can and "$" not in can:
                        return {"canonical": can, "via": "library_return", "lvl": "P2"}
        if nm in OPTION_RETURNING and self._p2_receiver_chain_known(recv, stages, site):
            return {"canonical": "Option<_>" if nm not in ("binary_search", "binary_search_by", "binary_search_by_key")
                    else "Result<usize, usize>", "via": "library_return", "lvl": "P2"}
        return None

    def _p2_receiver_chain_known(self, recv, stages, site):
        r = recv
        while isinstance(r, str):
            if r.startswith("stage:"):
                s = stages[int(r.split(":")[1])]
                if s["name"] not in ITER_RETURNING:
                    return False
                r = s.get("receiver")
                continue
            return self._known_seq_type(r, site)
        return False

    def _absence_tail(self, top):
        """`<chain>.is_ok()` / `.is_some()` / `.is_none()` / `.is_err()` as the last call: the inner
        chain's result is only tested for absence (ir.md section 11, `absence_test`)."""
        if top.type != "call_expression":
            return None
        f, _ = self._method_parts(top)
        if f is None or f.type != "field_expression" or named_children(field(top, "arguments")):
            return None
        if text(field(f, "field")) not in ("is_ok", "is_some", "is_none", "is_err"):
            return None
        inner = unparen(field(f, "value"))
        if inner is None or inner.type not in ("call_expression", "index_expression"):
            return None
        return inner

    def _chain_site(self, top, ctx):
        """One chain site for the maximal chain at `top` (call or subscript)."""
        inner = self._absence_tail(top)
        if inner is not None:
            site = self.new_site("chain", inner, ctx)
            stages, base = self._stages(site, inner, ctx)
            if not stages or not any(s["name"] in TABLE_NAMES for s in stages):
                return
            site["anchor"] = dict(stages[-1]["anchor"])
            site["chain"] = {"stages": stages, "lvl": "P1"}
            self.site_of_node[top.id] = site["id"]
            site["result"] = {"use": "absence_test", "lvl": "P1",
                              "x_tested_by": text(field(self._method_parts(top)[0], "field"))}
            self._closure_body_sites(site)
            self._emit(site, top)
            return
        if top.type == "index_expression":
            cs = named_children(top)
            if len(cs) != 2:
                return
            lb = self._bracket(top)
            site = self.new_site("chain", lb, ctx, "[")
            rng, _ = self._range_index(cs[1], ctx)
            if rng is not None:
                stages, _ = self._stages(site, top, ctx)
            else:
                recv = self.vid(site, cs[0], ctx)
                self._sizes_tmp = self._local_sizes(cs[1], ctx)     # `let n = v.len(); v[n - 1]` (I197)
                try:
                    k, from_end = self.index_kind(cs[1], ctx)
                    ix = self.index_nf(cs[1], set(), {}, ctx, source_txt=text(unparen(cs[0])))
                finally:
                    self._sizes_tmp = None
                ix["k"] = k                      # IR 2 §16.3 (R-ACCESS index kind)
                if k == "constant" and ix.get("var"):
                    ix["constant"] = True
                    ix["names"] = sorted({text(x) for x in walk(cs[1]) if x.type == "identifier" and
                                          self._const_of(x, ctx) is not None})
                u = unparen(cs[1])
                if u is not None and u.type in ("string_literal", "raw_string_literal", "char_literal"):
                    ix = {"var": True, "key": "string" if u.type != "char_literal" else "char"}
                elif u is not None and u.type in ("identifier", "field_expression", "call_expression") and k == "variable":
                    ix["value"] = self.vid(site, u, ctx)
                ia = {"kind": "index", "index": ix, "lvl": "P1"}
                st = {"name": "[", "spelled": "[", "syntax": "subscript", "anchor": self.a(lb, "["), "receiver": recv,
                      "lvl": "P1", "args": [ia]}
                stages = [st]
        else:
            # candidate only if a stage name is a table name
            if self._len_normalized(top):
                return
            site = self.new_site("chain", top, ctx)
            stages, base = self._stages(site, top, ctx)
            if not stages or not any(s["name"] in TABLE_NAMES for s in stages):
                return
            last = stages[-1]
            site["anchor"] = dict(last["anchor"])
        site["chain"] = {"stages": stages, "lvl": "P1"}
        self.site_of_node[top.id] = site["id"]
        site["result"] = self._result(site, top, ctx)
        if site["result"].get("use") == "assignment_target" and stages and stages[-1].get("syntax") == "subscript":
            stages[-1]["mode"] = "readwrite" if site["result"].get("compound_op") else "write"
        if top.type == "call_expression" and stages and stages[-1]["name"] in ("collect", "to_vec", "concat", "join",
                                                                                 "to_string", "to_owned"):
            into = self._into_type(top, stages[-1], ctx)
            if into:
                site["result"]["into"] = into
                el = into.get("element") or ""
                if el.startswith("&"):
                    site["result"]["element_refs"] = True
        if any(st.get("name", "").startswith("from_utf") and st.get("qualifier", "").split("::")[-1] == "String"
               for st in stages) and "into" not in site["result"]:
            # `String::from_utf8_lossy(b).into_owned()`: the spelled constructor's type (R-ANCHOR-7 analogue)
            site["result"]["into"] = {"spelled": "String", "canonical": "String", "via": "constructor", "lvl": "P1"}
        self._closure_body_sites(site)
        self._emit(site, top)

    def _into_type(self, top, last, ctx):
        """Type of the container a materialising chain produces: turbofish or `let x: T` (P2),
        compiler type (P3/F)."""
        into = None
        if self.want("P2"):
            tf = last.get("x_turbofish")
            if tf:
                into = rtypes.type_fact(tf.strip()[1:-1].strip(), "declaration", "P2")
            else:
                p = top.parent
                while p is not None and p.type in ("parenthesized_expression", "try_expression"):
                    p = p.parent
                if p is not None and p.type == "let_declaration" and field(p, "type") is not None:
                    into = self._type_from_node(field(p, "type"), "declaration", ctx)
                elif p is not None and p.type == "block" and self._returns_from_fn(p, ctx):
                    fnn = ctx.fn.node
                    rt = field(fnn, "return_type") if fnn is not None and fnn.type == "function_item" else None
                    if rt is not None:
                        into = self._type_from_node(rt, "declaration", ctx)
                elif p is not None and p.type == "arguments" and p.parent is not None and \
                        p.parent.type == "call_expression":
                    # passed to a same-file function: the declared parameter type (`consume_vec(v.iter()..collect())`)
                    item = None
                    fnode = field(p.parent, "function")
                    if fnode is not None and fnode.type == "identifier":
                        item = getattr(self, "_fn_items", {}).get(text(fnode))
                    if item is not None and field(item, "type_parameters") is None:
                        args = [c for c in named_children(p) if c.type not in ("line_comment", "block_comment")]
                        prms = [c for c in named_children(field(item, "parameters")) if c.type == "parameter"]
                        k = next((i for i, c in enumerate(args) if unparen(c) is not None and
                                  unparen(c).id == unparen(top).id), None)
                        if k is not None and k < len(prms) and field(prms[k], "type") is not None:
                            into = self._type_from_node(field(prms[k], "type"), "declaration", ctx)
        if self.oracle is not None and not (ctx.macro and ctx.macro.get("role") == "body"):
            t = self.oracle.expr_type(self.path, top)
            if t and "{type error}" not in t:
                into = rtypes.type_fact(t, "compiler", self.olvl)
        return into

    def _closure_body_sites(self, site):
        """Fill closure.body_sites and element_of for closure parameters (done after all sites exist)."""
        site["_closures"] = []
        for i, st in enumerate(site.get("chain", {}).get("stages", [])):
            for a in st.get("args", []) or []:
                if a.get("kind") == "closure":
                    site["_closures"].append((i, a["closure"]))

    # ------------------------------------------------------------------ results
    def _result(self, site, top, ctx):
        n = top
        p = n.parent
        hops = 0
        while p is not None and p.type in ("parenthesized_expression", "try_expression", "type_cast_expression",
                                           "reference_expression"):
            if p.type == "type_cast_expression":
                hops += 1
            n, p = p, p.parent
        r = {"lvl": "P1"}
        if p is None:
            r["use"] = "unknown"
            return r
        t = p.type
        loop = self._enclosing_loop_header(n)
        if loop is not None:
            r["in_loop_header"] = loop
        if t == "let_declaration" and field(p, "value") is not None and field(p, "value").id == n.id:
            pat = field(p, "pattern")
            ids = pattern_idents(pat)
            if len(ids) == 1 and ids[0][2] == ():
                d = resolve(ctx.fn.decls, text(ids[0][0]), p.end_byte)
                r["use"] = "bound"
                if d is not None:
                    r["binding"] = {"name": d.name, "id": d.id, "reassigned": bool(ctx.fn.assigns.get(d.id)),
                                    "lvl": "P1", "uses": []}
                    self.pending_bindings.append((site, d, ctx))
            else:
                r["use"] = "bound"
                r["x_pattern"] = text(pat)
                ivu = self._tuple_ivar_use(site, p, n, ctx)
                if ivu:
                    r["use"] = "ivar_init"
                    r["site"] = ivu
            return r
        if t == "let_condition":
            pat = field(p, "pattern")
            ids = pattern_idents(pat)
            r["use"] = "bound"
            if len(ids) == 1:
                d = resolve(ctx.fn.decls, text(ids[0][0]), ids[0][0].end_byte + 1)
                if d is None:
                    d = next((x for x in ctx.fn.decls if x.node.id == ids[0][0].id), None)
                if d is not None:
                    r["binding"] = {"name": d.name, "id": d.id, "reassigned": False, "lvl": "P1", "uses": []}
                    if pat is not None and pat.type == "tuple_struct_pattern" and \
                            text(named_children(pat)[0]) in ("Some", "Ok"):
                        r["binding"]["uses"].append({"kind": "absence_test", "lvl": "P1"})
                    self.pending_bindings.append((site, d, ctx))
            r["x_pattern"] = text(pat)
            return r
        if t == "return_expression":
            r["use"] = "returned"
            return r
        if t in ("block",) and self._is_tail(n, p):
            if self._returns_from_fn(p, ctx):
                r["use"] = "returned"
                return r
            r["use"] = "unknown"
            return r
        if t == "closure_expression":
            r["use"] = "returned"
            r["from_closure"] = True
            return r
        if t == "expression_statement":
            r["use"] = "discarded"
            return r
        if t == "arguments":
            call = p.parent
            f = field(call, "function") if call is not None else None
            if call is not None and call.type == "call_expression" and f is not None:
                if f.type == "field_expression":
                    r["use"] = "passed"
                    r["callee"] = {"name": text(field(f, "field")), "lvl": "P1"}
                else:
                    nm = text(f)
                    r["use"] = "passed"
                    r["callee"] = {"name": nm, "lvl": "P1"}
                    self._callee_origin(r["callee"], call, nm)
                    raw = self._raw_view_sibling(site, n, p)
                    if raw is not None:
                        r = {"use": "arg_with_raw_view", "site": raw, "lvl": "P1", "callee": r["callee"]}
                        return r
                    # macro wrapper of a re-parsed macro argument: `m(...)`
                    if nm == "m" and ctx.macro and ctx.macro.get("role") == "argument":
                        mn = ctx.macro["name"].rstrip("!")
                        r["callee"] = {"name": ctx.macro["name"], "lvl": "P1"}
                        if mn in STD_MACROS:
                            r["callee"]["known_library"] = True
                            r["callee"]["origin"] = "std"
                            r["callee"]["lvl"] = "P2"
                        if mn in ("assert", "debug_assert") and named_children(p) and named_children(p)[0].id == n.id:
                            r = {"use": "condition", "lvl": "P1"}
                        elif mn in ("assert_eq", "assert_ne", "debug_assert_eq", "debug_assert_ne"):
                            r = {"use": "operand", "lvl": "P1"}
            else:
                r["use"] = "unknown"
            return r
        if t == "array_expression" and ctx.macro and ctx.macro.get("name") == "vec!":
            cs = named_children(p)
            if b";" in p.text and len(cs) == 2 and cs[1].id == n.id:
                r["use"] = "collected_into"
            else:
                r["use"] = "stored"
            return r
        ix = self._enclosing_index(n)
        if ix is not None:
            return {"use": "index_expr", "lvl": "P1", "x_index_of_node": ix}
        if t == "binary_expression":
            op = text(p.child_by_field_name("operator"))
            other = field(p, "right") if field(p, "left").id == n.id else field(p, "left")
            if op in ("<", ">", "<=", ">="):
                ot = self._chain_top_of(other)
                r["use"] = "compared_order"
                if ot is not None:
                    r["x_compared_with_node"] = [ot.start_byte, ot.end_byte]
                lp = self._loop_condition_of(p)
                if lp is not None:
                    r = {"use": "loop_bound", "site": lp, "lvl": "P1"}
                    if loop:
                        r["in_loop_header"] = loop
                return r
            if op in ("==", "!=") and unparen(other) is not None and text(unparen(other)) == "None":
                r["use"] = "absence_test"
                return r
            if op in ("==", "!="):
                r["use"] = "operand"
                return r
            r["use"] = "operand"
            if hops:
                r["x_cast"] = True
            return r
        if t in ("if_expression", "while_expression") and field(p, "condition") is not None and \
                field(p, "condition").id == n.id:
            r["use"] = "condition"
            return r
        if t == "unary_expression" and text(p).startswith("!"):
            r["use"] = "condition"
            return r
        if t == "range_expression":
            lp = self._enclosing_loop_header(p, direct=True)
            if lp is not None:
                return {"use": "loop_bound", "site": lp, "in_loop_header": lp, "lvl": "P1"}
            r["use"] = "operand"
            return r
        if t == "assignment_expression" and field(p, "right") is not None and field(p, "right").id == n.id:
            left = unparen(field(p, "left"))
            if left is not None and left.type == "identifier":
                d = resolve(ctx.fn.decls, text(left), left.start_byte)
                r["use"] = "bound" if d is not None else "stored"
                if d is not None:
                    r["binding"] = {"name": d.name, "id": d.id, "reassigned": True, "lvl": "P1", "uses": []}
            else:
                r["use"] = "stored"
            return r
        if t == "assignment_expression" and field(p, "left") is not None and field(p, "left").id == n.id:
            r["use"] = "assignment_target"
            return r
        if n.type == "index_expression" and t == "field_expression" and field(p, "value") is not None and \
                unparen(field(p, "value")).id == unparen(n).id:
            # `array[len]._type = x`: a write to a field of the element (defect F-FIELDWRITE)
            q = p.parent
            while q is not None and q.type == "field_expression":
                p, q = q, q.parent
            if q is not None and q.type in ("assignment_expression", "compound_assignment_expr") and \
                    field(q, "left") is not None and field(q, "left").id == p.id:
                r["use"] = "assignment_target"
                r["x_field_write"] = text(field(p, "field"))
                if q.type == "compound_assignment_expr":
                    r["compound_op"] = text(q.child_by_field_name("operator"))
                return r
        if t == "compound_assignment_expr" and field(p, "left") is not None and field(p, "left").id == n.id:
            r["use"] = "assignment_target"
            r["compound_op"] = text(p.child_by_field_name("operator"))
            return r
        if t == "compound_assignment_expr":
            r["use"] = "operand"
            return r
        if t in ("field_initializer", "shorthand_field_initializer", "array_expression", "tuple_expression"):
            if t == "tuple_expression":
                ivu = self._tuple_ivar_use(site, p.parent, n, ctx) if p.parent is not None else None
                if ivu:
                    return {"use": "ivar_init", "site": ivu, "lvl": "P1"}
            r["use"] = "stored"
            return r
        if t == "index_expression":
            r["use"] = "index_expr"
            outer = p
            r["x_index_of_node"] = [outer.start_byte, outer.end_byte]
            return r
        if t == "match_expression":
            r["use"] = "unknown"
            r["x_match_scrutinee"] = True
            return r
        if t == "for_expression":
            r["use"] = "iterated"
            return r
        r["use"] = "unknown"
        return r

    def _raw_view_sibling(self, site, n, args):
        """The id of a raw-view chain (`v.as_ptr()`) in the same argument list on the same receiver."""
        st = site.get("chain", {}).get("stages", [])
        if not st or st[-1]["name"] not in ("len",):
            return None
        recv_txt = None
        f, _ = self._method_parts(unparen(n)) if unparen(n).type == "call_expression" else (None, None)
        if f is not None and f.type == "field_expression":
            recv_txt = text(unparen(field(f, "value")))
        for c in named_children(args):
            u = unparen(c)
            if u is None or u.id == unparen(n).id or u.type != "call_expression":
                continue
            g, _ = self._method_parts(u)
            if g is not None and g.type == "field_expression" and text(field(g, "field")) in ("as_ptr", "as_mut_ptr") \
                    and text(unparen(field(g, "value"))) == recv_txt:
                return self.site_of_node.get(u.id)
        return None

    def _len_normalized(self, top):
        """`X.len()` that the enclosing subscript of X already encodes as its end position
        (`v[1..v.len() - 1]`, `a[a.len() - 1 - i]`): reported inside that subscript's index or
        range normal form (base `end`), so not a candidate of its own."""
        f, _ = self._method_parts(top)
        if f is None or f.type != "field_expression" or text(field(f, "field")) != "len" or \
                named_children(field(top, "arguments")):
            return False
        recv = text(unparen(field(f, "value")))
        x, p = top, top.parent
        while p is not None and p.type in ("binary_expression", "parenthesized_expression", "range_expression",
                                           "type_cast_expression"):
            x, p = p, p.parent
        if p is None or p.type != "index_expression":
            return False
        cs = named_children(p)
        if len(cs) != 2 or cs[1].id != x.id or text(unparen(cs[0])) != recv:
            return False
        idx = unparen(cs[1])
        parts = [idx]
        if idx is not None and idx.type == "range_expression":
            parts = [c for c in idx.children if c.is_named]
        for part in parts:
            if not (part.start_byte <= top.start_byte < part.end_byte):
                continue
            lin = self.linear(part, self._loop_names_at(p), {})
            return lin is not None and lin[2] == "end" and lin[3] == recv
        return False

    def _loop_names_at(self, n):
        names = set()
        for (s0, e0), fid in self.fact_spans.items():
            if s0 <= n.start_byte < e0:
                f = self.fact_by_id.get(fid)
                if f is not None and f.get("construct") == "loop":
                    def rec(lp):
                        for iv in lp.get("induction", []):
                            names.add(iv["name"])
                        for x in lp.get("loops", []):
                            rec(x)
                    rec(f["loop"])
        return names

    def _enclosing_index(self, n):
        """[start, end] of the chain top or loop whose subscript index (or slice bounds) contain n,
        through arithmetic (`c[c.len() / 2]`, `v[1..v.len() - 1]`)."""
        x, p = n, n.parent
        while p is not None and p.type in ("binary_expression", "parenthesized_expression", "range_expression",
                                           "type_cast_expression", "unary_expression"):
            x, p = p, p.parent
        if p is None or p.type != "index_expression":
            return None
        cs = named_children(p)
        if len(cs) != 2 or cs[1].id != x.id:
            return None
        # the subscript's site: a loop that consumed it, or the chain whose base it is
        q = p
        while q.parent is not None and q.parent.type in ("field_expression", "call_expression", "generic_function",
                                                         "parenthesized_expression", "try_expression",
                                                         "reference_expression"):
            q = q.parent
        if p.id in self.consumed:
            lp = q
            while lp is not None and lp.type not in ("for_expression", "while_expression", "loop_expression"):
                lp = lp.parent
            if lp is not None and hasattr(self, "_loop_fact_id") and lp.id in self._loop_fact_id:
                fid = self._loop_fact_id[lp.id]
                f = self.fact_by_id.get(fid)
                if f is not None and f.get("_node") is not None:
                    return [f["_node"].start_byte, f["_node"].end_byte]
        if q.type == "call_expression" or q.type == "index_expression":
            return [q.start_byte, q.end_byte]
        return [p.start_byte, p.end_byte]

    def _callee_origin(self, callee, call, nm):
        last = nm.split("::")[-1]
        if self.want("P2"):
            if "::" not in nm and last in self.fn_names:
                callee["origin"] = "repo"
                callee["known_library"] = False
                callee["lvl"] = "P2"
            elif nm.startswith(("std::", "core::", "alloc::")):
                callee["origin"] = "std"
                callee["known_library"] = True
                callee["lvl"] = "P2"
        if self.oracle is not None:
            fs = self.oracle.expr(self.path, call)
            o = self.oracle._one(fs, "origin")
            if o:
                callee["origin"] = {"std": "std", "local": "repo", "dep": "dependency"}[o]
                callee["known_library"] = o == "std"
                callee["lvl"] = self.olvl

    def _is_tail(self, n, block):
        cs = [c for c in block.children if c.is_named and c.type not in ("line_comment", "block_comment")]
        return bool(cs) and cs[-1].id == n.id

    def _returns_from_fn(self, block, ctx):
        """Is `block`'s value the value of the enclosing function (through if/else/match/blocks)?"""
        b = block
        while True:
            p = b.parent
            if p is None:
                return False
            if p.type == "function_item":
                return True
            if p.type == "closure_expression":
                return False
            if p.type in ("if_expression", "else_clause", "match_arm", "match_block", "match_expression",
                          "unsafe_block", "block", "expression_statement"):
                if p.type == "block" and not self._is_tail(b, p):
                    return False
                if p.type == "expression_statement":
                    q = p.parent
                    if q is None or q.type != "block" or not self._is_tail(p, q):
                        return False
                b = p
                continue
            return False

    def _enclosing_loop_header(self, n, direct=False):
        """Id of the loop fact whose header contains n (P0/P1 `in_loop_header`)."""
        p = n.parent
        while p is not None:
            if p.type == "for_expression":
                v = field(p, "value")
                if v is not None and v.start_byte <= n.start_byte < v.end_byte:
                    return self._loop_fact_id.get(p.id) if hasattr(self, "_loop_fact_id") else None
                return None
            if p.type == "while_expression":
                c = field(p, "condition")
                if c is not None and c.start_byte <= n.start_byte < c.end_byte:
                    return self._loop_fact_id.get(p.id) if hasattr(self, "_loop_fact_id") else None
                return None
            if p.type in ("block", "closure_expression", "function_item"):
                return None
            p = p.parent
        return None

    def _loop_condition_of(self, cmp):
        p = cmp.parent
        while p is not None and p.type in ("parenthesized_expression", "binary_expression"):
            p = p.parent
        if p is not None and p.type == "while_expression":
            return self._loop_fact_id.get(p.id) if hasattr(self, "_loop_fact_id") else None
        return None

    def _tuple_ivar_use(self, site, let, tup, ctx):
        """`let (mut i, mut j) = (0, a.len())` before a loop that uses j as an induction variable."""
        if let is None or let.type != "let_declaration":
            return None
        pat = field(let, "pattern")
        if pat is None or pat.type != "tuple_pattern":
            return None
        tv = unparen(field(let, "value"))
        if tv is None or tv.type != "tuple_expression":
            return None
        idx = None
        for i, c in enumerate(named_children(tv)):
            if c.start_byte <= site_start(site, tup) < c.end_byte:
                idx = i
        ids = pattern_idents(pat)
        names = [text(x[0]) for x in ids if x[2] == (idx,)]
        if not names:
            return None
        for start, nm_set, fid, lid in sorted(getattr(self, "_loops_by_pos", [])):
            if fid == ctx.fn.fid and start >= let.end_byte and names[0] in nm_set:
                return lid
        return None

    # ------------------------------------------------------------------ linking of bound results
    def _link_bindings(self, fn):
        """Fill result.binding.uses for chains bound to locals (ir.md section 11)."""
        todo = [x for x in self.pending_bindings if x[2].fn.fid == fn.fid or getattr(x[2].fn, "parent", None) is fn]
        if not todo:
            return
        for site, d, ctx in todo:
            uses = site["result"]["binding"]["uses"]
            for n in walk(fn.body):
                if n.type != "identifier" or text(n) != d.name or n.id == d.node.id:
                    continue
                if n.start_byte < d.start:
                    continue
                if resolve(fn.decls, d.name, n.start_byte) is not d:
                    continue
                u = self._use_kind(n, d, ctx)
                if u and not (u.get("site") and any(x.get("site") == u["site"] and x.get("kind") == u["kind"]
                                                    for x in uses)):
                    uses.append(u)      # one use entry per consuming site
        self.pending_bindings = [x for x in self.pending_bindings if x not in todo]

    def _use_kind(self, n, d, ctx):
        # Which site consumes this identifier occurrence?
        fid = self._fact_using_node(n)
        p = n.parent
        while p is not None and p.type in ("parenthesized_expression", "reference_expression", "type_cast_expression"):
            p = p.parent
        if p is None:
            return None
        if fid is not None:
            f = self.fact_by_id.get(fid)
            kind = "source_of"
            if f is not None and f.get("construct") == "chain":
                # a position argument of another chain (`v.remove(i)`)
                for st in f["chain"]["stages"]:
                    for a in st.get("args", []) or []:
                        if a.get("kind") in ("value", "variable", "index") and a.get("_node") == n.id:
                            kind = "position_arg"
                if p.type == "arguments":
                    kind = "position_arg"
                if p.type == "index_expression" and named_children(p) and named_children(p)[0].id != n.id:
                    kind = "position_arg"
                # a bound of a range subscript (`&seg[..to_pos]`, `&s[i + 4..]`) is a position too (F-IFLET)
                q = n.parent
                while q is not None and q.type in ("binary_expression", "parenthesized_expression",
                                                   "type_cast_expression", "unary_expression"):
                    q = q.parent
                if q is not None and q.type == "range_expression" and q.parent is not None and \
                        unparen(q).parent is not None and q.parent.type == "index_expression" and \
                        named_children(q.parent)[0].id != q.id:
                    kind = "position_arg"
            if f is not None and f.get("construct") == "loop":
                lp = f.get("loop", {})
                if lp.get("syntax") == "while_let" and any(iv.get("name") == d.name and iv.get("kind") == "iterator"
                                                           for iv in lp.get("induction", [])):
                    return {"kind": "source_of", "site": fid, "lvl": "P1"}
                if self._node_in_loop_bound(n, f):
                    return {"kind": "loop_bound", "site": fid, "lvl": "P1"}
                if self._node_is_ivar_init(n, f):
                    return {"kind": "ivar_init", "site": fid, "lvl": "P1"}
                if p.type == "index_expression" and named_children(p) and named_children(p)[0].id != n.id:
                    return {"kind": "index_expr", "site": fid, "lvl": "P1"}
            return {"kind": kind, "site": fid, "lvl": "P1"}
        if p.type == "return_expression":
            return {"kind": "returned", "lvl": "P1"}
        if p.type == "block" and self._is_tail(n if n.parent.id == p.id else n.parent, p) and self._returns_from_fn(p, ctx):
            return {"kind": "returned", "lvl": "P1"}
        if p.type == "arguments":
            call = p.parent
            f = field(call, "function") if call is not None else None
            nm = text(field(f, "field")) if f is not None and f.type == "field_expression" else text(f)
            if ctx.macro is None and nm == "m":
                nm = "?"
            c = {"name": nm, "lvl": "P1"}
            if f is not None and f.type != "field_expression":
                self._callee_origin(c, call, nm)
            return {"kind": "passed", "callee": c, "lvl": "P1"}
        if p.type in ("binary_expression", "compound_assignment_expr", "unary_expression"):
            return {"kind": "operand", "lvl": "P1"}
        if p.type in ("field_initializer", "shorthand_field_initializer", "assignment_expression"):
            return {"kind": "stored", "lvl": "P1"}
        if p.type in ("macro_invocation", "token_tree"):
            return {"kind": "passed", "callee": {"name": "macro", "lvl": "P1"}, "lvl": "P1"}
        return None

    def _node_in_loop_bound(self, n, f):
        ln = f.get("_node")
        if ln is None:
            return False
        c = field(ln, "condition")
        if c is not None and c.start_byte <= n.start_byte < c.end_byte:
            return True
        v = field(ln, "value")
        if v is not None and v.start_byte <= n.start_byte < v.end_byte:
            vv = unparen(v)
            # range bound in `for i in 0..n`
            for x in walk(v):
                if x.type == "range_expression" and x.start_byte <= n.start_byte < x.end_byte:
                    return True
        return False

    def _node_is_ivar_init(self, n, f):
        return False

    def _fact_using_node(self, n):
        """Id of the site fact whose receiver/iterated values include identifier node n."""
        best = None
        for (s, e), fid in self.fact_spans.items():
            if s <= n.start_byte and n.end_byte <= e:
                f = self.fact_by_id[fid]
                if f.get("construct") == "chain":
                    # the identifier must be the base of the chain or an argument value
                    if not self._ident_is_chain_input(f, n):
                        continue
                if best is None or (e - s) < (best[1] - best[0]):
                    best = (s, e, fid)
        return best[2] if best else None

    def _ident_is_chain_input(self, f, n):
        top = f.get("_node")
        if top is None:
            return False
        # base of the chain
        b = top
        while b is not None:
            b = unparen(b)
            if b is None:
                break
            if b.type == "call_expression":
                ff, _ = self._method_parts(b)
                if ff is not None and ff.type == "field_expression":
                    b = field(ff, "value")
                    continue
                args = field(b, "arguments")
                if args is not None and any(unparen(c) is not None and unparen(c).id == n.id for c in named_children(args)):
                    return True
                break
            if b.type == "index_expression":
                cs = named_children(b)
                if cs and unparen(cs[0]) is not None and unparen(cs[0]).id == n.id:
                    return True
                if len(cs) == 2 and cs[1].start_byte <= n.start_byte < cs[1].end_byte:
                    return True
                b = cs[0] if cs else None
                continue
            if b.type == "try_expression":
                b = named_children(b)[0]
                continue
            break
        if b is not None and b.id == n.id:
            return True
        # arguments of any stage (`v.remove(i)`, `a.iter().zip(b)`)
        for x in walk(top):
            if x.type == "arguments":
                for c in named_children(x):
                    u = unparen(c)
                    while u is not None and u.type == "reference_expression" and named_children(u):
                        u = unparen(named_children(u)[-1])
                    # an argument pipeline inlined as stages (`a.chain(b.clone().filter_map(f))`): its base
                    while u is not None and u.id != n.id and u.type in ("call_expression", "try_expression"):
                        if u.type == "try_expression":
                            u = unparen(named_children(u)[0]) if named_children(u) else None
                            continue
                        ff, _ = self._method_parts(u)
                        if ff is None or ff.type != "field_expression":
                            break
                        u = unparen(field(ff, "value"))
                    if u is not None and u.id == n.id:
                        # only arguments of the chain's own stages (not inside closures)
                        q = x.parent
                        inside_closure = False
                        while q is not None and q.id != top.id:
                            if q.type == "closure_expression":
                                inside_closure = True
                                break
                            q = q.parent
                        if not inside_closure:
                            return True
        return False

    # ------------------------------------------------------------------ emission
    def _emit(self, site, node):
        site["_node"] = node
        self.facts.append(site)
        self.fact_spans[(node.start_byte, node.end_byte)] = site["id"]
        self.fact_by_id[site["id"]] = site

    def finish(self):
        """Second pass: loop body_sites, closure body_sites and element_of links; strip private keys."""
        sites = [f for f in self.facts if f.get("fact") == "site"]
        chains = [f for f in sites if f.get("construct") == "chain" and f.get("_node") is not None]
        for f in sites:
            if f.get("construct") == "loop":
                self._loop_body_sites(f["loop"], chains, f)
        for f in chains:
            for i, cl in f.get("_closures", []):
                node = cl.get("_closure_node")
                if node is None:
                    continue
                inner = [g for g in sites if g is not f and g.get("_node") is not None and
                         node.start_byte <= g["_node"].start_byte < node.end_byte]
                if inner:
                    cl["body_sites"] = [g["id"] for g in inner]
                ps = field(node, "parameters")
                if ps is None:
                    continue
                rcv = f["chain"]["stages"][i].get("receiver")
                prod = int(rcv.split(":")[1]) if isinstance(rcv, str) and rcv.startswith("stage:") else i
                for g in inner:
                    for v in g.get("values", []):
                        ds = v.get("_decl_start")
                        if ds is not None and ps.start_byte <= ds < ps.end_byte:
                            v["element_of"] = {"site": f["id"], "stage": prod, "lvl": "P1"}
        spans = {}
        for f in sites:
            if f.get("_node") is not None:
                spans.setdefault((f["_node"].start_byte, f["_node"].end_byte), f["id"])
        for f in chains:
            r = f.get("result") or {}
            cw = r.pop("x_compared_with_node", None)
            if cw and tuple(cw) in spans:
                r["compared_with"] = spans[tuple(cw)]
            io = r.pop("x_index_of_node", None)
            if io and tuple(io) in spans and spans[tuple(io)] != f["id"]:
                r["site"] = spans[tuple(io)]
            elif io and r.get("use") == "index_expr" and "site" not in r:
                r["use"] = "operand"
        if self.level == "F" and self.oracle is not None:
            for f in sites:
                self._instantiations(f)
        out = [_strip(f) for f in self.facts]
        return out

    def _instantiations(self, f):
        """F: one entry per distinct tuple of concrete type arguments seen at calls of the generic
        function that encloses the site (ir.md 5.5); the values' concrete types by substitution."""
        ctx = f.get("_ctx")
        fn = ctx.fn if ctx is not None else None
        while fn is not None and fn.kind == "lambda":
            fn = getattr(fn, "parent", None)
        if fn is None or fn.node is None or fn.node.type != "function_item" or not fn.generic_names:
            return
        gvals = []
        for v in f.get("values", []):
            for t in v.get("types", []):
                if t.get("generic_param"):
                    gvals.append((v, t))
                    break
        if not gvals:
            return
        insts = self.oracle.instantiations(self.path, field(fn.node, "name"))
        seen = {}
        for o in insts:
            targs = tuple(tuple(x) for x in o.get("type_args", []))
            if not targs or targs in seen:
                continue
            if any(re.search(r"\b[A-Z]\b", t) and t in fn.generic_names for _, t in targs):
                continue        # a generic-to-generic call: not a concrete instantiation
            sub = dict(targs)
            vals = []
            for v, t in gvals:
                sp = t.get("spelled") or t.get("canonical") or ""
                conc = re.sub(r"\b(%s)\b" % "|".join(map(re.escape, sub)), lambda m: sub[m.group(1)], sp)
                vals.append({"vid": v["vid"], "types": [rtypes.type_fact(conc, "compiler", "F")]})
            at = o["at"]["s"]
            seen[targs] = {"type_args": [t for _, t in targs],
                           "at": {"path": o["at_path"], "line": at[0], "col": at[1] + 1,
                                  "token": o.get("callee", "").split("::")[-1]},
                           "values": vals, "lvl": "F"}
        if seen:
            f["instantiations"] = list(seen.values())

    def _loop_body_sites(self, lp, chains, fact):
        body = lp.get("_body")
        if body is None:
            return
        nested_bodies = [x.get("_body") for x in lp.get("loops", []) if x.get("_body") is not None]
        ids = []
        for g in chains:
            s = g["_node"].start_byte
            if body.start_byte <= s < body.end_byte and not any(b.start_byte <= s < b.end_byte for b in nested_bodies):
                ids.append(g["id"])
        if ids:
            lp["body_sites"] = ids
        for x in lp.get("loops", []):
            self._loop_body_sites(x, chains, fact)

    # ------------------------------------------------------------------ index normal form
    def linear(self, e, ivars, midpoints, consts=None):
        """Linear form of an index/bound expression: (terms{name: coef}, const, base, of) or None.

        base is 'end' when the expression contains `X.len()` (then of = spelling of X); of is
        'var' when it contains a variable that is not an induction variable.
        """
        e = unparen(e)
        if e is None:
            return None
        t = e.type
        if t == "integer_literal":
            try:
                return ({}, _int(text(e)), "start", None)
            except ValueError:
                return None
        if t == "identifier":
            nm = text(e)
            if nm in ivars:
                return ({nm: 1}, 0, "start", None)
            sizes = getattr(self, "_sizes_tmp", None)
            if sizes and nm in sizes:
                return ({}, 0, "end", sizes[nm])
            if consts and nm in consts:
                return ({}, consts[nm], "start", None)
            return ({}, 0, "start", "var:" + nm)
        if t == "type_cast_expression":
            return self.linear(field(e, "value"), ivars, midpoints, consts)
        if t == "call_expression":
            f, _ = self._method_parts(e)
            if f is not None and f.type == "field_expression" and text(field(f, "field")) == "len" and \
                    not named_children(field(e, "arguments")):
                return ({}, 0, "end", text(unparen(field(f, "value"))))
            return None
        if t == "binary_expression":
            op = text(e.child_by_field_name("operator"))
            l = self.linear(field(e, "left"), ivars, midpoints, consts)
            r = self.linear(field(e, "right"), ivars, midpoints, consts)
            if l is None or r is None:
                return None
            if op in ("+", "-"):
                sign = 1 if op == "+" else -1
                if r[2] == "end" and op == "-":
                    return None
                terms = dict(l[0])
                for k, v in r[0].items():
                    if isinstance(v, int) and isinstance(terms.get(k, 0), int):
                        terms[k] = terms.get(k, 0) + sign * v
                    else:
                        terms[k] = "var"
                base = "end" if "end" in (l[2], r[2]) else "start"
                of = l[3] if l[3] is not None else r[3]
                if l[3] and r[3] and l[3] != r[3]:
                    of = "var"
                terms = {k: v for k, v in terms.items() if v != 0}
                return (terms, l[1] + sign * r[1], base, of)
            if op == "*":
                if not l[0] and l[3] is None and l[2] == "start":
                    return ({k: (v * l[1] if isinstance(v, int) else "var") for k, v in r[0].items()}, l[1] * r[1],
                            r[2], r[3]) if r[2] == "start" else None
                if not r[0] and r[3] is None and r[2] == "start":
                    return ({k: (v * r[1] if isinstance(v, int) else "var") for k, v in l[0].items()}, l[1] * r[1],
                            l[2], l[3]) if l[2] == "start" else None
                if not l[0] and not r[0]:          # `(h - 1) * w`: a loop-invariant variable
                    return ({}, 0, "start", "var")
                # i * cols: coefficient is a variable
                if l[0] and not r[0]:
                    return ({k: "var" for k in l[0]}, 0, "start", None)
                if r[0] and not l[0]:
                    return ({k: "var" for k in r[0]}, 0, "start", None)
                return None
            if op == "/":
                if l[0] or r[0]:
                    return None
                return ({}, 0, "start", "var")
            return None
        if t == "unary_expression" and text(e).startswith("-"):
            x = self.linear(named_children(e)[0], ivars, midpoints, consts)
            if x is None:
                return None
            return ({k: (-v if isinstance(v, int) else v) for k, v in x[0].items()}, -x[1], x[2], x[3])
        return None

    def index_nf(self, e, ivars, midpoints, ctx, source_txt=None):
        """Index normal form (ir.md 7.4) of a subscript index expression."""
        e = unparen(e)
        if e is None:
            return {"unknown": True}
        if e.type == "identifier" and text(e) in midpoints:
            return {"midpoint": midpoints[text(e)]}
        if e.type == "index_expression":
            return {"indirect": True}
        if e.type in ("call_expression",) and not (field(e, "function") is not None and
                                                    field(e, "function").type == "field_expression" and
                                                    text(field(field(e, "function"), "field")) == "len"):
            return {"var": True} if not any(x.type == "identifier" and text(x) in ivars for x in walk(e)) else \
                {"unknown": True}
        consts = self._local_consts(e, ctx)
        lin = self.linear(e, ivars, midpoints, consts)
        if lin is None:
            if any(x.type == "identifier" and text(x) in ivars for x in walk(e)):
                if any(x.type == "index_expression" for x in walk(e)):
                    return {"indirect": True}
                return {"unknown": True}
            return {"var": True}
        terms, const, base, of = lin
        if of is not None and (of == "var" or of.startswith("var:")):
            if not terms:
                return {"var": True}
            # a variable stride plus a loop-invariant variable offset (`a[(w * i + w - 1) as usize]`): the
            # access is still the strided term; the offset is reported as variable (defect F-INDEXNORM)
            if any(v == "var" for v in terms.values()):
                out = {"terms": [{"ivar": k, "coef": v} for k, v in terms.items()], "const": const,
                       "x_offset": "variable"}
                if base == "end":
                    out["base"] = "end"
                return out
            # a non-induction variable added to an induction variable: offset unknown
            return {"terms": [{"ivar": k, "coef": v} for k, v in terms.items()], "const": const, "base": base,
                    "x_plus_variable": True} if False else {"unknown": True}
        if base == "end" and source_txt is not None and of != source_txt:
            return {"var": True} if not terms else {"unknown": True}
        out = {"terms": [{"ivar": k, "coef": v} for k, v in terms.items()], "const": const}
        if base == "end":
            out["base"] = "end"
        return out

    def _local_sizes(self, e, ctx):
        """Immutable, never reassigned locals initialised with `X.len()` (R-UNIT-5 size locals): name -> X."""
        out = {}
        for x in walk(e):
            if x.type != "identifier":
                continue
            d = resolve(ctx.fn.decls, text(x), x.start_byte)
            if d is None or d.kind != "local" or d.mutable or d.init is None or ctx.fn.assigns.get(d.id):
                continue
            i = unparen(d.init)
            if i is not None and i.type == "call_expression":
                f, _ = self._method_parts(i)
                if f is not None and f.type == "field_expression" and text(field(f, "field")) == "len" and \
                        not named_children(field(i, "arguments")):
                    out[text(x)] = text(unparen(field(f, "value")))
        return out

    def _local_consts(self, e, ctx):
        """Immutable locals initialised with an integer literal, and SCREAMING_CASE constants
        with a literal value in this file (compile-time constants visible in the tree)."""
        out = {}
        for x in walk(e):
            if x.type != "identifier":
                continue
            nm = text(x)
            d = resolve(ctx.fn.decls, nm, x.start_byte)
            if d is not None and d.kind == "local" and not d.mutable and d.init is not None and \
                    unparen(d.init) is not None and unparen(d.init).type == "integer_literal" and \
                    not ctx.fn.assigns.get(d.id):
                out[nm] = _int(text(unparen(d.init)))
        return out



def code_lines(root):
    """In-scope code lines (non-blank, not only comment), run-length encoded [[first, count], ...] (IR 2 §16.4): every line
    that holds part of a token other than a comment; a multi-line token (string literal) covers its lines."""
    lines = set()
    stack = [root]
    while stack:
        n = stack.pop()
        if n.type in ("line_comment", "block_comment"):
            continue
        if n.child_count == 0:
            if n.end_byte > n.start_byte:
                lines.update(range(n.start_point[0] + 1, n.end_point[0] + 2 if n.end_point[1] > 0 else
                                   n.end_point[0] + 1))
            continue
        if n.type in ("string_literal", "raw_string_literal") and n.end_point[0] > n.start_point[0]:
            lines.update(range(n.start_point[0] + 1, n.end_point[0] + 2))
            continue
        stack.extend(n.children)
    out = []                     # IR 2 correction: `code_lines_rle` = [[first, count], ...]
    for ln in sorted(lines):
        if out and out[-1][0] + out[-1][1] == ln:
            out[-1][1] += 1
        else:
            out.append([ln, 1])
    return out


def site_start(site, node):
    return node.start_byte


def _int(s):
    s = s.replace("_", "")
    m = re.match(r"^(0x[0-9a-fA-F]+|0o[0-7]+|0b[01]+|[0-9]+)", s)
    if not m:
        raise ValueError(s)
    return int(m.group(1), 0)


ITER_RETURNING = {"iter", "iter_mut", "into_iter", "drain", "chars", "bytes", "char_indices", "lines",
                  "split_whitespace", "windows", "chunks", "chunks_exact", "rchunks", "chunk_by", "keys", "values",
                  "values_mut", "into_keys", "into_values", "map", "filter", "filter_map", "flat_map", "flatten",
                  "enumerate", "zip", "chain", "rev", "skip", "take", "step_by", "skip_while", "take_while",
                  "map_while", "inspect", "peekable", "cloned", "copied", "cycle", "fuse", "scan", "by_ref"}
OPTION_RETURNING = {"min", "max", "min_by_key", "max_by_key", "min_by", "max_by", "find", "find_map", "position",
                    "rposition", "rfind", "last", "nth", "next", "next_back", "first", "get", "get_mut", "pop",
                    "binary_search", "binary_search_by", "binary_search_by_key", "reduce"}


def _strip(o):
    if isinstance(o, dict):
        return {k: _strip(v) for k, v in o.items() if not k.startswith("_")}
    if isinstance(o, list):
        return [_strip(x) for x in o]
    return o


from . import loops as _L  # noqa: E402

for _name in ("_loop_site", "_loop_node", "_range_ivar", "_indexed_source", "_pos", "_while_ivars", "_updates",
              "_extra_cursors",
              "_body_scan", "_effect", "_var_type", "_recursion", "_derivation", "_header_is_chain",
              "_local_names_in", "_expr_returned"):
    setattr(FileWalker, _name, getattr(_L, _name))
