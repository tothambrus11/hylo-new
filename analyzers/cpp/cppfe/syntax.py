"""Syntax-tree front end for C++ (ir.md, IR 1).

One `Extractor` per file. It reports observations only (ir.md section 1): names as spelled,
receivers, argument shapes, loop shapes normalised relative to sources, what results are
bound to and how they are used. Every object carries the level (`lvl`) whose information it
needed:

* P0/P1: the concrete syntax tree of this file only (no name or type resolution),
* P2: declared types of locals, parameters and fields in this file, aliases and using
  directives of this file, and the table's `library_returns`,
* P3/F: facts supplied by a semantic oracle (`clangsem.Semantics`), tagged with the run level.

The level given to the constructor decides which information is *computed at all*: a P1 run
never looks at declared types, so no P1 fact can depend on them.
"""
import re

from . import typespell as T
from .table import table
from .tsparse import Src, parse, field, children, strip_parens, walk, contains

RANK = {"P0": 0, "P1": 1, "P2": 2, "P3": 3, "F": 4}
LOOP_TYPES = {"for_statement": "c_for", "for_range_loop": "range_for", "while_statement": "while", "do_statement": "do_while"}
FUNC_TYPES = ("function_definition", "lambda_expression")
ITER_BEGIN = {"begin": "begin", "cbegin": "begin", "end": "end", "cend": "end", "rbegin": "rbegin", "crbegin": "rbegin",
              "rend": "rend", "crend": "rend", "data": "data"}
SIZE_METHODS = {"size", "length", "ssize"}
MUTATING_METHODS = {"push_back", "emplace_back", "push_front", "emplace_front", "insert", "emplace", "erase", "pop_back",
                    "pop_front", "clear", "resize", "append", "push", "pop", "splice", "remove", "remove_if", "unique",
                    "assign", "swap", "insert_after", "erase_after", "emplace_after", "emplace_hint"}
KNOWN_LIBRARY_MACROS = {"assert"}
COMPARE_OPS = {"<", "<=", ">", ">=", "!=", "=="}
ASSIGN_OPS = {"+=": "+", "-=": "-", "*=": "*", "/=": "/", "%=": "%", "&=": "&", "|=": "|", "^=": "^", "<<=": "<<", ">>=": ">>"}
EXEC_POLICIES = {"par", "par_unseq", "seq", "unseq"}
INSERTERS = {"back_inserter", "front_inserter", "inserter", "ostream_iterator"}
APPENDERS = {"push_back", "emplace_back", "push_front", "emplace_front", "append", "push", "insert", "emplace"}


def _int(s):
    s = s.rstrip("uUlLzZ")
    try:
        return int(s, 0)
    except ValueError:
        return None


class Decl:
    __slots__ = ("name", "kind", "type_node", "declarator", "init", "start", "scope_end", "id", "node", "line", "col",
                 "spelled", "is_ref", "is_const_ref", "is_pointer", "array", "func", "is_auto", "struct_binding",
                 "range_of", "params_of_macro", "cls")

    def __init__(self, **kw):
        for k in self.__slots__:
            setattr(self, k, kw.get(k))


class Func:
    def __init__(self, node, kind, name, qualified, fid, parent=None, cls=None):
        self.node, self.kind, self.name, self.qualified, self.id, self.parent = node, kind, name, qualified, fid, parent
        self.cls = cls
        self.decls = []
        self.generic_params = []      # [{name, constraint, kind}]
        self.template_names = set()
        self.body = None
        self.params = []
        self.macro_name = None
        self.enclosing_attrs = []


class Values:
    """The `values` array of one site fact."""

    def __init__(self, ex, func):
        self.ex, self.func = ex, func
        self.items = []
        self.by_key = {}
        self.ivars = set()
        self.ctx = {}

    def vid(self, node, expr_text=None):
        ex = self.ex
        node = strip_parens(node)
        text = expr_text or ex.squash(node)
        decl = None
        if node is not None and node.type == "identifier":
            decl = ex.lookup(text, node.start_byte, self.func)
        elif node is not None and node.type == "field_expression":
            arg = field(node, "argument")
            if arg is not None and arg.type == "this":
                decl = ex.field_decl(ex.src.text(field(node, "field")), self.func)
        key = (text, decl.id if decl else None)
        if key in self.by_key:
            return self.by_key[key]
        vid = f"v{len(self.items)}"
        self.by_key[key] = vid
        v = {"vid": vid, "expr": text, "lvl": "P1"}
        self.items.append(v)
        if decl is not None:
            v["binding"] = ex.binding_obj(decl, node, self)
            if isinstance(decl.range_of, tuple) and decl.range_of[0] == "element_of":
                v["element_of"] = {"site": decl.range_of[1], "stage": decl.range_of[2]}
            v["searched"] = ["declaration", "uses"]
            su = ex.sequence_uses(decl, node)
            if su:
                v["sequence_uses"] = su
        elif node is not None and node.type == "identifier" and text not in ex.defined_functions:
            # no declaration in this file (a member or global declared in a header, or a dependency)
            fid = self.func.id if self.func is not None else ex.path
            v["binding"] = {"name": text, "id": f"{fid}#?{text}", "declared_in": "not_found", "lvl": "P1"}
            v["searched"] = ["declaration", "uses"]
            if ex.sem is not None:
                ref = ex.sem.decl_at(ex.path, node.start_point[0] + 1, node.start_point[1] + 1)
                if ref:
                    # F6 at P3/F: the compiler found the declaration (another file or a dependency)
                    v["binding"] = {"name": text, "id": f"decl:{ref['qualified']}", "lvl": ex.tlvl,
                                    "declared_in": "other_file" if ref.get("path") != ex.path else "same_file"}
                    if ref.get("path"):
                        v["binding"]["decl_at"] = {"line": ref["line"], "col": 1}
                        v["binding"]["x_decl_path"] = ref["path"]
                    kd = {"PARM_DECL": "param", "FIELD_DECL": "field", "VAR_DECL": "global"}.get(ref.get("kind"))
                    if kd:
                        v["binding"]["decl"] = kd
                    v["searched"] = ["declaration", "uses", "repository"]
        elif node is not None and node.type == "field_expression":
            fc = ex.from_call_of(node)
            if fc:
                v["from_call"] = fc
            if ex.p2:
                mt = ex.member_type_fact(node, self.func)
                if mt:
                    v.setdefault("types", []).append(mt)
            v["searched"] = ["declaration"] + (["repository"] if ex.sem is not None else [])
        elif node is not None and node.type == "call_expression":
            fc = ex.from_call_of(node)
            if fc:
                v["from_call"] = fc
        if node is not None and node.type == "subscript_expression" and "derived" not in v:
            base = field(node, "argument")
            idx = self.ex.subscript_index_node(node)
            bvid = self.vid(base)
            v["derived"] = {"from": bvid, "how": "index",
                            "index": self.ex.index_form(idx, self.ivars, self.ctx) if idx is not None else {"unknown": True}}
            if ex.p2:
                for bt in self.get(bvid).get("types", []):
                    if bt.get("element") and bt["lvl"] == "P2":
                        el = bt["element"]
                        tf = {"canonical": el, "via": "inference", "lvl": "P2"}
                        e2 = T.element_of(el)
                        if e2:
                            tf["element"] = e2
                        v.setdefault("types", []).append(tf)
                        break
        elif node is not None and node.type == "pointer_expression" and ex.src.text(node).startswith("*"):
            v["derived"] = {"from": self.vid(field(node, "argument")), "how": "deref"}
        tys = ex.type_facts(node, decl, self)
        if tys:
            v.setdefault("types", []).extend(tys)
        return vid

    def get(self, vid):
        for v in self.items:
            if v["vid"] == vid:
                return v
        return None


class Extractor:
    def __init__(self, relpath, data: bytes, level="P1", sem=None, macro_body=None, function_index=None):
        self.path = relpath
        self.src = Src(data)
        self.level = level
        self.rank = RANK[level]
        self.p2 = self.rank >= 2
        self.sem = sem if self.rank >= 3 else None
        self.tlvl = level if self.rank >= 3 else None    # level tag for compiler facts
        self.tab = table()
        self.tree = parse(data)
        self.root = self.tree.root_node
        self.macro_body = macro_body                      # (name, params, def_line) when parsing a macro body
        self.function_index = function_index or {}        # repo-wide function names (for callee origin at P1: same file only)
        self.facts = []
        self.funcs = []
        self.func_of_node = {}
        self.globals = []
        self.fields = {}            # class name -> {field: Decl}
        self.aliases = {}           # alias -> spelled type (P2)
        self.using_std = False
        self.using_names = set()
        self.macros = {}            # name -> (params or None, node)
        self.defined_functions = set()
        self.errors = []
        self.site_seq = 0
        self.absorbed = set()       # node ids absorbed into loop sites (accesses, calls, header chains, size bounds)
        self.site_of_node = {}      # (start,end,type) -> site id for chain roots / loops
        self.loop_infos = {}
        self.chain_roots = []
        self.stats = {"sites": 0, "site_errors": 0}
        self.cond_lines = set()      # lines inside a branch of conditional compilation (preproc.py), F7
        self.enumerators = set()
        self.class_methods = {}      # class (qualified) -> method names declared or defined in its body
        self.class_decl_line = {}    # class (qualified) -> line of its definition

    # ------------------------------------------------------------------ helpers
    def key(self, n):
        return (n.start_byte, n.end_byte, n.type)

    def t(self, n):
        return self.src.text(n)

    def squash(self, n):
        return re.sub(r"\s+", " ", self.t(n)).strip()

    def anchor(self, n, token=None):
        return {"path": self.path, "line": n.start_point[0] + 1, "col": n.start_point[1] + 1,
                "token": token if token is not None else self.t(n)}

    def new_id(self, prefix):
        self.site_seq += 1
        return f"{prefix}{self.site_seq}"

    # ------------------------------------------------------------------ pass 0: file-level declarations
    def collect(self):
        self._collect(self.root, None, [], None)
        self.enumerators = set()
        stack = [self.root]
        while stack:
            x = stack.pop()
            if x.type == "enumerator":
                nm = field(x, "name")
                if nm is not None:
                    self.enumerators.add(self.t(nm))
                continue
            if x.type in ("compound_statement",) and x.parent is not None and x.parent.type == "function_definition":
                # enumerators of local enums are still visible in the function: keep walking
                pass
            stack.extend(x.children)

    def _qual(self, ns, name):
        return "::".join([x for x in ns if x] + [name])

    def _collect(self, node, func, ns, cls):
        for c in node.children:
            t = c.type
            if t == "namespace_definition":
                nm = self.t(field(c, "name")) if field(c, "name") is not None else ""
                body = field(c, "body")
                if body is not None:
                    self._collect(body, func, ns + [nm], cls)
                continue
            if t in ("class_specifier", "struct_specifier", "union_specifier"):
                nm_node = field(c, "name")
                nm = self.t(nm_node) if nm_node is not None else ""
                body = field(c, "body")
                if body is not None:
                    qcls = self._qual(ns, nm) if nm else (cls or "")
                    self._collect_fields(body, qcls)
                    self._collect(body, func, ns + [nm], qcls)
                continue
            if t == "template_declaration":
                self._collect(c, func, ns, cls)
                continue
            if t == "function_definition":
                self._add_function(c, func, ns, cls)
                continue
            if t in ("preproc_function_def", "preproc_def"):
                nm = self.t(field(c, "name"))
                params = None
                if t == "preproc_function_def":
                    params = [self.t(p) for p in children(field(c, "parameters"))] if field(c, "parameters") is not None else []
                self.macros[nm] = (params, c)
                continue
            if t == "using_declaration" or t == "alias_declaration" or t == "type_definition":
                self._collect_alias(c)
            if t == "declaration" and func is None:
                for d in self._decls_from_declaration(c, None, "global", self.root.end_byte):
                    self.globals.append(d)
            if t in ("linkage_specification", "declaration_list", "preproc_if", "preproc_ifdef", "preproc_else",
                     "preproc_elif", "field_declaration_list"):
                self._collect(c, func, ns, cls)
                continue
            if t == "ERROR":
                self._collect(c, func, ns, cls)

    def _collect_alias(self, c):
        txt = self.squash(c)
        if c.type == "using_declaration":
            if re.match(r"^using\s+namespace\s+std\s*;", txt):
                self.using_std = True
            m = re.match(r"^using\s+std::([A-Za-z_][A-Za-z0-9_]*)\s*;", txt)
            if m:
                self.using_names.add(m.group(1))
        elif c.type == "alias_declaration":
            nm = field(c, "name")
            ty = field(c, "type")
            if nm is not None and ty is not None:
                self.aliases[self.t(nm)] = self.squash(ty)
        elif c.type == "type_definition":
            ty = field(c, "type")
            for d in c.children_by_field_name("declarator"):
                if d.type == "type_identifier" and ty is not None:
                    self.aliases[self.t(d)] = self.squash(ty)

    def _collect_fields(self, body, cls):
        fmap = self.fields.setdefault(cls, {})
        meths = self.class_methods.setdefault(cls, set())
        if body.parent is not None:
            self.class_decl_line.setdefault(cls, body.parent.start_point[0] + 1)
        for c in walk(body):
            if c.type == "field_declaration_list" and c is not body:
                continue
            if c.parent is not None and c.parent.type not in ("field_declaration_list", "preproc_if", "preproc_ifdef",
                                                               "preproc_else", "preproc_elif"):
                continue
            if c.type in ("field_declaration", "declaration", "function_definition", "template_declaration"):
                for x in walk(c):
                    if x.type == "function_declarator":
                        dn = field(x, "declarator")
                        if dn is not None:
                            meths.add(self.squash(dn).replace(" ", ""))
                        break
                    if x.type == "field_declaration_list":
                        break
        kids = []
        stack = list(reversed(body.children))
        while stack:                     # members inside #if/#ifdef branches of the class body count too
            c = stack.pop()
            if c.type in ("preproc_if", "preproc_ifdef", "preproc_else", "preproc_elif", "preproc_elifdef"):
                stack.extend(reversed(c.children))
                continue
            kids.append(c)
        for c in kids:
            if c.type == "field_declaration":
                ty = field(c, "type")
                for d in c.children_by_field_name("declarator"):
                    name_node, mods = self._declarator_name(d)
                    if name_node is None or name_node.type in ("function_declarator",):
                        continue
                    dd = self._make_decl(name_node, "field", ty, d, None, c, self.root.end_byte, None, mods, cls=cls)
                    dd.id = f"field:{cls}::{dd.name}"
                    fmap[dd.name] = dd

    def _declarator_name(self, d):
        """Return (identifier node, modifiers dict) for a declarator."""
        mods = {"ref": False, "rref": False, "pointer": False, "array": None}
        while d is not None:
            t = d.type
            if t in ("identifier", "field_identifier"):
                return d, mods
            if t == "reference_declarator":
                if self.t(d).lstrip().startswith("&&"):
                    mods["rref"] = True
                else:
                    mods["ref"] = True
                d = d.named_children[-1] if d.named_children else None
                continue
            if t == "pointer_declarator":
                mods["pointer"] = True
                d = field(d, "declarator")
                continue
            if t == "array_declarator":
                sz = field(d, "size")
                mods["array"] = self.t(sz) if sz is not None else ""
                d = field(d, "declarator")
                continue
            if t in ("init_declarator",):
                d = field(d, "declarator")
                continue
            if t == "function_declarator":
                return None, mods
            if t == "parenthesized_declarator":
                d = d.named_children[0] if d.named_children else None
                continue
            if t == "structured_binding_declarator":
                return d, mods
            if t == "qualified_identifier":
                return None, mods
            return None, mods
        return None, mods

    def _make_decl(self, name_node, kind, type_node, declarator, init, node, scope_end, func, mods, cls=None):
        base = self.squash(type_node) if type_node is not None else ""
        quals = []
        for q in node.children:
            if q.type == "type_qualifier":
                quals.append(self.t(q))
        spelled = " ".join(quals + [base]).strip()
        if mods.get("pointer"):
            spelled += "*"
        if mods.get("array") is not None:
            spelled += f"[{mods['array']}]"
        if mods.get("ref"):
            spelled += "&"
        if mods.get("rref"):
            spelled += "&&"
        is_auto = base in ("auto", "decltype(auto)") or base.endswith(" auto")
        d = Decl(name=self.t(name_node), kind=kind, type_node=type_node, declarator=declarator, init=init,
                 start=name_node.start_byte, scope_end=scope_end, node=node, line=name_node.start_point[0] + 1,
                 col=name_node.start_point[1] + 1, spelled=spelled, is_ref=mods.get("ref") or mods.get("rref"),
                 is_const_ref=("const" in quals) and (mods.get("ref") or mods.get("rref")), is_pointer=mods.get("pointer"),
                 array=mods.get("array"), func=func, is_auto=is_auto, cls=cls)
        if func is not None:
            d.id = f"{func.id}#{d.name}@{d.line}:{d.col}"
        else:
            d.id = f"{self.path}:{d.name}@{d.line}:{d.col}"
        return d

    def _decls_from_declaration(self, c, func, kind, scope_end):
        out = []
        ty = field(c, "type")
        static = any(ch.type == "storage_class_specifier" and self.t(ch) == "static" for ch in c.children)
        for d in c.children_by_field_name("declarator"):
            init = None
            if d.type == "init_declarator":
                init = field(d, "value")
            name_node, mods = self._declarator_name(d)
            if name_node is None:
                continue
            if name_node.type == "structured_binding_declarator":
                for nn in children(name_node):
                    if nn.type == "identifier":
                        dd = self._make_decl(nn, kind, ty, d, None, c, scope_end, func, mods)
                        dd.struct_binding = True
                        out.append(dd)
                continue
            out.append(self._make_decl(name_node, "static" if (static and kind == "local") else kind, ty, d, init, c,
                                       scope_end, func, mods))
        return out

    def _add_function(self, node, parent, ns, cls):
        decl = field(node, "declarator")
        fd = decl
        while fd is not None and fd.type in ("reference_declarator", "pointer_declarator"):
            fd = fd.named_children[-1] if fd.named_children else None
        if fd is None or fd.type != "function_declarator":
            name, qual = "<unknown>", "<unknown>"
        else:
            nn = field(fd, "declarator")
            name_txt = self.squash(nn) if nn is not None else "<unknown>"
            name = name_txt.split("::")[-1]
            qual = self._qual(ns, name_txt)
            if cls and "::" not in name_txt:
                qual = f"{cls}::{name_txt}" if not qual.startswith(cls) else qual
        kind = "method" if (cls or "::" in qual.replace(self._qual(ns, ""), "", 1)) else "function"
        fid = f"{self.path}:{qual}@{node.start_point[0] + 1}"
        f = Func(node, kind, name, qual, fid, parent, cls)
        f.body = field(node, "body")
        self.defined_functions.add(name)
        # template parameters
        p = node.parent
        while p is not None and p.type in ("template_declaration",):
            self._template_params(p, f)
            p = p.parent
        if fd is not None and fd.type == "function_declarator":
            params = field(fd, "parameters")
            if params is not None:
                for pd in children(params):
                    if pd.type not in ("parameter_declaration", "optional_parameter_declaration",
                                       "variadic_parameter_declaration"):
                        continue
                    ty = field(pd, "type")
                    dnode = field(pd, "declarator")
                    if dnode is None:
                        continue
                    name_node, mods = self._declarator_name(dnode)
                    if name_node is None:
                        continue
                    end = node.end_byte
                    dd = self._make_decl(name_node, "param", ty, dnode, None, pd, end, f, mods)
                    f.decls.append(dd)
                    f.params.append(dd)
                    if ty is not None and self.t(ty) == "auto":
                        f.generic_params.append({"name": dd.name, "constraint": "unconstrained", "kind": "auto"})
                        f.template_names.add(dd.name)
        if name in self.tab.test_attrs or name in self.tab.bench_attrs:
            f.enclosing_attrs = [name]
        self.funcs.append(f)
        self.func_of_node[self.key(node)] = f
        if f.body is not None:
            self._collect_locals(f.body, f)

    def _template_params(self, tnode, f):
        plist = field(tnode, "parameters")
        constraint_clause = None
        for c in tnode.children:
            if c.type == "requires_clause":
                constraint_clause = self.squash(c)
        if plist is None:
            return
        for p in children(plist):
            txt = self.squash(p)
            if p.type in ("type_parameter_declaration", "variadic_type_parameter_declaration"):
                nm = p.named_children[-1] if p.named_children else None
                if nm is None:
                    continue
                name = self.t(nm)
                f.generic_params.append({"name": name, "constraint": constraint_clause or "unconstrained", "kind": "type"})
                f.template_names.add(name)
            elif p.type in ("parameter_declaration", "optional_type_parameter_declaration",
                            "optional_parameter_declaration"):
                # constrained parameter: 'std::ranges::random_access_range R'
                ty = field(p, "type")
                dn = field(p, "declarator") or field(p, "name")
                if dn is None:
                    continue
                name = self.t(dn).split("=")[0].strip()
                ctext = self.squash(ty) if ty is not None else "unconstrained"
                if ctext in ("int", "std::size_t", "size_t", "bool", "unsigned", "char", "long"):
                    continue    # non-type template parameter
                f.generic_params.append({"name": name, "constraint": ctext, "kind": "type"})
                f.template_names.add(name)

    def _collect_locals(self, body, f):
        """Locals, loop variables, lambda (closure) parameters inside a function body."""
        stack = [(body, f)]
        while stack:
            n, fn = stack.pop()
            for c in n.children:
                t = c.type
                if t == "lambda_expression":
                    lf = self._add_lambda(c, fn)
                    b = field(c, "body")
                    if b is not None:
                        stack.append((b, lf))
                    continue
                if t == "declaration":
                    scope_end = self._scope_end(c)
                    for d in self._decls_from_declaration(c, fn, "local", scope_end):
                        fn.decls.append(d)
                elif t == "for_range_loop":
                    ty = field(c, "type")
                    dn = field(c, "declarator")
                    if dn is not None:
                        name_node, mods = self._declarator_name(dn)
                        if name_node is not None and name_node.type == "structured_binding_declarator":
                            for nn in children(name_node):
                                if nn.type == "identifier":
                                    dd = self._make_decl(nn, "loop_var", ty, dn, None, c, c.end_byte, fn, mods)
                                    dd.struct_binding = True
                                    dd.range_of = field(c, "right")
                                    fn.decls.append(dd)
                        elif name_node is not None:
                            dd = self._make_decl(name_node, "loop_var", ty, dn, None, c, c.end_byte, fn, mods)
                            dd.range_of = field(c, "right")
                            fn.decls.append(dd)
                elif t == "condition_clause":
                    for cc in c.children:
                        if cc.type == "declaration":
                            for d in self._decls_from_declaration(cc, fn, "local", self._scope_end(c)):
                                fn.decls.append(d)
                elif t == "catch_clause":
                    pass
                stack.append((c, fn))

    def _scope_end(self, n):
        p = n.parent
        while p is not None:
            if p.type in ("compound_statement", "for_statement", "for_range_loop", "while_statement", "if_statement",
                          "switch_statement", "translation_unit", "lambda_expression", "function_definition"):
                return p.end_byte
            p = p.parent
        return self.root.end_byte

    def _add_lambda(self, node, parent):
        line = node.start_point[0] + 1
        fid = f"{parent.id}/lambda@{line}:{node.start_point[1] + 1}"
        f = Func(node, "lambda", "<lambda>", f"{parent.qualified}::<lambda>", fid, parent, parent.cls)
        f.body = field(node, "body")
        decl = field(node, "declarator")
        if decl is not None:
            params = field(decl, "parameters")
            if params is not None:
                for pd in children(params):
                    if pd.type not in ("parameter_declaration", "optional_parameter_declaration"):
                        continue
                    ty = field(pd, "type")
                    dnode = field(pd, "declarator")
                    if dnode is None:
                        continue
                    name_node, mods = self._declarator_name(dnode)
                    if name_node is None:
                        continue
                    dd = self._make_decl(name_node, "closure_param", ty, dnode, None, pd, node.end_byte, f, mods)
                    f.decls.append(dd)
                    f.params.append(dd)
                    if ty is not None and self.t(ty) == "auto":
                        f.generic_params.append({"name": dd.name, "constraint": "unconstrained", "kind": "auto"})
                        f.template_names.add(dd.name)
        self.funcs.append(f)
        self.func_of_node[self.key(node)] = f
        return f

    # ------------------------------------------------------------------ name lookup
    def lookup(self, name, pos, func):
        f = func
        while f is not None:
            best = None
            for d in f.decls:
                if d.name == name and d.start <= pos <= (d.scope_end or 0):
                    if best is None or d.start > best.start:
                        best = d
            if best is not None:
                return best
            if f.kind == "lambda":
                f = f.parent
                continue
            break
        cls = func.cls if func is not None else None
        if cls:
            d = self.field_decl(name, func)
            if d is not None:
                return d
        best = None
        for d in self.globals:
            if d.name == name and d.start <= pos:
                best = d
        return best

    def field_decl(self, name, func):
        cls = func.cls if func is not None else None
        if cls is None and func is not None and "::" in func.qualified:
            cls = func.qualified.rsplit("::", 1)[0]
        if not cls:
            return None
        for c, fm in self.fields.items():
            if (c == cls or c.endswith("::" + cls) or cls.endswith("::" + c)) and name in fm:
                return fm[name]
        return None

    def func_at(self, node):
        p = node
        while p is not None:
            if p.type in FUNC_TYPES:
                f = self.func_of_node.get(self.key(p))
                if f is not None:
                    return f
            p = p.parent
        return None

    def first_use_at(self, decl, pos):
        """No reference to the variable between its declaration and position pos."""
        f = decl.func
        if f is None or f.body is None:
            return False
        end_decl = decl.node.end_byte if decl.node is not None else decl.start
        for x in walk(f.body):
            if x.type == "identifier" and self.t(x) == decl.name and end_decl <= x.start_byte < pos:
                if self.lookup(decl.name, x.start_byte, self.func_at(x) or f) is decl:
                    return False
        return True

    def binding_obj(self, decl, node, values):
        b = {"name": decl.name, "id": decl.id, "decl": decl.kind, "declared_in": "same_file",
             "decl_at": {"line": decl.line, "col": decl.col}}
        if decl.kind not in ("param", "field", "global", "closure_param"):
            b["reassigned"] = self.reassigned(decl, node.start_byte)
        values._use_pos = node.start_byte
        init = self.init_obj(decl, values)
        cl = self.creation_length(decl)
        if cl:
            init = dict(init or {"kind": "sized", "lvl": "P1"})
            cl["lvl"] = "P1"
            init["length"] = cl
        if init:
            b["init"] = init
        return b

    def reassigned(self, decl, pos):
        f = decl.func
        if f is None or f.body is None:
            return False
        for n in walk(f.body):
            if n.start_byte <= decl.start or n.start_byte >= pos:
                continue
            if n.type == "assignment_expression":
                left = strip_parens(field(n, "left"))
                if left is not None and left.type == "identifier" and self.t(left) == decl.name:
                    if self.lookup(decl.name, left.start_byte, f) is decl:
                        return True
            elif n.type == "update_expression":
                a = strip_parens(field(n, "argument"))
                if a is not None and a.type == "identifier" and self.t(a) == decl.name:
                    if self.lookup(decl.name, a.start_byte, f) is decl:
                        return True
        return False

    def init_obj(self, decl, values):
        init = strip_parens(decl.init)
        if init is None:
            if decl.node is not None and decl.declarator is not None and decl.declarator.type == "init_declarator":
                v = field(decl.declarator, "value")
                if v is not None and v.type in ("argument_list", "initializer_list"):
                    args = children(v)
                    if len(args) == 1 and self.size_call_of(args[0]) is not None:
                        return {"kind": "sized", "lvl": "P1"}
                    if args and all(a.type in ("number_literal", "string_literal", "char_literal") for a in args):
                        return {"kind": "literal", "lvl": "P1"}
            return None
        if init.type in ("identifier",):
            other = self.lookup(self.t(init), init.start_byte, decl.func)
            if other is not None and other is not decl and not decl.is_ref:
                o = {"kind": "copy", "of": values.vid(init), "lvl": "P1"}
                if getattr(values, "_use_pos", None) is not None:
                    o["first_use_is_this_site"] = self.first_use_at(decl, values._use_pos)
                return o
            return {"kind": "other", "lvl": "P1"}
        if init.type in ("initializer_list", "number_literal", "string_literal", "char_literal", "true", "false"):
            return {"kind": "literal", "lvl": "P1"}
        sid = self.site_of_node.get(self.key(init))
        if sid is not None:
            return {"kind": "site_result", "site": sid, "lvl": "P1"}
        if init.type == "call_expression":
            return {"kind": "call", "lvl": "P1"}
        return {"kind": "other", "lvl": "P1"}

    # ------------------------------------------------------------------ site status facts (IR 2, 16.2)
    SEQ_ONLY_STD = {"sort", "stable_sort", "partial_sort", "nth_element", "reverse", "rotate", "shuffle", "unique",
                    "for_each", "transform", "accumulate", "reduce", "copy", "copy_if", "fill", "iota", "find",
                    "find_if", "count", "count_if", "all_of", "any_of", "none_of", "min_element", "max_element",
                    "minmax_element", "lower_bound", "upper_bound", "equal_range", "binary_search", "remove",
                    "remove_if", "partition", "stable_partition", "is_sorted", "equal", "mismatch", "search",
                    "inner_product", "partial_sum", "adjacent_difference", "begin", "end", "size", "data", "empty",
                    "next_permutation", "prev_permutation", "make_heap", "push_heap", "pop_heap", "sort_heap",
                    "merge", "includes", "set_union", "set_intersection", "set_difference", "replace", "replace_if",
                    "generate", "swap_ranges", "distance", "adjacent_find", "rbegin", "rend", "cbegin", "cend"}

    def sequence_uses(self, decl, at_node):
        """R-STATUS-1.2 uses of the same variable in the enclosing function (not reassigned in between is left to
        the engine with `reassigned`): iterated by a range-for, passed to a std:: sequence-only operation (also
        through `x.begin()`/`std::begin(x)`), subscripted by an integer literal."""
        f = decl.func
        body = f.body if f is not None else None
        if body is None:
            return []
        out, seen = [], set()
        for x in walk(body):
            if x.type != "identifier" or self.t(x) != decl.name:
                continue
            if self.lookup(decl.name, x.start_byte, self.func_at(x) or f) is not decl:
                continue
            p = x.parent
            while p is not None and p.type == "parenthesized_expression":
                p = p.parent
            if p is None:
                continue
            u = None
            if p.type == "for_range_loop" and self.key(strip_parens(field(p, "right")) or p) == self.key(x):
                u = {"kind": "foreach", "anchor": self.anchor(self.loop_keyword(p))}
            elif p.type == "subscript_expression" and self.key(strip_parens(field(p, "argument"))) == self.key(x):
                idx = strip_parens(self.subscript_index_node(p))
                if idx is not None and idx.type == "number_literal":
                    u = {"kind": "int_subscript", "anchor": self.anchor(self.subscript_bracket(p), "[")}
            else:
                call, arg = None, x
                if p.type == "field_expression":     # x.begin() / x.end() handed to an algorithm
                    gp = p.parent
                    fld = field(p, "field")
                    if gp is not None and gp.type == "call_expression" and fld is not None and \
                            self.t(fld) in ITER_BEGIN:
                        arg = gp
                        p = gp.parent
                if p is not None and p.type == "argument_list":
                    call = p.parent
                elif p is not None and p.type == "call_expression" and arg is not x:
                    call = None
                if call is not None and call.type == "call_expression":
                    cp = self.call_parts(call)
                    if cp is None and call.parent is not None and call.parent.type == "argument_list":
                        cp = None
                    if cp is not None and cp["syntax"] == "call" and cp["name"] in ITER_BEGIN and \
                            call.parent is not None and call.parent.type == "argument_list":
                        call = call.parent.parent
                        cp = self.call_parts(call)
                    if cp is not None and cp["syntax"] == "call" and (cp["qualifier"] or "").startswith("std") and \
                            cp["name"] in self.SEQ_ONLY_STD and cp["name"] not in ITER_BEGIN:
                        u = {"kind": "seq_call", "name": cp["spelled"], "anchor": self.anchor(cp["name_node"])}
            if u is not None:
                k = (u["kind"], u["anchor"]["line"], u["anchor"]["col"])
                if k not in seen:
                    seen.add(k)
                    u["lvl"] = "P1"
                    out.append(u)
        return out

    def from_call_of(self, node):
        """value.from_call: the value is a call's result or a field of one (`f().x`, `obj.get()->items`)."""
        cur = strip_parens(node)
        while cur is not None and cur.type == "field_expression":
            cur = strip_parens(field(cur, "argument"))
        if cur is None or cur.type != "call_expression":
            return None
        cp = self.call_parts(cur)
        if cp is None:
            return None
        o = {"name": cp["name"], "lvl": "P1"}
        if cp.get("qualifier"):
            o["qualified"] = cp["qualifier"] + "::" + cp["name"]
            if cp["qualifier"].split("::")[0] == "std":
                o["origin"] = "std"
        elif cp["syntax"] == "call" and cp["name"] in self.defined_functions:
            o["origin"] = "repo"
        return o

    def class_key(self, canon):
        """The same-file class a canonical type names (through pointers and smart pointers), or None."""
        c = T.strip_cv_ref(canon or "").rstrip("*").strip()
        head, args = T.split_template(c)
        if head.split("::")[-1] in ("shared_ptr", "unique_ptr", "intrusive_ptr", "weak_ptr", "scoped_ptr",
                                     "QSharedPointer", "QScopedPointer", "Ptr", "RefPtr", "ComPtr") and args:
            c = T.strip_cv_ref(args[0]).rstrip("*").strip()
            head, args = T.split_template(c)
        name = head.split("::")[-1] if head else c.split("::")[-1]
        for k in self.fields:
            if k == head or k.split("::")[-1] == name:
                return k
        for k in self.class_methods:
            if k == head or k.split("::")[-1] == name:
                return k
        return None

    def expr_declared_type(self, n, func, depth=0):
        """P2: canonical declared type of an expression from declarations in this file (identifiers, `this`,
        member chains `a.b`, `p->b`, element of a subscript), or None."""
        n = strip_parens(n)
        if n is None or depth > 6:
            return None
        if n.type == "identifier":
            d = self.lookup(self.t(n), n.start_byte, func)
            if d is None:
                return None
            tf = self.declared_type_fact(d) if not d.is_auto else self.inferred_type_fact(d, None)
            return (tf or {}).get("canonical")
        if n.type == "this":
            cls = func.cls if func is not None else None
            if cls is None and func is not None and "::" in func.qualified:
                cls = func.qualified.rsplit("::", 1)[0]
            return (cls + "*") if cls else None
        if n.type == "field_expression":
            base = self.expr_declared_type(field(n, "argument"), func, depth + 1)
            if base is None:
                return None
            ck = self.class_key(base)
            if ck is None:
                return None
            fd = self.fields.get(ck, {}).get(self.t(field(n, "field")))
            if fd is None:
                return None
            tf = self.declared_type_fact(fd)
            return (tf or {}).get("canonical")
        if n.type == "subscript_expression":
            base = self.expr_declared_type(field(n, "argument"), func, depth + 1)
            return T.element_of(base) if base else None
        return None

    def member_type_fact(self, node, func):
        """F-SAMEFILE: type of a member chain whose classes are defined in this file (`m_imp->m_stack`)."""
        arg = strip_parens(field(node, "argument"))
        if arg is not None and arg.type == "this":
            return None          # handled through the field's own declaration
        canon = self.expr_declared_type(node, func)
        if not canon:
            return None
        tf = {"canonical": canon, "via": "declaration", "lvl": "P2"}
        el = T.element_of(canon)
        if el:
            tf["element"] = el
        self.add_origin(tf)
        return tf

    def add_origin(self, tf):
        """types[].origin / decl_at / defines / extent / element_is_reference from what this file shows (P2)."""
        canon = tf.get("canonical") or ""
        c = T.strip_cv_ref(canon)
        base = re.sub(r"\[[^\]]*\]$", "", c).rstrip("*").strip()
        head, args = T.split_template(base)
        if c.startswith("std::") or head.startswith("std::"):
            tf.setdefault("origin", "std")
        elif base in T.FUNDAMENTAL or (c != base and base in T.FUNDAMENTAL):
            tf.setdefault("origin", "builtin")
        else:
            ck = self.class_key(base)
            if ck is not None and (c.endswith("*") is False or True):
                if not c.rstrip().endswith("*") and not re.search(r"\[[^\]]*\]$", c):
                    tf.setdefault("origin", "repo")
                    if ck in self.class_decl_line:
                        tf["decl_at"] = {"path": self.path, "line": self.class_decl_line[ck]}
                    meths = self.class_methods.get(ck, set())
                    d = []
                    if {"begin", "end"} <= meths:
                        d.append("iteration_protocol")
                    if "operator[]" in meths:
                        d.append("int_subscript")
                    tf["defines"] = d
            elif re.search(r"\[[^\]]*\]$", c) or c.endswith("*"):
                tf.setdefault("origin", "builtin")
        m = re.search(r"\[\s*(\d+)\s*\](?:\[[^\]]*\])*$", c)
        if m:
            tf["extent"] = int(m.group(1))
        elif head in ("std::array",) and args and len(args) == 2 and args[1].strip().isdigit():
            tf["extent"] = int(args[1].strip())
        el = tf.get("element")
        if el:
            e = T.strip_cv_ref(el)
            eh, _ = T.split_template(e)
            if e.endswith("*") or eh.split("::")[-1] in ("shared_ptr", "unique_ptr", "weak_ptr", "intrusive_ptr",
                                                        "reference_wrapper"):
                tf["element_is_reference"] = True
        return tf

    # ------------------------------------------------------------------ types (P2 / P3 / F)
    def canonical_declared(self, spelled):
        s = T.strip_cv_ref(spelled)
        # resolve aliases of this file (P2)
        for _ in range(4):
            base = s.rstrip("*")
            stars = s[len(base):]
            if base in self.aliases:
                s = T.strip_cv_ref(self.aliases[base]) + stars
            else:
                break
        head, args = T.split_template(s)
        if self.using_std or self.using_names:
            def qual(h):
                if "::" in h:
                    return h
                if h in self.tab.std_type_names and (self.using_std or h in self.using_names):
                    return "std::" + h
                return h
            if args is not None:
                s = T.join_template(qual(head), [self.canonical_arg(a) for a in args])
            else:
                base = s.rstrip("*")
                s = qual(base) + s[len(base):]
        if s == "size_t":
            s = "std::size_t"
        return s

    def canonical_arg(self, a):
        c = a.strip()
        const = c.startswith("const ")
        inner = self.canonical_declared(c[6:] if const else c)
        return ("const " + inner) if const else inner

    def generic_param_of(self, spelled, func):
        f = func
        names = set()
        while f is not None:
            names |= f.template_names
            f = f.parent
        for nm in names:
            if re.search(r"(?<![A-Za-z0-9_])" + re.escape(nm) + r"(?![A-Za-z0-9_])", spelled or ""):
                return nm
        return None

    def declared_type_fact(self, decl):
        """Type fact from the declaration in this file (P2)."""
        if not decl.spelled or decl.is_auto:
            return None
        if decl.kind == "param" and decl.func is not None and decl.func.kind != "lambda" and \
                decl.type_node is not None and self.t(decl.type_node) == "auto":
            return None
        canon = self.canonical_declared(decl.spelled)
        tf = {"spelled": decl.spelled, "canonical": canon, "via": "declaration", "lvl": "P2"}
        el = T.element_of(canon)
        if el:
            tf["element"] = el
        gp = self.generic_param_of(decl.spelled, decl.func)
        if gp:
            tf["generic_param"] = gp
        else:
            self.add_origin(tf)
        return tf

    def inferred_type_fact(self, decl, values, depth=0):
        """`auto x = ...` with a visible copy source, constructor, literal or library return (P2)."""
        init = strip_parens(decl.init)
        if init is None or depth > 3:
            return None
        if init.type == "identifier":
            other = self.lookup(self.t(init), init.start_byte, decl.func)
            if other is not None and other is not decl:
                tf = self.declared_type_fact(other) or self.inferred_type_fact(other, values, depth + 1)
                if tf:
                    tf = dict(tf)
                    tf.pop("spelled", None)
                    tf["via"] = "inference"
                    return tf
            return None
        if init.type == "call_expression":
            fn = field(init, "function")
            fname = self.squash(fn) if fn is not None else ""
            args = children(field(init, "arguments")) if field(init, "arguments") is not None else []
            q = fname if fname.startswith("std::") else ("std::" + fname if self.using_std else fname)
            row = self.tab.library_return(q, len(args))
            if row is None and q.startswith("std::ranges::views::"):
                row = self.tab.library_return(q.replace("std::ranges::views::", "std::views::"), len(args))
            if row is not None:
                canon = row["returns"].get("canonical", "")
                for i, a in enumerate(args, 1):
                    canon = canon.replace(f"$A{i}", self.literal_type(a) or "$A%d" % i)
                if "$" in canon:
                    return None
                tf = {"canonical": canon, "via": "library_return", "lvl": "P2"}
                el = T.element_of(canon)
                if el:
                    tf["element"] = el
                return tf
            if fn is not None and fn.type in ("template_type", "qualified_identifier") and "<" in fname:
                canon = self.canonical_declared(fname)
                tf = {"spelled": fname, "canonical": canon, "via": "constructor", "lvl": "P2"}
                el = T.element_of(canon)
                if el:
                    tf["element"] = el
                return tf
        if init.type == "compound_literal_expression":
            ty = field(init, "type")
            if ty is not None:
                canon = self.canonical_declared(self.squash(ty))
                return {"spelled": self.squash(ty), "canonical": canon, "via": "constructor", "lvl": "P2"}
        if init.type == "string_literal":
            return {"canonical": "const char*", "element": "char", "via": "literal", "lvl": "P2"}
        if init.type == "new_expression":
            # F-NEWARR: `auto p = new int[100][200]` allocates an array of 100 rows of int[200]
            ty = field(init, "type")
            dcl = field(init, "declarator")
            if ty is not None and dcl is not None and dcl.type == "new_declarator":
                dims = re.findall(r"\[([^\]]*)\]", self.t(dcl))
                if dims:
                    base = self.canonical_declared(self.squash(ty))
                    spell = base + "".join(f"[{d.strip()}]" if re.fullmatch(r"\s*\d+\s*", d) else "[]" for d in dims)
                    tf = {"canonical": spell, "via": "constructor",
                          "element": base + "".join(f"[{d.strip()}]" for d in dims[1:]), "lvl": "P2"}
                    self.add_origin(tf)
                    return tf
        return None

    def enclosing_named_function(self, f):
        while f is not None and f.kind == "lambda":
            f = f.parent
        return f

    def lambda_entry(self, lam_node, f):
        """The compiler's instantiated view of a lambda (sem.lambda_info), keyed by the lambda's '['."""
        g = self.enclosing_named_function(f)
        if g is None or self.sem is None or not hasattr(self.sem, "lambda_info"):
            return None
        info = self.sem.lambda_info(self.path, g.name)
        return info.get((lam_node.start_point[0] + 1, lam_node.start_point[1] + 1))

    def lambda_param_type(self, decl):
        """P3/F: the type a generic lambda's parameter was instantiated with (one instantiation only)."""
        lf = decl.func
        if lf is None or lf.kind != "lambda":
            return None
        ent = self.lambda_entry(lf.node, lf)
        if not ent:
            return None
        ts = ent["params"].get(decl.name) or []
        if len(ts) != 1:
            return None
        c = T.clean_compiler_spelling(ts[0])
        out = {"canonical": c, "spelled": T.squash(ts[0])}
        el = T.element_of(c)
        if el:
            out["element"] = el
        return out

    PASS_ELEMENT = {"filter", "take", "drop", "reverse", "common", "all", "as_const", "stride", "take_while",
                    "drop_while", "ref", "owning", "as_rvalue"}

    def element_through_chain(self, n, values, depth):
        """P3/F: element type of a view pipeline, from its source's element type and the compiler's result
        types of transform closures (range_value_t of the views in the table's adaptor rows)."""
        if n is None or depth > 12:
            return None
        st = self._raw_stage(n)
        if st is None:
            if n.type == "identifier":
                d = self.lookup(self.t(n), n.start_byte, self.func_at(n))
                if d is None:
                    return None
                tfs = []
                if self.p2:
                    tf = self.declared_type_fact(d)
                    if tf:
                        tfs.append(tf)
                if self.sem is not None and d.kind != "field":
                    ti = self.sem.decl_type(self.path, d.line, d.col)
                    if ti:
                        tfs.append(ti)
                for tf in tfs:
                    if tf.get("element"):
                        return tf["element"]
                if d.init is not None:
                    return self.element_through_chain(strip_parens(d.init), values, depth + 1)
            return None
        name = st["name"]
        src = st.get("receiver")
        if src is None and st.get("args"):
            src = st["args"][0]
        if name in self.PASS_ELEMENT:
            return self.element_through_chain(strip_parens(src), values, depth + 1)
        if name == "transform" and st["syntax"] in ("pipe", "call"):
            lam = None
            for a in st.get("args", []):
                a = strip_parens(a)
                if a is not None and a.type == "lambda_expression":
                    lam = a
            if lam is None:
                return None
            ent = self.lambda_entry(lam, self.func_at(lam) and self.func_of_node.get(self.key(lam)) or self.func_at(lam))
            if ent and len(ent["returns"]) == 1:
                return T.clean_compiler_spelling(ent["returns"][0])
        return None

    def literal_type(self, a):
        a = strip_parens(a)
        if a is None:
            return None
        if a.type == "number_literal":
            s = self.t(a)
            if re.search(r"[.eE]", s) and not s.lower().startswith("0x"):
                return "float" if s.lower().endswith("f") else "double"
            suf = re.sub(r"^[0-9a-fA-FxX']+", "", s).lower()
            return {"": "int", "l": "long", "ll": "long long", "u": "unsigned int", "ul": "unsigned long",
                    "lu": "unsigned long", "ull": "unsigned long long", "z": "long", "uz": "std::size_t"}.get(suf, "int")
        if a.type == "char_literal":
            return "char"
        if a.type in ("true", "false"):
            return "bool"
        return None

    def library_return_fact(self, node):
        """P2: the type of a call listed in the table's library_returns (std::views::iota(1))."""
        cp = self.call_parts(node)
        if cp is None or cp["syntax"] != "call":
            return None
        q = (cp["qualifier"] + "::" if cp["qualifier"] else ("std::" if self.using_std else "")) + cp["name"]
        row = self.tab.library_return(q, len(cp["args"]))
        if row is None and q.startswith("std::ranges::views::"):
            row = self.tab.library_return(q.replace("std::ranges::views::", "std::views::"), len(cp["args"]))
        if row is None:
            return None
        canon = row["returns"].get("canonical", "")
        for i, a in enumerate(cp["args"], 1):
            canon = canon.replace(f"$A{i}", self.literal_type(a) or f"$A{i}")
        if "$" in canon:
            return None
        tf = {"canonical": canon, "via": "library_return", "lvl": "P2"}
        el = T.element_of(canon)
        if el:
            tf["element"] = el
        return tf

    def sem_type_of(self, node, depth=0):
        """P3/F: compiler type of an identifier or member chain when the expression itself carries none (a unit
        with errors drops the member expression): the referenced declaration's type, else the member's declared
        type looked up from the base's type (F-P3MEMBER)."""
        if self.sem is None or node is None or depth > 6:
            return None
        n = strip_parens(node)
        st = self.sem.expr_type(self.path, n.start_point[0] + 1, n.start_point[1] + 1, n.end_point[0] + 1,
                                n.end_point[1] + 1)
        if st is not None and not (st.get("canonical") == "int" and n.type == "field_expression"):
            return st
        if n.type == "identifier":
            ref = self.sem.decl_at(self.path, n.start_point[0] + 1, n.start_point[1] + 1)
            if ref and ref.get("type"):
                return ref["type"]
            d = self.lookup(self.t(n), n.start_byte, self.func_at(n))
            if d is not None and d.kind != "field":
                return self.sem.decl_type(self.path, d.line, d.col)
            return None
        if n.type == "this":
            f = self.func_at(n)
            cls = f.cls if f is not None else None
            return {"canonical": cls + "*"} if cls else None
        if n.type == "field_expression":
            fld = field(n, "field")
            if fld is None:
                return None
            ref = self.sem.decl_at(self.path, fld.start_point[0] + 1, fld.start_point[1] + 1)
            if ref and ref.get("type"):
                return ref["type"]
            base = self.sem_type_of(field(n, "argument"), depth + 1)
            if base is None and strip_parens(field(n, "argument")) is not None and \
                    strip_parens(field(n, "argument")).type == "this":
                f = self.func_at(n)
                cls = (f.cls if f is not None else None) or (f.qualified.rsplit("::", 1)[0] if f and "::" in f.qualified
                                                             else None)
                base = {"canonical": cls} if cls else None
            if base is None or not hasattr(self.sem, "member_type"):
                return None
            return self.sem.member_type(base["canonical"], self.t(fld))
        return None

    def temporary_type_fact(self, node):
        """F-TEMPTYPE: a temporary built by naming a standard type: `std::string("c")`, `std::vector<int>(n)`."""
        cp = self.call_parts(node)
        if cp is None:
            return None
        spelled = None
        if cp["syntax"] == "constructor":
            spelled = cp["spelled"]
        elif cp["syntax"] == "call" and cp["qualifier"] == "std" and cp["name"] in self.tab.std_type_names:
            spelled = cp["spelled"]
        elif cp["syntax"] == "call" and not cp["qualifier"] and self.using_std and cp["name"] in self.tab.std_type_names \
                and cp["name"] not in self.defined_functions:
            spelled = "std::" + cp["name"]
        if not spelled:
            return None
        canon = self.canonical_declared(spelled)
        if "::" not in canon and "<" not in canon:
            return None
        tf = {"spelled": spelled, "canonical": canon, "via": "constructor", "origin": "std" if canon.startswith("std::")
              else "unknown", "lvl": "P2"}
        el = T.element_of(canon)
        if el:
            tf["element"] = el
        return tf

    def braced_list_type_fact(self, node):
        """F-TEMPTYPE: a braced list of literals iterated or passed on: std::initializer_list of the literal type."""
        els = children(node)
        if not els:
            return None
        tys = {self.literal_type(e) or ("const char*" if strip_parens(e).type == "string_literal" else None) for e in els}
        if len(tys) != 1 or None in tys:
            return None
        el = tys.pop()
        return {"canonical": f"std::initializer_list<{el}>", "element": el, "via": "literal", "origin": "std",
                "extent": len(els), "lvl": "P2"}

    def type_facts(self, node, decl, values):
        out = []
        if self.p2 and decl is None and node is not None and node.type == "call_expression":
            tf = self.library_return_fact(node) or self.temporary_type_fact(node)
            if tf is not None:
                out.append(tf)
        if self.p2 and decl is None and node is not None and node.type == "initializer_list":
            tf = self.braced_list_type_fact(node)
            if tf is not None:
                out.append(tf)
        if self.p2 and decl is not None:
            tf = self.declared_type_fact(decl)
            if tf is None and decl.is_auto:
                tf = self.inferred_type_fact(decl, values)
            if tf is not None:
                out.append(tf)
        if self.sem is not None:
            try:
                if decl is not None and decl.kind != "field":
                    st = self.sem.decl_type(self.path, decl.line, decl.col)
                else:
                    st = None
                if st is None and node is not None:
                    st = self.sem.expr_type(self.path, node.start_point[0] + 1, node.start_point[1] + 1,
                                            node.end_point[0] + 1, node.end_point[1] + 1)
                if st is None and decl is not None and decl.kind == "closure_param":
                    st = self.lambda_param_type(decl)
                if st is None and node is not None and node.type in ("field_expression", "identifier"):
                    st = self.sem_type_of(node)
                if st is not None:
                    tf = {"canonical": st["canonical"], "via": "compiler", "lvl": self.tlvl}
                    if st.get("spelled"):
                        tf["spelled"] = st["spelled"]
                    if st.get("element"):
                        tf["element"] = st["element"]
                    for k in ("origin", "module", "decl_at", "defines", "extent"):
                        if k in st and not st.get("dependent"):
                            tf[k] = st[k]
                    if tf.get("element"):
                        e = T.strip_cv_ref(tf["element"])
                        if e.endswith("*") or T.split_template(e)[0].split("::")[-1] in (
                                "shared_ptr", "unique_ptr", "weak_ptr", "intrusive_ptr", "reference_wrapper"):
                            tf["element_is_reference"] = True
                    if decl is not None:
                        gp = self.generic_param_of(decl.spelled or "", decl.func) if decl.spelled else None
                        if gp and st.get("dependent"):
                            tf["generic_param"] = gp
                    elif st.get("dependent"):
                        tf["x_dependent"] = True
                    out.append(tf)
                    if not tf.get("element") and decl is not None and decl.init is not None:
                        el = self.element_through_chain(strip_parens(decl.init), values, 0)
                        if el:
                            out.append({"canonical": st["canonical"], "element": el, "via": "inference",
                                        "lvl": self.tlvl})
            except Exception as e:      # semantic lookups never abort a file
                self.errors.append(f"sem: {e}")
        return out

    # ------------------------------------------------------------------ expression shapes
    def call_parts(self, n):
        """For a call_expression: dict(name, qualifier, spelled, syntax, receiver, args, name_node) or None."""
        n = strip_parens(n)
        if n is None or n.type != "call_expression":
            return None
        fn = field(n, "function")
        argl = field(n, "arguments")
        args = children(argl) if argl is not None else []
        args = [a for a in args if a.type != "comment"]
        if fn is None:
            return None
        if fn.type == "field_expression":
            fld = field(fn, "field")
            name_node = fld
            if fld is not None and fld.type == "template_method":
                name_node = field(fld, "name") or fld
            return {"name": self.t(name_node), "qualifier": None, "spelled": self.squash(fn), "syntax": "method",
                    "receiver": field(fn, "argument"), "args": args, "name_node": name_node, "node": n,
                    "arrow": self.t(fn).find("->") >= 0}
        if fn.type == "identifier":
            return {"name": self.t(fn), "qualifier": None, "spelled": self.t(fn), "syntax": "call", "receiver": None,
                    "args": args, "name_node": fn, "node": n}
        if fn.type == "template_function":
            nm = field(fn, "name")
            if self.t(nm) in ("vector", "deque", "list", "set", "map", "string", "unordered_set", "unordered_map",
                              "array", "multiset", "forward_list"):
                return {"name": self.t(nm), "qualifier": None, "spelled": self.squash(fn), "syntax": "constructor",
                        "receiver": None, "args": args, "name_node": nm, "node": n}
            return {"name": self.t(nm), "qualifier": None, "spelled": self.squash(fn), "syntax": "call", "receiver": None,
                    "args": args, "name_node": nm, "node": n}
        if fn.type == "qualified_identifier":
            parts = []
            cur = fn
            name_node = None
            while cur is not None and cur.type == "qualified_identifier":
                sc = field(cur, "scope")
                if sc is not None:
                    parts.append(self.squash(sc))
                nm = field(cur, "name")
                cur = nm
            name_node = cur
            if name_node is not None and name_node.type in ("template_function",):
                tf_name = self.t(field(name_node, "name"))
                if tf_name in self.tab.std_type_names and parts and parts[0] == "std":
                    return {"name": tf_name, "qualifier": "::".join(parts), "spelled": self.squash(fn),
                            "syntax": "constructor", "receiver": None, "args": args,
                            "name_node": field(name_node, "name"), "node": n}
                name_node = field(name_node, "name")
            if name_node is not None and name_node.type == "template_type":
                return {"name": self.t(field(name_node, "name")), "qualifier": "::".join(parts),
                        "spelled": self.squash(fn), "syntax": "constructor", "receiver": None, "args": args,
                        "name_node": field(name_node, "name"), "node": n}
            if name_node is None:
                return None
            if parts == ["std"] and self.t(name_node) in ("string", "wstring", "u8string", "u16string", "u32string",
                                                         "string_view") and any(self.iter_form(a) for a in args):
                # std::string(bytes.begin(), bytes.end()): a construction from an iterator pair
                return {"name": self.t(name_node), "qualifier": "std", "spelled": self.squash(fn),
                        "syntax": "constructor", "receiver": None, "args": args, "name_node": name_node, "node": n}
            return {"name": self.t(name_node), "qualifier": "::".join(parts), "spelled": self.squash(fn), "syntax": "call",
                    "receiver": None, "args": args, "name_node": name_node, "node": n}
        if fn.type == "template_type":
            return {"name": self.t(field(fn, "name")), "qualifier": None, "spelled": self.squash(fn),
                    "syntax": "constructor", "receiver": None, "args": args, "name_node": field(fn, "name"), "node": n}
        return None

    def iter_form(self, n):
        """v.begin() / std::begin(v) / v.end() - 1 ... -> (value node, pos, offset dict or None)."""
        n = strip_parens(n)
        if n is None:
            return None
        if n.type == "binary_expression":
            op = self.t(field(n, "operator"))
            if op in ("+", "-"):
                base = self.iter_form(field(n, "left"))
                if base is not None and base[2] is None:
                    r = strip_parens(field(n, "right"))
                    off = self.offset_obj(op, r)
                    return (base[0], base[1], off)
            return None
        cp = self.call_parts(n)
        if cp is None:
            return None
        if cp["syntax"] == "method" and cp["name"] in ITER_BEGIN and not cp["args"]:
            return (cp["receiver"], ITER_BEGIN[cp["name"]], None)
        if cp["syntax"] == "call" and cp["name"] in ITER_BEGIN and len(cp["args"]) == 1 and \
                (cp["qualifier"] in ("std", "std::ranges", None)):
            return (cp["args"][0], ITER_BEGIN[cp["name"]], None)
        if cp["syntax"] == "call" and cp["name"] in ("next", "prev") and cp["args"]:
            base = self.iter_form(cp["args"][0])
            if base is not None and base[2] is None:
                k = cp["args"][1] if len(cp["args"]) > 1 else None
                op = "+" if cp["name"] == "next" else "-"
                off = self.offset_obj(op, strip_parens(k)) if k is not None else {"sign": op, "k": "literal", "value": 1}
                return (base[0], base[1], off)
        return None

    def offset_obj(self, op, r):
        if r is None:
            return {"sign": op, "k": "other"}
        if r.type == "number_literal" and _int(self.t(r)) is not None:
            return {"sign": op, "k": "literal", "value": _int(self.t(r))}
        if r.type == "identifier":
            return {"sign": op, "k": "variable", "x_name": self.t(r)}
        return {"sign": op, "k": "variable", "x_name": self.squash(r)}

    def size_call_of(self, n):
        """a.size() / a.length() / std::size(a) / sizeof(a) / sizeof(a)/sizeof(a[0]) -> node of a."""
        n = strip_parens(n)
        so = self.sizeof_operand(n)
        if so is not None and so.type in ("identifier", "field_expression"):
            return so
        if n is not None and n.type == "binary_expression" and self.t(field(n, "operator")) == "/":
            a = self.sizeof_operand(strip_parens(field(n, "left")))
            b = self.sizeof_operand(strip_parens(field(n, "right")))
            if a is not None and b is not None:
                bb = strip_parens(b)
                inner = None
                if bb.type == "subscript_expression":
                    inner = field(bb, "argument")
                elif bb.type == "pointer_expression" and self.t(bb).startswith("*"):
                    inner = field(bb, "argument")
                if inner is not None and self.squash(strip_parens(inner)) == self.squash(strip_parens(a)):
                    return a
        cp = self.call_parts(n)
        if cp is None:
            return None
        if cp["syntax"] == "method" and cp["name"] in SIZE_METHODS and not cp["args"]:
            return cp["receiver"]
        if cp["syntax"] == "call" and cp["name"] in ("size", "ssize") and len(cp["args"]) == 1 and \
                cp["qualifier"] in ("std", "std::ranges"):
            return cp["args"][0]
        return None

    def sizeof_operand(self, n):
        """F-SIZEOF: `sizeof(x)` / `sizeof x` of an expression (not of a type) -> node of x."""
        if n is None or n.type != "sizeof_expression":
            return None
        v = field(n, "value")
        if v is None:
            return None
        v = strip_parens(v)
        if v is None or v.type not in ("identifier", "field_expression", "subscript_expression", "pointer_expression"):
            return None
        return v

    def end_call_of(self, n):
        f = self.iter_form(n)
        if f is not None and f[1] == "end" and f[2] is None:
            return f[0]
        return None

    def is_pipe(self, n):
        n = strip_parens(n)
        return n is not None and n.type == "binary_expression" and self.t(field(n, "operator")) == "|" and \
            self.pipe_stage(field(n, "right")) is not None

    def pipe_stage(self, r):
        r = strip_parens(r)
        if r is None:
            return None
        if r.type == "call_expression":
            cp = self.call_parts(r)
            if cp and cp["syntax"] == "call" and cp["qualifier"] and "views" in cp["qualifier"]:
                return cp
            if cp and cp["syntax"] == "call" and not cp["qualifier"] and cp["name"] in self.tab.pipe_names and \
                    self.using_views():
                return cp
            return None
        if r.type in ("qualified_identifier", "identifier"):
            txt = self.squash(r)
            parts = txt.split("::")
            if len(parts) >= 2 and "views" in parts[:-1]:
                return {"name": parts[-1], "qualifier": "::".join(parts[:-1]), "spelled": txt, "syntax": "pipe",
                        "receiver": None, "args": [], "name_node": self._last_name_node(r), "node": r}
        return None

    def using_views(self):
        return False

    def _last_name_node(self, r):
        cur = r
        while cur is not None and cur.type == "qualified_identifier":
            cur = field(cur, "name")
        return cur

    def stage_of(self, n):
        """Is node n a candidate stage? Return the parts dict (with 'syntax' adjusted) or None."""
        n = strip_parens(n)
        if n is None:
            return None
        k = self.key(n)
        if k in self.absorbed:
            return None
        if n.type == "binary_expression" and self.t(field(n, "operator")) == "|":
            ps = self.pipe_stage(field(n, "right"))
            if ps is None:
                return None
            d = dict(ps)
            d["syntax"] = "pipe"
            d["receiver"] = field(n, "left")
            d["node"] = n
            return d
        if n.type == "init_declarator":
            dn = field(n, "declarator")
            val0 = strip_parens(field(n, "value"))
            if dn is not None and dn.type == "structured_binding_declarator" and val0 is not None and \
                    val0.type in ("identifier", "field_expression", "subscript_expression"):
                # R-UNIT-11: `auto [a, b] = arr;` destructures a sequence into a fixed number of names
                names = [x for x in children(dn) if x.type == "identifier"]
                return {"name": "=", "qualifier": None, "spelled": self.squash(n), "syntax": "pattern",
                        "receiver": val0, "args": [], "name_node": dn.children[0] if dn.children else dn, "node": n,
                        "pattern_arity": len(names)}
        if n.type in ("binary_expression", "assignment_expression"):
            so = self.string_operator(n)
            if so is not None:
                return so
        if n.type == "init_declarator":
            val = field(n, "value")
            decl = n.parent
            ty = field(decl, "type") if decl is not None and decl.type == "declaration" else None
            if val is None or val.type not in ("argument_list",) or ty is None:
                return None
            args = [a for a in children(val) if a.type != "comment"]
            if not self.constructor_from_range(args):
                return None
            nm_node = ty
            q = None
            while nm_node is not None and nm_node.type == "qualified_identifier":
                q = (q + "::" if q else "") + self.t(field(nm_node, "scope"))
                nm_node = field(nm_node, "name")
            if nm_node is not None and nm_node.type == "template_type":
                nm_node = field(nm_node, "name")
            if nm_node is None:
                return None
            return {"name": self.t(nm_node), "qualifier": q, "spelled": self.squash(ty), "syntax": "constructor",
                    "receiver": None, "args": args, "name_node": nm_node, "node": n}
        if n.type == "pointer_expression" and self.t(n).startswith("&"):
            rv = self.addr_raw_view(n)
            if rv is not None:
                return rv
            return None
        if n.type == "pointer_expression" and self.t(n).startswith("*"):
            return self.deref_access(n)
        if n.type == "sizeof_expression":
            so = self.sizeof_operand(n)
            if so is None or so.type not in ("identifier", "field_expression"):
                return None
            p = n.parent
            while p is not None and p.type == "parenthesized_expression":
                p = p.parent
            if p is not None and p.type == "binary_expression" and self.t(field(p, "operator")) == "/" and \
                    self.size_call_of(p) is not None:
                return None          # sizeof(a)/sizeof(a[0]): the division is the size query
            return {"name": "sizeof", "qualifier": None, "spelled": "sizeof", "syntax": "call", "receiver": None,
                    "args": [so], "name_node": n.children[0], "node": n}
        if n.type == "binary_expression" and self.t(field(n, "operator")) == "/":
            a = self.sizeof_operand(strip_parens(field(n, "left")))
            if a is not None and self.size_call_of(n) is not None:
                lft = strip_parens(field(n, "left"))
                return {"name": "sizeof", "qualifier": None, "spelled": "sizeof/sizeof", "syntax": "call",
                        "receiver": None, "args": [a], "name_node": lft.children[0], "node": n}
        if n.type == "subscript_expression":
            return {"name": "[", "qualifier": None, "spelled": "[]", "syntax": "subscript",
                    "receiver": field(n, "argument"), "args": [n], "name_node": self.subscript_bracket(n), "node": n,
                    "subscript_self": True}
        if n.type == "call_expression":
            cp = self.call_parts(n)
            if cp is None:
                return None
            if cp["syntax"] == "constructor":
                return cp if self.constructor_from_range(cp["args"]) else None
            if cp["name"] in self.tab.candidate_names:
                if cp["syntax"] == "call" and cp["name"] in ITER_BEGIN:
                    return None
                if cp["syntax"] == "call" and self.is_library_source_call(cp):
                    return None
                return cp
        return None

    STRING_TYPES = ("std::string", "std::wstring", "std::u8string", "std::u16string", "std::u32string",
                    "std::string_view", "std::basic_string", "QString")

    def string_operand(self, x):
        """'literal' for a string literal, 'typed' for a value whose declared type (this file, P2) is a string."""
        x = strip_parens(x)
        if x is None:
            return None
        if x.type in ("string_literal", "raw_string_literal", "concatenated_string"):
            return "literal"
        if self.p2 and x.type in ("identifier", "field_expression", "call_expression", "subscript_expression"):
            canon = None
            if x.type == "call_expression":
                tf = self.temporary_type_fact(x)
                canon = (tf or {}).get("canonical")
            else:
                canon = self.expr_declared_type(x, self.func_at(x))
            if canon and T.strip_cv_ref(canon).split("<")[0] in self.STRING_TYPES:
                return "typed"
        return None

    def string_operator(self, n):
        """R-OP concat/append on strings (`a + b`, `s + ".txt"`, `s += t`): a candidate when one operand is a
        string literal (P1) or a value declared with a string type in this file (P2)."""
        op = self.t(field(n, "operator"))
        if n.type == "binary_expression" and op != "+":
            return None
        if n.type == "assignment_expression" and op != "+=":
            return None
        left, right = strip_parens(field(n, "left")), strip_parens(field(n, "right"))
        kl, kr = self.string_operand(left), self.string_operand(right)
        if n.type == "binary_expression":
            if not (kl or kr) or (kl == "literal" and kr == "literal"):
                return None
            # a char literal + string, `"a" + 1` pointer arithmetic: only when the other side is not a number
            other = right if kl else left
            if other is not None and other.type in ("number_literal", "char_literal"):
                return None
        else:
            if kl != "typed" and kr != "literal":
                return None
        lvl = "P2" if "literal" not in (kl, kr) else "P1"
        opnode = field(n, "operator")
        return {"name": op, "qualifier": None, "spelled": op, "syntax": "operator", "receiver": left, "args": [right],
                "name_node": opnode, "node": n, "site_lvl": lvl}

    def deref_access(self, n):
        """R-UNIT-10 / R-CANON-12 (v2): `*v.begin()`, `*std::prev(v.end())`, and straight-line cursors (`auto it =
        v.begin(); a = *it; ++it; b = *it;`) read one element at a literal step from an end: a `*` stage with an
        index argument (the table's `*` row, `has_index_arg`)."""
        a = strip_parens(field(n, "argument"))
        if a is None:
            return None
        itf = self.iter_form(a)
        steps = 0
        if itf is None and a.type == "identifier":
            d = self.lookup(self.t(a), a.start_byte, self.func_at(a))
            if d is None or d.kind != "local" or d.init is None:
                return None
            itf = self.iter_form(strip_parens(d.init))
            if itf is None:
                return None
            f = d.func
            # every change of the cursor between its declaration and this use: literal steps only, not in a loop
            for x in walk(f.body):
                if not (d.node.end_byte <= x.start_byte < n.start_byte):
                    continue
                if x.type == "update_expression" and self.t(strip_parens(field(x, "argument"))) == d.name:
                    if any(p.type in LOOP_TYPES for p in self._ancestors_until(x, f.body)):
                        return None
                    steps += 1 if "++" in self.t(x) else -1
                elif x.type == "assignment_expression" and self.t(strip_parens(field(x, "left"))) == d.name:
                    return None
            if any(p.type in LOOP_TYPES for p in self._ancestors_until(n, f.body)):
                return None
        if itf is None or itf[1] not in ("begin", "end"):
            return None
        off = itf[2]
        if off is not None and off.get("k") != "literal":
            return None
        k = (off["value"] * (1 if off["sign"] == "+" else -1) if off else 0) + steps
        index = {"terms": [], "const": k, "k": "literal"} if itf[1] == "begin" else \
            {"terms": [], "const": k, "base": "end", "k": "literal"}
        if itf[1] == "end" and k >= 0:
            return None
        return {"name": "*", "qualifier": None, "spelled": "*" + self.squash(a), "syntax": "operator",
                "receiver": itf[0], "args": [], "name_node": n.children[0], "node": n, "deref_index": index}

    def _ancestors_until(self, x, stop):
        p = x.parent
        while p is not None and self.key(p) != self.key(stop):
            yield p
            p = p.parent

    def bound_tokens(self, nm, cond):
        """The other side of the first comparison of nm in the loop condition, as written (whitespace squashed)."""
        for c in self.conjuncts(cond):
            c = strip_parens(c)
            if c is None or c.type != "binary_expression" or self.t(field(c, "operator")) not in COMPARE_OPS:
                continue
            l, r = strip_parens(field(c, "left")), strip_parens(field(c, "right"))
            if l is not None and l.type == "identifier" and self.t(l) == nm and r is not None:
                return self.squash(r)
            if r is not None and r.type == "identifier" and self.t(r) == nm and l is not None:
                return self.squash(l)
        return None

    def tests_empty(self, cond):
        c = strip_parens(cond)
        if c is None:
            return None
        for x in self.conjuncts(c):
            x = strip_parens(x)
            if x is not None and x.type == "unary_expression" and self.t(x).startswith("!"):
                inner = strip_parens(field(x, "argument"))
                cp = self.call_parts(inner)
                if cp and cp["syntax"] == "method" and cp["name"] in ("empty", "isEmpty") and not cp["args"]:
                    return cp["receiver"]
            if x is not None and x.type == "binary_expression" and self.t(field(x, "operator")) in (">", "!="):
                s_ = self.size_call_of(strip_parens(field(x, "left")))
                r = strip_parens(field(x, "right"))
                if s_ is not None and r is not None and r.type == "number_literal" and _int(self.t(r)) == 0:
                    return s_
        return None

    def creation_length(self, decl):
        """R-LOOP-4.2 (F2): the creation length of a local or field source as written: `std::vector<T> a(n, x)`,
        `std::vector<T> a(n)`, `T a[N]`, `std::array<T, N>`, `new T[n]`."""
        if decl is None:
            return None
        if decl.array is not None and decl.array != "":
            return {"tokens": re.sub(r"\s+", " ", decl.array).strip(), "declared": True}
        sp = decl.spelled or ""
        m = re.match(r"^(?:const\s+)?std::array<.*,\s*([^<>,]+)>$", sp)
        if m:
            return {"tokens": m.group(1).strip(), "declared": True}
        dcl = decl.declarator
        if dcl is not None and dcl.type == "init_declarator":
            v = field(dcl, "value")
            if v is not None and v.type == "argument_list" and re.match(r"^(?:const\s+)?(?:std::)?(vector|deque|string|"
                                                                    r"list|valarray)\b", sp):
                args = children(v)
                if 1 <= len(args) <= 2 and self.iter_form(args[0]) is None and args[0].type not in (
                        "initializer_list", "string_literal"):
                    return {"tokens": self.squash(args[0]), "declared": False}
        init = strip_parens(decl.init) if decl.init is not None else None
        if init is not None and init.type == "new_expression":
            nd = field(init, "declarator")
            if nd is not None:
                dims = re.findall(r"\[([^\]]*)\]", self.t(nd))
                if dims:
                    out = {"tokens": re.sub(r"\s+", " ", dims[0]).strip(), "declared": False}
                    if len(dims) > 1:
                        out["dims"] = [re.sub(r"\s+", " ", d).strip() for d in dims]
                    return out
        return None

    def addr_raw_view(self, n):
        """F-ADDROF: `&v[0]` (also `&v.front()`, `&*v.begin()`) handed on as a pointer (argument, initialiser,
        assignment, return): a raw view of v, anchored at the `[` (or the method name)."""
        inner = strip_parens(field(n, "argument"))
        if inner is None:
            return None
        p = n.parent
        while p is not None and p.type == "parenthesized_expression":
            p = p.parent
        if p is None or p.type not in ("argument_list", "init_declarator", "assignment_expression", "return_statement",
                                       "cast_expression", "initializer_list"):
            return None
        base, name_node = None, None
        if inner.type == "subscript_expression":
            idx = strip_parens(self.subscript_index_node(inner))
            if idx is not None and idx.type == "number_literal" and _int(self.t(idx)) == 0:
                base, name_node = field(inner, "argument"), self.subscript_bracket(inner)
        elif inner.type == "call_expression":
            cp = self.call_parts(inner)
            if cp and cp["syntax"] == "method" and cp["name"] == "front" and not cp["args"]:
                base, name_node = cp["receiver"], cp["name_node"]
        elif inner.type == "pointer_expression" and self.t(inner).startswith("*"):
            itf = self.iter_form(field(inner, "argument"))
            if itf is not None and itf[1] == "begin" and itf[2] is None:
                base, name_node = itf[0], inner.children[0]
        if base is None:
            return None
        return {"name": "&", "qualifier": None, "spelled": "&" + self.squash(inner), "syntax": "operator",
                "receiver": base, "args": [], "name_node": name_node, "node": n}

    def is_library_source_call(self, cp):
        """Callees listed in the table's library_returns (std::views::iota, ...) produce sources, not stages."""
        q = cp.get("qualifier") or ""
        for row in self.tab.library_returns:
            c = row.get("callee", "").split("::")
            if c[-1] == cp["name"] and q and q.split("::")[-1] == c[-2]:
                return True
        return False

    def constructor_from_range(self, args):
        """Container construction from an iterator pair or a view (R-EXCL-3 contrast): a candidate."""
        if any(self.iter_form(a) is not None for a in args):
            return True
        for a in args:
            st = self.stage_of(a)
            if st is not None and st["syntax"] == "pipe":
                return True
        return False

    def subscript_index_node(self, n):
        idx = field(n, "indices") or field(n, "index")
        if idx is not None and idx.type == "subscript_argument_list":
            kids = children(idx)
            return kids[0] if kids else None
        return idx

    def subscript_bracket(self, n):
        for c in n.children:
            if c.type == "[":
                return c
            if c.type == "subscript_argument_list":
                for cc in c.children:
                    if cc.type == "[":
                        return cc
        return n

    # ------------------------------------------------------------------ index normal form
    def strip_cast(self, n):
        """F-INDEXNORM: `(int)i`, `static_cast<size_t>(i)`, `size_t(i)` -> i."""
        n = strip_parens(n)
        for _ in range(4):
            if n is None:
                return n
            if n.type == "cast_expression":
                n = strip_parens(field(n, "value"))
                continue
            if n.type == "call_expression":
                fn = field(n, "function")
                args = children(field(n, "arguments")) if field(n, "arguments") is not None else []
                if fn is not None and len(args) == 1 and (
                        (fn.type == "template_function" and self.t(field(fn, "name")) in
                         ("static_cast", "reinterpret_cast", "const_cast")) or
                        (fn.type in ("primitive_type", "type_identifier") or
                         self.t(fn) in ("size_t", "std::size_t", "int", "unsigned", "long", "ptrdiff_t", "std::ptrdiff_t"))):
                    n = strip_parens(args[0])
                    continue
            break
        return n

    def linear(self, n, ivars):
        """Return (terms dict ivar->coef, const, other) for an integer expression; other=True if non-linear parts."""
        n = self.strip_cast(n)
        if n is None:
            return {}, 0, True
        t = n.type
        if t == "number_literal":
            v = _int(self.t(n))
            return ({}, v, False) if v is not None else ({}, 0, True)
        if t == "identifier":
            nm = self.t(n)
            if nm in ivars:
                return {nm: 1}, 0, False
            al = getattr(self, "cur_aliases", None) or {}
            if nm in al and al[nm] is not n:
                saved = self.cur_aliases
                self.cur_aliases = {k: v for k, v in al.items() if k != nm}
                try:
                    return self.linear(al[nm], ivars)
                finally:
                    self.cur_aliases = saved
            return {}, 0, True
        if t == "update_expression":
            a = strip_parens(field(n, "argument"))
            if a is not None and a.type == "identifier" and self.t(a) in ivars:
                txt = self.t(n)
                nm = self.t(a)
                # value of the expression: post-increment reads the old value
                if txt.endswith("++") or txt.endswith("--"):
                    return {nm: 1}, 0, False
                return {nm: 1}, (1 if txt.startswith("++") else -1), False
            return {}, 0, True
        if t == "binary_expression":
            op = self.t(field(n, "operator"))
            lt, lc, lo = self.linear(field(n, "left"), ivars)
            rt, rc, ro = self.linear(field(n, "right"), ivars)
            if op in ("+", "-"):
                s = 1 if op == "+" else -1
                terms = dict(lt)
                for k, v in rt.items():
                    terms[k] = self._addc(terms.get(k, 0), v, s)
                return terms, lc + s * rc, lo or ro
            if op == "*":
                if not lt and not lo:
                    return {k: self._mulc(v, lc) for k, v in rt.items()}, lc * rc, ro
                if not rt and not ro:
                    return {k: self._mulc(v, rc) for k, v in lt.items()}, lc * rc, lo
                # i * cols (cols a variable): coefficient "var"
                if lt and not rt and ro:
                    return {k: "var" for k in lt}, 0, False
                if rt and not lt and lo:
                    return {k: "var" for k in rt}, 0, False
                return {}, 0, True
            return {}, 0, True
        return {}, 0, True

    @staticmethod
    def _addc(a, b, s):
        if a == "var" or b == "var":
            return "var"
        return a + s * b

    @staticmethod
    def _mulc(a, k):
        if a == "var":
            return "var"
        return a * k

    def index_form(self, n, ivars, ctx):
        """Index normal form (ir.md 7.4) with the IR 2 index kind (16.3): `k`, `constant`/`names`, `key`."""
        ix = self._index_form(n, ivars, ctx)
        try:
            self.annotate_index(ix, strip_parens(n), ivars)
        except Exception as e:          # never lose the index because of the annotation
            self.errors.append(f"index kind: {e}")
        return ix

    def annotate_index(self, ix, n, ivars):
        if n is None or not isinstance(ix, dict):
            return
        if n.type in ("string_literal", "raw_string_literal", "concatenated_string"):
            ix.clear()
            ix["key"] = "string"
            return
        if "terms" in ix and not ix["terms"] and not ix.get("unknown"):
            ix["k"] = "literal"
            return
        if ix.get("var"):
            kind, names = self.constness(n)
            if kind == "constant":
                ix["constant"] = True
                ix["names"] = names
                ix["k"] = "constant"
            elif kind == "variable":
                ix["k"] = "variable"

    INT_CONST_MACRO = re.compile(r"^[\s()0-9xXa-fA-FuUlL+\-*/%<>&|^~]*$")

    def constness(self, n):
        """('constant', names) when every name of the expression is a compile-time constant visible in this file
        (const/constexpr variable, enumerator, integer object-like macro; sizeof); ('variable', names) when some
        name is a same-file non-constant variable or parameter; (None, names) when a name is not declared here."""
        names, unknown, variable = [], False, False
        stack = [n]
        while stack:
            x = stack.pop()
            if x.type == "sizeof_expression":
                names.append(self.squash(x))
                continue
            if x.type in ("call_expression", "field_expression", "subscript_expression", "pointer_expression"):
                if x.type == "field_expression" or x.type == "subscript_expression" or x.type == "pointer_expression":
                    return "variable", names
                return None, names           # a call: value not known
            if x.type == "qualified_identifier":
                nm = self.squash(x)
                last = nm.split("::")[-1]
                names.append(nm)
                if last in self.enumerators:
                    continue
                if self.sem is not None:
                    nn = x
                    while nn is not None and nn.type == "qualified_identifier":
                        nn = field(nn, "name")
                    ref = self.sem.decl_at(self.path, nn.start_point[0] + 1, nn.start_point[1] + 1) if nn else None
                    if ref and (ref.get("kind") == "ENUM_CONSTANT_DECL" or ref.get("const_integral")):
                        continue
                unknown = True
                continue
            if x.type == "identifier":
                nm = self.t(x)
                names.append(nm)
                d = self.lookup(nm, x.start_byte, self.func_at(x))
                if d is not None:
                    if self.is_constexpr_decl(d, depth=len(names)):
                        continue
                    variable = True
                    continue
                if nm in self.enumerators:
                    continue
                if self.sem is not None:
                    ref = self.sem.decl_at(self.path, x.start_point[0] + 1, x.start_point[1] + 1)
                    if ref and (ref.get("kind") == "ENUM_CONSTANT_DECL" or ref.get("const_integral")):
                        continue        # F-CONSTIDX: an enumerator or integral constant declared elsewhere
                    if ref and ref.get("kind") in ("VAR_DECL", "PARM_DECL", "FIELD_DECL"):
                        variable = True
                        continue
                m = self.macros.get(nm)
                if m is not None and m[0] is None:
                    val = field(m[1], "value")
                    if val is not None and self.INT_CONST_MACRO.match(self.t(val)) and re.search(r"[0-9]", self.t(val)):
                        continue
                unknown = True
                continue
            stack.extend(x.named_children)
        if variable:
            return "variable", names
        if unknown or not names:
            return None, names
        return "constant", names

    def is_constexpr_decl(self, d, depth=0):
        """A variable whose value is fixed at compile time: `constexpr`, or `const` (not a parameter, pointer, array
        or reference) initialised by a constant expression."""
        node = d.node
        if node is None or d.kind in ("param", "closure_param", "loop_var") or d.is_pointer or d.array is not None \
                or d.is_ref:
            return False
        quals = {self.t(c) for c in node.children if c.type in ("type_qualifier", "storage_class_specifier")}
        if quals & {"constexpr", "consteval", "constinit"}:
            return True
        if "const" in quals or (d.spelled or "").startswith("const "):
            init = strip_parens(d.init) if d.init is not None else None
            if init is None and d.declarator is not None and d.declarator.type == "init_declarator":
                init = strip_parens(field(d.declarator, "value"))
            if init is None or depth > 20:
                return False
            if init.type in ("number_literal", "char_literal", "true", "false"):
                return True
            if init.type in ("initializer_list", "argument_list") and len(init.named_children) == 1:
                init = init.named_children[0]
            guard = getattr(self, "_const_guard", set())
            if d.id in guard or len(guard) > 8:
                return False
            guard.add(d.id)
            self._const_guard = guard
            try:
                return self.constness(init)[0] == "constant"
            finally:
                guard.discard(d.id)
        return False

    def _index_form(self, n, ivars, ctx):
        """Index normal form (ir.md section 7.4). ctx: {'midpoints': {name: [lo, hi]}, 'size_locals': {...}}."""
        n = strip_parens(n)
        if n is None:
            return {"unknown": True}
        mids = ctx.get("midpoints", {}) if ctx else {}
        if n.type == "identifier" and self.t(n) in mids:
            return {"midpoint": mids[self.t(n)]}
        if n.type == "subscript_expression":
            inner = self.subscript_index_node(n)
            if inner is not None and self.mentions(inner, ivars):
                return {"indirect": True}
        if n is not None and self.mentions(n, ivars) and self.ivars_only_in_element_reads(n, ivars):
            return {"indirect": True}
        n = self.strip_cast(n)
        # F-INDEXNORM: `(i + 1) % a.size()` (wrap-around over a source): the linear part, marked
        if n is not None and n.type == "binary_expression" and self.t(field(n, "operator")) == "%" and \
                self.size_call_of(strip_parens(field(n, "right"))) is not None and self.mentions(n, ivars):
            inner = self._index_form(field(n, "left"), ivars, ctx)
            if "terms" in inner:
                inner["x_wrap"] = "size"
                return inner
            return {"unknown": True}
        # base end: expressions mentioning a size of a source: n - 1 - i, a.size() - 1 - i
        end_base = False
        terms, const, other = self.linear_with_size(n, ivars, ctx)
        if other and terms and isinstance(terms, tuple) is False and ctx and ctx.get("modified") is not None:
            pass
        if other and ctx and ctx.get("modified") is not None and self.mentions(n, ivars):
            inv = self.invariant_offset_form(n, ivars, ctx)
            if inv is not None:
                return inv
        if terms is None:
            return {"unknown": True}
        if isinstance(terms, tuple):
            terms, end_base = terms
        if not terms:
            if not other and not end_base:
                return {"terms": [], "const": const}
            if end_base and not other:
                return {"terms": [], "const": const, "base": "end"}
            if self.mentions(n, ivars):
                return {"unknown": True}     # a non-linear function of an induction variable
            return {"var": True}
        if other:
            if self.mentions(n, ivars):
                return {"unknown": True}
            return {"var": True}
        out = {"terms": [{"ivar": k, "coef": v} for k, v in terms.items() if v != 0], "const": const}
        if end_base:
            out["base"] = "end"
        return out

    def ivars_only_in_element_reads(self, n, ivars):
        """Every mention of an induction variable in n is inside a dereference or subscript (an element read)
        within n: `t[(crc ^ *p++) & 0xFF]` reads t at a position given by an element (indirect)."""
        found = False
        for x in walk(n):
            if x.type != "identifier" or self.t(x) not in ivars:
                continue
            inside = False
            p = x
            while p is not None and contains(n, p):
                if (p.type == "pointer_expression" and self.t(p).startswith("*")) or \
                        (p.type == "subscript_expression" and p is not x):
                    inside = True
                    break
                if self.key(p) == self.key(n):
                    break
                p = p.parent
            if not inside:
                return False
            found = True
        return found

    def invariant_offset_form(self, n, ivars, ctx):
        """F-INDEXNORM: `hs_offset[0] + i`, `base + 2*i + 1`: the linear part in the induction variables plus
        additive terms that the loop never modifies; the invariant part is reported in `x_invariant_offset`."""
        terms, const, inv = {}, 0, []
        modified = ctx.get("modified") or set()

        def rec(e, sign):
            nonlocal const
            e = self.strip_cast(e)
            if e is None:
                return False
            if e.type == "binary_expression" and self.t(field(e, "operator")) in ("+", "-"):
                s2 = 1 if self.t(field(e, "operator")) == "+" else -1
                return rec(field(e, "left"), sign) and rec(field(e, "right"), sign * s2)
            if self.mentions(e, ivars):
                tt, cc, oo = self.linear(e, ivars)
                if oo:
                    return False
                for k, v in tt.items():
                    terms[k] = self._addc(terms.get(k, 0), v if sign > 0 else self._mulc(v, -1), 1)
                const += sign * cc
                return True
            if self.idents(e) & modified:
                return False
            if any(x.type in ("call_expression", "assignment_expression", "update_expression") for x in walk(e)):
                return False
            inv.append(("-" if sign < 0 else "") + self.squash(e))
            return True

        if not rec(n, 1) or not terms or not inv:
            return None
        return {"terms": [{"ivar": k, "coef": v} for k, v in terms.items() if v != 0], "const": const,
                "x_invariant_offset": inv}

    def linear_with_size(self, n, ivars, ctx):
        """Like linear(), but a size of a source (or a local holding it) counts as the end base."""
        size_nodes = []

        def rec(x):
            x = strip_parens(x)
            if x is None:
                return {}, 0, True, False
            if self.size_call_of(x) is not None:
                return {}, 0, False, True
            if x.type == "identifier" and self.t(x) in (ctx or {}).get("size_locals", {}):
                return {}, 0, False, True
            if x.type == "identifier" and not ivars:
                d = self.lookup(self.t(x), x.start_byte, self.func_at(x))
                if d is not None and d.kind == "local" and d.init is not None and \
                        self.size_call_of(strip_parens(d.init)) is not None and not self.reassigned(d, x.start_byte):
                    return {}, 0, False, True      # `auto n = v.size(); v[n - 1]` (R-UNIT-5, R-CANON-12)
            if x.type == "binary_expression" and self.t(field(x, "operator")) in ("+", "-"):
                op = self.t(field(x, "operator"))
                lt, lc, lo, le = rec(field(x, "left"))
                rt, rc, ro, re_ = rec(field(x, "right"))
                s = 1 if op == "+" else -1
                terms = dict(lt)
                for k, v in rt.items():
                    terms[k] = self._addc(terms.get(k, 0), v, s)
                if re_ and s < 0:
                    return terms, lc + s * rc, True, le
                return terms, lc + s * rc, lo or ro, le or re_
            tt, cc, oo = self.linear(x, ivars)
            return tt, cc, oo, False

        terms, const, other, end = rec(n)
        return (terms, end), const, other

    def mentions(self, n, names):
        if n is None or not names:
            return False
        al = getattr(self, "cur_aliases", None) or {}
        for x in walk(n):
            if x.type == "identifier":
                t = self.t(x)
                if t in names or (t in al and self.idents(al[t]) & set(names)):
                    return True
        return False

    def loop_aliases(self, lp, ivars):
        """Locals assigned exactly once in the loop nest's bodies (plain `=`, or a declaration) from an expression
        that reads an induction variable linearly and holds no call, and modified nowhere else in the nest."""
        out, count = {}, {}
        for x in self.body_nodes(lp, stop_loops=False):
            nm, rhs = None, None
            if x.type == "assignment_expression":
                left = strip_parens(field(x, "left"))
                if left is not None and left.type == "identifier":
                    nm = self.t(left)
                    rhs = field(x, "right") if self.t(field(x, "operator")) == "=" else None
            elif x.type == "init_declarator":
                dn = field(x, "declarator")
                if dn is not None and dn.type == "identifier":
                    nm, rhs = self.t(dn), field(x, "value")
            elif x.type == "update_expression":
                a = strip_parens(field(x, "argument"))
                if a is not None and a.type == "identifier":
                    count[self.t(a)] = count.get(self.t(a), 0) + 2
                continue
            if nm is None:
                continue
            count[nm] = count.get(nm, 0) + 1
            if rhs is None or nm in ivars:
                continue
            r = self.strip_cast(rhs)
            if r is None or not (self.idents(r) & ivars) or any(y.type == "call_expression" and
                                                                  self.strip_cast(y) is y for y in walk(r)):
                continue
            tt, cc, oo = self.linear(r, ivars)
            if not oo and tt:
                out[nm] = r
        return {k: v for k, v in out.items() if count.get(k) == 1}

    def idents(self, n):
        out = set()
        if n is None:
            return out
        for x in walk(n):
            if x.type == "identifier":
                out.add(self.t(x))
        return out

    # ------------------------------------------------------------------ main entry
    def run(self):
        self.collect()
        funcs = list(self.funcs)
        # pass A: loops (structure, absorbed nodes) and ids
        for f in funcs:
            if f.body is None:
                continue
            for lp in self.outer_loops(f.body):
                try:
                    info = self.loop_structure(lp, f)
                    info["id"] = self.new_id("L")
                    self.loop_infos[self.key(lp)] = info
                    self.site_of_node[self.key(lp)] = info["id"]
                except Exception as e:
                    self.errors.append(f"loop {lp.start_point}: {type(e).__name__}: {e}")
        # chain roots
        for f in funcs:
            if f.body is None:
                continue
            for root in self.chain_roots_in(f.body):
                if self.key(root) not in self.site_of_node:
                    self.site_of_node[self.key(root)] = self.new_id("C")
                    self.chain_roots.append((root, self.func_at(root) or f))   # lambda bodies: the lambda's scope
        self.recursions = []
        for f in funcs:
            if f.kind == "lambda" or f.body is None:
                continue
            r = self.recursion_calls(f)
            if r:
                rid = self.new_id("R")
                self.recursions.append((f, r, rid))
        # pass B: facts
        for f in funcs:
            if f.body is None:
                continue
            for lp in self.outer_loops(f.body):
                info = self.loop_infos.get(self.key(lp))
                if info is None:
                    continue
                self._safe(self.emit_loop, lp, f, info)
        for root, f in self.chain_roots:
            self._safe(self.emit_chain, root, f)
        for f, calls, rid in self.recursions:
            self._safe(self.emit_recursion, f, calls, rid)
        if self.macro_body is None:
            self.facts.extend(self.macro_body_facts())
        self.facts.sort(key=lambda x: (x["anchor"]["line"], x["anchor"]["col"]))
        return self.facts

    def _safe(self, fn, *args):
        try:
            fn(*args)
            self.stats["sites"] += 1
        except Exception as e:
            self.stats["site_errors"] += 1
            import traceback
            self.errors.append(f"{fn.__name__}: {type(e).__name__}: {e} {traceback.format_exc().splitlines()[-3:]}")

    # ------------------------------------------------------------------ loops: discovery
    def outer_loops(self, body):
        """Outermost loops of a function body (lambda bodies are their own functions)."""
        out = []
        stack = [body]
        while stack:
            n = stack.pop()
            for c in n.children:
                if c.type in LOOP_TYPES:
                    out.append(c)
                    continue
                if c.type == "lambda_expression":
                    continue
                stack.append(c)
        return sorted(out, key=lambda x: x.start_byte)

    def nested_loops(self, lp):
        out = []
        stack = [c for c in lp.children]
        while stack:
            n = stack.pop()
            if n.type in LOOP_TYPES:
                out.append(n)
                continue
            if n.type == "lambda_expression":
                continue
            stack.extend(n.children)
        return sorted(out, key=lambda x: x.start_byte)

    def loop_parts(self, lp):
        t = lp.type
        if t == "for_statement":
            init = field(lp, "initializer")
            cond = field(lp, "condition")
            upd = field(lp, "update")
            return init, cond, upd, field(lp, "body")
        if t == "while_statement":
            c = field(lp, "condition")
            if c is not None and c.type == "condition_clause":
                v = field(c, "value")
                if v is None:
                    v = c.named_children[0] if c.named_children else None
                c = v
            return None, c, None, field(lp, "body")
        if t == "do_statement":
            c = field(lp, "condition")
            if c is not None and c.type == "parenthesized_expression" and c.named_children:
                c = c.named_children[0]
            return None, c, None, field(lp, "body")
        if t == "for_range_loop":
            return None, None, None, field(lp, "body")
        return None, None, None, None

    def body_nodes(self, n, stop_loops=True):
        """Descendants of n, not entering nested loops (if stop_loops) or lambdas."""
        if n is not None and stop_loops and n.type in LOOP_TYPES:
            return
        stack = [n] if n is not None else []
        while stack:
            x = stack.pop()
            yield x
            for c in reversed(x.children):
                if c.type == "lambda_expression":
                    continue
                if stop_loops and c.type in LOOP_TYPES:
                    continue
                stack.append(c)

    # ------------------------------------------------------------------ loops: structure (pass A)
    def loop_structure(self, lp, f):
        """Analyse a loop nest: induction variables of every loop and the nodes absorbed into the site."""
        nest = [lp] + self.nested_loops_all(lp)
        infos = {}
        all_ivars = set()
        mids = set()
        for L in nest:
            infos[self.key(L)] = self.ivars_of(L, f)
        for L in nest:
            own = set(infos[self.key(L)]["own"])
            inner = set()
            for N in self.nested_loops_all(L):
                inner |= set(infos[self.key(N)]["names"])
            infos[self.key(L)]["names"] = [n for n in infos[self.key(L)]["names"] if n in own or n not in inner]
        for L in nest:
            all_ivars |= set(infos[self.key(L)]["names"])
            mids |= set(infos[self.key(L)]["mids"])
        # F-ALIAS (R-UNIT-3b): locals assigned once in the body from an expression linear in the induction
        # variables (`__pyx_v_d = __pyx_t_13;`, `j = i + 1;`) are substituted in indices
        elem_vars = set()
        for L in nest:
            elem_vars |= set(self.element_names(L))
        aliases_by_loop = {self.key(L): self.loop_aliases(L, all_ivars | mids) for L in nest}
        aliases = {}
        for m in aliases_by_loop.values():
            aliases.update(m)
        self.cur_aliases = aliases
        # absorbed nodes: subscripts/derefs through ivars, mutating calls on sources, size calls in headers
        for L in nest:
            li = infos[self.key(L)]
            init, cond, upd, body = self.loop_parts(L)
            for part in (init, cond, upd):
                if part is None:
                    continue
                for x in walk(part):
                    self._absorb_access(x, all_ivars | mids | set(aliases))
            for x in self.body_nodes(body):
                # R-UNIT-3a (v2): for-each element variables are loop variables (`for (idx : idxs) s += a[idx]`)
                self._absorb_access(x, all_ivars | mids | set(aliases) | elem_vars)
            if L.type == "for_range_loop":
                rng = field(L, "right")
                if rng is not None:
                    for x in walk(rng):
                        if x.type == "lambda_expression":
                            break
                    self._absorb_header(rng)
        self.cur_aliases = {}
        info = {"nest": nest, "ivars": infos, "all_ivars": all_ivars | mids, "func": f, "aliases": aliases,
                "aliases_by_loop": aliases_by_loop}
        srcs = self.loop_sources(lp, info, None)
        elem_set = set()
        for L in nest:
            elem_set |= set(self.element_names(L))
        for L in nest:
            body = infos[self.key(L)]["body"]
            for x in self.body_nodes(body):
                if x.type != "call_expression":
                    continue
                cp = self.call_parts(x)
                if cp is None:
                    continue
                if self.is_loop_call(cp, srcs, all_ivars | mids, elem_set, lp):
                    self.absorbed.add(self.key(x))
                elif cp["syntax"] == "method" and cp["name"] == "at" and cp["args"] and \
                        self.mentions(cp["args"][0], all_ivars | mids):
                    self.absorbed.add(self.key(x))
                elif cp["syntax"] == "call" and cp["name"] in ("swap", "iter_swap") and cp["args"] and \
                        all(strip_parens(a) is not None and self.key(strip_parens(a)) in self.absorbed for a in cp["args"]):
                    self.absorbed.add(self.key(x))
        return info

    def element_names(self, L):
        if L.type != "for_range_loop":
            return []
        dn = field(L, "declarator")
        nn, _ = self._declarator_name(dn) if dn is not None else (None, None)
        if nn is None:
            return []
        if nn.type == "structured_binding_declarator":
            return [self.t(x) for x in children(nn) if x.type == "identifier"]
        return [self.t(nn)]

    def is_loop_call(self, cp, srcs, ivars, elem_set, L=None):
        if cp["syntax"] != "method" or cp["name"] not in MUTATING_METHODS:
            return False
        recv = strip_parens(cp["receiver"])
        rtxt = self.squash(recv) if recv is not None else ""
        from_elems = any(self.reads_loop_elements(a, ivars, elem_set) for a in cp["args"])
        return rtxt in srcs or from_elems or (L is not None and cp["name"] in APPENDERS and
                                               self.controlled_by_elements(cp["node"], L, ivars, elem_set))

    def controlled_by_elements(self, x, L, ivars, elem_set):
        """F-SINK: the call is under a condition of the loop body that reads elements of the loop's sources
        (`if (A[i] == '1') res.push_back('1')`): what is appended is chosen by the elements."""
        return any(self.reads_loop_elements(c, ivars, elem_set) for c in self.enclosing_conditions(x, L) if c is not None)

    def nested_loops_all(self, lp):
        out = []
        for n in self.nested_loops(lp):
            out.append(n)
            out.extend(self.nested_loops_all(n))
        return out

    def call_index_parts(self, x, ivars):
        """F-CALLIDX: `T(i, j)` where T is a variable of this file (Eigen-style call-syntax element access) and an
        argument reads an induction variable -> (value node, [index nodes]) or None."""
        if x.type != "call_expression":
            return None
        fn = strip_parens(field(x, "function"))
        if fn is None or fn.type not in ("identifier", "field_expression"):
            return None
        args = children(field(x, "arguments")) if field(x, "arguments") is not None else []
        if not 1 <= len(args) <= 3 or not any(self.mentions(a, ivars) for a in args):
            return None
        if fn.type == "identifier":
            d = self.lookup(self.t(fn), fn.start_byte, self.func_at(x))
            if d is None or d.kind not in ("local", "param", "field", "global", "static") or d.is_pointer:
                return None
            ty = (d.spelled or "").replace(" ", "")
            if re.search(r"(function<|\(\*|lambda|auto$)", ty) or d.is_auto:
                return None
        else:
            return None
        return fn, args

    def _absorb_access(self, x, ivars):
        if x.type == "call_expression" and self.call_index_parts(x, ivars) is not None:
            self.absorbed.add(self.key(x))
            return
        if x.type == "subscript_expression":
            idx = self.subscript_index_node(x)
            if idx is not None and self.mentions(idx, ivars):
                self.absorbed.add(self.key(x))
                base = strip_parens(field(x, "argument"))
                # F-DPROW: the row base of `a[0][i]` is absorbed only when its own index is a loop position;
                # a constant outer subscript stays a candidate of its own (an access site)
                if base is not None and base.type == "subscript_expression":
                    bidx = self.subscript_index_node(base)
                    if bidx is not None and self.mentions(bidx, ivars):
                        self.absorbed.add(self.key(base))

    def _absorb_header(self, rng):
        rng = strip_parens(rng)
        st = self.stage_of(rng)
        if st is None:
            return
        self.absorbed.add(self.key(rng))
        if st.get("receiver") is not None:
            self._absorb_header(st["receiver"])
        for a in st.get("args", []):
            if a is not None and self.stage_of(a) is not None:
                self._absorb_header(a)

    def ivars_of(self, L, f):
        init, cond, upd, body = self.loop_parts(L)
        n_init, init_vals = [], {}
        if init is not None:
            if init.type == "declaration":
                for d in init.children_by_field_name("declarator"):
                    if d.type == "init_declarator":
                        nm = self.t(field(d, "declarator")).lstrip("*& ")
                        n_init.append(nm)
                        init_vals[nm] = field(d, "value")
                    else:
                        nn, _ = self._declarator_name(d)
                        if nn is not None:
                            n_init.append(self.t(nn))
            else:
                for x in walk(init):
                    if x.type == "assignment_expression" and self.t(field(x, "operator")) == "=":
                        left = strip_parens(field(x, "left"))
                        if left is not None and left.type == "identifier":
                            n_init.append(self.t(left))
                            init_vals[self.t(left)] = field(x, "right")
        n_upd = self.modified_names(upd) if upd is not None else set()
        n_cond = self.idents(cond)
        body_mod = self.modified_names(body, stop_loops=False)
        cond_mod = self.modified_names(cond) if cond is not None else set()
        n_index = set()
        for part in (cond, body):
            if part is None:
                continue
            for x in self.body_nodes(part, stop_loops=False):
                if x.type == "subscript_expression":
                    idx = self.subscript_index_node(x)
                    n_index |= self.idents(idx)
                elif x.type == "pointer_expression" and self.t(x).startswith("*"):
                    n_index |= self.idents(field(x, "argument"))
                elif x.type == "field_expression" and "->" in self.t(x)[:self.t(x).find(self.t(field(x, "field")))]:
                    a = strip_parens(field(x, "argument"))
                    if a is not None and a.type == "identifier":
                        n_index.add(self.t(a))
        cond_order = []
        for x in walk(cond) if cond is not None else []:
            if x.type == "identifier" and self.t(x) not in cond_order:
                cond_order.append(self.t(x))
        order = {nm: i for i, nm in enumerate(cond_order)}
        names = list(dict.fromkeys(n_init + sorted(n_upd, key=lambda z: (order.get(z, 99), z))))
        own = list(names)
        # F-INDVAR: a variable declared in the body, or one that the body only ever assigns afresh (the
        # right-hand side does not read it: `lastjoy = open(i)`, `onOpen = NULL`), is not carried from one
        # iteration to the next and is not an induction variable.
        body_decl = self.declared_names(body) if body is not None else set()
        fresh = {nm for nm in body_mod if self.only_fresh_assignments(nm, body)}
        not_carried = body_decl | fresh
        for nm in sorted(n_cond & (body_mod | n_upd | cond_mod), key=lambda z: (order.get(z, 99), z)):
            if nm not in names:
                names.append(nm)
        for nm in sorted(n_index & (body_mod | cond_mod)):
            if nm not in names and (nm not in not_carried or nm in cond_mod):
                # an accumulator updated by arithmetic on itself (`crc = (crc >> 8) ^ t[...]`) is not a cursor;
                # a step (`++`, `+=`, `p = p->next`) or a jump through the data (`j = next[j]`) is
                if nm in cond_mod or self.self_stepped(nm, body) or self.jump_assigned(nm, body) or nm in n_upd:
                    names.append(nm)
        # F-PTRCHASE: a pointer declared before the loop and stepped in the body (`ip++`, `p += k`, `p = p->next`)
        # is a cursor even when it is only handed to calls (`Load64(ip)`)
        for nm in sorted(body_mod - body_decl - set(names)):
            if nm in fresh:
                continue
            d = self.lookup(nm, L.start_byte, f)
            if d is not None and d.is_pointer and d.kind in ("local", "param") and self.self_stepped(nm, body):
                names.append(nm)
        # midpoints computed in the body from two ivars
        mids = {}
        for x in self.body_nodes(body, stop_loops=False) if body is not None else []:
            nm, val = None, None
            if x.type == "init_declarator":
                nm, val = self.t(field(x, "declarator")), field(x, "value")
            elif x.type == "assignment_expression" and self.t(field(x, "operator")) == "=":
                left = strip_parens(field(x, "left"))
                if left is not None and left.type == "identifier":
                    nm, val = self.t(left), field(x, "right")
            if nm and val is not None:
                mp = self.midpoint_of(val, set(names))
                if mp:
                    mids[nm] = mp
        names = [n for n in names if n not in mids]
        # drop names that are clearly not positions: those used only as containers (receivers)
        return {"names": names, "own": own, "init_vals": init_vals, "mids": mids, "cond": cond, "upd": upd,
                "body": body, "init": init, "loop": L}

    def declared_names(self, n):
        """Names declared by declarations inside n (not inside lambdas)."""
        out = set()
        for x in self.body_nodes(n, stop_loops=False):
            if x.type == "declaration":
                for d in x.children_by_field_name("declarator"):
                    nn, _ = self._declarator_name(d)
                    if nn is not None and nn.type == "identifier":
                        out.add(self.t(nn))
        return out

    def self_stepped(self, nm, body):
        for x in self.body_nodes(body, stop_loops=False):
            if x.type == "update_expression":
                a = strip_parens(field(x, "argument"))
                if a is not None and a.type == "identifier" and self.t(a) == nm:
                    return True
            elif x.type == "assignment_expression":
                left = strip_parens(field(x, "left"))
                if left is not None and left.type == "identifier" and self.t(left) == nm:
                    op = self.t(field(x, "operator"))
                    r = self.strip_cast(field(x, "right"))
                    if op in ("+=", "-="):
                        return True
                    if op == "=" and r is not None and r.type == "field_expression" and \
                            self.t(strip_parens(field(r, "argument")) or r) == nm:
                        return True
                    if op == "=" and r is not None and r.type == "binary_expression" and \
                            self.t(field(r, "operator")) in ("+", "-"):
                        sides = [strip_parens(field(r, "left")), strip_parens(field(r, "right"))]
                        if any(z is not None and z.type == "identifier" and self.t(z) == nm for z in sides):
                            return True
        return False

    def jump_assigned(self, nm, body):
        """`j = next[j]`, `p = *p`, `it = v.erase(it)`, `it = f(it)`: nm is reassigned from data or a call that
        reads it."""
        for x in self.body_nodes(body, stop_loops=False):
            if x.type == "assignment_expression" and self.t(field(x, "operator")) == "=":
                left = strip_parens(field(x, "left"))
                if left is not None and left.type == "identifier" and self.t(left) == nm:
                    y = self.strip_cast(field(x, "right"))
                    if y is not None and y.type in ("subscript_expression", "call_expression") and self.mentions(y, {nm}):
                        return True
                    if y is not None and y.type == "pointer_expression" and self.t(y).startswith("*") and \
                            self.mentions(y, {nm}):
                        return True
        return False

    def only_fresh_assignments(self, nm, body):
        """Every modification of nm in body is a plain `nm = e` whose e does not mention nm."""
        seen = False
        for x in self.body_nodes(body, stop_loops=False):
            if x.type == "update_expression":
                a = strip_parens(field(x, "argument"))
                if a is not None and a.type == "identifier" and self.t(a) == nm:
                    return False
            elif x.type == "assignment_expression":
                left = strip_parens(field(x, "left"))
                if left is not None and left.type == "identifier" and self.t(left) == nm:
                    if self.t(field(x, "operator")) != "=" or self.mentions(field(x, "right"), {nm}):
                        return False
                    seen = True
            elif x.type == "call_expression":
                cp = self.call_parts(x)
                if cp and cp["syntax"] == "call" and cp["name"] == "advance" and cp["args"] and \
                        self.t(strip_parens(cp["args"][0])) == nm:
                    return False
        return seen

    def midpoint_of(self, val, names):
        """(lo + hi) / 2, lo + (hi - lo) / 2, (lo + hi) >> 1 -> [lo, hi]."""
        v = strip_parens(val)
        if v is None or v.type != "binary_expression":
            return None
        txt = re.sub(r"\s+", "", self.t(v))
        ids = [i for i in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", txt) if i in names]
        uniq = list(dict.fromkeys(ids))
        if len(uniq) != 2:
            return None
        a, b = uniq
        pats = [rf"^\(?{a}\+{b}\)?/2$", rf"^\(?{b}\+{a}\)?/2$", rf"^{a}\+\({b}-{a}\)/2$", rf"^{b}\+\({a}-{b}\)/2$",
                rf"^\({a}\+{b}\)>>1$", rf"^\({b}\+{a}\)>>1$"]
        for p in pats:
            if re.match(p, txt):
                return [a, b] if re.match(rf"^\(?{a}", txt) else [b, a]
        return None

    def modified_names(self, n, stop_loops=True):
        out = set()
        if n is None:
            return out
        for x in self.body_nodes(n, stop_loops=stop_loops):
            if x.type == "update_expression":
                a = strip_parens(field(x, "argument"))
                if a is not None and a.type == "identifier":
                    out.add(self.t(a))
            elif x.type == "assignment_expression":
                left = strip_parens(field(x, "left"))
                if left is not None and left.type == "identifier":
                    out.add(self.t(left))
            elif x.type == "call_expression":
                cp = self.call_parts(x)
                if cp and cp["syntax"] == "call" and cp["name"] == "advance" and cp["args"]:
                    a = strip_parens(cp["args"][0])
                    if a is not None and a.type == "identifier":
                        out.add(self.t(a))
        return out

    # ------------------------------------------------------------------ chains: discovery
    def chain_roots_in(self, body):
        roots = []
        for n in walk(body):
            st = self.stage_of(n)
            if st is None:
                continue
            if self.consumer_of(n) is not None:
                continue
            if self.in_recursion_arg(n):
                continue
            roots.append(n)
        # deduplicate parentheses
        seen, out = set(), []
        for r in roots:
            k = self.key(strip_parens(r))
            if k not in seen:
                seen.add(k)
                out.append(strip_parens(r))
        return out

    def consumer_of(self, n):
        """The candidate stage that takes n (a candidate) as receiver or direct argument, if any."""
        c = self._consumer_of(n)
        if c is not None:
            return c
        # a candidate inside an absorbed header chain or loop access is part of the loop site
        p = n.parent
        while p is not None and p.type == "parenthesized_expression":
            p = p.parent
        if p is not None and p.type == "binary_expression" and self.key(p) in self.absorbed:
            return p
        if p is not None and p.type == "argument_list" and p.parent is not None and self.key(p.parent) in self.absorbed \
                and self._raw_stage(p.parent) is not None:
            return p.parent
        return None

    def _consumer_of(self, n):
        p = n.parent
        child = n
        while p is not None and p.type == "parenthesized_expression":
            child, p = p, p.parent
        if p is None:
            return None
        if p.type == "argument_list":
            call = p.parent
            st = self.stage_of(call) if call is not None else None
            if st is not None:
                return call
            # constructor in a declaration: std::vector<int> v(b, e)
            return None
        if p.type == "field_expression" and field(p, "argument") is not None and \
                self.key(strip_parens(field(p, "argument"))) == self.key(strip_parens(child)):
            call = p.parent
            if call is not None and call.type == "call_expression" and self.stage_of(call) is not None:
                return call
            return None
        if p.type == "binary_expression" and self.t(field(p, "operator")) == "|":
            if self.stage_of(p) is not None and (self.key(field(p, "left")) == self.key(child) or
                                                 self.key(field(p, "right")) == self.key(child)):
                return p
        if p.type == "subscript_expression" and self.key(field(p, "argument")) == self.key(child):
            if self.stage_of(p) is not None:
                return p
        if p.type == "pointer_expression" and self.t(p).startswith("&") and self.stage_of(p) is not None:
            return p            # &v[0]: the subscript is part of the raw-view stage
        if p.type == "pointer_expression" and self.t(p).startswith("*") and self.stage_of(p) is not None:
            return p            # *std::prev(v.end()): the iterator call is part of the element access
        if p.type == "pointer_expression" and self.t(p).startswith("*"):
            gp = p.parent
            while gp is not None and gp.type == "parenthesized_expression":
                gp = gp.parent
            if gp is not None and gp.type == "pointer_expression" and self.t(gp).startswith("&") and \
                    self.stage_of(gp) is not None:
                return gp
        if p.type == "subscript_argument_list":
            sub = p.parent
            if sub is not None and self.stage_of(sub) is not None and n.type == "subscript_expression":
                return None
        return None

    # ------------------------------------------------------------------ chains: facts
    def emit_chain(self, root, f):
        sid = self.site_of_node[self.key(root)]
        values = Values(self, f)
        stages = []
        self._site_lvl = None
        self.build(root, values, stages, sid)
        st0 = stages[-1]
        fact = {"fact": "site", "id": sid, "lvl": self._site_lvl or "P0", "anchor": dict(st0["anchor"]),
                "construct": "chain", "function": self.function_obj(f), "chain": {"stages": stages}}
        ctx = self.context_obj(root, f)
        if ctx:
            fact["context"] = ctx
        res = self.result_obj(root, f, values, sid)
        mode, through = self.lvalue_mode_through(root)
        if through and mode != "read" and stages[-1]["syntax"] in ("subscript", "method", "call"):
            # F-FIELDWRITE: `v[0].x = e`, `v.back().x = e` write into the element (R-MUT decides by element storage)
            stages[-1]["mode"] = mode
            stages[-1]["through"] = through
            res = {"use": "assignment_target", "lvl": "P1"}
            if mode == "readwrite":
                q = root.parent
                while q is not None and q.type not in ("assignment_expression", "update_expression"):
                    q = q.parent
                if q is not None and q.type == "assignment_expression":
                    res["compound_op"] = self.t(field(q, "operator")).rstrip("=")
                elif q is not None:
                    res["compound_op"] = "+" if "++" in self.t(q) else "-"
        if res:
            last = stages[-1]
            if last["syntax"] == "constructor" and self.p2 and "into" not in res:
                spelled = last.get("spelled") or ""
                if "<" in spelled or spelled in self.STRING_TYPES:
                    canon = self.canonical_declared(spelled)
                    into = {"spelled": spelled, "canonical": canon, "via": "constructor", "lvl": "P2"}
                    el = T.element_of(canon)
                    if el:
                        into["element"] = el
                    res["into"] = into
            fact["result"] = res
        if values.items:
            fact["values"] = values.items
        inst = self.instantiations_obj(f, values)
        if inst:
            fact["instantiations"] = inst
        self.facts.append(fact)

    def build(self, n, values, stages, sid):
        """Append the stages of the chain rooted at n (data-flow order); return its reference."""
        n = strip_parens(n)
        st = self.stage_of(n)
        if st is None:
            return values.vid(n)
        recv = None
        if st.get("receiver") is not None:
            r = strip_parens(st["receiver"])
            if self.stage_of(r) is not None:
                recv = self.build(r, values, stages, sid)
            else:
                recv = values.vid(r)
        args = []
        for i, a in enumerate(st.get("args", [])):
            if a is None:
                continue
            if st.get("subscript_self"):
                idx = self.subscript_index_node(a)
                hiv = getattr(self, "cur_ivars", None) or set()
                args.append({"kind": "index", "value": recv if recv and not recv.startswith("stage:") else values.vid(field(a, "argument")),
                             "index": self.index_form(idx, hiv, {}) if idx is not None else {"unknown": True}, "lvl": "P1"})
                continue
            args.append(self.arg_obj(a, values, stages, sid, st, len(stages)))
        name_node = st.get("name_node") or n
        stage = {"name": st["name"], "spelled": st.get("spelled") or st["name"], "syntax": st["syntax"],
                 "anchor": self.anchor(name_node, st["name"] if st["name"] != "[" else "["), "lvl": "P0"}
        if st.get("qualifier"):
            stage["qualifier"] = st["qualifier"]
        if recv is not None:
            stage["receiver"] = recv
        if args:
            stage["args"] = args
        stage["arity"] = len([a for a in st.get("args", []) if a is not None])
        if st.get("pattern_arity") is not None:
            stage["arity"] = st["pattern_arity"]
            stage["args"] = [{"kind": "index", "index": {"terms": [], "const": 0, "k": "literal"}, "lvl": "P1"}]
        if st.get("deref_index") is not None:
            stage["args"] = [{"kind": "index", "index": st["deref_index"], "lvl": "P1"}]
            stage["arity"] = 1
        if st.get("site_lvl") == "P2":
            self._site_lvl = "P2"
        self.stage_decl(stage, name_node)
        if self.sem is not None and st["syntax"] in ("pipe", "call", "method"):
            self.stage_result_type(stage, n)
        stages.append(stage)
        # closures: element_of for parameters (filled after the stage index is known)
        return f"stage:{len(stages) - 1}"

    def stage_decl(self, stage, name_node):
        """P2: qualification through using-directives; P3/F: the compiler's declaration."""
        if self.sem is not None:
            try:
                d = self.sem.decl_at(self.path, name_node.start_point[0] + 1, name_node.start_point[1] + 1)
            except Exception as e:
                d = None
                self.errors.append(f"sem decl: {e}")
            if d is not None:
                stage["decl"] = {"qualified": d["qualified"], "origin": d["origin"], "lvl": self.tlvl}
                for k in ("path", "line", "module", "owner", "mutating"):
                    if k in d:
                        stage["decl"][k] = d[k]
                kind = {"FUNCTION_DECL": "function", "FUNCTION_TEMPLATE": "function", "CXX_METHOD": "method",
                        "CONSTRUCTOR": "constructor", "CONVERSION_FUNCTION": "operator",
                        "MACRO_DEFINITION": "macro"}.get(d.get("kind"))
                if kind == "method" and stage["name"].startswith("operator"):
                    kind = "operator"
                if kind:
                    stage["decl"]["kind"] = kind
                if d.get("result_type"):
                    rt = {"canonical": d["result_type"], "via": "compiler", "lvl": self.tlvl}
                    stage["result_type"] = rt
                return
        if stage["syntax"] in ("call",) and not stage.get("qualifier") and stage["name"] in self.defined_functions:
            # IR 2 (16.2): a callee defined in this file is visible at P1 (R-EXCL-7a): a free function of the
            # file, or a method of the enclosing class called without a receiver
            nm = stage["name"]
            caller = self.func_at(name_node)
            ccls = None
            cur = caller
            while cur is not None and ccls is None:
                ccls = cur.cls or (cur.qualified.rsplit("::", 1)[0] if cur.kind == "method" and "::" in cur.qualified
                                   else None)
                cur = cur.parent
            for g in self.funcs:
                if g.name != nm or g.kind == "lambda":
                    continue
                gcls = g.cls or (g.qualified.rsplit("::", 1)[0] if g.kind == "method" and "::" in g.qualified else None)
                if g.kind == "function" and not gcls or (gcls and ccls and (gcls == ccls or gcls.endswith("::" + ccls)
                                                                              or ccls.endswith("::" + gcls))):
                    stage["decl"] = {"qualified": g.qualified, "origin": "repo", "path": self.path,
                                     "line": g.node.start_point[0] + 1, "kind": "method" if gcls else "function",
                                     "lvl": "P1"}
                    return
        if self.p2 and stage["syntax"] in ("call",) and not stage.get("qualifier"):
            nm = stage["name"]
            if (self.using_std or nm in self.using_names) and nm in self.tab.op_names and nm not in self.defined_functions:
                stage["decl"] = {"qualified": "std::" + nm, "origin": "std", "lvl": "P2"}

    def stage_result_type(self, stage, n):
        """P3/F: the type of the stage's result and, for views, its element type (R-ORDER-2 reads it)."""
        try:
            ti = self.sem.expr_type(self.path, n.start_point[0] + 1, n.start_point[1] + 1, n.end_point[0] + 1,
                                    n.end_point[1] + 1)
        except Exception:
            ti = None
        el = (ti or {}).get("element")
        via = "compiler"
        if not el:
            el = self.element_through_chain(n, None, 0)
            via = "inference" if el else via
        rt = dict(stage.get("result_type") or {})
        if ti and not rt.get("canonical"):
            rt["canonical"] = ti["canonical"]
        if el:
            rt["element"] = el
        if rt:
            rt["via"] = via if el and via == "inference" else rt.get("via", "compiler")
            rt["lvl"] = self.tlvl
            stage["result_type"] = rt

    def lvalue_mode(self, n):
        return self.lvalue_mode_through(n)[0]

    def lvalue_mode_through(self, n):
        """(mode, through): through is "field" when the write goes through a member of the element
        (`v[i].x = e`, `v.back().x += e`; F-FIELDWRITE), else None."""
        p = n.parent
        child = n
        through = None
        while p is not None:
            if p.type == "parenthesized_expression":
                child, p = p, p.parent
                continue
            if p.type == "field_expression" and self.key(strip_parens(field(p, "argument")) or p) == \
                    self.key(strip_parens(child)) and not self.t(p)[len(self.t(field(p, "argument"))):].lstrip().startswith("->"):
                through = "field"
                child, p = p, p.parent
                continue
            if through and p.type == "subscript_expression" and \
                    self.key(strip_parens(field(p, "argument"))) == self.key(strip_parens(child)):
                child, p = p, p.parent        # v[i].arr[k] = e: still a write into the element
                continue
            break
        if p is None:
            return "read", None
        if p.type == "assignment_expression" and self.key(field(p, "left")) == self.key(child):
            return ("write" if self.t(field(p, "operator")) == "=" else "readwrite"), through
        if p.type == "update_expression":
            return "readwrite", through
        return "read", None

    def arg_obj(self, a, values, stages, sid, st, stage_idx):
        a0 = a
        a = strip_parens(a)
        if a is None:
            return {"kind": "other", "text": "", "lvl": "P1"}
        t = a.type
        if t == "lambda_expression":
            return {"kind": "closure", "closure": self.closure_obj(a, sid, stage_idx), "lvl": "P1"}
        if t == "subscript_expression":
            idx = self.subscript_index_node(a)
            return {"kind": "index", "value": values.vid(field(a, "argument")),
                    "index": self.index_form(idx, set(), {}), "lvl": "P1"}
        itf = self.iter_form(a)
        if itf is not None:
            o = {"kind": "iter", "value": values.vid(itf[0]), "pos": itf[1], "lvl": "P1"}
            if itf[2] is not None:
                o["offset"] = itf[2]
            return o
        if self.stage_of(a) is not None:
            ref = self.build(a, values, stages, sid)
            return {"kind": "stage", "stage": ref, "lvl": "P1"}
        if t == "call_expression":
            cp = self.call_parts(a)
            if cp and cp["name"] in INSERTERS and cp["args"]:
                return {"kind": "inserter", "name": cp["spelled"], "value": values.vid(cp["args"][0]), "lvl": "P1"}
            if cp and cp["syntax"] == "constructor" and not cp["args"]:
                return {"kind": "function", "name": self.squash(a), "lvl": "P1"}
            if cp and cp["syntax"] == "call" and self.is_library_source_call(cp):
                return {"kind": "value", "value": values.vid(a), "lvl": "P1"}
        if t == "compound_literal_expression":
            init = field(a, "value")
            if init is None or not children(init):
                return {"kind": "function", "name": self.squash(field(a, "type")) if field(a, "type") is not None else self.squash(a), "lvl": "P1"}
            return {"kind": "value", "value": values.vid(a), "lvl": "P1"}
        if t == "pointer_expression" and self.t(a).startswith("&"):
            inner = strip_parens(field(a, "argument"))
            if inner is not None and inner.type == "qualified_identifier":
                return {"kind": "projection", "name": self.squash(a), "lvl": "P1"}
        if t == "initializer_list" and not children(a):
            return {"kind": "default", "lvl": "P1"}
        if t in ("qualified_identifier",):
            txt = self.squash(a)
            if txt.startswith("std::execution::") or txt.split("::")[-1] in EXEC_POLICIES and "execution" in txt:
                return {"kind": "exec_policy", "name": txt, "lvl": "P1"}
            if txt.endswith("npos"):
                return {"kind": "literal", "literal": txt, "lvl": "P1"}
        if t in ("number_literal", "string_literal", "char_literal", "true", "false", "nullptr",
                 "concatenated_string", "raw_string_literal"):
            return {"kind": "literal", "literal": self.t(a), "lvl": "P1"}
        if t == "subscript_expression":
            idx = self.subscript_index_node(a)
            return {"kind": "index", "value": values.vid(field(a, "argument")),
                    "index": self.index_form(idx, set(), {}), "lvl": "P1"}
        if t == "identifier":
            nm = self.t(a)
            d = self.lookup(nm, a.start_byte, self.func_at(a))
            if d is None and nm in self.defined_functions:
                return {"kind": "function", "name": nm, "lvl": "P1"}
            pos_site = self.position_source(d)
            if pos_site is not None and st is not None and st["syntax"] == "method" and \
                    st["name"] in ("erase", "insert", "emplace", "erase_after", "insert_after", "splice"):
                return {"kind": "position", "site": pos_site, "value": nm, "lvl": "P1"}
            return {"kind": "value", "value": values.vid(a), "lvl": "P1"}
        if t in ("field_expression",):
            return {"kind": "value", "value": values.vid(a), "lvl": "P1"}
        return {"kind": "other", "text": self.squash(a0)[:200], "lvl": "P1"}

    def position_source(self, decl):
        """If decl is a local initialised by a candidate site, return that site's id."""
        if decl is None or decl.init is None:
            return None
        return self.site_of_node.get(self.key(strip_parens(decl.init)))

    def closure_obj(self, lam, sid, stage_idx):
        decl = field(lam, "declarator")
        params = []
        if decl is not None and field(decl, "parameters") is not None:
            for pd in children(field(decl, "parameters")):
                if pd.type in ("parameter_declaration", "optional_parameter_declaration",
                               "variadic_parameter_declaration"):
                    dn = field(pd, "declarator")
                    nn, _ = self._declarator_name(dn) if dn is not None else (None, None)
                    params.append(self.t(nn) if nn is not None else "")
        body = field(lam, "body")
        o = {"params": len(params), "shape": self.closure_shape(body, params), "lvl": "P1"}
        bs = []
        lf = self.func_of_node.get(self.key(lam))
        for n in walk(body) if body is not None else []:
            k = self.key(n)
            if k in self.site_of_node and k != self.key(lam):
                bs.append(self.site_of_node[k])
        if bs:
            o["body_sites"] = sorted(set(bs))
        # element_of for the closure's parameters: elements produced by the previous stage
        if lf is not None and stage_idx > 0:
            for d in lf.params:
                d.range_of = ("element_of", sid, stage_idx - 1)
        captured_writes = False
        if body is not None and lf is not None:
            for nm in self.modified_names(body):
                d = self.lookup(nm, body.start_byte, lf)
                if d is None or d.func is not lf:
                    captured_writes = True
        if captured_writes:
            o["captures_mutable"] = True
        return o

    def closure_shape(self, body, params):
        if body is None:
            return {"kind": "other"}
        stmts = [c for c in children(body) if c.type != "comment"]
        if len(stmts) != 1 or stmts[0].type != "return_statement":
            return {"kind": "other"}
        e = strip_parens(stmts[0].named_children[0]) if stmts[0].named_children else None
        if e is None:
            return {"kind": "other"}
        txt = re.sub(r"\s+", "", self.t(e))
        if len(params) == 1 and txt == params[0]:
            return {"kind": "identity"}
        if e.type == "binary_expression":
            op = self.t(field(e, "operator"))
            lt = re.sub(r"\s+", "", self.t(field(e, "left")))
            rt = re.sub(r"\s+", "", self.t(field(e, "right")))
            if len(params) == 2 and {lt, rt} == set(params) and lt == params[0]:
                return {"kind": "binop", "op": op}
            if len(params) == 2 and op in ("<", ">") and \
                    re.match(rf"^{re.escape(params[0])}(\.|->)", lt) and re.match(rf"^{re.escape(params[1])}(\.|->)", rt):
                return {"kind": "key_compare"}
            if op in COMPARE_OPS or op in ("&&", "||"):
                return {"kind": "predicate"}
        if e.type == "unary_expression" and self.t(e).startswith("!"):
            return {"kind": "predicate"}
        if len(params) == 1:
            p = params[0]
            if re.match(rf"^{re.escape(p)}(\.|->)has_value\(\)$", txt) or txt == f"{p}.has_value()":
                return {"kind": "has_value"}
            if txt == f"*{p}" or txt == f"{p}.value()":
                return {"kind": "deref"}
            if re.match(rf"^{re.escape(p)}(\.|->)[A-Za-z_][A-Za-z0-9_]*$", txt):
                return {"kind": "projection"}
        if e.type in ("true", "false"):
            return {"kind": "predicate"}
        return {"kind": "other"}

    # ------------------------------------------------------------------ result of a chain
    def result_obj(self, root, f, values, sid):
        use = self.use_of(root, f, values, sid, as_result=True)
        if use is None:
            return None
        use["lvl"] = "P1"
        zt = self.zero_test(root)
        if zt:
            use["zero_test"] = True
        return use

    def guarded_access(self, cmp, size_node, other):
        """R-UNIT-5 / F9: `i < a.size() ? a[i] : 0`, `if (i < a.size()) use(a[i])`: the size query only guards an
        element access of the same source by the same index; returns that access's site id."""
        src = self.size_call_of(size_node)
        if src is None or other is None:
            return None
        q, child = self.up(cmp)
        branch = None
        if q is not None and q.type == "conditional_expression" and self.key(field(q, "condition")) == self.key(child):
            branch = field(q, "consequence")
        elif q is not None and q.type in ("condition_clause", "parenthesized_expression"):
            qq = q.parent
            if qq is not None and qq.type == "if_statement":
                branch = field(qq, "consequence")
        elif q is not None and q.type == "if_statement":
            branch = field(q, "consequence")
        if branch is None:
            return None
        want_src, want_idx = self.squash(strip_parens(src)), self.squash(strip_parens(other))
        for x in walk(branch):
            if x.type == "subscript_expression" and self.squash(strip_parens(field(x, "argument"))) == want_src:
                idx = self.subscript_index_node(x)
                if idx is not None and self.squash(strip_parens(idx)) == want_idx:
                    sid = self.site_of_node.get(self.key(x))
                    if sid:
                        return sid
        return None

    def zero_test(self, n):
        """R-CANON-14 (IR 2 `result.zero_test`): the value is compared with zero (`v.size() > 0`, `!v.size()`,
        `n == 0`), directly or through a local that holds it."""
        p, child = self.up(n)
        if p is None:
            return False
        if p.type == "unary_expression" and self.t(p).startswith("!"):
            return True
        if p.type == "binary_expression" and self.t(field(p, "operator")) in ("==", "!=", ">", "<", ">=", "<="):
            other = field(p, "right") if self.key(field(p, "left")) == self.key(child) else field(p, "left")
            other = strip_parens(other)
            if other is not None and other.type == "number_literal" and _int(self.t(other)) == 0:
                op = self.t(field(p, "operator"))
                onleft = self.key(field(p, "left")) == self.key(child)
                # `size > 0`, `size != 0`, `size == 0`, `0 < size`; not `size >= 0` / `size < 0`
                return op in ("==", "!=") or (op == ">" and onleft) or (op == "<" and not onleft)
        return False

    def up(self, n):
        """Parent skipping parentheses and transparent casts; returns (parent, child)."""
        child, p = n, n.parent
        while p is not None:
            if p.type == "parenthesized_expression":
                child, p = p, p.parent
                continue
            if p.type == "argument_list" and p.parent is not None and p.parent.type == "call_expression":
                cp = self.call_parts(p.parent)
                if cp and cp["name"] in ("static_cast", "move", "forward", "as_const") or \
                        (cp and cp["syntax"] == "call" and cp["spelled"].startswith("static_cast")):
                    child, p = p.parent, p.parent.parent
                    continue
            if p.type == "cast_expression":
                child, p = p, p.parent
                continue
            break
        return p, child

    def is_end_like(self, n):
        n = strip_parens(n)
        if n is None:
            return False
        if self.end_call_of(n) is not None:
            return True
        txt = self.squash(n)
        return txt.endswith("npos") or txt in ("nullptr", "NULL")

    def use_of(self, n, f, values, sid, as_result=False, decl=None):
        """Classify how the value of expression n is used (ir.md section 11)."""
        if n.type == "init_declarator":
            dn = field(n, "declarator")
            nn, _ = self._declarator_name(dn) if dn is not None else (None, None)
            d = self.lookup(self.t(nn), nn.start_byte, f) if nn is not None else None
            return self.bound_use(d, f, sid) if d is not None else {"use": "unknown"}
        p, child = self.up(n)
        if p is None:
            return {"use": "unknown"}
        t = p.type
        if t == "assignment_expression" and self.key(field(p, "left")) == self.key(child):
            return {"use": "assignment_target"}
        if t == "expression_statement":
            return {"use": "discarded"}
        if t == "return_statement" or (t == "lambda_expression"):
            return {"use": "returned"}
        if t == "init_declarator":
            lsid = self.loop_whose_init(p)
            if lsid is not None:
                return {"use": "ivar_init", "site": lsid}
            dn = field(p, "declarator")
            nn, _ = self._declarator_name(dn) if dn is not None else (None, None)
            if nn is None:
                return {"use": "unknown"}
            iv_site = self.later_ivar_site(self.t(nn), p, f)
            if iv_site is not None:
                return {"use": "ivar_init", "site": iv_site}
            if nn.type == "structured_binding_declarator":
                return {"use": "bound"}
            d = self.lookup(self.t(nn), nn.start_byte, f)
            if d is None:
                return {"use": "unknown"}
            if d.kind in ("global", "static"):
                return {"use": "stored"}
            return self.bound_use(d, f, sid)
        if t == "argument_list" and p.parent is not None:
            # constructor argument in a declaration (std::vector<int> out(a.size()))
            if p.parent.type == "init_declarator":
                return {"use": "collected_into"}
            call = p.parent
            if call.type == "call_expression":
                csid = self.site_of_node.get(self.key(call))
                cp = self.call_parts(call)
                if cp is not None and cp["syntax"] == "call" and cp["name"] in KNOWN_LIBRARY_MACROS:
                    return {"use": "condition"}
                # same argument list as a raw view of the same source
                if self.size_call_of(n) is not None:
                    for sib in children(p):
                        cps = self.call_parts(sib)
                        if cps and cps["syntax"] == "method" and cps["name"] in ("data", "c_str") and \
                                self.squash(cps["receiver"]) == self.squash(self.size_call_of(n)):
                            rid = self.site_of_node.get(self.key(sib))
                            if rid:
                                return {"use": "arg_with_raw_view", "site": rid}
                if cp is not None:
                    return {"use": "passed", "callee": self.callee_obj(cp)}
            return {"use": "passed"}
        if t == "condition_clause" or (t in ("if_statement", "while_statement") and field(p, "condition") == child):
            return {"use": "condition"}
        if t == "unary_expression" and self.t(p).startswith("!"):
            return {"use": "condition"}
        if t == "conditional_expression" and self.key(field(p, "condition")) == self.key(child):
            return {"use": "condition"}
        if t == "pointer_expression" and self.t(p).startswith("*"):
            return {"use": "deref_after_end_test"}
        if t == "binary_expression":
            op = self.t(field(p, "operator"))
            other = field(p, "right") if self.key(field(p, "left")) == self.key(child) else field(p, "left")
            if op in ("!=", "==") and self.is_end_like(other):
                gp, _ = self.up(p)
                if gp is not None and gp.type == "conditional_expression":
                    return {"use": "deref_after_end_test"}
                return {"use": "absence_test"}
            if op in ("<", ">", "<=", ">="):
                # loop bound
                lsid = self.loop_whose_condition(p)
                if lsid is not None and self.size_call_of(n) is not None:
                    return {"use": "loop_bound", "site": lsid}
                g = self.guarded_access(p, n, other)
                if g is not None:
                    return {"use": "guard", "site": g}
                osid = self.site_of_node.get(self.key(strip_parens(other)))
                if osid is not None:
                    return {"use": "compared_order", "compared_with": osid}
                return {"use": "operand"}
            if op in ("&&", "||"):
                return {"use": "condition"}
            # inside an index / iterator-offset expression of a candidate
            ix = self.index_context(p)
            if ix is not None:
                return {"use": "index_expr", "site": ix}
            lsid = self.loop_whose_condition(p)
            if lsid is not None:
                return {"use": "loop_bound", "site": lsid}
            bsid = self.bound_only_local(p, f)
            if bsid is not None:
                return {"use": "loop_bound", "site": bsid}
            return {"use": "operand"}
        if t == "subscript_argument_list" or t == "subscript_expression":
            sub = p if t == "subscript_expression" else p.parent
            ssid = self.site_of_node.get(self.key(sub)) if sub is not None else None
            if ssid is None and sub is not None:
                ssid = self.enclosing_site(sub)
            return {"use": "index_expr", "site": ssid} if ssid else {"use": "operand"}
        if t == "assignment_expression":
            left = strip_parens(field(p, "left"))
            if self.key(field(p, "right")) == self.key(child):
                if left is not None and left.type == "identifier":
                    d = self.lookup(self.t(left), left.start_byte, f)
                    if d is not None and d.kind in ("local", "param") and not d.is_ref:
                        return self.bound_use(d, f, sid, after=p.end_byte)
                    return {"use": "stored"}
                return {"use": "stored"}
        if t == "for_range_loop":
            lsid = self.site_of_node.get(self.key(p))
            return {"use": "iterated", "site": lsid} if lsid else {"use": "iterated"}
        if t == "field_expression":
            return {"use": "operand"}
        if t == "conditional_expression":
            return {"use": "operand"}
        if t in ("declaration", "compound_statement"):
            return {"use": "discarded"}
        return {"use": "operand"}

    def later_ivar_site(self, name, decl_node, f):
        """Site id of the first later loop of f in which `name` is an induction variable initialised here."""
        for k, info in sorted(self.loop_infos.items()):
            if info["func"] is not f or info["nest"][0].start_byte < decl_node.end_byte:
                continue
            for li in info["ivars"].values():
                if name in li["names"] and name not in li["init_vals"]:
                    node, _ = self.init_before(name, li["loop"], f)
                    if node is not None and contains(decl_node, node):
                        return info["id"]
        return None

    def bound_only_local(self, expr, f):
        """`rows = a.size() / cols`: the arithmetic initialises a local whose every later use is a loop bound;
        return that loop's site id (the size value reaches only the bound, R-UNIT-5 observation)."""
        p, child = self.up(expr)
        while p is not None and p.type in ("binary_expression", "parenthesized_expression"):
            p, child = self.up(p)
        if p is None or p.type != "init_declarator":
            return None
        nn, _ = self._declarator_name(field(p, "declarator"))
        if nn is None:
            return None
        d = self.lookup(self.t(nn), nn.start_byte, f)
        if d is None or d.kind != "local":
            return None
        u = self.bound_use(d, f, None)
        uses = u["binding"]["uses"]
        if uses and not u["binding"]["reassigned"] and all(x.get("kind") == "loop_bound" for x in uses):
            return uses[0]["site"]
        return None

    def callee_obj(self, cp):
        nm = cp["name"]
        q = cp.get("qualifier")
        o = {"name": cp["spelled"], "lvl": "P1"}
        if q and (q == "std" or q.startswith("std::")):
            o["origin"] = "std"
            o["known_library"] = True
        elif nm in self.defined_functions:
            o["origin"] = "repo"
            o["known_library"] = False
        else:
            o["origin"] = "unknown"
        if self.sem is not None:
            try:
                d = self.sem.decl_at(self.path, cp["name_node"].start_point[0] + 1, cp["name_node"].start_point[1] + 1)
            except Exception:
                d = None
            if d is not None:
                o = {"name": d["qualified"], "origin": d["origin"], "known_library": d["origin"] == "std",
                     "lvl": self.tlvl}
        return o

    def loop_whose_condition(self, n):
        p = n
        while p is not None:
            pp = p.parent
            if pp is None:
                return None
            if pp.type in LOOP_TYPES:
                init, cond, upd, body = self.loop_parts(pp)
                if cond is not None and contains(cond, n):
                    return self.outer_site_of_loop(pp)
                return None
            if pp.type in ("compound_statement", "expression_statement", "lambda_expression", "function_definition"):
                return None
            p = pp
        return None

    def outer_site_of_loop(self, L):
        cur = L
        best = None
        while cur is not None:
            if cur.type in LOOP_TYPES and self.key(cur) in self.site_of_node:
                best = self.site_of_node[self.key(cur)]
            if cur.type in FUNC_TYPES:
                break
            cur = cur.parent
        return best

    def index_context(self, n):
        """If n lies in an index or argument expression of a candidate (chain root or loop), return its id."""
        p = n
        while p is not None:
            pp = p.parent
            if pp is None:
                return None
            if pp.type in ("subscript_argument_list",):
                sub = pp.parent
                return self.site_of_node.get(self.key(sub)) or self.enclosing_site(sub)
            if pp.type == "argument_list" and pp.parent is not None:
                k = self.key(pp.parent)
                if k in self.site_of_node:
                    return self.site_of_node[k]
                if self.stage_of(pp.parent) is not None:
                    return self.enclosing_site(pp.parent)
                return None
            if pp.type in ("expression_statement", "compound_statement", "return_statement", "init_declarator"):
                return None
            p = pp
        return None

    def enclosing_site(self, n):
        p = n
        while p is not None:
            k = self.key(p)
            if k in self.site_of_node:
                return self.site_of_node[k]
            if p.type in FUNC_TYPES:
                return None
            p = p.parent
        return None

    def bound_use(self, d, f, sid, after=None):
        """result.use = bound, with every later use of the local classified."""
        b = {"name": d.name, "id": d.id, "reassigned": False, "uses": []}
        start = after if after is not None else d.start
        body = f.body if f.kind != "lambda" else f.body
        uses = []
        reassigned = False
        for x in walk(body) if body is not None else []:
            if x.type != "identifier" or x.start_byte <= start or self.t(x) != d.name:
                continue
            if self.lookup(d.name, x.start_byte, self.func_at(x) or f) is not d:
                continue
            u = self.use_of_local(x, d, f)
            if u is None:
                continue
            if u.get("kind") == "__reassigned":
                reassigned = True
                continue
            if u.get("site") and any(x.get("kind") == u["kind"] and x.get("site") == u["site"] for x in uses):
                continue    # several references inside one consumer are one use
            uses.append(u)
        b["reassigned"] = reassigned
        b["uses"] = uses
        return {"use": "bound", "binding": b}

    def use_of_local(self, x, d, f):
        p, child = self.up(x)
        if p is None:
            return None
        t = p.type
        # assignment target
        if t == "assignment_expression" and self.key(field(p, "left")) == self.key(child):
            return {"kind": "__reassigned"}
        if t == "update_expression":
            return {"kind": "operand"}
        if t == "for_range_loop" and self.key(field(p, "right")) == self.key(child):
            lsid = self.site_of_node.get(self.key(p)) or self.outer_site_of_loop(p)
            return {"kind": "source_of", "site": lsid} if lsid else None
        # receiver / argument of a candidate chain
        sid = self.chain_site_using(x)
        if sid is not None:
            st_call = p.parent if t == "argument_list" else None
            if st_call is not None:
                cp = self.call_parts(st_call)
                if cp and cp["syntax"] == "method" and cp["name"] in ("erase", "insert", "emplace", "erase_after",
                                                                         "insert_after", "splice") and \
                        children(p) and self.key(children(p)[0]) == self.key(child):
                    return {"kind": "position_arg", "site": sid}
            return {"kind": "source_of", "site": sid}
        if t == "binary_expression":
            op = self.t(field(p, "operator"))
            other = field(p, "right") if self.key(field(p, "left")) == self.key(child) else field(p, "left")
            if op in ("!=", "==") and self.is_end_like(other):
                gp, _ = self.up(p)
                if gp is not None and gp.type == "conditional_expression":
                    return {"kind": "deref_after_end_test"}
                return {"kind": "absence_test"}
            if op in ("<", "<=", ">", ">=", "!="):
                lsid = self.loop_whose_condition(p)
                if lsid is not None:
                    return {"kind": "loop_bound", "site": lsid}
                if op != "!=":
                    oth = strip_parens(other)
                    if oth is not None and oth.type == "identifier":
                        od = self.lookup(self.t(oth), oth.start_byte, f)
                        osid = self.position_source(od)
                        if osid is not None:
                            return {"kind": "compared_order", "site": osid}
            ix = self.index_context(p)
            if ix is not None:
                return {"kind": "index_expr", "site": ix}
            return {"kind": "operand"}
        if t in ("subscript_argument_list",):
            sub = p.parent
            ssid = self.site_of_node.get(self.key(sub)) or self.enclosing_site(sub)
            if ssid:
                return {"kind": "index_expr", "site": ssid}
            return {"kind": "number"}
        if t == "return_statement":
            return {"kind": "returned"}
        if t == "pointer_expression":
            gp, _ = self.up(p)
            if gp is not None and gp.type == "conditional_expression":
                return None    # covered by the end test in the condition
            return {"kind": "operand"}
        if t == "field_expression":
            return {"kind": "operand"}
        if t == "argument_list" and p.parent is not None and p.parent.type == "call_expression":
            cp = self.call_parts(p.parent)
            if cp is not None:
                if cp["syntax"] == "method" and cp["name"] in ("push_back", "emplace_back", "insert", "push"):
                    return {"kind": "stored"}
                return {"kind": "passed", "callee": self.callee_obj(cp)}
        if t == "init_declarator":
            dd = field(p, "declarator")
            init = self.loop_whose_init(p)
            if init is not None:
                return {"kind": "ivar_init", "site": init}
            return {"kind": "operand"}
        if t == "assignment_expression":
            left = strip_parens(field(p, "left"))
            init = self.loop_whose_init(p)
            if init is not None:
                return {"kind": "ivar_init", "site": init}
            if left is not None and left.type != "identifier":
                return {"kind": "stored"}
            return {"kind": "operand"}
        return {"kind": "operand"}

    def loop_whose_init(self, n):
        p = n
        while p is not None:
            pp = p.parent
            if pp is None:
                return None
            if pp.type == "for_statement":
                init = field(pp, "initializer")
                if init is not None and contains(init, n):
                    return self.outer_site_of_loop(pp)
                return None
            if pp.type in ("compound_statement", "function_definition"):
                return None
            p = pp
        return None

    def chain_site_using(self, x):
        """Site id of the chain (root or header) in which identifier x is a receiver/argument value."""
        p = x
        while p is not None:
            k = self.key(p)
            if k in self.site_of_node and p.type not in LOOP_TYPES:
                return self.site_of_node[k]
            if p.type in LOOP_TYPES:
                rng = field(p, "right") if p.type == "for_range_loop" else None
                if rng is not None and contains(rng, x):
                    return self.outer_site_of_loop(p)
                return None
            if p.type in ("expression_statement", "compound_statement", "return_statement", "declaration",
                          "lambda_expression", "function_definition", "condition_clause"):
                return None
            if p.type == "binary_expression" and self.t(field(p, "operator")) in COMPARE_OPS:
                return None
            p = p.parent
        return None

    # ------------------------------------------------------------------ template instantiations (F)
    def template_name_pos(self, f):
        decl = field(f.node, "declarator")
        while decl is not None and decl.type in ("reference_declarator", "pointer_declarator"):
            decl = decl.named_children[-1] if decl.named_children else None
        if decl is None or decl.type != "function_declarator":
            return None
        nn = field(decl, "declarator")
        while nn is not None and nn.type == "qualified_identifier":
            nn = field(nn, "name")
        if nn is None:
            return None
        return nn.start_point[0] + 1, nn.start_point[1] + 1

    def instantiations_obj(self, f, values):
        if self.sem is None or self.level != "F":
            return None
        g = f
        while g is not None and g.kind == "lambda":
            g = g.parent
        if g is None or not g.generic_params:
            return None
        pos = self.template_name_pos(g)
        if pos is None:
            return None
        insts = self.sem.instantiations(self.path, pos[0], pos[1])
        if not insts:
            return None
        order = [gp["name"] for gp in g.generic_params if gp["kind"] == "type"] + \
                [gp["name"] for gp in g.generic_params if gp["kind"] == "auto"]
        out = []
        for inst in insts:
            args = inst["type_args"]
            sub = {nm: args[i] for i, nm in enumerate(order) if i < len(args)}
            vals = []
            for v in values.items:
                for tf in v.get("types", []):
                    gp = tf.get("generic_param")
                    if gp and gp in sub and tf.get("spelled") is not None:
                        spelled = re.sub(r"(?<![A-Za-z0-9_])" + re.escape(gp) + r"(?![A-Za-z0-9_])", sub[gp], tf["spelled"])
                        canon = T.clean_compiler_spelling(spelled)
                        t2 = {"canonical": canon, "via": "compiler", "lvl": "F"}
                        el = T.element_of(canon)
                        if el:
                            t2["element"] = el
                        vals.append({"vid": v["vid"], "types": [t2]})
                        break
            at = dict(inst["at"])
            out.append({"type_args": args, "at": at, "values": vals, "lvl": "F"})
        return out or None

    # ------------------------------------------------------------------ function / context objects
    def function_obj(self, f):
        o = {"id": f.id, "name": f.name, "qualified": f.qualified, "kind": f.kind, "lvl": "P1"}
        if f.macro_name:
            o["macro_name"] = f.macro_name
        gps = []
        cur = f
        while cur is not None:
            gps.extend(cur.generic_params)
            if cur.kind != "lambda":
                break
            cur = cur.parent
        if gps:
            o["generic_params"] = gps
        return o

    def function_facts(self):
        """Region frame (ir.md 16.5): one `function` fact per function-like definition of the file, whether or
        not it holds a candidate; ids are the strings the site facts carry in `function.id`."""
        if not self.funcs and not self.macros:
            self.collect()
        out = []
        for f in self.funcs:
            node = f.node
            start_node = node
            p = node.parent
            while p is not None and p.type == "template_declaration":
                start_node = p
                p = p.parent
            kind = "closure" if f.kind == "lambda" else f.kind
            o = {"fact": "function", "id": f.id, "path": self.path, "kind": kind, "name": f.name,
                 "qualified": f.qualified,
                 "start": {"line": start_node.start_point[0] + 1, "col": start_node.start_point[1] + 1},
                 "end": {"line": node.end_point[0] + 1, "col": max(1, node.end_point[1])},
                 "parent": f.parent.id if f.parent is not None else None, "outermost": f.parent is None, "lvl": "P1"}
            if f.cls:
                o["parent_type"] = f.cls
            if f.generic_params:
                o["generic_params"] = [dict(g) for g in f.generic_params]
            out.append(o)
        for name, (params, node) in self.macros.items():
            if params is None:
                continue
            out.append({"fact": "function", "id": f"{self.path}:#define {name}", "path": self.path, "kind": "macro",
                        "name": name, "qualified": name,
                        "start": {"line": node.start_point[0] + 1, "col": node.start_point[1] + 1},
                        "end": {"line": node.end_point[0] + (0 if node.end_point[1] == 0 else 1),
                                "col": max(1, node.end_point[1])},
                        "parent": None, "outermost": True, "lvl": "P1"})
        return out

    def context_obj(self, n, f):
        ctx = {}
        attrs = []
        cur = f
        while cur is not None:
            attrs = cur.enclosing_attrs + attrs
            cur = cur.parent
        if attrs:
            ctx["enclosing_attrs"] = attrs
        if n is not None and (n.start_point[0] + 1) in self.cond_lines:
            ctx["conditional"] = True
        if self.macro_body is not None:
            ctx["macro"] = {"role": "body", "name": self.macro_body[0], "defined_in_repo": True}
        else:
            m = self.macro_arg_of(n)
            if m is not None:
                ctx["macro"] = m
        if ctx:
            ctx["lvl"] = "P0"
        return ctx

    def macro_arg_of(self, n):
        """Is n inside the argument list of a function-like macro invocation?"""
        if self.sem is not None:
            try:
                m = self.sem.macro_at(self.path, n.start_point[0] + 1, n.start_point[1] + 1)
            except Exception:
                m = None
            if m is not None:
                return {"role": "argument", "name": m["name"], "defined_in_repo": m["defined_in_repo"], "lvl": self.tlvl}
        p = n.parent
        while p is not None:
            if p.type == "call_expression":
                fn = field(p, "function")
                if fn is not None and fn.type == "identifier":
                    nm = self.t(fn)
                    if nm in KNOWN_LIBRARY_MACROS:
                        return {"role": "argument", "name": nm, "defined_in_repo": False}
                    if nm in self.macros and self.macros[nm][0] is not None:
                        return {"role": "argument", "name": nm, "defined_in_repo": True}
            if p.type in FUNC_TYPES:
                return None
            p = p.parent
        return None

    # ------------------------------------------------------------------ loops: facts (pass B)
    def emit_loop(self, lp, f, info):
        sid = info["id"]
        values = Values(self, f)
        values.ivars = set(info["all_ivars"])
        mids = {}
        for li in info["ivars"].values():
            mids.update(li["mids"])
        values.ctx = {"midpoints": mids, "size_locals": self.size_locals(f, lp),
                      "modified": self.modified_names(lp, stop_loops=False) | set(info["all_ivars"])}
        self.cur_ivars = set(info["all_ivars"])     # header subscripts by an outer induction variable (R-UNIT-3)
        try:
            loop = self.loop_obj(lp, f, info, values, sid, outer=True)
        finally:
            self.cur_aliases = {}
            self.cur_ivars = set()
        fact = {"fact": "site", "id": sid, "lvl": "P0", "anchor": self.anchor(self.loop_keyword(lp)),
                "construct": "loop", "function": self.function_obj(f), "loop": loop}
        ctx = self.context_obj(lp, f)
        if ctx:
            fact["context"] = ctx
        if values.items:
            fact["values"] = values.items
        inst = self.instantiations_obj(f, values)
        if inst:
            fact["instantiations"] = inst
        self.facts.append(fact)

    def loop_keyword(self, lp):
        for c in lp.children:
            if c.type in ("for", "while", "do"):
                return c
        return lp

    def loop_obj(self, L, f, info, values, sid, outer=False):
        li = info["ivars"][self.key(L)]
        nest_ivars = info["all_ivars"]
        init, cond, upd, body = li["init"], li["cond"], li["upd"], li["body"]
        o = {"syntax": LOOP_TYPES[L.type], "lvl": "P1"}
        if not outer:
            o["anchor"] = self.anchor(self.loop_keyword(L))
        # aliases visible in this loop: its own and those of the loops that enclose it (inner ones win)
        abl = info.get("aliases_by_loop") or {}
        al = {}
        for A in info["nest"]:
            if contains(A, L):
                al.update(abl.get(self.key(A), {}))
        al.update(abl.get(self.key(L), {}))
        saved_aliases = getattr(self, "cur_aliases", {})
        self.cur_aliases = al
        own_al = abl.get(self.key(L), {})
        if own_al:
            o["locals"] = [{"name": nm, "assigned_once": True, "before_loop": False,
                            "index": self.index_form(node, set(nest_ivars), {}),
                            "reads": sorted(self.idents(node) & set(nest_ivars)), "lvl": "P1"}
                           for nm, node in sorted(own_al.items())]
        ctx = {"midpoints": dict(li["mids"]), "size_locals": self.size_locals(f, L),
               "modified": self.modified_names(info["nest"][0], stop_loops=False) | set(nest_ivars)}
        for k, li2 in info["ivars"].items():
            ctx["midpoints"].update(li2["mids"])
        # range-for header
        elem_names = []
        if L.type == "for_range_loop":
            rng = strip_parens(field(L, "right"))
            if rng is not None and self.stage_of_header(rng):
                stages = []
                ref = self.build_header(rng, values, stages, sid)
                o["header"] = {"stages": stages}
                o["iterates"] = ref
            elif rng is not None:
                o["iterates"] = values.vid(rng)
            dn = field(L, "declarator")
            ty = field(L, "type")
            nn, mods = self._declarator_name(dn) if dn is not None else (None, {})
            if nn is not None and nn.type == "structured_binding_declarator":
                elem_names = [self.t(x) for x in children(nn) if x.type == "identifier"]
                o["element"] = {"names": elem_names, "binding": "destructure"}
            elif nn is not None:
                elem_names = [self.t(nn)]
                const = any(self.t(q) == "const" for q in L.children if q.type == "type_qualifier") or \
                    (ty is not None and self.t(ty).startswith("const"))
                if mods.get("ref") or mods.get("rref"):
                    kind = "ref" if const else "mut_ref"
                else:
                    kind = "value"
                o["element"] = {"names": elem_names, "binding": kind}
        # induction variables
        ind = []
        sources_by_ivar = self.ivar_sources(L, li, nest_ivars)
        for nm in li["names"]:
            iv = self.ivar_obj(nm, L, li, f, values, sources_by_ivar, nest_ivars, ctx)
            if iv is not None:
                ind.append(iv)
        for nm, mp in li["mids"].items():
            ind.append({"name": nm, "kind": "integer", "derived": {"kind": "midpoint", "of": mp}})
        st_var = self.traversal_state(cond)
        if st_var is not None and not any(i["name"] == st_var[0] for i in ind):
            sv = values.vid(st_var[1])
            ind.append({"name": st_var[0], "kind": "state", "of": sv, "init": {"kind": "start", "of": sv, "offset": 0},
                        "bound": {"kind": "end", "of": sv, "offset": 0}, "updates": [{"delta": 1}]})
        for iv in ind:
            # R-LOOP-4 (F2): the bound as written, for comparison with a source's creation length
            tok = self.bound_tokens(iv["name"], cond)
            if tok and isinstance(iv.get("bound"), dict) and iv["bound"].get("kind") not in ("none",):
                iv["bound"]["tokens"] = tok
        if ind:
            o["induction"] = ind
        # R-UNIT-3f: a worklist loop tests a container for emptiness (`while (!st.empty())`)
        te = self.tests_empty(cond)
        if te is not None:
            o["condition_tests_empty"] = values.vid(te)
        # condition reads
        cr = self.condition_reads(cond, li, nest_ivars, elem_names)
        if cr:
            o["condition_reads"] = cr
        # accesses, calls, exits, effects
        accesses, calls, exits, effects = [], [], [], []
        enum_counter = None
        if o.get("header") and o["header"]["stages"] and o["header"]["stages"][-1]["name"] == "enumerate" and \
                o.get("element", {}).get("binding") == "destructure" and elem_names:
            enum_counter = elem_names[0]
        elem_set = set(elem_names) - ({enum_counter} if enum_counter else set())
        for part in ([cond] if cond is not None else []) + [body]:
            if part is None:
                continue
            self.collect_accesses(part, L, li, info, values, accesses, ctx, elem_set, o.get("iterates"),
                                  in_cond=(part is cond))
        self.outer_row_accesses(L, li, info, values, accesses, ctx)
        if body is not None:
            self.collect_calls(body, L, info, values, calls, accesses, ctx, elem_set, o)
            self.collect_exits(body, L, info, exits, elem_set, accesses)
        if body is not None:
            self.collect_effects(body, L, info, values, effects, elem_set, enum_counter, f, calls)
        if "element" in (cr or []):
            exits.append({"kind": "condition", "depends": ["element"]})
        # updates that come from calls (it = v.erase(it))
        for iv in ind:
            for u in iv.get("updates", []):
                if u.get("delta") == "call" and "_call_node" in u:
                    node = u.pop("_call_node")
                    for i, c in enumerate(calls):
                        if c.get("_node") == node:
                            u["from_call"] = i
                            c["result_to_ivar"] = iv["name"]
                u.pop("_call_node", None)
        for c in calls:
            c.pop("_node", None)
        o["accesses"] = accesses
        if calls:
            o["calls"] = calls
        if exits:
            o["exits"] = exits
        o["effects"] = effects
        # nested loops
        nested = []
        for N in self.nested_loops(L):
            nested.append(self.loop_obj(N, f, info, values, sid))
        if nested:
            o["loops"] = nested
        # body sites
        bs = []
        if body is not None:
            for x in walk(body):
                k = self.key(x)
                if k in self.site_of_node and self.site_of_node[k] != sid:
                    bs.append(self.site_of_node[k])
        if bs and outer:
            o["body_sites"] = sorted(set(bs), key=lambda s: int(s[1:]))
        # P3/F: clang-tidy modernize-loop-convert verdict for this loop
        if self.sem is not None and L.type == "for_statement":
            kw = self.loop_keyword(L)
            try:
                verdict = self.sem.loop_convert(self.path, kw.start_point[0] + 1, kw.start_point[1] + 1)
            except Exception:
                verdict = None
            if verdict is not None:
                o["x_loop_convert"] = dict(verdict, lvl=self.tlvl)
        self.cur_aliases = saved_aliases
        return o

    def stage_of_header(self, rng):
        return self.stage_of(rng) is not None or self.key(rng) in self.absorbed and self._raw_stage(rng) is not None

    def _raw_stage(self, n):
        k = self.key(n)
        saved = k in self.absorbed
        if saved:
            self.absorbed.discard(k)
        try:
            return self.stage_of(n)
        finally:
            if saved:
                self.absorbed.add(k)

    def build_header(self, rng, values, stages, sid):
        """Build the header chain (its nodes are absorbed, so temporarily un-absorb them)."""
        absorbed = [x for x in walk(rng) if self.key(x) in self.absorbed]
        for x in absorbed:
            self.absorbed.discard(self.key(x))
        try:
            return self.build(rng, values, stages, sid)
        finally:
            for x in absorbed:
                self.absorbed.add(self.key(x))

    def size_locals(self, f, L):
        """Locals initialised exactly with a size of a source and not reassigned before the loop: name -> node."""
        out = {}
        for d in f.decls:
            if d.kind != "local" or d.init is None or d.start > L.start_byte:
                continue
            s = self.size_call_of(strip_parens(d.init))
            if s is not None and not self.reassigned(d, L.end_byte):
                out[d.name] = s
        return out

    def size_derived_locals(self, f, L):
        """Locals whose initialiser contains a size of a source (rows = a.size() / cols): name -> source node."""
        out = {}
        for d in f.decls:
            if d.kind != "local" or d.init is None or d.start > L.start_byte:
                continue
            for x in walk(d.init):
                s = self.size_call_of(x)
                if s is not None:
                    out[d.name] = s
                    break
        return out

    def ivar_sources(self, L, li, nest_ivars):
        """For each ivar: the source nodes it indexes (subscripts in the loop and nested loops)."""
        out = {}
        init, cond, upd, body = li["init"], li["cond"], li["upd"], li["body"]
        for part in (cond, body):
            if part is None:
                continue
            for x in self.body_nodes(part, stop_loops=False):
                if x.type == "subscript_expression":
                    idx = self.subscript_index_node(x)
                    for nm in self.idents(idx) & set(li["names"]):
                        out.setdefault(nm, []).append(field(x, "argument"))
                elif x.type == "call_expression":
                    cp = self.call_parts(x)
                    if cp and cp["syntax"] == "method" and cp["name"] == "at" and cp["args"]:
                        for nm in self.idents(cp["args"][0]) & set(li["names"]):
                            out.setdefault(nm, []).append(cp["receiver"])
        return out

    def ivar_obj(self, nm, L, li, f, values, sources_by_ivar, nest_ivars, ctx):
        init_node = li["init_vals"].get(nm)
        decl = None
        if init_node is None:
            # declared before the loop: most recent initialisation or assignment before the loop
            init_node, decl = self.init_before(nm, L, f)
        # kind
        kind = "other"
        of_node = None
        itf = self.iter_form(init_node) if init_node is not None else None
        d = self.lookup(nm, L.start_byte + 1 if L.type != "for_statement" else (li["init"].end_byte if li["init"] is not None else L.start_byte), f) or decl
        srcs = sources_by_ivar.get(nm, [])
        derefd = self.is_dereferenced(nm, L)
        if itf is not None:
            kind = "iterator"
            of_node = itf[0]
        elif d is not None and d.is_pointer:
            kind = "pointer"
            of_node = None
        elif srcs:
            kind = "integer"
        elif derefd:
            kind = "iterator"
        elif init_node is not None and (strip_parens(init_node).type == "number_literal" or
                                        self.size_call_of(init_node) is not None):
            kind = "integer"
        elif init_node is not None and self.mentions(init_node, set(li["names"]) | nest_ivars):
            kind = "integer"
        # the source this ivar is normalised against
        bound_src = self.bound_source(nm, li["cond"], ctx)
        direct = self.direct_index_sources(nm, L, li)
        src_node = of_node or bound_src or (direct[0] if direct else None)
        if src_node is None and li["mids"] and any(nm in mp for mp in li["mids"].values()):
            src_node = self.midpoint_source(L, li) or self.sibling_init_source(L, li, f)
        if kind == "pointer":
            if init_node is not None:
                itp = self.iter_form(init_node)
                if itp is not None:
                    src_node = itp[0]
                else:
                    base = self.pointer_base(init_node, f, L)
                    if base is not None:
                        src_node = base
            elif d is not None and d.kind == "param":
                src_node = d.node and self._param_ident(d)
        o = {"name": nm, "kind": kind}
        if kind in ("iterator", "pointer") and src_node is not None:
            o["of"] = values.vid(src_node)
        post_dec = self.post_decrement_in_cond(nm, li["cond"])
        o["init"] = self.norm_init(init_node, src_node, values, li, nest_ivars, d, kind, post_dec)
        o["bound"] = self.norm_bound(nm, li["cond"], src_node, values, ctx, f, L, kind, post_dec)
        o["updates"] = self.updates_of(nm, L, li, ctx, post_dec)
        return o

    def pointer_offset(self, init_node, src_node, d, depth=0):
        """Offset of a pointer initialiser from its base (`p = base` 0, `base + 2` 2, `base + k` "var"), through
        casts and aliasing locals; None when the initialiser is not that base."""
        n = self.strip_cast(init_node)
        if n is None or depth > 3:
            return None
        if self.key(n) == self.key(strip_parens(src_node)) or self.squash(n) == self.squash(strip_parens(src_node)):
            return 0
        if n.type == "binary_expression" and self.t(field(n, "operator")) in ("+", "-"):
            b = self.pointer_offset(field(n, "left"), src_node, d, depth + 1)
            if b is None:
                return None
            r = strip_parens(field(n, "right"))
            k = _int(self.t(r)) if r is not None and r.type == "number_literal" else None
            if k is None or b == "var":
                return "var"
            return b + (k if self.t(field(n, "operator")) == "+" else -k)
        if n.type == "identifier":
            dd = self.lookup(self.t(n), n.start_byte, self.func_at(n))
            if dd is not None and dd.kind == "local" and dd.init is not None:
                return self.pointer_offset(dd.init, src_node, dd, depth + 1)
        return None

    def pointer_base(self, init_node, f, L, depth=0):
        """F-ALIAS: the storage a pointer cursor starts in, through casts (`(const uint8_t*) this->p`), offsets
        (`argnames + num_pos_args`) and locals that alias another pointer and are not reassigned
        (`first_kw_arg = argnames + k; name = first_kw_arg`)."""
        n = self.strip_cast(init_node)
        if n is None or depth > 3:
            return None
        if n.type == "binary_expression" and self.t(field(n, "operator")) in ("+", "-"):
            return self.pointer_base(field(n, "left"), f, L, depth + 1)
        if n.type == "pointer_expression" and self.t(n).startswith("&"):
            inner = strip_parens(field(n, "argument"))
            if inner is not None and inner.type == "subscript_expression":
                return strip_parens(field(inner, "argument"))
            return None
        if n.type == "identifier":
            d = self.lookup(self.t(n), n.start_byte, f)
            if d is not None and d.kind == "local" and d.is_pointer and d.init is not None and \
                    not self.reassigned(d, L.start_byte):
                b = self.pointer_base(d.init, f, L, depth + 1)
                if b is not None:
                    return b
            return n
        if n.type == "field_expression":
            return n
        return None

    def direct_index_sources(self, nm, L, li):
        """Sources indexed by `nm + c` alone (coefficient 1, no other term)."""
        out = []
        for part in (li["cond"], li["body"]):
            for x in self.body_nodes(part, stop_loops=False) if part is not None else []:
                if x.type == "subscript_expression":
                    terms, const, other = self.linear(self.subscript_index_node(x), {nm})
                    if not other and terms == {nm: 1}:
                        out.append(field(x, "argument"))
        return out

    def midpoint_source(self, L, li):
        for x in self.body_nodes(li["body"], stop_loops=False) if li["body"] is not None else []:
            if x.type == "subscript_expression":
                idx = strip_parens(self.subscript_index_node(x))
                if idx is not None and idx.type == "identifier" and self.t(idx) in li["mids"]:
                    return field(x, "argument")
        return None

    def sibling_init_source(self, L, li, f):
        for nm in li["names"]:
            node, _ = self.init_before(nm, L, f)
            if node is None:
                node = li["init_vals"].get(nm)
            s = self.size_call_of(node) if node is not None else None
            if s is not None:
                return s
        return None

    def _param_ident(self, d):
        return self.find_ident(d.node, d.name)

    def find_ident(self, node, name):
        for x in walk(node):
            if x.type == "identifier" and self.t(x) == name:
                return x
        return None

    def init_before(self, nm, L, f):
        best_node, best_pos, decl = None, -1, None
        for d in f.decls:
            if d.name == nm and d.start < L.start_byte and d.start <= L.start_byte <= (d.scope_end or 0):
                if d.start > best_pos:
                    best_pos, best_node, decl = d.start, d.init, d
                    if d.kind == "param":
                        best_node = None
        if f.body is not None:
            for x in walk(f.body):
                if x.start_byte >= L.start_byte:
                    continue
                if x.type == "assignment_expression" and self.t(field(x, "operator")) == "=":
                    left = strip_parens(field(x, "left"))
                    if left is not None and left.type == "identifier" and self.t(left) == nm and x.start_byte > best_pos:
                        # only assignments not inside an earlier loop body at a deeper level
                        best_pos, best_node = x.start_byte, field(x, "right")
        return best_node, decl

    def is_dereferenced(self, nm, L):
        for x in walk(L):
            if x.type == "pointer_expression" and self.t(x).startswith("*"):
                a = strip_parens(field(x, "argument"))
                if a is not None and nm in self.idents(a):
                    return True
            if x.type == "field_expression" and "->" in self.t(x):
                a = strip_parens(field(x, "argument"))
                if a is not None and a.type == "identifier" and self.t(a) == nm:
                    return True
        return False

    def post_decrement_in_cond(self, nm, cond):
        """`i-- > 0` style: the condition decrements the variable before the body runs."""
        if cond is None:
            return False
        for x in walk(cond):
            if x.type == "update_expression":
                a = strip_parens(field(x, "argument"))
                if a is not None and self.t(a) == nm and self.t(x).endswith("--"):
                    return True
        return False

    def bound_source(self, nm, cond, ctx):
        for conj in self.conjuncts(cond):
            if conj.type != "binary_expression" or self.t(field(conj, "operator")) not in COMPARE_OPS:
                continue
            l, r = field(conj, "left"), field(conj, "right")
            for side in (l, r):
                s = self.size_call_of(side) or self.end_call_of(side)
                if s is not None and (nm in self.idents(l) or nm in self.idents(r)):
                    return s
                ss = strip_parens(side)
                if ss is not None and ss.type == "identifier" and self.t(ss) in ctx.get("size_locals", {}) and \
                        (nm in self.idents(l) or nm in self.idents(r)):
                    return ctx["size_locals"][self.t(ss)]
        return None

    def conjuncts(self, cond):
        cond = strip_parens(cond)
        if cond is None:
            return []
        if cond.type == "binary_expression" and self.t(field(cond, "operator")) == "&&":
            return self.conjuncts(field(cond, "left")) + self.conjuncts(field(cond, "right"))
        if cond.type == "declaration":
            return []
        return [cond]

    def pos_of(self, e, values, nest_ivars, d=None, kind=None):
        """Normalise a position expression: dict(kind, of?, offset, ivar?, ...)."""
        e = strip_parens(e)
        if e is None:
            return {"kind": "var"}
        if e.type == "number_literal" and _int(self.t(e)) is not None:
            return {"kind": "const", "value": _int(self.t(e))}
        s = self.size_call_of(e)
        if s is not None:
            return {"kind": "end", "of": values.vid(s), "offset": 0}
        itf = self.iter_form(e)
        if itf is not None:
            off = 0
            if itf[2] is not None:
                if itf[2].get("k") == "literal":
                    off = itf[2]["value"] * (1 if itf[2]["sign"] == "+" else -1)
                else:
                    return {"kind": "var"}
            pos = itf[1]
            if pos == "begin" or pos == "data":
                return {"kind": "start", "of": values.vid(itf[0]), "offset": off}
            if pos == "end":
                return {"kind": "end", "of": values.vid(itf[0]), "offset": off}
            if pos == "rbegin":
                return {"kind": "end", "of": values.vid(itf[0]), "offset": -1 - off}
            if pos == "rend":
                return {"kind": "start", "of": values.vid(itf[0]), "offset": -1 - off}
        if e.type == "binary_expression" and self.t(field(e, "operator")) in ("+", "-"):
            r = strip_parens(field(e, "right"))
            if r is not None and r.type == "number_literal" and _int(self.t(r)) is not None:
                base = self.pos_of(field(e, "left"), values, nest_ivars)
                k = _int(self.t(r)) * (1 if self.t(field(e, "operator")) == "+" else -1)
                if base["kind"] in ("end", "start", "ivar"):
                    base = dict(base)
                    base["offset"] = base.get("offset", 0) + k
                    return base
                if base["kind"] == "const":
                    return {"kind": "const", "value": base["value"] + k}
            return {"kind": "var"}
        if e.type == "identifier":
            nm = self.t(e)
            if nm in nest_ivars:
                return {"kind": "ivar", "ivar": nm, "offset": 0}
            fn = self.func_at(e)
            dd = self.lookup(nm, e.start_byte, fn) if fn is not None else None
            if dd is not None and dd.kind == "param" and dd.is_pointer:
                return {"kind": "param"}
            if dd is not None and dd.init is not None:
                s2 = self.size_call_of(strip_parens(dd.init))
                if s2 is not None and not self.reassigned(dd, e.start_byte):
                    return {"kind": "end", "of": values.vid(s2), "offset": 0, "_via_local": nm}
            return {"kind": "var", "name": nm}
        return {"kind": "var"}

    def norm_init(self, init_node, src_node, values, li, nest_ivars, d, kind, post_dec):
        if init_node is None:
            if d is not None and d.kind == "param":
                return {"kind": "param"}
            return {"kind": "var"}
        if kind == "pointer" and src_node is not None:
            off = self.pointer_offset(init_node, src_node, d)
            if off is not None:
                return {"kind": "start", "of": values.vid(src_node), "offset": off} if isinstance(off, int) else \
                    {"kind": "var"}
        p = self.pos_of(init_node, values, nest_ivars, d, kind)
        if p["kind"] == "const" and src_node is not None:
            p = {"kind": "start", "of": values.vid(src_node), "offset": p["value"]}
        p.pop("_via_local", None)
        if p["kind"] == "var":
            p.pop("name", None)
        return p

    def norm_bound(self, nm, cond, src_node, values, ctx, f, L, kind, post_dec):
        conj = self.conjuncts(cond)
        derived = self.size_derived_locals(f, L)
        for c in conj:
            c = strip_parens(c)
            # sentinel: while (*p), while (*p != '\0'), while (p[i])
            if c.type == "pointer_expression" and self.t(c).startswith("*") and nm in self.idents(c):
                return {"kind": "sentinel", "of": values.vid(src_node) if src_node is not None else values.vid(field(c, "argument"))}
            if c.type != "binary_expression":
                continue
            op = self.t(field(c, "operator"))
            if op not in COMPARE_OPS:
                continue
            l, r = strip_parens(field(c, "left")), strip_parens(field(c, "right"))
            lin_l = nm in self.idents(l)
            lin_r = nm in self.idents(r)
            if lin_l == lin_r:
                continue
            nest_names = self._nest_names(L)
            if lin_r and (self.idents(l) & nest_names):
                continue
            if lin_r:
                l, r = r, l
                op = {"<": ">", "<=": ">=", ">": "<", ">=": "<=", "!=": "!=", "==": "=="}[op]
            if l.type == "pointer_expression" and op in ("!=",) and self.t(r) in ("'\\0'", "0", "nullptr"):
                return {"kind": "sentinel", "of": values.vid(src_node) if src_node is not None else values.vid(field(l, "argument"))}
            # left must be nm, nm +- k, or nm-- / nm++
            shift = 0
            ll = l
            if ll.type == "update_expression":
                ll = strip_parens(field(ll, "argument"))
            if ll.type == "binary_expression" and self.t(field(ll, "operator")) in ("+", "-"):
                rr = strip_parens(field(ll, "right"))
                if rr is not None and rr.type == "number_literal" and _int(self.t(rr)) is not None:
                    shift = _int(self.t(rr)) * (1 if self.t(field(ll, "operator")) == "+" else -1)
                    ll = strip_parens(field(ll, "left"))
            if ll is None or ll.type != "identifier" or self.t(ll) != nm:
                continue
            if op in ("==",):
                continue
            pos = self.pos_of(r, values, {x for x in ctx.get("_nest", set())} | self._nest_names(L))
            if op in ("<", "<=", "!="):
                extra = 1 if op == "<=" else 0
                if pos["kind"] == "end":
                    b = {"kind": "end", "of": pos["of"], "offset": pos.get("offset", 0) - shift + extra}
                    if pos.get("_via_local"):
                        b["via_local"] = pos["_via_local"]
                    return b
                if pos["kind"] == "ivar":
                    return {"kind": "ivar", "ivar": pos["ivar"], "offset": pos.get("offset", 0) - shift + extra}
                if pos["kind"] == "const":
                    return {"kind": "const", "value": pos["value"] - shift + extra}
                if pos["kind"] == "start":
                    return {"kind": "start", "of": pos["of"], "offset": pos.get("offset", 0), "inclusive": op != "!="}
                if pos["kind"] == "var":
                    b = {"kind": "var"}
                    nmv = pos.get("name")
                    if nmv:
                        b["name"] = nmv
                        if nmv in derived:
                            b["from_size_of"] = values.vid(derived[nmv])
                    return b
                return {"kind": "var"}
            # decreasing: i > 0, i >= 0, i-- > 0 (written as the lowest value the body sees, inclusive)
            inclusive = op == ">="
            adj = (1 if op == ">" else 0) - (1 if post_dec else 0)
            if pos["kind"] == "const":
                lim = pos["value"] - shift + adj
                if src_node is not None:
                    return {"kind": "start", "of": values.vid(src_node), "offset": lim, "inclusive": True}
                return {"kind": "const", "value": lim}
            if pos["kind"] == "ivar":
                return {"kind": "ivar", "ivar": pos["ivar"], "offset": pos.get("offset", 0) - shift}
            if pos["kind"] in ("start", "end"):
                return {"kind": pos["kind"], "of": pos["of"], "offset": pos.get("offset", 0), "inclusive": inclusive}
            b = {"kind": "var"}
            if pos.get("name"):
                b["name"] = pos["name"]
            return b
        return {"kind": "none"}

    def _nest_names(self, L):
        info = None
        for k, v in self.loop_infos.items():
            if any(self.key(x) == self.key(L) for x in v["nest"]):
                info = v
                break
        return info["all_ivars"] if info else set()

    def updates_of(self, nm, L, li, ctx, post_dec):
        ups = []
        upd, body = li["upd"], li["body"]
        if post_dec:
            ups.append({"delta": -1})
        for part, cond_flag in ((upd, False), (body, True)):
            if part is None:
                continue
            for x in self.body_nodes(part):
                u = None
                if x.type == "update_expression":
                    a = strip_parens(field(x, "argument"))
                    if a is not None and a.type == "identifier" and self.t(a) == nm:
                        u = {"delta": 1 if "++" in self.t(x) else -1}
                elif x.type == "assignment_expression":
                    left = strip_parens(field(x, "left"))
                    if left is not None and left.type == "identifier" and self.t(left) == nm:
                        op = self.t(field(x, "operator"))
                        r = strip_parens(field(x, "right"))
                        if op in ("+=", "-="):
                            k = _int(self.t(r)) if r is not None and r.type == "number_literal" else None
                            u = {"delta": (k if op == "+=" else -k) if k is not None else "var"}
                            if k is None and r is not None and self.reads_elements(r):
                                u = {"delta": "data"}
                        elif op == "=":
                            u = self.assign_update(nm, r, ctx)
                        else:
                            u = {"delta": "data"}
                elif x.type == "call_expression":
                    cp = self.call_parts(x)
                    if cp and cp["syntax"] == "call" and cp["name"] == "advance" and cp["args"] and \
                            self.t(strip_parens(cp["args"][0])) == nm:
                        k = cp["args"][1] if len(cp["args"]) > 1 else None
                        kv = _int(self.t(k)) if k is not None and k.type == "number_literal" else None
                        u = {"delta": kv if kv is not None else "var"}
                if u is not None:
                    if cond_flag and self.is_conditional(x, L):
                        u["conditional"] = True
                    ups.append(u)
        return ups

    def assign_update(self, nm, r, ctx):
        if r is None:
            return {"delta": "data"}
        mids = ctx.get("midpoints", {})
        if r.type == "identifier" and self.t(r) in mids:
            return {"delta": "midpoint"}
        if r.type == "binary_expression":
            lt = strip_parens(field(r, "left"))
            rt = strip_parens(field(r, "right"))
            if lt is not None and lt.type == "identifier" and self.t(lt) in mids and rt is not None and rt.type == "number_literal":
                return {"delta": "midpoint"}
            if lt is not None and lt.type == "identifier" and self.t(lt) == nm and rt is not None and rt.type == "number_literal":
                k = _int(self.t(rt))
                if k is not None:
                    return {"delta": k if self.t(field(r, "operator")) == "+" else -k}
        if self.midpoint_of(r, {nm} | set(mids)):
            return {"delta": "midpoint"}
        cp = self.call_parts(r)
        if cp is not None:
            if cp["name"] in ("next",) and cp["args"] and self.t(strip_parens(cp["args"][0])) == nm:
                return {"delta": 1}
            return {"delta": "call", "_call_node": self.key(r)}
        rr = self.strip_cast(r)
        if rr is not None and rr.type == "field_expression":
            a = strip_parens(field(rr, "argument"))
            if a is not None and a.type == "identifier" and self.t(a) == nm:
                # F-PTRCHASE: `p = p->next` moves one link along the structure: a step, not a jump
                return {"delta": 1, "x_step": "link", "x_field": self.t(field(rr, "field"))}
        return {"delta": "data"}

    def reads_elements(self, n):
        for x in walk(n):
            if x.type == "subscript_expression" or (x.type == "pointer_expression" and self.t(x).startswith("*")):
                return True
        return False

    def is_conditional(self, x, stop):
        p = x.parent
        while p is not None and self.key(p) != self.key(stop):
            if p.type in ("if_statement", "conditional_expression", "switch_statement", "case_statement",
                          "else_clause"):
                return True
            if p.type == "binary_expression" and self.t(field(p, "operator")) in ("&&", "||"):
                return True
            p = p.parent
        return False

    def traversal_state(self, cond):
        """`getline(in, line)` / `in >> x` as the loop condition: (state variable, stream node)."""
        for c in self.conjuncts(cond):
            c = strip_parens(c)
            cp = self.call_parts(c)
            if cp and cp["name"] == "getline" and len(cp["args"]) >= 2:
                v = strip_parens(cp["args"][1])
                if v is not None and v.type == "identifier":
                    return (self.t(v), strip_parens(cp["args"][0]))
            if c is not None and c.type == "binary_expression" and self.t(field(c, "operator")) == ">>":
                left, right = strip_parens(field(c, "left")), strip_parens(field(c, "right"))
                while left is not None and left.type == "binary_expression" and self.t(field(left, "operator")) == ">>":
                    left = strip_parens(field(left, "left"))
                if left is not None and left.type == "identifier" and right is not None and right.type == "identifier":
                    return (self.t(right), left)
        return None

    def condition_reads(self, cond, li, nest_ivars, elem_names):
        out = []
        for c in self.conjuncts(cond):
            c = strip_parens(c)
            if c is None:
                continue
            ids = self.idents(c)
            if c.type == "binary_expression" and self.t(field(c, "operator")) in COMPARE_OPS and ids & set(li["names"]) and \
                    not self.reads_source_elements(c, li["names"]):
                continue
            if c.type == "pointer_expression" and ids & set(li["names"]):
                continue
            if c.type == "update_expression":
                continue
            if self.reads_source_elements(c, nest_ivars):
                out.append("element")
                continue
            cp = self.call_parts(c)
            if (cp and cp["name"] in ("getline", "next", "read", "fgets", "scanf", "fscanf", "readdir", "getc", "fgetc")) or \
                    (c.type == "binary_expression" and self.t(field(c, "operator")) == ">>"):
                out.append("traversal")
                continue
            if c.type == "binary_expression":
                inner = [self.call_parts(x) for x in (field(c, "left"), field(c, "right"))]
                if any(ip and ip["name"] in ("getline",) for ip in inner):
                    out.append("traversal")
                    continue
            out.append("other")
        return list(dict.fromkeys(out))

    def reads_source_elements(self, n, ivars):
        for x in walk(n):
            if x.type == "subscript_expression":
                idx = self.subscript_index_node(x)
                if idx is not None and self.mentions(idx, set(ivars)):
                    return True
            if x.type == "pointer_expression" and self.t(x).startswith("*"):
                a = field(x, "argument")
                if self.mentions(a, set(ivars)):
                    return True
        return False

    # ------------------------------------------------------------------ loop body: accesses
    def collect_accesses(self, part, L, li, info, values, accesses, ctx, elem_set, iterates, in_cond=False):
        nest_ivars = info["all_ivars"]
        own = set(li["names"]) | set(li["mids"])
        ivar_of = {}
        for k, li2 in info["ivars"].items():
            for nm in li2["names"]:
                ivar_of[nm] = li2
        for x in self.body_nodes(part):
            if x.type == "subscript_expression":
                idx = self.subscript_index_node(x)
                if idx is None or not self.mentions(idx, nest_ivars | set(ctx["midpoints"]) | (elem_set if not in_cond
                                                                                              else set())):
                    continue
                base = strip_parens(field(x, "argument"))
                # a row base m[i] of m[i][j]: attributed to the loop that owns i (handled when visiting the base)
                p = x.parent
                is_row_base = p is not None and p.type == "subscript_expression" and \
                    self.key(strip_parens(field(p, "argument"))) == self.key(x)
                ids = self.idents(idx) & nest_ivars
                cond_row = in_cond and p is not None and p.type == "field_expression"
                if (is_row_base or cond_row) and ids and not (ids & own):
                    continue   # attributed to the outer loop that owns the index
                mode, through = self.lvalue_mode_through(x)
                acc = {"value": values.vid(base), "index": self.index_form(idx, nest_ivars | (elem_set & self.idents(idx)),
                                                                          ctx),
                       "mode": mode, "syntax": "subscript", "anchor": self.anchor(self.subscript_bracket(x), "[")}
                if through:
                    acc["through"] = through
                if self.element_ref_kept(x):
                    acc["element_ref"] = "kept"
                accesses.append(acc)
            elif x.type == "pointer_expression" and self.t(x).startswith("*"):
                a = strip_parens(field(x, "argument"))
                ids = self.idents(a) & nest_ivars
                if not ids:
                    continue
                iv = sorted(ids)[0]
                of = self.ivar_of_value(iv, info, values, L)
                if of is None:
                    continue
                terms, const, other = self.linear(a, nest_ivars)
                index = {"terms": [{"ivar": k, "coef": v} for k, v in terms.items()], "const": const} if not other else {"unknown": True}
                acc = {"value": of, "index": index, "mode": self.lvalue_mode(x), "syntax": "deref",
                       "anchor": self.anchor(x, "*")}
                accesses.append(acc)
            elif x.type == "field_expression" and self.t(x)[len(self.t(field(x, "argument"))):].lstrip().startswith("->"):
                a = strip_parens(field(x, "argument"))
                if a is None or a.type != "identifier" or self.t(a) not in nest_ivars:
                    continue
                of = self.ivar_of_value(self.t(a), info, values, L)
                if of is None:
                    continue
                mode = self.lvalue_mode(x)
                accesses.append({"value": of, "index": {"terms": [{"ivar": self.t(a), "coef": 1}], "const": 0},
                                 "mode": mode, "syntax": "arrow"})
            elif x.type == "call_expression" and self.call_index_parts(x, nest_ivars) is not None:
                fn, args = self.call_index_parts(x, nest_ivars)
                forms = [self.index_form(a, nest_ivars, ctx) for a in args]
                if len(forms) == 1:
                    lin = forms[0]
                else:
                    # column-major linearisation (Eigen's default storage): first index unit stride, others "var"
                    terms, ok = [], True
                    for k, fm in enumerate(forms):
                        if "terms" not in fm:
                            ok = False
                            break
                        for t in fm["terms"]:
                            terms.append({"ivar": t["ivar"], "coef": t["coef"] if k == 0 else "var"})
                    lin = {"terms": terms, "const": forms[0].get("const", 0)} if ok else {"unknown": True}
                mode, through = self.lvalue_mode_through(x)
                acc = {"value": values.vid(fn), "index": lin, "mode": mode, "syntax": "call",
                       "anchor": self.anchor(fn), "x_call_index": True}
                if len(forms) > 1:
                    acc["subscripts"] = forms
                accesses.append(acc)
            elif x.type == "call_expression":
                cp = self.call_parts(x)
                if cp and cp["syntax"] == "method" and cp["name"] == "at" and cp["args"] and \
                        self.mentions(cp["args"][0], nest_ivars):
                    accesses.append({"value": values.vid(cp["receiver"]),
                                     "index": self.index_form(cp["args"][0], nest_ivars, ctx),
                                     "mode": self.lvalue_mode(x), "syntax": "call"})
                    self.absorbed.add(self.key(x))
            elif x.type == "identifier" and self.t(x) in elem_set and iterates is not None and not in_cond:
                mode = self.lvalue_mode(x)
                if mode != "read":
                    accesses.append({"value": iterates if not iterates.startswith("stage:") else iterates,
                                     "mode": mode, "syntax": "element"})
            elif x.type == "field_expression" and iterates is not None and not in_cond:
                a = strip_parens(field(x, "argument"))
                if a is not None and a.type == "identifier" and self.t(a) in elem_set:
                    mode = self.lvalue_mode(x)
                    if mode != "read":
                        accesses.append({"value": iterates, "mode": mode, "syntax": "element"})

    def outer_row_accesses(self, L, li, info, values, accesses, ctx):
        """Row bases m[i] of m[i][j] inside nested loops whose index belongs to this loop."""
        own = set(li["names"])
        seen = set()
        for N in self.nested_loops(L):
            for x in walk(N):
                if x.type != "subscript_expression":
                    continue
                p = x.parent
                if not (p is not None and p.type == "subscript_expression" and
                        self.key(strip_parens(field(p, "argument"))) == self.key(x)):
                    continue
                idx = self.subscript_index_node(x)
                ids = self.idents(idx) & info["all_ivars"]
                if not ids or not ids <= own:
                    continue
                k = self.squash(x)
                if k in seen:
                    continue
                seen.add(k)
                accesses.append({"value": values.vid(field(x, "argument")),
                                 "index": self.index_form(idx, info["all_ivars"], ctx), "mode": "read",
                                 "syntax": "subscript", "anchor": self.anchor(self.subscript_bracket(x), "[")})

    def ivar_of_value(self, iv, info, values, L):
        for k, li2 in info["ivars"].items():
            if iv in li2["names"]:
                init_node = li2["init_vals"].get(iv)
                if init_node is None:
                    init_node, d = self.init_before(iv, li2["loop"], info["func"])
                else:
                    d = None
                itf = self.iter_form(init_node) if init_node is not None else None
                if itf is not None:
                    return values.vid(itf[0])
                if init_node is not None:
                    base = self.pointer_base(init_node, info["func"], li2["loop"])
                    if base is not None:
                        return values.vid(base)
                dd = self.lookup(iv, li2["loop"].start_byte, info["func"])
                if dd is not None and dd.kind == "param":
                    ident = self._param_ident(dd)
                    if ident is not None:
                        return values.vid(ident)
                return None
        return None

    def element_ref_kept(self, x):
        p, child = self.up(x)
        if p is not None and p.type == "pointer_expression" and self.t(p).startswith("&"):
            gp, _ = self.up(p)
            if gp is not None and gp.type in ("argument_list", "return_statement", "init_declarator", "assignment_expression"):
                return True
        return False

    # ------------------------------------------------------------------ loop body: calls on sources
    def loop_sources(self, L, info, o):
        """Expressions (squashed text) that are sources of this loop nest."""
        srcs = set()
        for Lx in info["nest"]:
            li = info["ivars"][self.key(Lx)]
            for part in (li["cond"], li["body"]):
                if part is None:
                    continue
                for x in self.body_nodes(part, stop_loops=False):
                    if x.type == "subscript_expression":
                        idx = self.subscript_index_node(x)
                        if idx is not None and self.mentions(idx, info["all_ivars"]):
                            srcs.add(self.squash(field(x, "argument")))
            for nm in li["names"]:
                init_node = li["init_vals"].get(nm)
                if init_node is None:
                    init_node, _ = self.init_before(nm, Lx, info["func"])
                itf = self.iter_form(init_node) if init_node is not None else None
                if itf is not None:
                    srcs.add(self.squash(itf[0]))
            if Lx.type == "for_range_loop":
                rng = strip_parens(field(Lx, "right"))
                if rng is not None:
                    srcs.add(self.squash(rng))
                    st = self._raw_stage(rng)
                    cur = rng
                    while st is not None and st.get("receiver") is not None:
                        cur = strip_parens(st["receiver"])
                        st = self._raw_stage(cur)
                    srcs.add(self.squash(cur))
            # the size bound's source
            for c in self.conjuncts(li["cond"]):
                for x in walk(c):
                    s = self.size_call_of(x) or self.end_call_of(x)
                    if s is not None:
                        srcs.add(self.squash(s))
        return srcs

    def collect_calls(self, body, L, info, values, calls, accesses, ctx, elem_set, o):
        nest_ivars = info["all_ivars"]
        srcs = self.loop_sources(L, info, o)
        for x in self.body_nodes(body):
            if x.type != "call_expression":
                continue
            cp = self.call_parts(x)
            if cp is None:
                continue
            if cp["syntax"] == "method" and cp["name"] in MUTATING_METHODS:
                recv = strip_parens(cp["receiver"])
                from_elems = any(self.reads_loop_elements(a, nest_ivars, elem_set) for a in cp["args"])
                if self.is_loop_call(cp, srcs, nest_ivars | set(ctx["midpoints"]), elem_set, L):
                    c = {"value": values.vid(recv), "name": cp["name"], "spelled": cp["spelled"],
                         "args_from_elements": from_elems, "anchor": self.anchor(cp["name_node"]), "_node": self.key(x)}
                    if not from_elems and self.controlled_by_elements(x, L, nest_ivars, elem_set):
                        c["x_chosen_by_elements"] = True
                    pos = None
                    if cp["args"] and cp["name"] in ("insert", "erase", "emplace", "erase_after", "insert_after", "splice"):
                        a0 = strip_parens(cp["args"][0])
                        itf = self.iter_form(a0)
                        if a0 is not None and a0.type == "identifier" and self.t(a0) in nest_ivars:
                            pos = {"terms": [{"ivar": self.t(a0), "coef": 1}], "const": 0}
                        elif itf is not None and itf[1] == "begin":
                            off = itf[2]
                            if off is None:
                                pos = {"terms": [], "const": 0}
                            elif off.get("k") == "literal":
                                pos = {"terms": [], "const": off["value"] * (1 if off["sign"] == "+" else -1)}
                            else:
                                # v.begin() + i + 1: re-linearise the whole offset
                                expr = strip_parens(a0)
                                pos = self.offset_index(expr, nest_ivars, ctx)
                        elif itf is not None and itf[1] == "end":
                            pos = {"terms": [], "const": 0, "base": "end"}
                        elif a0 is not None and ".begin()" in self.t(a0):
                            pos = self.offset_index(a0, nest_ivars, ctx)
                    c["position"] = pos
                    if any(self.addr_of_element(a, elem_set, nest_ivars) for a in cp["args"]):
                        c["element_ref"] = "kept"
                    if self.is_conditional(x, L):
                        c["conditional"] = True
                    calls.append(c)
                    self.absorbed.add(self.key(x))
            elif cp["syntax"] == "call" and cp["name"] not in self.tab.candidate_names and len(cp["args"]) >= 2 and \
                    any(self.squash(strip_parens(a)) in srcs for a in cp["args"] if a is not None) and \
                    any(self.bare_ivar_use(a, nest_ivars) for a in cp["args"] if a is not None):
                # R-EXCL-8 (v2): `use_at(v, i)`: the index is handed to a callee together with the source it positions
                src_arg = next(a for a in cp["args"] if a is not None and self.squash(strip_parens(a)) in srcs)
                pos_arg = next(a for a in cp["args"] if a is not None and self.bare_ivar_use(a, nest_ivars))
                c = {"value": values.vid(strip_parens(src_arg)), "name": cp["name"], "spelled": cp["spelled"],
                     "args_from_elements": False, "anchor": self.anchor(cp["name_node"]),
                     "position": self.index_form(pos_arg, nest_ivars, ctx), "syntax": "call", "x_free_call": True}
                if self.is_conditional(x, L):
                    c["conditional"] = True
                calls.append(c)
            elif cp["syntax"] == "call" and cp["name"] in ("swap", "iter_swap") and cp["qualifier"] in ("std", None):
                if all(strip_parens(a) is not None and self.key(strip_parens(a)) in self.absorbed for a in cp["args"]) and \
                        cp["args"]:
                    for acc in accesses:
                        pass
                    self.absorbed.add(self.key(x))
                    for a in cp["args"]:
                        for acc in accesses:
                            if acc.get("anchor") and acc["anchor"]["line"] == strip_parens(a).start_point[0] + 1 and \
                                    acc["anchor"]["col"] == self.subscript_bracket(strip_parens(a)).start_point[1] + 1:
                                acc["mode"] = "readwrite"

    def offset_index(self, expr, ivars, ctx):
        """`v.begin() + i + 1` -> {terms: [{i, 1}], const: 1}."""
        terms, const = {}, 0

        def rec(e, sign):
            nonlocal const
            e = strip_parens(e)
            if e is None:
                return False
            itf_ok = False
            cp = self.call_parts(e)
            if cp and cp["syntax"] == "method" and cp["name"] in ("begin", "cbegin") and not cp["args"]:
                return True
            if e.type == "binary_expression" and self.t(field(e, "operator")) in ("+", "-"):
                s2 = 1 if self.t(field(e, "operator")) == "+" else -1
                return rec(field(e, "left"), sign) and rec(field(e, "right"), sign * s2)
            if e.type == "number_literal" and _int(self.t(e)) is not None:
                const += sign * _int(self.t(e))
                return True
            if e.type == "identifier" and self.t(e) in ivars:
                terms[self.t(e)] = terms.get(self.t(e), 0) + sign
                return True
            return False

        ok = rec(expr, 1)
        if not ok:
            return {"unknown": True}
        if not terms:
            return {"terms": [], "const": const}
        return {"terms": [{"ivar": k, "coef": v} for k, v in terms.items()], "const": const}

    def reads_loop_elements(self, n, ivars, elem_set):
        if n is None:
            return False
        for x in walk(n):
            if x.type == "identifier" and self.t(x) in elem_set:
                return True
            if x.type == "subscript_expression":
                idx = self.subscript_index_node(x)
                if idx is not None and self.mentions(idx, ivars):
                    return True
            if x.type == "pointer_expression" and self.t(x).startswith("*") and self.mentions(field(x, "argument"), ivars):
                return True
        return False

    def addr_of_element(self, a, elem_set, ivars):
        a = strip_parens(a)
        if a is not None and a.type == "pointer_expression" and self.t(a).startswith("&"):
            inner = strip_parens(field(a, "argument"))
            if inner is not None and (self.t(inner) in elem_set or
                                      (inner.type == "subscript_expression" and self.mentions(inner, ivars))):
                return True
        return False

    # ------------------------------------------------------------------ loop body: exits
    def collect_exits(self, body, L, info, exits, elem_set, accesses):
        nest_ivars = info["all_ivars"]
        for x in self.body_nodes(body, stop_loops=False):
            t = x.type
            kind = None
            if t == "break_statement":
                # a break inside a nested loop or switch exits that, not this loop
                ib = self.innermost_breakable(x)
                if ib is None or self.key(ib) != self.key(L):
                    continue
                kind = "break"
            elif t == "return_statement":
                kind = "return"
            elif t == "throw_statement":
                kind = "throw"
            elif t == "goto_statement":
                kind = "goto"
            elif t == "co_return_statement":
                kind = "return"
            if kind is None:
                continue
            e = {"kind": kind}
            conds = self.enclosing_conditions(x, L)
            deps = set()
            modified = self.modified_names(L, stop_loops=False)
            for c in conds:
                if self.reads_loop_elements(c, nest_ivars, elem_set):
                    deps.add("element")
                if self.bare_ivar_use(c, nest_ivars):
                    deps.add("ivar")
                if (self.idents(c) - nest_ivars - elem_set) & modified:
                    deps.add("other")
            e["depends"] = sorted(deps)
            e["conditional"] = bool(conds)
            if kind == "return":
                rv = x.named_children[0] if x.named_children else None
                rv = strip_parens(rv)
                if rv is None:
                    e["returns"] = "none"
                elif rv.type in ("number_literal", "true", "false", "nullptr", "string_literal", "char_literal"):
                    e["returns"] = "const"
                elif rv.type == "identifier" and self.t(rv) in elem_set:
                    e["returns"] = "element"
                elif rv.type == "identifier" and self.t(rv) in nest_ivars:
                    e["returns"] = "position"
                elif self.reads_loop_elements(rv, nest_ivars, elem_set) and rv.type in ("subscript_expression", "pointer_expression"):
                    e["returns"] = "element"
                else:
                    e["returns"] = "other"
            exits.append(e)

    def bare_ivar_use(self, n, ivars):
        """An induction variable read as a number (not only inside an index expression)."""
        for x in walk(n):
            if x.type == "identifier" and self.t(x) in ivars:
                p = x.parent
                inside = False
                while p is not None and self.key(p) != self.key(n):
                    if p.type == "subscript_argument_list" or (p.type == "pointer_expression" and self.t(p).startswith("*")):
                        inside = True
                        break
                    p = p.parent
                if not inside:
                    return True
        return False

    def innermost_breakable(self, x):
        p = x.parent
        while p is not None:
            if p.type in LOOP_TYPES or p.type == "switch_statement":
                return p
            p = p.parent
        return None

    def enclosing_conditions(self, x, stop):
        out = []
        p = x.parent
        child = x
        while p is not None and self.key(p) != self.key(stop):
            if p.type == "if_statement":
                c = field(p, "condition")
                if c is not None and not contains(c, x):
                    out.append(c)
            elif p.type in ("while_statement", "for_statement", "do_statement"):
                c = field(p, "condition")
                if c is not None:
                    out.append(c)
            elif p.type == "conditional_expression":
                out.append(field(p, "condition"))
            elif p.type == "case_statement" or p.type == "switch_statement":
                c = field(p, "condition")
                if c is not None:
                    out.append(c)
            child = p
            p = p.parent
        return out

    # ------------------------------------------------------------------ loop body: effects
    def collect_effects(self, body, L, info, values, effects, elem_set, enum_counter, f, calls):
        nest_ivars = info["all_ivars"]
        self._all_nest_ivars = nest_ivars
        call_nodes = set()
        for x in self.body_nodes(body):
            if x.type == "call_expression" and self.key(x) in self.absorbed:
                call_nodes.add(self.key(x))
        stmts = [x for x in self.body_nodes(body) if x.type in ("expression_statement", "declaration")]
        for st in stmts:
            cond = self.is_conditional(st, L)
            for e in self.effects_of_stmt(st, nest_ivars, elem_set, enum_counter, f, call_nodes, body):
                if cond:
                    e["conditional"] = True
                effects.append(e)
        # element references escaping through calls
        for c in calls:
            if c.get("element_ref") == "kept":
                effects.append({"kind": "element_ref_escapes", "how": "collected"})

    def effects_of_stmt(self, st, ivars, elem_set, enum_counter, f, call_nodes, body):
        out = []
        if st.type == "declaration":
            for d in st.children_by_field_name("declarator"):
                if d.type != "init_declarator":
                    continue
                nm = self.t(field(d, "declarator")).lstrip("*& ")
                if nm in ivars or nm in self._all_nest_ivars:
                    continue
                val = field(d, "value")
                out.append({"kind": "assign", "var": nm, "rhs": self.rhs_kind(val, ivars, elem_set, enum_counter, assign=True)})
            return out
        e = st.named_children[0] if st.named_children else None
        e = strip_parens(e)
        if e is None:
            return out
        if e.type == "assignment_expression":
            left = strip_parens(field(e, "left"))
            op = self.t(field(e, "operator"))
            right = field(e, "right")
            if left is not None and left.type == "identifier":
                nm = self.t(left)
                if nm in ivars or nm in elem_set:
                    return out
                vt = self.var_type(nm, left, f)
                if op in ASSIGN_OPS:
                    eff = {"kind": "update", "var": nm, "op": ASSIGN_OPS[op],
                           "rhs": self.rhs_kind(right, ivars, elem_set, enum_counter)}
                else:
                    r = strip_parens(right)
                    if r is not None and nm in self.idents(r):
                        opx = "other"
                        if r.type == "binary_expression":
                            bop = self.t(field(r, "operator"))
                            lt = strip_parens(field(r, "left"))
                            rt = strip_parens(field(r, "right"))
                            if lt is not None and lt.type == "identifier" and self.t(lt) == nm and nm not in self.idents(rt):
                                opx = bop
                                right = rt
                            elif rt is not None and rt.type == "identifier" and self.t(rt) == nm and \
                                    nm not in self.idents(lt) and bop in ("+", "*", "&", "|", "^", "&&", "||"):
                                opx = bop
                                right = lt
                        cp = self.call_parts(r)
                        if cp and cp["name"] in ("max", "min") and len(cp["args"]) == 2 and \
                                any(self.t(strip_parens(a)) == nm for a in cp["args"]):
                            opx = cp["name"]
                            right = [a for a in cp["args"] if self.t(strip_parens(a)) != nm][0]
                        eff = {"kind": "update", "var": nm, "op": opx,
                               "rhs": self.rhs_kind(right, ivars, elem_set, enum_counter)}
                    else:
                        eff = {"kind": "assign", "var": nm, "rhs": self.rhs_kind(right, ivars, elem_set, enum_counter, assign=True)}
                if vt is not None:
                    eff["var_type"] = vt[0]
                    eff["lvl"] = vt[1]
                out.append(eff)
                return out
            # writes into sources are accesses; other lvalues (fields, outer containers) -> other
            if left is not None and left.type in ("subscript_expression",) and self.key(left) in self.absorbed:
                return out
            if left is not None and left.type == "pointer_expression" and self.mentions(left, ivars):
                return out
            if left is not None and left.type == "field_expression":
                a = strip_parens(field(left, "argument"))
                if a is not None and (self.t(a) in elem_set or self.t(a) in ivars):
                    return out
            out.append({"kind": "other", "text": self.squash(e)[:120]})
            return out
        if e.type == "update_expression":
            a = strip_parens(field(e, "argument"))
            if a is not None and a.type == "identifier":
                nm = self.t(a)
                if nm in ivars or nm in elem_set:
                    return out
                eff = {"kind": "update", "var": nm, "op": "+" if "++" in self.t(e) else "-", "rhs": "const"}
                vt = self.var_type(nm, a, f)
                if vt is not None:
                    eff["var_type"] = vt[0]
                    eff["lvl"] = vt[1]
                out.append(eff)
            return out
        if e.type == "call_expression":
            if self.key(e) in call_nodes:
                return out
            cp = self.call_parts(e)
            if cp is None:
                return out
            sid = self.site_of_node.get(self.key(e))
            eff = {"kind": "call", "callee": cp["spelled"],
                   "args_from_elements": any(self.reads_loop_elements(a, ivars, elem_set) for a in cp["args"])}
            co = self.callee_obj(cp)
            eff["origin"] = co.get("origin", "unknown")
            out.append(eff)
            return out
        if e.type == "binary_expression" and self.t(field(e, "operator")) == "<<":
            out.append({"kind": "call", "callee": "operator<<", "origin": "std" if "std::" in self.t(e) else "unknown",
                        "args_from_elements": self.reads_loop_elements(e, ivars, elem_set)})
            return out
        out.append({"kind": "other", "text": self.squash(e)[:120]})
        return out

    def var_type(self, nm, node, f):
        if not self.p2 and self.sem is None:
            return None
        d = self.lookup(nm, node.start_byte, f)
        if d is None:
            return None
        if self.p2 and d.spelled and not d.is_auto:
            return (T.strip_cv_ref(self.canonical_declared(d.spelled)), "P2")
        if self.sem is not None:
            try:
                st = self.sem.decl_type(self.path, d.line, d.col)
            except Exception:
                st = None
            if st is not None:
                return (st["canonical"], self.tlvl)
        return None

    def rhs_kind(self, r, ivars, elem_set, enum_counter, assign=False):
        r = strip_parens(r)
        if r is None:
            return "other"
        if r.type in ("number_literal", "true", "false", "char_literal", "string_literal", "nullptr"):
            return "const"
        if r.type == "identifier":
            nm = self.t(r)
            if nm in elem_set:
                return "element"
            if nm in ivars or (enum_counter and nm == enum_counter):
                return "position" if assign else "index"
        if r.type == "subscript_expression":
            idx = self.subscript_index_node(r)
            if idx is not None and self.mentions(idx, ivars):
                return "element"
        if r.type == "pointer_expression" and self.t(r).startswith("*") and self.mentions(field(r, "argument"), ivars):
            return "element"
        reads_el = self.reads_loop_elements(r, ivars, elem_set)
        ids = self.idents(r)
        if enum_counter and enum_counter in ids:
            return "index"
        bare_ivar = False
        for x in walk(r):
            if x.type == "identifier" and self.t(x) in ivars:
                p = x.parent
                inside_index = False
                while p is not None and p != r:
                    if p.type in ("subscript_argument_list",):
                        inside_index = True
                        break
                    if p.type == "pointer_expression" and self.t(p).startswith("*"):
                        inside_index = True
                        break
                    p = p.parent
                if not inside_index:
                    bare_ivar = True
        if bare_ivar:
            return "index"
        if reads_el:
            if self.call_parts(r) is not None and not (r.type == "binary_expression"):
                return "other"
            return "elements"
        return "other"

    # ------------------------------------------------------------------ recursion
    def in_recursion_arg(self, n):
        """Accesses on the recursion parameter inside a recursive function belong to the recursion site."""
        f = self.func_at(n)
        if f is None or f.kind == "lambda":
            return False
        if not getattr(self, "_rec_funcs", None):
            self._rec_funcs = {}
        if f.id not in self._rec_funcs:
            self._rec_funcs[f.id] = self.recursion_calls(f)
        calls = self._rec_funcs[f.id]
        if not calls:
            return False
        params = {c["param"] for c in calls if c.get("param")}
        st = self.stage_of(n)
        if st is None:
            return False
        for c in calls:
            for a in children(field(c["node"], "arguments")):
                if self.key(strip_parens(a)) == self.key(n):
                    return True
        return False

    def recursion_calls(self, f):
        if f.body is None or f.kind == "lambda":
            return []
        pnames = [d.name for d in f.params]
        out = []
        for x in walk(f.body):
            if x.type != "call_expression":
                continue
            cp = self.call_parts(x)
            if cp is None or cp["syntax"] != "call" or cp["name"] != f.name:
                continue
            if len(cp["args"]) != len(f.params):
                continue
            deriv, param = None, None
            for a in cp["args"]:
                dv = self.derivation(a, pnames, f)
                if dv is not None:
                    deriv, param = dv
                    break
            if deriv is None:
                continue
            out.append({"node": x, "name_node": cp["name_node"], "derivation": deriv, "param": param})
        return out

    def derivation(self, a, pnames, f):
        r = self._derivation(a, pnames, f)
        if r is not None and "k" in r[0] and r[0]["k"] is None:
            return {"kind": "other"}, r[1]      # a non-integer literal offset (e.g. 1.0f)
        return r

    def _derivation(self, a, pnames, f):
        a = strip_parens(a)
        cp = self.call_parts(a)
        if cp is not None and cp["syntax"] == "method":
            recv = strip_parens(cp["receiver"])
            if recv is None or recv.type != "identifier" or self.t(recv) not in pnames:
                return None
            p = self.t(recv)
            args = cp["args"]
            nm = cp["name"]
            if nm == "subspan" and len(args) >= 1:
                k = strip_parens(args[0])
                if k.type == "number_literal":
                    return {"kind": "drop_front", "k": _int(self.t(k))}, p
                return {"kind": "split_second", "at": self.mid_kind(k, p, f)}, p
            if nm == "first" and args:
                k = strip_parens(args[0])
                if k.type == "binary_expression" and self.size_call_of(field(k, "left")) is not None:
                    r = strip_parens(field(k, "right"))
                    if r.type == "number_literal":
                        return {"kind": "drop_back", "k": _int(self.t(r))}, p
                return {"kind": "split_first", "at": self.mid_kind(k, p, f)}, p
            if nm == "last" and args:
                k = strip_parens(args[0])
                return {"kind": "split_second", "at": self.mid_kind(k, p, f)}, p
            if nm == "substr" and args:
                k = strip_parens(args[0])
                if k.type == "number_literal" and len(args) == 1:
                    return {"kind": "drop_front", "k": _int(self.t(k))}, p
                return {"kind": "other"}, p
        if a is not None and a.type == "binary_expression" and self.t(field(a, "operator")) in ("+", "-"):
            l = strip_parens(field(a, "left"))
            r = strip_parens(field(a, "right"))
            if l is not None and l.type == "identifier" and self.t(l) in pnames and r is not None and r.type == "number_literal":
                kind = "drop_front" if self.t(field(a, "operator")) == "+" else "drop_back"
                return {"kind": kind, "k": _int(self.t(r))}, self.t(l)
        return None

    def mid_kind(self, k, p, f):
        k = strip_parens(k)
        if k is None:
            return "var"
        if k.type == "identifier":
            for d in f.decls:
                if d.name == self.t(k) and d.init is not None:
                    txt = re.sub(r"\s+", "", self.t(d.init))
                    if re.match(rf"^{re.escape(p)}\.size\(\)/2$", txt) or re.match(rf"^\(?{re.escape(p)}\.size\(\)\)?>>1$", txt):
                        return "midpoint"
        txt = re.sub(r"\s+", "", self.t(k))
        if re.match(rf"^{re.escape(p)}\.size\(\)/2$", txt):
            return "midpoint"
        return "var"

    def emit_recursion(self, f, calls, rid):
        values = Values(self, f)
        first = min(calls, key=lambda c: c["name_node"].start_byte)
        pdecl = next((d for d in f.params if d.name == first["param"]), None)
        pident = self._param_ident(pdecl) if pdecl is not None else None
        rec = {"param": values.vid(pident) if pident is not None else values.vid(first["node"], first["param"]),
               "calls": [], "lvl": "P1"}
        for c in sorted(calls, key=lambda c: c["name_node"].start_byte):
            rec["calls"].append({"anchor": self.anchor(c["name_node"]), "derivation": c["derivation"], "copies": False})
        rec["base_case"] = self.base_case(f, first["param"])
        comb = self.combine_shape(calls)
        if comb:
            rec["combine"] = comb
        fact = {"fact": "site", "id": rid, "lvl": "P1", "anchor": self.anchor(first["name_node"]),
                "construct": "recursion", "function": self.function_obj(f), "values": values.items, "recursion": rec}
        stmt = first["node"]
        while stmt is not None and stmt.type not in ("return_statement", "expression_statement", "declaration",
                                                     "compound_statement"):
            stmt = stmt.parent
        if stmt is not None and stmt.type == "return_statement":
            fact["result"] = {"use": "returned", "lvl": "P1"}
        ctx = self.context_obj(first["node"], f)
        if ctx:
            fact["context"] = ctx
        self.facts.append(fact)

    def base_case(self, f, p):
        txt = re.sub(r"\s+", "", self.t(f.body))
        if re.search(rf"{re.escape(p)}\.empty\(\)", txt) or re.search(rf"{re.escape(p)}\.size\(\)==0", txt):
            return "empty"
        if re.search(rf"{re.escape(p)}\.size\(\)(==1|<=1|<2)", txt):
            return "size_le_1"
        return "other"

    def combine_shape(self, calls):
        n = calls[0]["node"]
        p, child = self.up(n)
        if p is not None and p.type == "binary_expression":
            return {"params": 2, "shape": {"kind": "binop", "op": self.t(field(p, "operator"))}}
        if p is not None and p.type == "argument_list" and p.parent is not None:
            cp = self.call_parts(p.parent)
            if cp and cp["name"] in ("max", "min", "plus"):
                return {"params": 2, "shape": {"kind": "binop", "op": cp["name"]}}
        return None

    # ------------------------------------------------------------------ macro bodies (R-CTX-MACRO body)
    def macro_body_facts(self):
        out = []
        for name, (params, node) in self.macros.items():
            if params is None:
                continue
            val = field(node, "value")
            if val is None:
                continue
            body_txt = self.t(val)
            if not re.search(r"\b(for|while|do)\b", body_txt) and \
                    not any(re.search(r"\b" + re.escape(n) + r"\s*\(", body_txt) for n in self.tab.op_names):
                continue
            data = bytearray(len(self.src.data))
            for i, b in enumerate(self.src.data):
                data[i] = b if b in (10,) else 32
            start, end = val.start_byte, val.end_byte
            seg = bytes(self.src.data[start:end]).replace(b"\\\n", b" \n").replace(b"\\\r\n", b"  \n")
            # strip a trailing comment of the body
            data[start:end] = seg
            header = b"void m(){"
            # the wrapper overwrites the (blanked) '#define NAME(...)' prefix, so body positions are preserved
            pos = node.start_byte
            if start - pos >= len(header):
                data[pos:pos + len(header)] = header
                data.extend(b"\n;}\n")
                sub = Extractor(self.path, bytes(data), self.level, None, macro_body=(name, params, node.start_point[0] + 1))
                sub.sem = None
                try:
                    facts = sub.run()
                except Exception as e:
                    self.errors.append(f"macro {name}: {e}")
                    continue
                for fct in facts:
                    fct["function"] = {"id": f"{self.path}:#define {name}", "name": name, "qualified": name,
                                       "kind": "macro", "macro_name": name, "lvl": "P1"}
                    fct["id"] = f"M{name}_{fct['id']}"
                    fct["lvl"] = "P1"
                    # relabel internal references
                    fct_str = None
                    for v in fct.get("values", []):
                        b = v.get("binding")
                        if b is not None:
                            if v["expr"] in params:
                                b["id"] = f"{self.path}:#define {name}#{v['expr']}"
                                b["decl"] = "param"
                    out.append(self._relabel(fct, name))
        return out

    def _relabel(self, fct, name):
        import json
        s = json.dumps(fct)
        s = re.sub(r'"(site|compared_with|in_loop_header)": "([LCR]\d+)"', lambda m: f'"{m.group(1)}": "M{name}_{m.group(2)}"', s)
        return json.loads(s)


def file_fact(relpath, data: bytes, included_by=None, is_submodule=False):
    """`file` fact (ir.md section 4): head comments are lexical (P0)."""
    tree = parse(data)
    comments = []
    stack = [tree.root_node]
    while stack:
        n = stack.pop()
        if n.start_point[0] >= 20:
            continue
        if n.type == "comment":
            comments.append((n.start_byte, data[n.start_byte:n.end_byte].decode("utf-8", "replace")))
            continue
        stack.extend(n.children)
    comments.sort()
    o = {"fact": "file", "path": relpath, "language": "cpp", "lvl": "P0", "head_comments": [c for _, c in comments],
         "is_submodule": bool(is_submodule), "included_by": sorted(set(included_by or [])), "sibling_templates": []}
    return o
