"""Julia syntax-tree front end (levels P1 and P2): site facts (analyzers/common/ir.md, IR 1).

One pass per file over the tree-sitter concrete syntax tree. Every fact carries the lowest level
whose information it needed: P1 for what the tree shows (constructs, names as spelled, argument
shapes, loop structure, local data flow), P2 for declared types of parameters, locals and fields
in the same file, imports, literal and constructor types, and the library return types of the
table. Facts of both levels go into one file; the engine deletes facts above its run level
(ir.md section 3), so a P1 run sees exactly what a P1 front end would see.

The front end reports observations only (ir.md section 1). Where the IR has no field for an
observation the codebook needs, the observation is an optional `x_` field listed in
analyzers/julia/ir-requests.md.
"""
import re

from . import cst
from .cst import named, child_of_type, callee_parts, call_args, macro_name, macro_args, strip_parens
from . import jtypes

FRONT_END = {"name": "julia-syntax", "version": "0.2.0"}

LOOP_TYPES = ("for_statement", "while_statement")
FUNC_TYPES = ("function_definition", "macro_definition", "arrow_function_expression", "do_clause")
MUTATORS = {"push!", "append!", "pushfirst!", "prepend!", "insert!", "deleteat!", "pop!", "popfirst!", "splice!",
            "resize!", "empty!", "popat!", "keepat!"}
POSITION_ARG = {"insert!": 1, "deleteat!": 1, "splice!": 1, "popat!": 1}
SIZE_FUNS = {"length", "lastindex", "size", "eachindex", "axes", "firstindex", "LinearIndices", "keys"}
CMP_OPS = {"<", ">", "<=", ">=", "≤", "≥"}
EQ_OPS = {"==", "!=", "===", "!==", "≠", "≢"}
PRED_FUNS = re.compile(r"^(is[a-z_]*|in|occursin|startswith|endswith|haskey|any|all|iszero|isone|isempty|isnothing|ismissing)$")
STRING_TYPES = {"string_literal", "prefixed_string_literal", "command_literal"}
LITERALS = {"integer_literal", "float_literal", "string_literal", "character_literal", "boolean_literal",
            "prefixed_string_literal"}
TEST_ATTRS = ("testset", "test", "test_throws", "test_broken", "test_skip", "benchmark", "btime", "benchmarkable", "belapsed")
KNOWN_FUNCTION_ARGS = {"iseven", "isodd", "isnothing", "ismissing", "identity", "abs", "abs2", "sqrt", "exp", "log", "string",
                       "first", "last", "length", "isempty", "sum", "prod", "maximum", "minimum", "max", "min", "iszero",
                       "isone", "isnan", "isfinite", "isinf", "isletter", "isdigit", "isspace", "uppercase", "lowercase",
                       "Int", "Float64", "Char", "String", "Symbol", "uppercasefirst", "strip", "parse", "round", "floor",
                       "ceil", "sign", "inv", "zero", "one", "typeof", "eltype", "collect", "sort", "reverse", "+", "-",
                       "*", "/", "&", "|", "xor", "!", "~", "vcat", "hcat", "push!", "tuple", "Ref", "Pair", "=>"}


STD_MODULES = {"Base", "Core", "Iterators", "Statistics", "LinearAlgebra", "SparseArrays", "Random", "Dates", "Printf",
               "Test", "DelimitedFiles", "Distributed", "Serialization", "Sockets", "SharedArrays", "Markdown",
               "InteractiveUtils", "Pkg", "TOML", "UUIDs", "Unicode", "Logging", "Libdl", "Mmap", "Profile", "REPL",
               "Base64", "CRC32c", "FileWatching", "Future", "LibGit2", "Downloads", "Tar", "ArgTools", "NetworkOptions",
               "SHA", "StyledStrings", "Meta", "Threads", "Broadcast", "Sys", "Filesystem", "GC", "Math", "Libc",
               "MathConstants", "Docs", "Experimental"}
# string operations and the position of their pattern operand (R-SCOPE-TEXT; FE-julia-pattern-arg)
PATTERN_FUNS = {"startswith": 1, "endswith": 1, "occursin": 0, "contains": 1, "findfirst": 0, "findlast": 0,
                "findnext": 0, "findprev": 0, "findall": 0, "split": 1, "rsplit": 1, "count": 0, "replace": 1,
                "strip": 1, "lstrip": 1, "rstrip": 1, "chopprefix": 1, "chopsuffix": 1, "eachsplit": 1}
CURRYING_FUNS = {"startswith", "endswith", "occursin", "contains", "isequal", "in", "isless"}
# macros of Base and the standard library (R-CTX-MACRO: not defined in the repository)
STD_MACROS = {"test", "test_throws", "test_broken", "test_skip", "testset", "test_logs", "test_warn", "test_nowarn",
              "inferred", "view", "views", "inbounds", "simd", "threads", "spawn", "async", "sync", "distributed",
              "assert", "show", "time", "elapsed", "allocated", "timed", "info", "warn", "error", "debug", "eval",
              "macroexpand", "generated", "inline", "noinline", "nospecialize", "specialize", "propagate_inbounds",
              "boundscheck", "fastmath", "polly", "static", "goto", "label", "__dir__", "__FILE__", "__LINE__",
              "__MODULE__", "doc", "enum", "kwdef", "r_str", "b_str", "s_str", "raw_str", "big_str", "cmd", "printf",
              "sprintf", "everywhere", "fetchfrom", "preserve", "ccall", "cfunction", "lock", "atomic", "invokelatest",
              "deprecate", "nloops", "nexprs", "ntuple", "ncall", "evalpoly", "code_warntype", "code_typed",
              "code_llvm", "code_native", "which", "edit", "less", "functionloc", "isdefined", "locals", "something",
              "coalesce", "allocations", "timev", "task", "ccallable", "constprop", "assume_effects", "invoke", "dot"}
# operations whose sequence parameters accept only sequences (R-STATUS-1.2(b)); qualified Iterators.* too
SEQ_ONLY_CALLS = {"push!", "append!", "pop!", "popfirst!", "pushfirst!", "insert!", "deleteat!", "splice!", "resize!",
                  "sort!", "sort", "sortperm", "reverse!", "unique!", "filter!", "map!", "cumsum!", "accumulate!",
                  "enumerate", "zip", "eachindex", "firstindex", "lastindex", "permute!", "circshift!", "empty!",
                  "keepat!", "popat!", "prepend!", "partialsort", "partialsort!", "eachslice", "eachrow", "eachcol",
                  "view", "Iterators.reverse", "Iterators.filter", "Iterators.map", "Iterators.take", "Iterators.drop",
                  "Iterators.partition", "Iterators.flatten", "Iterators.product", "Iterators.cycle",
                  "Iterators.takewhile", "Iterators.dropwhile", "Iterators.enumerate", "Iterators.zip"}


def lv(obj, level):
    obj["lvl"] = level
    return obj


class Param:
    def __init__(self, name, annot, node, keyword=False, slurp=False):
        self.name, self.annot, self.node, self.keyword, self.slurp = name, annot, node, keyword, slurp


class Scope:
    def __init__(self, fa, node, kind, name, parent):
        self.fa, self.node, self.kind, self.name, self.parent = fa, node, kind, name, parent
        self.params = []
        self.where_vars = set()
        self.assigns = {}       # name -> [(byte, assignment node, rhs node or None, lhs node, typed annot or None)]
        self.loopvars = {}      # name -> [loop node]
        self.body = []
        line = fa.src.line(node) if node is not None else 0
        self.id = f"{fa.src.path}:{name}@{line}" if node is not None else f"{fa.src.path}:<toplevel>"
        if node is not None:
            used = fa.__dict__.setdefault("_scope_ids", set())
            if self.id in used:          # two definitions with the same name on one line: keep ids unique
                self.id = f"{self.id}:{fa.src.col(node)}"
            used.add(self.id)

    def param(self, name):
        for p in self.params:
            if p.name == name:
                return p
        return None


class Site:
    def __init__(self, fa, sid, node, construct, scope):
        self.fa, self.id, self.node, self.construct, self.scope = fa, sid, node, construct, scope
        self.values = []
        self.vids = {}
        self.fact = {"fact": "site", "id": sid, "lvl": "P0", "construct": construct}

    def vid_for(self, node, binding_node=None):
        fa = self.fa
        node = strip_parens(node)
        key = fa.value_key(node)
        if key in self.vids:
            return self.vids[key]
        vid = f"v{len(self.values)}"
        self.vids[key] = vid
        v = {"vid": vid, "expr": fa.src.text(node), "lvl": "P1"}
        self.values.append(v)
        fa.describe_value(self, v, node)
        return vid

    def add_value(self, expr, **kw):
        vid = f"v{len(self.values)}"
        v = {"vid": vid, "expr": expr, "lvl": "P1"}
        v.update(kw)
        self.values.append(v)
        return vid


class FileAnalysis:
    def __init__(self, path, data, table, file_no, submodule=False, included_by=()):
        self.src = cst.Source(path, data)
        self.table = table
        self.file_no = file_no
        self.submodule = submodule
        self.included_by = list(included_by)
        self.sites = []
        self.site_of_node = {}       # (start,end,type) -> Site (root candidates)
        self.scopes = {}             # node id -> Scope
        self.structs = {}            # name -> {"params": [...], "fields": {name: spelling}}
        self.abstracts = set()
        self.functions = {}          # name -> [node]
        self.globals = set()
        self.imports = []
        self.includes = []
        self.counter = 0
        self.suppressed = set()      # node keys that must not become separate sites (recursion parts)
        self.modules_here = set()    # modules defined in this file
        self.consts = {}             # const global name -> value node (Julia `const`, R-ACCESS `constant`)
        self.selected_imports = {}   # name -> module of `using M: name` / `import M: name`
        self.project_name = None     # the repository's package name (Project.toml), set by the repository runner
        self.stats = {"error_nodes": 0}

    # ------------------------------------------------------------------ utilities
    def value_key(self, n):
        """Values are listed once per site: one per variable, else one per spelling."""
        if n.type == "identifier":
            decl, sc, prm = self.resolve(self.t(n), n)
            if decl is not None:
                return ("b", sc.id, self.t(n))
        return ("e", re.sub(r"\s+", "", self.t(n)))

    def key(self, n):
        return (n.start_byte, n.end_byte, n.type)

    def t(self, n):
        return self.src.text(n)

    def new_id(self):
        self.counter += 1
        return f"j{self.file_no}-{self.counter}"

    # ------------------------------------------------------------------ pre-pass
    def prepass(self):
        root = self.src.root
        self.stats["error_nodes"] = len(self.src.error_nodes())
        for n in cst.walk(root):
            ty = n.type
            if ty == "struct_definition":
                th = child_of_type(n, "type_head")
                if th is None:
                    continue
                head = named(th)[0] if named(th) else None
                if head is not None and head.type == "binary_expression":
                    head = named(head)[0]
                name, params = None, []
                if head is not None:
                    if head.type == "identifier":
                        name = self.t(head)
                    elif head.type == "parametrized_type_expression":
                        name = self.t(named(head)[0])
                        params = [self.t(x) for x in named(named(head)[1])] if len(named(head)) > 1 else []
                fields, flines = {}, {}
                for c in named(n):
                    if c.type == "typed_expression":
                        nm = named(c)
                        if len(nm) >= 2 and nm[0].type == "identifier":
                            fields[self.t(nm[0])] = self.t(nm[-1])
                            flines[self.t(nm[0])] = self.src.line(c)
                    elif c.type == "identifier":
                        fields[self.t(c)] = None
                        flines[self.t(c)] = self.src.line(c)
                if name:
                    self.structs[name] = {"params": params, "fields": fields, "line": self.src.line(n), "lines": flines,
                                          "mutable": self.t(n).lstrip().startswith("mutable")}
            elif ty == "module_definition":
                nm2 = [c for c in named(n) if c.type == "identifier"]
                if nm2:
                    self.modules_here.add(self.t(nm2[0]))
            elif ty == "abstract_definition":
                th = child_of_type(n, "type_head")
                if th is not None and named(th):
                    h = named(th)[0]
                    if h.type == "binary_expression":
                        h = named(h)[0]
                    if h.type == "parametrized_type_expression":
                        h = named(h)[0]
                    self.abstracts.add(self.t(h))
            elif ty in ("using_statement", "import_statement"):
                for c in named(n):
                    if c.type == "selected_import":
                        self.imports.append(self.t(named(c)[0]))
                    else:
                        self.imports.append(self.t(c))
            elif ty == "call_expression":
                nm, sp, q, _ = callee_parts(self.src, n)
                if nm == "include":
                    pos, _, _ = call_args(self.src, n)
                    if pos and pos[0].type == "string_literal":
                        self.includes.append(self.t(pos[0]).strip('"'))
        # top-level definitions and globals
        for n in cst.walk(root):
            if n.type in ("function_definition", "macro_definition"):
                nm = self.def_name(n)
                if nm:
                    self.functions.setdefault(nm, []).append(n)
            elif n.type == "assignment" and self.is_short_def(n):
                nm = self.def_name(n)
                if nm:
                    self.functions.setdefault(nm, []).append(n)
        # IR 2 facts: own (unqualified, not imported-from-Base) definitions, const globals, struct methods
        self.own_defs = {}           # name -> line of the first unqualified definition that does not extend Base
        imported_names = set()
        for n in cst.walk(root):
            if n.type in ("using_statement", "import_statement"):
                for c in named(n):
                    if c.type == "selected_import":
                        mod = self.t(named(c)[0]) if named(c) else ""
                        for x in named(c)[1:]:
                            imported_names.add(self.t(x).split(".")[-1])
                            self.selected_imports.setdefault(self.t(x).split(".")[-1], mod)
        for nm, nodes in self.functions.items():
            for d in nodes:
                call, _ = self.signature_call(d)
                if call is None:
                    continue
                cn, sp, q, _ = callee_parts(self.src, call)
                if q is None and nm not in imported_names:
                    self.own_defs.setdefault(nm, self.src.line(d))
                    break
        self.struct_defines = {}
        for nm in ("iterate", "getindex"):
            for d in self.functions.get(nm, []):
                call, _ = self.signature_call(d)
                if call is None:
                    continue
                pos, kw, _ = call_args(self.src, call)
                if not pos:
                    continue
                p0 = self.param_of(pos[0], False)
                if p0 is None or not p0.annot:
                    continue
                h, _ = jtypes.head_params(p0.annot)
                h = h.split(".")[-1]
                if nm == "getindex" and len(pos) < 2:
                    continue
                self.struct_defines.setdefault(h, set()).add("iteration_protocol" if nm == "iterate" else "int_subscript")
        for n in self.toplevel_statements(root):
            a = n
            if a.type == "const_statement" and named(a):
                a = named(a)[0]
                if a.type == "assignment" and named(a) and named(a)[0].type == "identifier":
                    self.consts[self.t(named(a)[0])] = named(a)[-1]
            if a.type == "assignment" and not self.is_short_def(a):
                lhs = named(a)[0] if named(a) else None
                if lhs is not None and lhs.type == "identifier":
                    self.globals.add(self.t(lhs))
                elif lhs is not None and lhs.type == "typed_expression" and named(lhs)[0].type == "identifier":
                    self.globals.add(self.t(named(lhs)[0]))

    def toplevel_statements(self, root):
        out = []
        for c in named(root):
            if c.type == "module_definition":
                out.extend(self.toplevel_statements(c))
            else:
                out.append(c)
        return out

    def is_short_def(self, n):
        """`f(x) = ...`, `f(x)::T = ...`, `f(x) where T = ...` at assignment position."""
        if n.type != "assignment" or not named(n):
            return False
        lhs = named(n)[0]
        while lhs.type in ("typed_expression", "where_expression") and named(lhs):
            lhs = named(lhs)[0]
        if lhs.type != "call_expression":
            return False
        # `a[i](x) = ...` cannot happen; `f.g(x) = ` is a method definition too
        head = lhs.children[0] if lhs.children else None
        return head is not None and head.type in ("identifier", "field_expression", "operator", "parenthesized_expression")

    def signature_call(self, n):
        """The call_expression of a definition's signature, and the where-expression (or None)."""
        if n.type in ("function_definition", "macro_definition"):
            sig = child_of_type(n, "signature")
            if sig is None:
                return None, None
            c = named(sig)[0] if named(sig) else None
        elif n.type == "assignment":
            c = named(n)[0]
        else:
            return None, None
        where = None
        while c is not None and c.type in ("typed_expression", "where_expression"):
            if c.type == "where_expression":
                where = c
            c = named(c)[0] if named(c) else None
        if c is not None and c.type == "call_expression":
            return c, where
        if c is not None and c.type == "identifier":   # function f end
            return None, None
        return None, None

    def def_name(self, n):
        c, _ = self.signature_call(n)
        if c is None:
            return None
        nm, sp, q, _ = callee_parts(self.src, c)
        return nm

    # ------------------------------------------------------------------ scopes
    def build_scopes(self):
        top = Scope(self, None, "toplevel", "<toplevel>", None)
        top.body = [self.src.root]
        self.top = top
        self.scope_nodes = {}
        self._scope_walk(self.src.root, top)
        return top

    def _scope_walk(self, node, scope):
        for c in node.children:
            sc = scope
            if c.type in ("function_definition", "macro_definition") or (c.type == "assignment" and self.is_short_def(c)):
                sc = self.make_def_scope(c, scope)
            elif c.type in ("arrow_function_expression", "do_clause"):
                sc = self.make_lambda_scope(c, scope)
            self.record_bindings(c, sc)
            self._scope_walk(c, sc)

    def make_def_scope(self, n, parent):
        kind = "macro" if n.type == "macro_definition" else "function"
        name = self.def_name(n) or "<anon>"
        sc = Scope(self, n, kind, name, parent)
        call, where = self.signature_call(n)
        if where is not None:
            for x in named(where)[1:]:
                for v in cst.walk(x):
                    if v.type == "identifier" and (v.parent.type in ("curly_expression", "where_expression") or
                                                   (v.parent.type == "binary_expression" and v == named(v.parent)[0])):
                        sc.where_vars.add(self.t(v))
        if call is not None:
            pos, kw, _ = call_args(self.src, call)
            for a in pos:
                sc.params.append(self.param_of(a, False))
            for nm, a in kw:
                p = self.param_of(a.parent if a is not None and a.parent.type == "named_argument" else a, True)
                if p is not None:
                    p.name = p.name or nm
                    sc.params.append(p)
        sc.params = [p for p in sc.params if p is not None and p.name]
        self.scopes[self.key(n)] = sc
        return sc

    def param_of(self, a, keyword):
        if a is None:
            return None
        if a.type == "named_argument":
            nm = named(a)
            inner = nm[0] if nm else None
            p = self.param_of(inner, keyword) if inner is not None else None
            if p is not None:
                p.keyword = keyword
            return p
        if a.type == "identifier":
            return Param(self.t(a), None, a, keyword)
        if a.type == "typed_expression":
            nm = named(a)
            if len(nm) == 1:     # ::Type (anonymous)
                return Param("_", self.t(nm[0]), a, keyword)
            if nm and nm[0].type == "identifier":
                return Param(self.t(nm[0]), self.t(nm[-1]), a, keyword)
        if a.type in ("splat_expression",):
            nm = named(a)
            if nm:
                p = self.param_of(nm[0], keyword)
                if p:
                    p.slurp = True
                return p
        if a.type == "optional_argument" or a.type == "assignment":
            nm = named(a)
            return self.param_of(nm[0], keyword) if nm else None
        return None

    def make_lambda_scope(self, n, parent):
        sc = Scope(self, n, "lambda", f"#lambda", parent)
        sc.id = f"{self.src.path}:#lambda@{self.src.line(n)}:{self.src.col(n)}"
        self._scope_ids.add(sc.id)
        if n.type == "arrow_function_expression":
            p = n.children[0]
            ps = [p] if p.type in ("identifier", "typed_expression") else named(p) if p.type in ("tuple_expression", "argument_list", "parenthesized_expression") else []
        else:
            al = child_of_type(n, "argument_list")
            ps = named(al) if al is not None else []
        for a in ps:
            pp = self.param_of(a, False)
            if pp is not None:
                sc.params.append(pp)
            elif a.type == "tuple_expression":
                for b in named(a):
                    pp = self.param_of(b, False)
                    if pp:
                        sc.params.append(pp)
        self.scopes[self.key(n)] = sc
        return sc

    def record_bindings(self, n, scope):
        if n.type == "assignment" and not self.is_short_def(n):
            nm = named(n)
            if not nm:
                return
            lhs = nm[0]
            rhs = nm[-1] if len(nm) > 1 else None
            for name, annot in self.lhs_names(lhs):
                scope.assigns.setdefault(name, []).append((n.start_byte, n, rhs, lhs, annot))
        elif n.type == "compound_assignment_expression":
            nm = named(n)
            if nm and nm[0].type == "identifier":
                scope.assigns.setdefault(self.t(nm[0]), []).append((n.start_byte, n, None, nm[0], None))
        elif n.type == "for_binding":
            nm = named(n)
            if nm:
                for name, _ in self.lhs_names(nm[0]):
                    scope.loopvars.setdefault(name, []).append(n)

    def lhs_names(self, lhs):
        if lhs.type == "identifier":
            return [(self.t(lhs), None)]
        if lhs.type == "typed_expression":
            nm = named(lhs)
            if nm and nm[0].type == "identifier":
                return [(self.t(nm[0]), self.t(nm[-1]))]
        if lhs.type in ("open_tuple", "tuple_expression", "parenthesized_expression"):
            out = []
            for c in named(lhs):
                out.extend(self.lhs_names(c))
            return out
        return []

    def scope_of(self, n):
        p = n
        while p is not None:
            if p.type in FUNC_TYPES or (p.type == "assignment" and self.is_short_def(p)):
                sc = self.scopes.get(self.key(p))
                if sc is not None and not self.in_signature(n, p):
                    return sc
            p = p.parent
        return self.top

    def in_signature(self, n, defnode):
        if defnode.type in ("function_definition", "macro_definition"):
            sig = child_of_type(defnode, "signature")
            return sig is not None and sig.start_byte <= n.start_byte and n.end_byte <= sig.end_byte
        if defnode.type == "assignment":
            lhs = named(defnode)[0]
            return lhs.start_byte <= n.start_byte and n.end_byte <= lhs.end_byte
        if defnode.type == "arrow_function_expression":
            p = defnode.children[0]
            return p.start_byte <= n.start_byte and n.end_byte <= p.end_byte
        if defnode.type == "do_clause":
            al = child_of_type(defnode, "argument_list")
            return al is not None and al.start_byte <= n.start_byte and n.end_byte <= al.end_byte
        return False

    # ------------------------------------------------------------------ bindings
    def resolve(self, name, at, scope=None):
        """(decl, scope, param or None) for an identifier `name` used at node `at`."""
        scope = scope or self.scope_of(at)
        sc = scope
        # comprehension / generator variables
        p = at
        while p is not None and p is not (sc.node if sc else None):
            if p.type in ("comprehension_expression", "parenthesized_expression", "argument_list"):
                for fc in cst.children_of_type(p, "for_clause"):
                    for fb in cst.children_of_type(fc, "for_binding"):
                        nm = named(fb)
                        if nm and name in [x for x, _ in self.lhs_names(nm[0])]:
                            return "loop_var", sc, None
            p = p.parent
        while sc is not None:
            prm = sc.param(name)
            if prm is not None:
                return ("closure_param" if sc.kind == "lambda" else "param"), sc, prm
            if name in sc.loopvars:
                return "loop_var", sc, None
            if name in sc.assigns and sc.kind != "toplevel":
                return "local", sc, None
            if sc.kind == "toplevel" and (name in sc.assigns or name in self.globals):
                return "global", sc, None
            sc = sc.parent
        return None, None, None

    def binding_for(self, node, site_node):
        """IR binding object for an identifier (or the head identifier of a field/index chain)."""
        if node.type == "index_expression":
            # `m[i]` is not a variable: it is described by `derived` (ir.md 5.3)
            return None, None
        head = node
        while head.type in ("field_expression", "index_expression") and named(head):
            head = named(head)[0]
        if head.type != "identifier":
            return None, None
        name = self.t(head)
        decl, sc, prm = self.resolve(name, head)
        if decl is None:
            if name in ("end", "begin", "nothing", "missing", "true", "false") or name in self.functions or \
                    name in self.structs or name in jtypes.CONCRETE_HEADS or name in jtypes.ABSTRACT_HEADS:
                return None, None
            # a name with no declaration in this file (IR 2 section 16.2): the declaration is elsewhere
            # (another file of the package, a dependency or Base); P0-P2 read one file
            b = {"name": self.t(node) if node.type == "field_expression" else name, "declared_in": "other_file"}
            if head is not node and node.type == "field_expression":
                b["decl"] = "field"
            return b, None
        b = {"name": name, "id": f"{sc.id}#{name}", "decl": decl if head is node else decl}
        dline = self.decl_line(name, decl, sc, prm, head)
        b["declared_in"] = "same_file"
        if dline:
            b["decl_at"] = {"path": self.src.path, "line": dline}
        if head is not node and node.type == "field_expression":
            b["decl"] = "field"
            b["name"] = self.t(node)
            b["id"] = f"{sc.id}#{self.t(node)}"
            # the field's declaration: a struct of this file whose field list names it, else elsewhere
            fl = self.field_decl_line(node)
            if fl:
                b["decl_at"] = {"path": self.src.path, "line": fl}
            else:
                b["declared_in"] = "other_file"
                b.pop("decl_at", None)
        if decl in ("local", "global"):
            asg = [a for a in sc.assigns.get(name, []) if a[0] < site_node.start_byte]
            b["reassigned"] = len(asg) > 1
            if asg and head is node:
                init = self.init_of(asg[-1], site_node, name, sc)
                if init:
                    b["init"] = init
        elif decl == "param":
            later = [a for a in sc.assigns.get(name, []) if a[0] < site_node.start_byte]
            b["reassigned"] = bool(later)
        return b, (decl, sc, prm, name)

    def decl_line(self, name, decl, sc, prm, at):
        if prm is not None and prm.node is not None:
            return self.src.line(prm.node)
        if decl in ("local", "global") and sc is not None:
            asg = sc.assigns.get(name) or []
            if asg:
                return self.src.line(asg[0][1])
        if decl == "loop_var":
            it = self.loop_var_iterable(name, at)
            if it is not None:
                return self.src.line(it)
            if sc is not None and sc.loopvars.get(name):
                return self.src.line(sc.loopvars[name][0])
        return None

    def field_decl_line(self, node):
        """Line of the declaration of field `obj.f` when obj's declared type is a struct of this file."""
        nm = named(node)
        if len(nm) != 2 or nm[1].type != "identifier":
            return None
        fname = self.t(nm[1])
        for b in self.expr_type_facts(nm[0], 1):
            h, _ = jtypes.head_params(b.get("canonical", ""))
            st = self.structs.get(h)
            if st and fname in st["fields"]:
                return st.get("lines", {}).get(fname) or st.get("line")
        return None

    def value_uses(self, sc):
        """Uses of every variable of scope `sc` (cached): name -> [(byte, kind, anchor node, name)] for the kinds
        R-STATUS-1.2 accepts (IR 2 `sequence_uses`), plus the bytes of its assignments."""
        cache = self.__dict__.setdefault("_uses_cache", {})
        if sc.id in cache:
            return cache[sc.id]
        uses = {}
        root = sc.node if sc.node is not None else self.src.root
        for n in cst.walk(root):
            if n.type != "identifier":
                continue
            p = n.parent
            if p is None:
                continue
            kind, name_s = None, None
            if p.type == "for_binding" and len(named(p)) >= 2 and strip_parens(named(p)[-1]) == n:
                kind = "foreach"
            elif p.type == "argument_list" and p.parent is not None and p.parent.type == "call_expression":
                cn, sp, q, _ = callee_parts(self.src, p.parent)
                pos, kw, _ = call_args(self.src, p.parent)
                if any(x == n for x in pos) and (sp in SEQ_ONLY_CALLS or cn in SEQ_ONLY_CALLS and q in (None, "Base")):
                    kind, name_s = "seq_call", sp
            elif p.type == "index_expression" and named(p) and named(p)[0] == n and len(named(p)) > 1:
                items = named(named(p)[1])
                if items and all(self.is_int_index(x) for x in items):
                    kind = "int_subscript"
            if kind is None:
                continue
            if self.scope_of(n) is not sc:
                decl, dsc, _ = self.resolve(self.t(n), n)
                if dsc is not sc:
                    continue
            uses.setdefault(self.t(n), []).append((n.start_byte, kind, n, name_s))
        cache[sc.id] = uses
        return uses

    def is_int_index(self, x):
        """An index that is an integer position as written: an integer literal, `end`/`begin` arithmetic, or an
        induction variable of an integer range (R-STATUS-1.2(c)); keys and unknown expressions are not."""
        x = strip_parens(x)
        if x.type == "integer_literal":
            return True
        if x.type == "identifier":
            nm = self.t(x)
            if nm in ("end", "begin"):
                return True
            it = self.loop_var_iterable(nm, x)
            return it is not None and self.int_range_kind(it) is not None
        if x.type == "binary_expression":
            op, _ = cst.op_text(self.src, x)
            ops = [c for c in named(x) if c.type != "operator"]
            return op in ("+", "-", "*", "÷") and len(ops) == 2 and all(self.is_int_index(o) for o in ops)
        return False

    def sequence_uses(self, site, node, binding):
        """IR 2 `sequence_uses` of a variable value: its other uses in the enclosing function (same binding,
        no assignment in between) that R-STATUS-1.2 accepts."""
        name = binding.get("name")
        if not name or binding.get("decl") == "field" or "." in name:
            return []
        decl, sc, prm = self.resolve(name, node)
        if sc is None:
            return []
        fsc = self.scope_of(node)
        uses = self.value_uses(fsc).get(name, [])
        asg = sorted(a[0] for a in sc.assigns.get(name, []))
        lo, hi = site.node.start_byte, site.node.end_byte
        out = []
        for byte, kind, n, nm in uses:
            if lo <= byte < hi:
                continue
            a, b = sorted((byte, node.start_byte))
            if any(a < x < b for x in asg):
                continue
            u = {"kind": kind, "anchor": self.src.anchor(n), "lvl": "P1"}
            if nm:
                u["name"] = nm
            out.append(u)
            if len(out) >= 5:
                break
        return out

    def from_call(self, node):
        """IR 2 `value.from_call`: the value is a call result or a field of one."""
        c = node
        while c.type == "field_expression" and named(c):
            c = named(c)[0]
        if c.type != "call_expression":
            return None
        nm, sp, q, _ = callee_parts(self.src, c)
        if not nm:
            return None
        out = {"name": nm, "lvl": "P1"}
        if sp and sp != nm:
            out["qualified"] = sp
        org = self.callee_origin(nm, q)
        if org:
            out.update(org)
        return out

    def callee_origin(self, nm, q):
        """origin facts of a callee name: `repo` for an own definition in this file (P1), the module of an explicit
        import (P2: `repo` for the package's own modules, `std` for the standard library, else `third_party`),
        `std` for Base-qualified names."""
        if q is None and nm in self.own_defs:
            return {"origin": "repo"}
        root = (q or "").split(".")[0]
        if q and root in STD_MODULES:
            return {"origin": "std"}
        if q is None and nm in self.selected_imports:
            mod = self.selected_imports[nm]
            r = mod.lstrip(".").split(".")[0]
            if mod.startswith(".") or r in self.repo_modules():
                return {"origin": "repo", "x_via": "import", "x_lvl": "P2"}
            if r in STD_MODULES:
                return {"origin": "std", "x_via": "import", "x_lvl": "P2"}
            if self.project_name is not None:     # the repository's packages are known: another module is a dependency
                return {"origin": "third_party", "module": r, "x_via": "import", "x_lvl": "P2"}
            return None
        if q and root and root not in STD_MODULES:
            if root in self.repo_modules():
                return {"origin": "repo", "x_lvl": "P2"}
            imp = {i.lstrip(".").split(".")[0] for i in self.imports}
            if root in imp and self.project_name is not None:
                return {"origin": "third_party", "module": root, "x_lvl": "P2"}
        return None

    def repo_modules(self):
        names = set(self.modules_here)
        pn = self.project_name
        if isinstance(pn, str):
            names.add(pn)
        elif pn:
            names |= set(pn)
        return names

    def init_of(self, asg, site_node, name, sc):
        byte, anode, rhs, lhs, annot = asg
        if rhs is None or anode.type != "assignment":
            return None
        if lhs.type not in ("identifier", "typed_expression"):
            # tuple destructuring
            return {"kind": "other", "lvl": "P1"}
        r = strip_parens(rhs)
        out = {"lvl": "P1"}
        rsite = self.root_site_at(r)
        if rsite is not None:
            out.update(kind="site_result", site=rsite.id)
        elif r.type == "call_expression":
            nm, sp, q, _ = callee_parts(self.src, r)
            if nm in ("copy", "deepcopy"):
                out["kind"] = "copy"
            elif nm == "collect":
                out["kind"] = "collect"
            elif nm in ("Array", "Vector", "Matrix"):
                pos, _, _ = call_args(self.src, r)
                out["kind"] = "sized" if pos and self.t(pos[0]) in ("undef",) else "convert"
            elif nm in ("zeros", "ones", "fill", "similar", "trues", "falses", "Vector", "Array"):
                out["kind"] = "sized"
            else:
                out["kind"] = "call"
            ln = self.creation_length(r)
            if ln is not None:
                ln["invalidated_before"] = self.length_invalidations(ln.pop("_names"), name, byte, sc, site_node)
                if not ln["invalidated_before"]:
                    ln.pop("invalidated_before")
                out["length"] = ln
        elif r.type in ("vector_expression", "matrix_expression", "tuple_expression") or r.type in LITERALS:
            out["kind"] = "literal"
        elif r.type == "index_expression" and self.is_typed_literal(r):
            out["kind"] = "literal"
        else:
            out["kind"] = "other"
        # first use after the initialisation is this site?
        first = self.first_use_after(name, byte + 1, sc)
        if first is not None:
            out["first_use_is_this_site"] = site_node.start_byte <= first.start_byte < site_node.end_byte
        return out

    SIZED_CTORS = {"zeros": 1, "ones": 1, "trues": 0, "falses": 0, "fill": 1, "rand": 1, "randn": 1, "Vector": 1,
                   "Array": 1, "Matrix": 1, "BitVector": 1, "BitArray": 1}

    def guarded_access(self, s, stages):
        """`i <= length(a) ? a[i] : d`, `if i <= length(a) ... a[i]`, `i <= length(a) && a[i] > 0`: the id of the
        guarded subscript site of the same source by the same index, else None."""
        if len(stages) != 1 or stages[0].get("name") not in ("length", "lastindex", "size", "checkbounds") or \
                s.node.type != "call_expression":
            return None
        pos, _, _ = call_args(self.src, s.node)
        if not pos:
            return None
        src_t = self.t(strip_parens(pos[0]))
        cmp_ = s.node.parent
        while cmp_ is not None and cmp_.type == "parenthesized_expression":
            cmp_ = cmp_.parent
        if cmp_ is None or cmp_.type != "binary_expression" or cst.op_text(self.src, cmp_)[0] not in CMP_OPS:
            return None
        other = [strip_parens(x) for x in named(cmp_) if x.type != "operator" and strip_parens(x) != s.node]
        if len(other) != 1 or other[0].type != "identifier":
            return None
        idx = self.t(other[0])
        holder = cmp_.parent
        while holder is not None and holder.type == "parenthesized_expression":
            holder = holder.parent
        if holder is None:
            return None
        if holder.type == "ternary_expression" and named(holder) and strip_parens(named(holder)[0]) == cmp_:
            region = named(holder)[1:2]
        elif holder.type in ("if_statement", "elseif_clause"):
            region = [c for c in named(holder) if c != cmp_ and c.type not in ("else_clause", "elseif_clause")]
        elif holder.type == "binary_expression" and cst.op_text(self.src, holder)[0] == "&&":
            region = [x for x in named(holder) if x.type != "operator" and strip_parens(x) != cmp_]
        else:
            return None
        for r in region:
            for x in cst.walk(r):
                if x.type == "index_expression" and len(named(x)) > 1 and self.t(named(x)[0]) == src_t:
                    items = named(named(x)[1])
                    if len(items) == 1 and self.t(strip_parens(items[0])) == idx:
                        rs = self.root_site_at(x)
                        if rs is not None:
                            return rs.id
        return None

    def empty_tested(self, cond):
        """The container whose emptiness a loop condition tests (`!isempty(x)`, `length(x) > 0`, `length(x) != 0`,
        possibly as one operand of `&&`), or None."""
        if cond is None:
            return None
        c = strip_parens(cond)
        if c.type == "binary_expression":
            op, _ = cst.op_text(self.src, c)
            ops = [strip_parens(x) for x in named(c) if x.type != "operator"]
            if op == "&&":
                for o in ops:
                    r = self.empty_tested(o)
                    if r is not None:
                        return r
                return None
            if op in (">", "!=", "≠", ">=", "≥") and len(ops) == 2 and ops[1].type == "integer_literal" and \
                    self.t(ops[1]) == ("1" if op in (">=", "≥") else "0") and ops[0].type == "call_expression" and \
                    callee_parts(self.src, ops[0])[0] == "length":
                pos, _, _ = call_args(self.src, ops[0])
                return strip_parens(pos[0]) if pos else None
            return None
        if c.type == "unary_expression" and cst.op_text(self.src, c)[0] == "!" and named(c):
            inner = strip_parens(named(c)[-1])
            if inner.type == "call_expression" and callee_parts(self.src, inner)[0] == "isempty":
                pos, _, _ = call_args(self.src, inner)
                return strip_parens(pos[0]) if pos else None
        return None

    def creation_length(self, call):
        """IR 2 F2: the length operand(s) of a sized construction (`ones(Int, n)`, `zeros(m, n)`, `fill(x, n)`,
        `Vector{T}(undef, n)`), as written; None when the call is not one."""
        nm, sp, q, _ = callee_parts(self.src, call)
        f = call.children[0] if call.children else None
        head = nm
        if f is not None and f.type == "parametrized_type_expression" and named(f):
            head = self.t(named(f)[0])
        if head not in self.SIZED_CTORS:
            return None
        pos, kw, _ = call_args(self.src, call)
        dims = list(pos)
        if head in ("Vector", "Array", "Matrix", "BitVector", "BitArray"):
            if not dims or self.t(dims[0]) != "undef":
                return None
            dims = dims[1:]
        elif head == "fill":
            dims = dims[1:]
        else:
            # zeros/ones/rand(T, dims...) take an optional element type first
            if dims and (dims[0].type in ("identifier", "parametrized_type_expression", "field_expression") and
                         (self.t(dims[0])[:1].isupper() or self.t(dims[0]) in jtypes.CONCRETE_HEADS)):
                dims = dims[1:]
        if len(dims) == 1 and strip_parens(dims[0]).type == "tuple_expression":
            dims = named(strip_parens(dims[0]))
        if not dims:
            return None
        toks = [self.t(strip_parens(d))[:120] for d in dims]
        names = {self.t(x) for d in dims for x in cst.walk(d) if x.type == "identifier"}
        return {"tokens": toks[0] if len(toks) == 1 else " * ".join(f"({t})" for t in toks), "dims": toks,
                "declared": False, "lvl": "P1", "_names": names}

    def length_invalidations(self, names, src_name, byte, sc, site_node):
        """Loop sites before which a variable of the length operand is reassigned, or the source structurally
        mutated, after its creation (`binding.init.length.invalidated_before`)."""
        root = sc.node if sc.node is not None else self.src.root
        marks = []
        for x in cst.walk(root):
            if x.start_byte <= byte or x.start_byte >= site_node.start_byte:
                continue
            if x.type in ("assignment", "compound_assignment_expression") and named(x):
                if any(nm in names for nm, _ in self.lhs_names(named(x)[0])):
                    marks.append(x.start_byte)
            elif x.type == "call_expression":
                cn = callee_parts(self.src, x)[0]
                pos, _, _ = call_args(self.src, x)
                if cn in MUTATORS and cn not in ("empty!",) and pos and self.t(strip_parens(pos[0])) == src_name:
                    marks.append(x.start_byte)
        if not marks:
            return []
        first = min(marks)
        out = []
        for s2 in self.sites:
            if s2.construct == "loop" and first < s2.node.start_byte <= site_node.start_byte:
                out.append(s2.id)
        return out

    def first_use_after(self, name, byte, sc):
        root = sc.node if sc.node is not None else self.src.root
        best = None
        for n in cst.walk(root):
            if n.type == "identifier" and self.t(n) == name and n.start_byte >= byte:
                p = n.parent
                if p is not None and p.type == "assignment" and named(p) and named(p)[0] == n:
                    continue
                if best is None or n.start_byte < best.start_byte:
                    best = n
        return best

    def is_typed_literal(self, n):
        """`Int[]`, `Float64[1, 2]`, `Vector{Int}[]`: the object is a type name, not a variable."""
        nm = named(n)
        if not nm:
            return False
        obj = nm[0]
        if obj.type == "parametrized_type_expression":
            return True
        if obj.type == "identifier":
            name = self.t(obj)
            decl, _, _ = self.resolve(name, obj)
            if decl is not None:
                return False
            if name[:1].isupper() and (name in jtypes.CONCRETE_HEADS or name in jtypes.ABSTRACT_HEADS or
                                       name in self.structs or name in self.abstracts or
                                       name in ("Any", "Symbol", "Number", "Real")):
                return True
            # `CircuitGate[]`, `CartesianIndex[]` (FE-typed-empty-literal): an empty bracket after an unbound
            # CamelCase name is a typed empty array literal (Julia's naming convention: types are CamelCase,
            # global constants such as `CACHE[]` (a Ref) are all upper case and stay subscripts)
            vec = nm[1] if len(nm) > 1 else None
            if vec is not None and not named(vec) and self.is_camel_type_name(name):
                return True
        return False

    @staticmethod
    def is_camel_type_name(name):
        base = name.split(".")[-1]
        return bool(re.match(r"^[A-Z][A-Za-z0-9]*$", base)) and any(ch.islower() for ch in base)
        return False

    # ------------------------------------------------------------------ P2 type facts
    def type_fact(self, spelling, via, generic_param=None, lvl="P2"):
        can = jtypes.canonical(spelling)
        t = {"spelled": spelling, "canonical": can, "via": via, "lvl": lvl}
        el = jtypes.element(can)
        if el:
            t["element"] = el
        if generic_param:
            t["generic_param"] = generic_param
        # IR 2 section 16.2: where the type is defined, what a same-file type defines, tuple shape, extent
        h, ps = jtypes.head_params(can)
        hb = h.split(".")[-1] if h else h
        root = h.split(".")[0] if h and "." in h else None
        if hb in self.structs and (root is None or root in self.modules_here):
            t["origin"] = "repo"
            t["decl_at"] = {"path": self.src.path, "line": self.structs[hb].get("line", 1)}
            t["defines"] = sorted(self.struct_defines.get(hb, set()))
            if self.structs[hb].get("mutable"):
                t["x_mutable_struct"] = True
        elif hb in self.abstracts:
            t["origin"] = "repo"
        elif h in jtypes.CONCRETE_HEADS or h in jtypes.ABSTRACT_HEADS or (root in STD_MODULES):
            t["origin"] = "std"
        elif root is not None:
            imp = {i.lstrip(".").split(".")[0] for i in self.imports}
            if root in self.repo_modules():
                t["origin"] = "repo"
            elif root in imp and self.project_name is not None:
                t["origin"] = "third_party"
                t["module"] = root
        if el:
            eh = jtypes.head_params(jtypes.canonical(el))[0].split(".")[-1]
            if eh in self.structs and self.structs[eh].get("mutable"):
                t["element_is_reference"] = True      # elements are instances of a mutable struct (R-MUT)
        if hb in ("Tuple", "NTuple"):
            if hb == "NTuple" and len(ps) == 2 and ps[0].isdigit():
                t["tuple"] = {"elements": [ps[1]] * int(ps[0]), "vararg": False}
                t["extent"] = int(ps[0])
            elif hb == "Tuple" and ps and not any(p.startswith("Vararg") for p in ps):
                t["tuple"] = {"elements": ps, "vararg": False}
                t["extent"] = len(ps)
            else:
                t["tuple"] = {"elements": [], "vararg": True}
        elif hb in ("SVector", "MVector", "SizedVector") and ps and ps[0].isdigit():
            t["extent"] = int(ps[0])
        return t

    def param_type_facts(self, prm, sc):
        if prm.annot is None:
            # untyped argument: a generic definition (R-CTX-GENERIC); visible in the tree
            return [{"generic_param": prm.name, "lvl": "P1"}]
        cls = jtypes.classify(prm.annot, set(self.structs), self.abstracts, sc.where_vars)
        gp = prm.name if cls == "abstract" else None
        if prm.slurp:
            return [self.type_fact(f"Tuple{{Vararg{{{prm.annot}}}}}", "declaration", prm.name)]
        return [self.type_fact(prm.annot, "declaration", gp)]

    def expr_type_facts(self, n, depth=0):
        """P2 type facts of an expression from the same file: literals, constructors, library returns,
        declarations of the variables it names, struct field declarations."""
        if depth > 4 or n is None:
            return []
        n = strip_parens(n)
        ty = n.type
        if ty in LITERALS:
            lt = jtypes.literal_type(ty, self.t(n))
            return [self.type_fact(lt, "literal")] if lt else []
        if ty == "quote_expression" and named(n) and named(n)[0].type == "identifier":
            # `:ToLower`: a Symbol literal (FE-tuple-literal-type)
            return [self.type_fact("Symbol", "literal")]
        if ty == "identifier" and self.resolve(self.t(n), n)[0] is None and self.t(n) in self.table_section("globals"):
            # a Base global listed by the table (`ENV`, `LOAD_PATH`): its documented type (P2, tables)
            t = self.type_fact(self.table_section("globals")[self.t(n)], "library_return")
            t["origin"] = "std"
            return [t]
        if ty == "identifier" and self.resolve(self.t(n), n)[0] is None and \
                (self.t(n) in jtypes.CONCRETE_HEADS or self.t(n) in jtypes.ABSTRACT_HEADS or self.t(n) in self.structs):
            # an unbound type name used as a value (`(Float32, Float64)`): a DataType (FE-tuple-literal-type)
            return [self.type_fact("DataType", "literal")]
        if ty == "vector_expression":
            els = named(n)
            kinds = {e.type for e in els}
            if els and kinds <= {"integer_literal"}:
                return [self.type_fact("Vector{Int64}", "literal")]
            if els and kinds <= {"integer_literal", "float_literal"}:
                return [self.type_fact("Vector{Float64}", "literal")]
            if els and kinds <= {"string_literal"}:
                return [self.type_fact("Vector{String}", "literal")]
            t = self.type_fact("Vector{Any}", "literal")
            t.pop("element", None)
            return [t]
        if ty == "matrix_expression":
            t = self.type_fact("Matrix{Any}", "literal")
            t.pop("element", None)
            return [t]
        if ty == "tuple_expression":
            parts = []
            for e in named(n):
                ft = self.expr_type_facts(e, depth + 1)
                parts.append(ft[0].get("canonical") if ft else None)
            if parts and all(parts):
                if len(set(parts)) == 1:
                    return [self.type_fact(f"NTuple{{{len(parts)}, {parts[0]}}}", "literal")]
                return [self.type_fact("Tuple{" + ", ".join(parts) + "}", "literal")]
            return []
        if ty == "range_expression":
            parts = [c for c in named(n)]
            if all(p.type in ("integer_literal", "identifier", "call_expression", "binary_expression", "parenthesized_expression")
                   for p in parts) and not any(p.type == "float_literal" for p in parts):
                r = self.table.range_return("$step_range" if len(parts) == 3 else "$colon_range")
                if r:
                    return [self.type_fact(r["canonical"], "library_return")]
            return []
        if ty == "comprehension_expression":
            # one `for` clause with N comma-separated bindings builds an N-dimensional array
            # (`[f(i, j) for i in 1:I, j in 1:J]` is a Matrix; FE-comprehension-dims); several `for` clauses flatten
            fcs = cst.children_of_type(n, "for_clause")
            dims = len(cst.children_of_type(fcs[0], "for_binding")) if len(fcs) == 1 else 1
            t = self.type_fact("Vector{Any}" if dims <= 1 else ("Matrix{Any}" if dims == 2 else f"Array{{Any, {dims}}}"),
                               "literal")
            t.pop("element", None)
            return [t]
        if ty == "index_expression" and self.is_typed_literal(n):
            obj = named(n)[0]
            return [self.type_fact(f"Vector{{{self.t(obj)}}}", "constructor")]
        if ty == "index_expression" and len(named(n)) > 1 and not self.is_range_index(named(n)[1]) and len(named(named(n)[1])) == 1:
            # `m[i]` with a scalar index of a declared array: its element type (local inference, P2)
            for b in self.expr_type_facts(named(n)[0], depth + 1):
                el = jtypes.element(b.get("canonical", ""))
                h, _ = jtypes.head_params(b.get("canonical", ""))
                if el and h in ("Vector", "Matrix", "Array", "SubArray", "NTuple"):
                    return [self.type_fact(el, "inference")]
            return []
        if ty == "call_expression":
            nm, sp, q, _ = callee_parts(self.src, n)
            pos, kw, _ = call_args(self.src, n)
            f = n.children[0]
            if f.type == "parametrized_type_expression":
                head = self.t(named(f)[0])
                if head in ("Vector", "Matrix", "Array", "Dict", "Set", "Channel"):
                    return [self.type_fact(self.t(f), "constructor")]
            if nm in ("Dict", "Set") and not pos:
                return [self.type_fact(f"{nm}{{Any, Any}}" if nm == "Dict" else "Set{Any}", "constructor")]
            if nm in self.structs and sp == nm:
                return [self.type_fact(nm, "constructor")]
            if sp:
                r = self.table.library_return(sp, len(pos))
                if r:
                    can = r["canonical"]
                    if "$T" in can:
                        can = can.replace("$T", "Any")
                    return [self.type_fact(can, "library_return")]
            return []
        if ty == "identifier":
            name = self.t(n)
            decl, sc, prm = self.resolve(name, n)
            if prm is not None:
                return self.param_type_facts(prm, sc)
            if decl == "loop_var":
                # the element type of a declared/literal container a for-each loop or comprehension iterates
                # (FE-loopvar-element-type): local inference, P2
                it = self.loop_var_iterable(name, n)
                if it is not None and depth < 4:
                    et = self.iter_element_type(it)
                    if et and et not in ("Any",):
                        return [self.type_fact(et, "inference")]
                return []
            if decl in ("local", "global") and sc is not None:
                asg = [a for a in sc.assigns.get(name, []) if a[0] < n.start_byte] or sc.assigns.get(name, [])[:1]
                out = []
                for byte, anode, rhs, lhs, annot in asg:
                    if annot:
                        out.append(self.type_fact(annot, "declaration"))
                        break
                if out:
                    return out
                if asg:
                    byte, anode, rhs, lhs, annot = asg[-1]
                    if rhs is not None and anode.type == "assignment" and lhs.type in ("identifier", "typed_expression"):
                        ft = [x for x in self.expr_type_facts(rhs, depth + 1) if x.get("canonical")]
                        if ft:
                            via = ft[0]["via"]
                            return [dict(ft[0], via="inference" if via == "declaration" else via)]
            return []
        if ty == "field_expression":
            nm = named(n)
            if len(nm) == 2 and nm[1].type == "identifier":
                base = self.expr_type_facts(nm[0], depth + 1)
                ft = self.table_section("field_types")
                for b in base:
                    h, _ = jtypes.head_params(b.get("canonical", ""))
                    key = f"{h}.{self.t(nm[1])}"
                    if key in ft:
                        # a field of a Base type listed by the table (`Expr.args`, `IOBuffer.data`)
                        return [self.type_fact(ft[key], "library_return")]
                    s = self.structs.get(h)
                    if s and self.t(nm[1]) in s["fields"] and s["fields"][self.t(nm[1])]:
                        return [self.type_fact(s["fields"][self.t(nm[1])], "declaration")]
            return []
        return []

    def table_section(self, name):
        sec = self.table.t.get(name) or {}
        add = self.table.add.get(name) or {}
        if isinstance(sec, dict):
            return dict(sec, **add) if isinstance(add, dict) else sec
        return sec

    def loop_var_iterable(self, name, at):
        """The iterable node of the innermost for-each loop, comprehension or generator that binds `name` (a
        plain identifier binding, not a destructuring) around `at`; None if not found."""
        p = at.parent
        while p is not None:
            fbs = []
            if p.type == "for_statement":
                fbs = cst.children_of_type(p, "for_binding")
            elif p.type in ("comprehension_expression", "parenthesized_expression", "argument_list"):
                for fc in cst.children_of_type(p, "for_clause"):
                    fbs += cst.children_of_type(fc, "for_binding")
            for fb in fbs:
                nm = named(fb)
                if len(nm) >= 2 and nm[0].type == "identifier" and self.t(nm[0]) == name:
                    it = nm[-1]
                    if it.start_byte <= at.start_byte < it.end_byte:
                        continue
                    return it
            if p.type in FUNC_TYPES:
                return None
            p = p.parent
        return None

    SCALAR_CALLS = {"length", "lastindex", "firstindex", "ndims", "sqrt", "exp", "log", "log2", "log10", "sin", "cos",
                    "tan", "abs", "abs2", "Int", "Float64", "Float32", "Int64", "floor", "ceil", "round", "trunc", "div",
                    "rem", "mod", "fld", "cld", "hypot", "atan", "sign", "real", "imag", "conj", "angle", "cbrt", "sinh",
                    "cosh", "tanh", "asin", "acos", "max", "min", "eps", "float", "deg2rad", "rad2deg"}
    ARITH = {"+", "-", "*", "/", "^", "÷", "%", "\\"}

    def scalar_vars(self, sc):
        """Variables of scope `sc` that local inference shows to be numbers (P2, FE-numeric-juxtaposition): used
        as a range endpoint through undotted arithmetic only (`0:0.1:da/2`), or every assignment is an undotted
        arithmetic expression of numbers and such variables (`D = da + db`)."""
        cache = self.__dict__.setdefault("_scalar_cache", {})
        if sc.id in cache:
            return cache[sc.id]
        root = sc.node if sc.node is not None else self.src.root
        known = set()

        def endpoint_names(e, out):
            e = strip_parens(e)
            if e.type == "identifier":
                out.add(self.t(e))
            elif e.type == "binary_expression" and cst.op_text(self.src, e)[0] in self.ARITH:
                for c in named(e):
                    if c.type != "operator":
                        endpoint_names(c, out)
            elif e.type == "unary_expression" and cst.op_text(self.src, e)[0] in ("-", "+") and named(e):
                endpoint_names(named(e)[-1], out)
            elif e.type == "juxtaposition_expression":
                for c in named(e):
                    endpoint_names(c, out)

        for x in cst.walk(root):
            if x.type == "range_expression" and self.scope_of(x) is sc:
                for part in self.range_parts(x):
                    endpoint_names(part, known)
        known = {k for k in known if self.resolve(k, root)[0] in ("local", "param", "global", None) and k not in ("end", "begin")}
        changed = True
        while changed:
            changed = False
            for name, asgs in sc.assigns.items():
                if name in known or not asgs:
                    continue
                if all(a[2] is not None and a[1].type == "assignment" and a[3].type == "identifier" and
                       self.is_scalar_expr(a[2], known) for a in asgs):
                    known.add(name)
                    changed = True
        cache[sc.id] = known
        return known

    def is_scalar_expr(self, e, known):
        e = strip_parens(e)
        ty = e.type
        if self.is_scalar_literal(e):
            return True
        if ty == "identifier":
            return self.t(e) in known or self.t(e) in ("pi", "π", "im", "Inf", "NaN", "ℯ")
        if ty == "binary_expression":
            op, _ = cst.op_text(self.src, e)
            ops = [c for c in named(e) if c.type != "operator"]
            return op in self.ARITH and len(ops) == 2 and all(self.is_scalar_expr(o, known) for o in ops)
        if ty == "unary_expression":
            op, _ = cst.op_text(self.src, e)
            return op in ("-", "+") and bool(named(e)) and self.is_scalar_expr(named(e)[-1], known)
        if ty == "juxtaposition_expression":
            nm = named(e)
            return len(nm) == 2 and self.is_scalar_literal(nm[0]) and self.is_scalar_expr(nm[1], known)
        if ty == "call_expression":
            nm, sp, q, _ = callee_parts(self.src, e)
            pos, kw, _ = call_args(self.src, e)
            if nm in ("length", "lastindex", "firstindex", "ndims"):
                return True
            if nm == "size" and len(pos) == 2:
                return True
            return nm in self.SCALAR_CALLS and bool(pos) and all(self.is_scalar_expr(p, known) for p in pos)
        return False

    def is_scalar_type(self, can):
        if not can:
            return False
        return can in self.table.scalar_names or can in ("Int64", "UInt64", "Char", "Bool", "Float64", "Float32", "Symbol",
                                                          "Nothing", "Missing", "Complex{Float64}", "Rational{Int64}")

    def is_scalar_literal(self, n):
        n = strip_parens(n)
        if n.type in ("integer_literal", "float_literal", "boolean_literal", "character_literal"):
            return True
        if n.type == "unary_expression" and named(n) and self.is_scalar_literal(named(n)[-1]):
            return True
        return False

    def describe_value(self, site, v, node):
        """Fill binding, type facts, derivation and scalar flags of one value."""
        node = strip_parens(node)
        b, info = self.binding_for(node, site.node)
        if b is not None:
            b["lvl"] = "P1"
            v["binding"] = b
        if self.is_scalar_literal(node):
            v["is_scalar"] = True
        if not v.get("is_scalar") and node.type in ("identifier", "juxtaposition_expression", "binary_expression",
                                                      "unary_expression"):
            sc0 = self.scope_of(node)
            if node.type != "binary_expression" or cst.op_text(self.src, node)[0] in self.ARITH:
                if self.is_scalar_expr(node, self.scalar_vars(sc0)) and not self.is_scalar_literal(node):
                    # a number by local inference (P2): the value object carries the level (ir.md 13.4)
                    v["is_scalar"] = True
                    v["lvl"] = "P2"
                    v["x_scalar_basis"] = "inference"
        types = self.expr_type_facts(node)
        if types:
            v["types"] = types
            if not v.get("is_scalar") and any(self.is_scalar_type(t.get("canonical")) for t in types):
                # known not to be a sequence from a declaration/literal type: a P2 observation; the value
                # object carries the level, as in ir.md section 13.4
                v["is_scalar"] = True
                v["lvl"] = "P2"
        if node.type == "tuple_expression" and not any(self.is_scalar_literal(m) or m.type in ("string_literal",) for m in named(node)):
            # a literal tuple of (possible) sequences, `(a, b)` (R-CANON-10 is the engine's)
            members = [site.vid_for(m) for m in named(node)]
            v["literal_list"] = members
        if node.type == "index_expression" and not self.is_typed_literal(node):
            nm = named(node)
            if len(nm) >= 2:
                base = site.vid_for(nm[0])
                items = named(nm[1])
                ivs = getattr(site, "all_ivars", None) or (self.loop_ivar_names(site.node) if site.construct == "loop" else set())
                ix = self.index_nf(site, items[0], ivs, None) if len(items) == 1 else {"unknown": True}
                d = {"from": base, "how": "slice" if self.is_range_index(nm[1]) else "index", "lvl": "P1"}
                if d["how"] == "index":
                    if len(items) == 1 and strip_parens(items[0]).type == "identifier" and ix.get("var") and \
                            not ix.get("constant"):
                        ix = dict(ix, value=site.vid_for(items[0]))      # `v[idx]`: the index's value (its type)
                    d["index"] = ix
                else:
                    d["x_range"] = self.range_arg(site, nm[1], base)
                v["derived"] = d
        elif node.type == "field_expression":
            nm = named(node)
            if nm and nm[0].type in ("identifier", "field_expression", "index_expression"):
                v["derived"] = {"from": site.vid_for(nm[0]), "how": "field", "lvl": "P1"}
        rs = self.root_site_at(node)
        if rs is not None and rs is not site:
            v["x_site_result"] = rs.id
        # IR 2 section 16.2: what shows the value to be (or not to be) a sequence
        fc = self.from_call(node)
        if fc is not None:
            if "x_lvl" in fc:
                fc["lvl"] = fc.pop("x_lvl")
            v["from_call"] = fc
        if b is not None:
            if node.type == "identifier" and b.get("declared_in") == "same_file":
                su = self.sequence_uses(site, node, b)
                if su:
                    v["sequence_uses"] = su
            v["searched"] = ["declaration", "uses"]

    # ------------------------------------------------------------------ candidate detection
    def stage_name(self, n):
        """(name, spelled, qualifier, name node, syntax) if `n` is a candidate chain stage."""
        ty = n.type
        if ty == "call_expression":
            nm, sp, q, nn = callee_parts(self.src, n)
            if nm == "ccall" and self.ccall_conversions(n):
                # arguments converted implicitly to C pointers (IR 2 F5, R-ACC-3 / R-ANCHOR-8)
                return nm, sp, q, nn, "call"
            if nm and self.table.is_candidate(nm, sp):
                if nm == "include":
                    return None
                return nm, sp, q, nn, "call"
            f = n.children[0]
            if f.type == "parametrized_type_expression" and nm in ("Vector", "Array") and self.table.is_candidate(nm):
                return nm, sp, q, nn, "constructor"
            return None
        if ty == "index_expression":
            if self.is_typed_literal(n):
                return None
            vec = named(n)[1] if len(named(n)) > 1 else None
            if vec is None:
                return None
            br = vec.children[0] if vec.children else vec
            return "[", "[", None, br, "subscript"
        if ty == "binary_expression":
            op, on = cst.op_text(self.src, n)
            if op in ("in", "∈", "∉"):
                return op, op, None, on, "operator"
            if op == "*" and self.string_concat_level(n) is not None:
                # string concatenation `a * b` (R-CANON-10/T8; CB-string-star-concat): an operand is a string
                # literal (P1) or declared/literal-typed String (P2)
                return op, op, None, on, "operator"
            if op == "|>":
                rhs = named(n)[-1]
                if rhs.type in ("identifier", "field_expression"):
                    nm = self.t(rhs).split(".")[-1]
                    if self.table.is_candidate(nm, self.t(rhs)):
                        nn = named(rhs)[-1] if rhs.type == "field_expression" else rhs
                        q = self.t(rhs)[: -len(nm) - 1] if rhs.type == "field_expression" else None
                        return nm, self.t(rhs), q, nn, "pipe"
            return None
        if ty == "macrocall_expression":
            mn, mi = macro_name(self.src, n)
            if mn in ("@view",) and self.table.is_candidate(mn):
                return mn, mn, None, mi, "macro"
        if ty == "vector_expression" and any(c.type == "splat_expression" for c in named(n)):
            # `[xs..., y]` lowers to `vect(xs..., y)`: a construction from a splatted sequence (R-CANON-19)
            return "vect", "vect", None, n.children[0], "call"
        if ty == "matrix_expression" and self.is_vcat_literal(n):
            # `[a; b]` lowers to `vcat(a, b)` (R-CANON-10; FE-vcat-literal)
            return "vcat", "vcat", None, n.children[0], "call"
        return None

    def literal_elements(self, n):
        """Elements of a `[xs..., y]` or `[a; b]` literal candidate, in source order."""
        if n.type == "matrix_expression":
            return [named(r)[0] for r in named(n) if r.type == "matrix_row" and named(r)]
        return named(n)

    def is_vcat_literal(self, n):
        """`[a; b]` (rows of one element each, at least two rows, no scalar literal): a vertical concatenation;
        `[1 2; 3 4]` and `[1; 2]` are matrix/vector literals of scalars."""
        rows = [r for r in named(n) if r.type == "matrix_row"]
        if len(rows) < 2 or any(len(named(r)) != 1 for r in rows):
            return False
        if any(c.type not in ("matrix_row",) and c.is_named and c.type not in ("line_comment", "block_comment")
               for c in named(n)):
            return False
        return not any(self.is_scalar_literal(named(r)[0]) or named(r)[0].type in LITERALS for r in rows)

    def ccall_conversions(self, n):
        """[(argument node, declared C type)] of a `ccall(f, R, (T1, ...), a1, ...)` whose declared type is a pointer
        (`Ptr{...}`, `Cstring`, `Cwstring`) and whose argument is a value Julia converts implicitly (not a literal,
        `C_NULL`, or an explicit `pointer(...)`)."""
        cache = self.__dict__.setdefault("_ccall_cache", {})
        k = self.key(n)
        if k in cache:
            return cache[k]
        pos, kw, _ = call_args(self.src, n)
        out = []
        if len(pos) >= 3:
            tt = strip_parens(pos[2]) if pos[2].type != "tuple_expression" else pos[2]
            types = named(tt) if tt.type == "tuple_expression" else [tt]
            for ty_n, a in zip(types, pos[3:]):
                ts = self.t(ty_n).replace(" ", "")
                a0 = strip_parens(a)
                if not (ts.startswith("Ptr{") or ts in ("Cstring", "Cwstring")):
                    continue
                if a0.type in LITERALS or self.t(a0) in ("C_NULL", "nothing") or (a0.type == "call_expression" and
                                                                                 callee_parts(self.src, a0)[0] in ("pointer", "Ptr", "pointer_from_objref")):
                    continue
                out.append((a0, ts))
        cache[k] = out
        return out

    def string_concat_level(self, n):
        """'P1' when an operand of `*` is a string literal (or another such concatenation), 'P2' when an operand has
        a String type fact, else None."""
        cache = self.__dict__.setdefault("_concat_cache", {})
        k = self.key(n)
        if k in cache:
            return cache[k]
        cache[k] = None
        ops = [strip_parens(c) for c in named(n) if c.type != "operator"]
        lvl = None
        for o in ops:
            if o.type in ("string_literal",):
                lvl = "P1"
                break
            if o.type == "binary_expression" and cst.op_text(self.src, o)[0] == "*" and self.string_concat_level(o) == "P1":
                lvl = "P1"
                break
        if lvl is None:
            for o in ops:
                if o.type in ("identifier", "field_expression", "call_expression", "index_expression") and \
                        any(t.get("canonical") in ("String", "SubString{String}") for t in self.expr_type_facts(o)):
                    lvl = "P2"
                    break
                if o.type == "binary_expression" and cst.op_text(self.src, o)[0] == "*" and self.string_concat_level(o):
                    lvl = "P2"
                    break
        cache[k] = lvl
        return lvl

    def is_range_index(self, vec):
        if vec is None:
            return False
        for c in named(vec):
            c = strip_parens(c)
            if c.type == "range_expression" or (c.type == "operator" and self.t(c) == ":"):
                return True
            if c.type in ("vector_expression", "comprehension_expression"):
                return True
        return False

    def flows_into(self, inner, outer):
        """Does the sequence produced by candidate `inner` flow into candidate `outer` (R-UNIT-1)?"""
        sn = self.stage_name(inner)
        if sn is None:
            return False
        name, sp, q, nn, syn = sn
        if syn == "subscript":
            yields = self.is_range_index(named(inner)[1] if len(named(inner)) > 1 else None)
        elif syn == "operator":
            yields = name == "*"          # a string concatenation yields a string
        elif name == "@view":
            yields = True
        else:
            yields = self.table.yields_sequence(name, sp)
        if not yields:
            return False
        osn = self.stage_name(outer)
        if osn is None:
            return False
        oname, osp, oq, onn, osyn = osn
        if osyn == "subscript":
            return named(outer)[0] == inner
        if osyn == "pipe":
            return named(outer)[0] == inner
        if osyn == "macro":
            return False
        if osyn == "operator":
            if oname == "*":
                return any(strip_parens(c) == inner for c in named(outer) if c.type != "operator")
            return named(outer)[-1] == inner
        if syn == "operator" and name == "*" and osyn not in ("operator",):
            # a concatenated string flows on only as the principal (first) argument of a sequence operation,
            # not into keyed lookups such as `haskey(d, prefix * "rgb")`
            if osyn != "call" or oname in self.table.coll_names:
                return False
            pos0, _, _ = call_args(self.src, outer)
            return bool(pos0) and strip_parens(pos0[0]) == inner
        if oname in MUTATORS:
            # push!(out, v[1:3]) appends a sequence only for append!/prepend!
            if oname not in ("append!", "prepend!"):
                return False
        if outer.type in ("vector_expression", "matrix_expression"):
            els = self.literal_elements(outer)
            return any(strip_parens(e) == inner or (e.type == "splat_expression" and named(e) and
                                                     strip_parens(named(e)[0]) == inner) for e in els)
        pos, kw, do = call_args(self.src, outer)
        return any(strip_parens(p) == inner for p in pos)

    def flow_parent(self, n):
        """The candidate node that `n`'s value flows into, if any."""
        p = n.parent
        cur = n
        while p is not None and p.type in ("parenthesized_expression",):
            cur, p = p, p.parent
        if p is None:
            return None
        if p.type == "argument_list":
            call = p.parent
            if call is not None and call.type in ("call_expression",) and self.stage_name(call) is not None:
                if self.flows_into(n, call):
                    return call
            return None
        if p.type == "macro_argument_list":
            mc = p.parent
            if mc is not None and self.stage_name(mc) is not None:
                return None
            return None
        if p.type in ("index_expression", "binary_expression") and self.stage_name(p) is not None:
            if self.flows_into(n, p):
                return p
        container = None
        if p.type == "splat_expression" and p.parent is not None:
            container = p.parent
        elif p.type == "matrix_row" and p.parent is not None:
            container = p.parent
        elif p.type == "vector_expression":
            container = p
        if container is not None and container.type in ("vector_expression", "matrix_expression") and \
                self.stage_name(container) is not None and self.flows_into(n, container):
            return container
        return None

    def generator_flow_parent(self, gen):
        """For a generator (parenthesized or bare in an argument list): the candidate call it feeds."""
        p = gen.parent
        if gen.type == "argument_list":     # bare generator: the argument list itself holds for_clause
            call = gen.parent
            return call if call is not None and self.stage_name(call) is not None else None
        if p is not None and p.type == "argument_list":
            call = p.parent
            if call is not None and call.type == "call_expression" and self.stage_name(call) is not None:
                return call
        return None

    def is_generator(self, n):
        return n.type == "parenthesized_expression" and child_of_type(n, "for_clause") is not None

    def is_bare_generator_args(self, n):
        return n.type == "argument_list" and child_of_type(n, "for_clause") is not None

    def dotted(self, n):
        """Is `n` a dotted (broadcast) operation node?"""
        if n.type == "broadcast_call_expression":
            return True
        if n.type in ("binary_expression", "compound_assignment_expression", "unary_expression"):
            op, on = cst.op_text(self.src, n)
            if op and op.startswith(".") and len(op) > 1 and op not in ("..", "..."):
                return True
        if n.type == "macrocall_expression":
            mn, _ = macro_name(self.src, n)
            if mn == "@.":
                return True
        return False

    def fused_parent(self, n):
        p = n.parent
        while p is not None and p.type == "parenthesized_expression":
            p = p.parent
        if p is not None and p.type == "argument_list" and p.parent is not None and p.parent.type == "broadcast_call_expression":
            return p.parent
        if p is not None and p.type == "macro_argument_list" and p.parent is not None and self.dotted(p.parent):
            return p.parent
        if p is not None and self.dotted(p):
            return p
        return None

    def in_macro_dot(self, n):
        for a in cst.ancestors(n):
            if a.type == "macrocall_expression" and macro_name(self.src, a)[0] == "@.":
                return a
            if a.type in FUNC_TYPES:
                return None
        return None

    # ------------------------------------------------------------------ driver
    def run(self):
        self.prepass()
        self.build_scopes()
        self.recursion_prepass()
        # pass 1: find root candidates in source order, create site ids
        self.roots = []
        self.collect_roots(self.src.root, loop_ctx=None)
        for kind, node, extra in self.roots:
            sid = self.new_id()
            s = Site(self, sid, node, kind, self.scope_of(node))
            s.extra = extra
            self.site_of_node[self.key(node)] = s
            self.sites.append(s)
        # pass 2: build facts
        for s in self.sites:
            try:
                if s.construct == "loop":
                    self.build_loop(s)
                elif s.construct == "chain":
                    self.build_chain(s)
                elif s.construct == "comprehension":
                    self.build_comprehension(s)
                elif s.construct == "broadcast":
                    self.build_broadcast(s)
                elif s.construct == "recursion":
                    self.build_recursion(s)
                self.common(s)
            except Exception as e:   # one bad site must not lose the file: it is dropped and counted
                s.failed = f"{type(e).__name__}: {e}"
                self.stats.setdefault("site_errors", []).append({"line": self.src.line(s.node), "error": s.failed[:200]})
        facts = [self.file_fact()] + self.function_facts()
        for s in self.sites:
            if getattr(s, "failed", None):
                continue
            if s.values:
                s.fact["values"] = s.values
            facts.append(s.fact)
        return facts

    def root_site_at(self, n):
        n = strip_parens(n) if n is not None else None
        if n is None:
            return None
        s = self.site_of_node.get(self.key(n))
        if s is not None:
            return s
        if n.type == "macrocall_expression":
            for a in macro_args(n):
                s = self.site_of_node.get(self.key(a))
                if s is not None:
                    return s
        return None

    def collect_roots(self, n, loop_ctx):
        for c in n.children:
            self.visit_candidate(c, loop_ctx)

    def visit_candidate(self, n, loop_ctx):
        ty = n.type
        if self.key(n) in self.suppressed:
            self.collect_roots(n, loop_ctx)
            return
        if ty in ("function_definition", "macro_definition", "arrow_function_expression", "do_clause") or \
                (ty == "assignment" and self.is_short_def(n)):
            # a new scope: loops inside are their own sites
            if ty == "assignment":
                for c in named(n)[1:]:
                    self.visit_candidate(c, None)
                return
            self.collect_roots(n, None)
            if self.key(n) in self.rec_sites:
                pass
            return
        if ty in ("string_literal", "command_literal"):
            # candidates inside `$( ... )` interpolations are code (error analysis FE-interpolation-missing);
            # the interpolation itself (formatting) is the engine's R-EXCL-5
            for c in n.children:
                if c.type == "string_interpolation":
                    self.collect_roots(c, loop_ctx)
            return
        if ty in ("line_comment", "block_comment", "prefixed_string_literal"):
            return
        if ty in LOOP_TYPES:
            if loop_ctx is None:
                self.roots.append(("loop", n, None))
                self.collect_roots(n, n)
            else:
                self.collect_roots(n, loop_ctx)
            return
        if ty == "for_binding" and n.parent is not None and n.parent.type == "for_clause":
            nm = named(n)
            if len(nm) >= 2:
                it = strip_parens(nm[-1])
                if self.stage_name(it) is not None or self.is_generator(it):
                    self.collect_nested_scopes(it, loop_ctx)
                    for x in cst.walk(it):
                        if x.type in ("comprehension_expression",) or self.is_generator(x):
                            if x is not it:
                                pass
                    return
            self.collect_roots(n, loop_ctx)
            return
        if ty == "for_binding" and loop_ctx is not None and n.parent is not None and n.parent.type == "for_statement":
            # the loop header belongs to the loop site; size queries in an integer range are still
            # candidates (their result is the loop bound, R-UNIT-5)
            nm = named(n)
            if len(nm) >= 2:
                it = strip_parens(nm[-1])
                if self.int_range_kind(it) is not None:
                    self.collect_size_queries(it, loop_ctx)
                    return
                if self.stage_name(it) is not None or it.type in ("comprehension_expression",) or self.is_generator(it):
                    # header chain: part of the loop; visit only closures and generator bodies inside
                    self.collect_nested_scopes(it, loop_ctx)
                    return
            self.collect_roots(n, loop_ctx)
            return
        if ty == "comprehension_expression" or self.is_generator(n) or self.is_bare_generator_args(n):
            fp = self.generator_flow_parent(n) if not ty == "comprehension_expression" else None
            if ty == "comprehension_expression":
                self.roots.append(("comprehension", n, None))
            else:
                self.roots.append(("comprehension", n, {"driver": fp}))
            self.collect_roots(n, loop_ctx)
            return
        if self.dotted(n) and self.fused_parent(n) is None and self.in_macro_dot(n) in (None, n):
            self.roots.append(("broadcast", n, None))
            self.collect_roots(n, loop_ctx)
            return
        if ty == "assignment" and self.is_destructure(n):
            self.roots.append(("chain", n, {"pattern": True}))
            self.collect_roots(n, loop_ctx)
            return
        if ty == "assignment" and self.is_tuple_swap(n):
            self.roots.append(("chain", n, {"swap": True}))
            for c in named(named(n)[-1]):
                self.collect_roots(c, loop_ctx)
            for c in named(named(n)[0]):
                for x in named(c)[1:]:
                    self.collect_roots(x, loop_ctx)
            return
        sn = self.stage_name(n)
        if sn is not None and ty == "index_expression" and n.parent is not None and n.parent.type == "macro_argument_list" \
                and self.stage_name(n.parent.parent) is not None:
            self.collect_roots(n, loop_ctx)
            return
        if sn is not None:
            if loop_ctx is not None and self.is_loop_owned(n, sn, loop_ctx):
                self.collect_roots(n, loop_ctx)
                return
            if sn[4] == "subscript" and self.comprehension_owner(n) is not None:
                # an element access through an index variable of an enclosing comprehension or generator belongs
                # to it (R-UNIT-3a: comprehension variables are loop variables; FE-comprehension-body-access)
                self.collect_roots(n, loop_ctx)
                return
            if ty == "index_expression" and self.is_dot_assign_target(n):
                self.collect_roots(n, loop_ctx)
                return
            if self.flow_parent(n) is None:
                self.roots.append(("chain", n, None))
        if ty == "call_expression" and self.key(n) in self.rec_calls:
            rs = self.rec_calls[self.key(n)]
            if rs not in [x[1] for x in self.roots if x[0] == "recursion"]:
                self.roots.append(("recursion", rs, {"call": n}))
        self.collect_roots(n, loop_ctx)

    def comprehension_vars(self, comp):
        """Index variables of a comprehension/generator node: names bound to integer ranges by its for clauses."""
        out = set()
        for fc in cst.children_of_type(comp, "for_clause"):
            for fb in cst.children_of_type(fc, "for_binding"):
                nm = named(fb)
                if len(nm) >= 2 and self.int_range_kind(nm[-1]) is not None:
                    out |= {a for a, _ in self.lhs_names(nm[0])}
        return out

    def comprehension_owner(self, n):
        """The nearest enclosing comprehension or generator (same function) whose integer-range variable appears in
        the index of subscript `n`, with `n` inside its element expression; else None."""
        vec = named(n)[1] if len(named(n)) > 1 else None
        if vec is None:
            return None
        used = {self.t(x) for x in cst.walk(vec) if x.type == "identifier"}
        if not used:
            return None
        for a in cst.ancestors(n):
            if a.type in FUNC_TYPES:
                return None
            if a.type == "comprehension_expression" or self.is_generator(a) or self.is_bare_generator_args(a):
                inside_clause = any(c.start_byte <= n.start_byte < c.end_byte for c in cst.children_of_type(a, "for_clause"))
                if inside_clause:
                    continue
                if used & self.comprehension_vars(a):
                    return a
        return None

    def is_destructure(self, n):
        """`a, b = v` (R-UNIT-11): names bound by destructuring one value that is not a tuple literal or a call."""
        nm = named(n)
        if len(nm) < 2 or self.is_short_def(n):
            return False
        lhs, rhs = nm[0], strip_parens(nm[-1])
        if lhs.type not in ("open_tuple", "tuple_expression") or len(named(lhs)) < 2:
            return False
        if not all(x.type == "identifier" for x in named(lhs)):
            return False
        base = rhs
        if base.type == "field_expression" and named(base) and self.t(named(base)[-1]) == "I":
            base = named(base)[0]
        if base.type == "identifier" and self.resolve(self.t(base), base)[0] == "loop_var":
            return False        # destructuring a loop element or induction variable (`mm, nn = k.I`): R-UNIT-3a
        return rhs.type in ("identifier", "field_expression") or (rhs.type == "index_expression" and
                                                                  self.is_range_index(named(rhs)[1] if len(named(rhs)) > 1 else None))

    def is_tuple_swap(self, n):
        """`a[i], a[j] = a[j], a[i]` (R-CANON-8 is the engine's; this only recognises the shape)."""
        nm = named(n)
        if len(nm) < 2:
            return False
        lhs, rhs = nm[0], nm[-1]
        if lhs.type != "open_tuple" or rhs.type != "open_tuple":
            return False
        L, R = named(lhs), named(rhs)
        if len(L) != 2 or len(R) != 2 or not all(x.type == "index_expression" for x in L + R):
            return False
        objs = {self.t(named(x)[0]) for x in L + R}
        return len(objs) == 1 and self.t(L[0]) == self.t(R[1]) and self.t(L[1]) == self.t(R[0])

    def is_dot_assign_target(self, n):
        p = n.parent
        return p is not None and p.type == "compound_assignment_expression" and named(p)[0] == n and self.dotted(p)

    def collect_size_queries(self, n, loop_ctx):
        for x in cst.walk(n):
            if x.type == "call_expression":
                sn = self.stage_name(x)
                if sn is not None and sn[0] in ("length", "lastindex", "firstindex", "size", "isempty") and self.flow_parent(x) is None:
                    self.roots.append(("chain", x, None))

    def collect_nested_scopes(self, n, loop_ctx):
        for x in cst.walk(n):
            if x.type in ("arrow_function_expression", "do_clause"):
                self.collect_roots(x, None)

    def is_loop_owned(self, n, sn, loop_ctx):
        """Accesses through induction variables and mutating calls on sources belong to the loop
        site (R-UNIT-3); everything else in the body is a separate candidate."""
        name, sp, q, nn, syn = sn
        ivars = self.loop_ivar_names(loop_ctx, n)
        if syn == "subscript":
            vec = named(n)[1] if len(named(n)) > 1 else None
            if vec is not None and any(x.type == "identifier" and self.t(x) in ivars for x in cst.walk(vec)):
                return True
            # an index through a local derived from an induction variable (FE-derived-induction)
            der = self.derived_locals(loop_ctx, ivars)
            if vec is not None and der and any(x.type == "identifier" and self.t(x) in der for x in cst.walk(vec)):
                return True
            if self.subscript_is_assign_target(n) and self.uses_any(n, ivars | self.element_names(loop_ctx)):
                return True
            return False
        if syn == "call" and name in MUTATORS:
            return True
        return False

    def subscript_is_assign_target(self, n):
        p = n.parent
        return p is not None and p.type in ("assignment", "compound_assignment_expression") and named(p)[0] == n

    def uses_any(self, n, names):
        return any(x.type == "identifier" and self.t(x) in names for x in cst.walk(n))

    # ------------------------------------------------------------------ recursion pre-pass
    def recursion_prepass(self):
        """Find functions that call themselves with an argument derived from a parameter by slicing."""
        self.rec_calls = {}
        self.rec_sites = {}
        for name, defs in self.functions.items():
            for d in defs:
                sc = self.scopes.get(self.key(d))
                if sc is None:
                    continue
                pnames = {p.name for p in sc.params}
                first = None
                info = []
                body_root = d
                for x in cst.walk(body_root):
                    if x.type != "call_expression" or self.in_signature(x, d):
                        continue
                    nm, sp, q, nn = callee_parts(self.src, x)
                    if nm != name or self.scope_of(x) is not sc:
                        continue
                    pos, kw, do = call_args(self.src, x)
                    for i, a in enumerate(pos):
                        der = self.derivation(a, pnames)
                        if der is not None:
                            info.append((x, i, der))
                            if first is None or x.start_byte < first.start_byte:
                                first = x
                if first is not None:
                    self.rec_sites[self.key(d)] = (d, info)
                    self.rec_calls[self.key(first)] = d
                    pname = info[0][2][0]
                    # parts of the recursion site: size tests, constant-index reads, derivations
                    for x in cst.walk(d):
                        if x.type == "call_expression":
                            nm, sp, q, nn = callee_parts(self.src, x)
                            pos, kw, do = call_args(self.src, x)
                            if nm in ("isempty", "length", "lastindex", "firstindex", "size", "first", "last") and pos and \
                                    strip_parens(pos[0]).type == "identifier" and self.t(strip_parens(pos[0])) == pname:
                                self.suppressed.add(self.key(x))
                        elif x.type in ("index_expression", "macrocall_expression"):
                            target = x
                            if x.type == "macrocall_expression":
                                ma = macro_args(x)
                                target = ma[0] if ma and ma[0].type == "index_expression" else None
                                if target is None:
                                    continue
                            nmx = named(target)
                            if nmx and nmx[0].type == "identifier" and self.t(nmx[0]) == pname:
                                self.suppressed.add(self.key(x))
                                self.suppressed.add(self.key(target))

    def derivation(self, a, pnames):
        a = strip_parens(a)
        copies = True
        if a.type == "macrocall_expression" and macro_name(self.src, a)[0] in ("@view", "@views"):
            ma = macro_args(a)
            if not ma:
                return None
            a, copies = ma[0], False
        if a.type == "call_expression":
            nm, sp, q, nn = callee_parts(self.src, a)
            pos, kw, do = call_args(self.src, a)
            if nm == "view" and len(pos) == 2 and pos[0].type == "identifier" and self.t(pos[0]) in pnames:
                return self.t(pos[0]), pos[1], False
            return None
        if a.type == "index_expression":
            nm = named(a)
            if len(nm) == 2 and nm[0].type == "identifier" and self.t(nm[0]) in pnames:
                vec = nm[1]
                items = named(vec)
                if len(items) == 1 and strip_parens(items[0]).type == "range_expression":
                    return self.t(nm[0]), strip_parens(items[0]), copies
        return None

    # ------------------------------------------------------------------ common parts of a site
    def common(self, s):
        f = s.fact
        sc = s.scope
        fn = {"id": sc.id, "name": sc.name if sc.kind != "toplevel" else "<toplevel>",
              "kind": sc.kind if sc.kind in ("function", "lambda", "macro", "toplevel") else "function", "lvl": "P1"}
        if sc.kind == "macro":
            fn["macro_name"] = sc.name
        gps = []
        for p in sc.params:
            if p.annot is None:
                gps.append({"name": p.name, "constraint": "unconstrained", "kind": "untyped", "lvl": "P1"})
            else:
                cls = jtypes.classify(p.annot, set(self.structs), self.abstracts, sc.where_vars)
                if cls == "abstract":
                    gps.append({"name": p.name, "constraint": p.annot, "kind": "abstract", "lvl": "P2"})
        if gps:
            fn["generic_params"] = gps
        f["function"] = fn
        ctx = {"lvl": "P0"}
        attrs, mrole, mname, defined = [], "none", None, None
        in_quote, expansion_time = False, False
        anchor_node = s.anchor_node if hasattr(s, "anchor_node") else s.node
        for a in cst.ancestors(anchor_node):
            if a.type == "macrocall_expression":
                mn, mi = macro_name(self.src, a)
                if mn is None:
                    continue
                if mi is not None and mi.start_byte <= anchor_node.start_byte < mi.end_byte:
                    continue
                bare = mn.split(".")[-1].lstrip("@")
                attrs.append(bare)
                if mrole == "none":
                    mrole, mname = "argument", mn
            elif a.type == "macro_definition":
                if in_quote:
                    mrole, mname, defined = "body", "@" + (self.def_name(a) or ""), True
                elif mrole == "none":
                    # code of the macro function that runs at expansion time (IR 2 macro.expansion_time)
                    expansion_time = True
                break
            elif a.type == "quote_statement" or a.type == "quote_expression":
                in_quote = True
                if mrole == "none":
                    mrole, mname, defined = "body", "quote", True
        attrs.reverse()
        if attrs:
            ctx["enclosing_attrs"] = attrs
        m = {"role": mrole, "lvl": "P1"}
        if mname:
            m["name"] = mname
        if mrole == "argument" and mname:
            bare_m = mname.split(".")[-1].lstrip("@")
            if bare_m in self.functions and any(d.type == "macro_definition" for d in self.functions[bare_m]):
                defined = True
            elif bare_m in STD_MACROS or mname.split(".")[0].lstrip("@") in STD_MODULES and "." in mname:
                defined = False
        if defined is not None:
            m["defined_in_repo"] = defined
        if expansion_time:
            m["expansion_time"] = True
        ctx["macro"] = m
        ctx["in_doc_comment"] = False
        f["context"] = ctx
        f.setdefault("anchor", self.src.anchor(anchor_node))
        # line span of the construct (used by the P3/F join, analyzers/julia/README.md "join")
        f["x_span"] = [s.node.start_point[0] + 1, s.node.end_point[0] + 1]

    # ------------------------------------------------------------------ results (ir.md section 11)
    def init_target(self, node):
        """(variable, assignment) when `node`'s value initialises a variable, possibly through
        arithmetic or a tuple assignment (`i, j = 1, length(a)`, `hi = length(a) + 1`)."""
        cur = node
        p = cur.parent
        while p is not None:
            if p.type in ("parenthesized_expression",):
                cur, p = p, p.parent
                continue
            if p.type == "binary_expression" and cst.op_text(self.src, p)[0] in ("+", "-", "÷", "*", ">>", "div"):
                cur, p = p, p.parent
                continue
            break
        if p is None:
            return None, None
        if p.type == "assignment" and not self.is_short_def(p):
            lhs, rhs = named(p)[0], named(p)[-1]
            if rhs == cur and lhs.type == "identifier":
                return self.t(lhs), p
        if p.type == "open_tuple" and p.parent is not None and p.parent.type == "assignment":
            a = p.parent
            lhs, rhs = named(a)[0], named(a)[-1]
            if rhs == p and lhs.type in ("open_tuple", "tuple_expression"):
                idx = named(p).index(cur) if cur in named(p) else -1
                ln = named(lhs)
                if 0 <= idx < len(ln) and ln[idx].type == "identifier":
                    return self.t(ln[idx]), a
        return None, None

    def ivar_init_site(self, node):
        name, a = self.init_target(node)
        if name is None:
            return None
        blk = a.parent
        if blk is None:
            return None
        for c in named(blk):
            if c.start_byte <= a.start_byte:
                continue
            if c.type == "while_statement" and name in self.while_ivars(c):
                return self.site_of_node.get(self.key(c))
            if c.type == "macrocall_expression":
                for m in macro_args(c):
                    if m.type == "while_statement" and name in self.while_ivars(m):
                        return self.site_of_node.get(self.key(m))
        return None

    def result_of(self, s, node):
        """What happens to the value produced by `node` (a root candidate)."""
        if node.type == "index_expression" and self.subscript_is_assign_target(node):
            return {"use": "assignment_target", "lvl": "P1"}
        lp = self.ivar_init_site(node)
        if lp is not None:
            return {"use": "ivar_init", "site": lp.id, "lvl": "P1"}
        ie = self.index_context(node)
        if ie is not None:
            return ie
        cur = node
        p = cur.parent
        while p is not None and p.type in ("parenthesized_expression",):
            cur, p = p, p.parent
        # the value of a macro argument is the value of the macro call for @assert/@inbounds/GC.@preserve
        while p is not None and p.type == "macro_argument_list":
            mc = p.parent
            mn, _ = macro_name(self.src, mc)
            if mn in ("@assert", "@test", "@test_broken"):
                return {"use": "condition", "lvl": "P1"}
            ma = macro_args(mc)
            if ma and ma[-1] != cur:
                return {"use": "unknown", "lvl": "P1"}
            cur, p = mc, mc.parent
            while p is not None and p.type == "parenthesized_expression":
                cur, p = p, p.parent
        if p is None:
            return {"use": "discarded", "lvl": "P1"}
        ty = p.type
        if ty == "assignment" and not self.is_short_def(p):
            lhs, rhs = named(p)[0], named(p)[-1]
            if rhs == cur:
                if lhs.type in ("identifier", "typed_expression"):
                    name = self.lhs_names(lhs)[0][0] if self.lhs_names(lhs) else None
                    sc = self.scope_of(p)
                    decl, dsc, prm = self.resolve(name, lhs) if name else (None, None, None)
                    if decl == "global" or sc.kind == "toplevel":
                        return {"use": "stored", "lvl": "P1"}
                    if self.is_last_expression(p):
                        return {"use": "returned", "lvl": "P1"}
                    return {"use": "bound", "lvl": "P1", "binding": self.binding_uses(name, p, sc, s)}
                if lhs.type in ("field_expression", "index_expression"):
                    return {"use": "stored", "lvl": "P1"}
                if lhs.type in ("open_tuple", "tuple_expression"):
                    return {"use": "bound", "lvl": "P1"}
            return {"use": "unknown", "lvl": "P1"}
        if ty == "short_function_definition" or (ty == "assignment" and self.is_short_def(p)):
            return {"use": "returned", "lvl": "P1"}
        if ty == "return_statement":
            return {"use": "returned", "lvl": "P1"}
        if ty in ("open_tuple", "tuple_expression"):
            pp = p.parent
            if pp is not None and pp.type == "return_statement":
                return {"use": "returned", "lvl": "P1"}
            if self.is_last_expression(p):
                return {"use": "returned", "lvl": "P1"}
            return {"use": "unknown", "lvl": "P1"}
        if ty == "argument_list":
            call = p.parent
            if call is not None and call.type in ("call_expression", "broadcast_call_expression"):
                nm, sp, q, nn = callee_parts(self.src, call)
                if nm in ("zeros", "ones", "fill", "similar", "Vector", "Array", "Matrix", "trues", "falses", "resize!", "sizehint!"):
                    return {"use": "collected_into", "lvl": "P1"}
                for c in call_args(self.src, call)[0]:
                    other = self.root_site_at(c)
                    if other is not None and other is not s and self.is_raw_view(c):
                        return {"use": "arg_with_raw_view", "site": other.id, "lvl": "P1"}
                cs = self.root_site_at(call)
                if cs is not None and cs is not s:
                    return {"use": "index_expr" if False else "passed", "lvl": "P1", "callee": self.callee(call)}
                return {"use": "passed", "lvl": "P1", "callee": self.callee(call)}
            return {"use": "unknown", "lvl": "P1"}
        if ty == "binary_expression":
            op, on = cst.op_text(self.src, p)
            other = [c for c in named(p) if c != cur and c.type != "operator"]
            if op in ("===", "!==", "==", "!=") and other and self.t(other[0]) in ("nothing", "missing"):
                return {"use": "absence_test", "lvl": "P1"}
            if op in CMP_OPS:
                r = {"use": "compared_order", "lvl": "P1"}
                if other:
                    os_ = self.root_site_at(other[0])
                    if os_ is not None:
                        r["compared_with"] = os_.id
                return r
            if op in ("&&", "||"):
                if named(p)[0] == cur:
                    return {"use": "condition", "lvl": "P1"}
                return self.result_of(s, p) if False else {"use": "discarded" if not self.is_last_expression(p) else "returned", "lvl": "P1"}
            if op in EQ_OPS:
                return {"use": "condition", "lvl": "P1"}
            if op == ":":
                return self.range_result(s, p)
            return {"use": "operand", "lvl": "P1"}
        if ty == "range_expression":
            return self.range_result(s, p)
        if ty in ("if_statement", "elseif_clause", "while_statement"):
            if p.child_by_field_name("condition") == cur or (named(p) and named(p)[0] == cur):
                return {"use": "condition", "lvl": "P1"}
        if ty == "ternary_expression":
            if named(p)[0] == cur:
                return {"use": "condition", "lvl": "P1"}
            return self.result_of(s, p)
        if ty == "unary_expression":
            op, _ = cst.op_text(self.src, p)
            if op == "!":
                return {"use": "condition", "lvl": "P1"}
            return {"use": "operand", "lvl": "P1"}
        if ty in ("vector_expression",) and p.parent is not None and p.parent.type == "index_expression":
            sub = p.parent
            os_ = self.root_site_at(sub)
            r = {"use": "index_expr", "lvl": "P1"}
            if os_ is not None:
                r["site"] = os_.id
            else:
                lp = self.enclosing_loop_site(sub)
                if lp is not None:
                    r["site"] = lp.id
            return r
        if ty == "for_binding":
            lp = self.enclosing_loop_site(p)
            r = {"use": "iterated", "lvl": "P1"}
            return r
        if ty in ("compound_statement", "block", "source_file", "module_definition", "let_statement", "if_statement",
                  "else_clause", "elseif_clause", "for_statement", "while_statement", "try_statement", "catch_clause",
                  "finally_clause", "function_definition", "macro_definition", "do_clause", "quote_statement"):
            if self.is_last_expression(cur):
                return {"use": "returned", "lvl": "P1"}
            return {"use": "discarded", "lvl": "P1"}
        if ty == "arrow_function_expression":
            return {"use": "returned", "lvl": "P1"}
        if ty in ("comprehension_expression", "parenthesized_expression", "argument_list") and child_of_type(p, "for_clause") is not None:
            return {"use": "operand", "lvl": "P1"}
        if ty == "interpolation_expression" or ty == "string_interpolation":
            return {"use": "passed", "lvl": "P1", "callee": {"name": "string", "lvl": "P1"}}
        if ty == "splat_expression":
            return {"use": "passed", "lvl": "P1"}
        return {"use": "unknown", "lvl": "P1"}

    def index_context(self, node):
        """A value used (through arithmetic) inside a subscript's index, or as a bound in a while
        condition: index_expr / loop_bound."""
        cur = node
        p = cur.parent
        while p is not None and (p.type == "parenthesized_expression" or
                                 (p.type == "binary_expression" and cst.op_text(self.src, p)[0] in ("+", "-", "*", "÷", "/", "%", ">>", "<<")) or
                                 (p.type == "unary_expression" and cst.op_text(self.src, p)[0] == "-") or
                                 (p.type == "argument_list" and p.parent is not None and p.parent.type == "call_expression" and
                                  callee_parts(self.src, p.parent)[0] in ("div", "fld", "cld", "max", "min"))):
            cur = p if p.type != "argument_list" else p.parent
            p = cur.parent
        if p is None:
            return None
        if p.type == "vector_expression" and p.parent is not None and p.parent.type == "index_expression" and named(p.parent)[1] == p:
            sub = p.parent
            os_ = self.root_site_at(sub)
            if os_ is None and sub.parent is not None and sub.parent.type == "macro_argument_list":
                os_ = self.root_site_at(sub.parent.parent)
            r = {"use": "index_expr", "lvl": "P1"}
            if os_ is not None:
                r["site"] = os_.id
                return r
            lp = self.enclosing_loop_site(sub)
            if lp is not None:
                r["site"] = lp.id
                return r
            return r
        if p.type == "range_expression":
            return None
        # a comparison in a while condition that bounds an induction variable
        if p.type == "binary_expression" and cst.op_text(self.src, p)[0] in CMP_OPS:
            for a in cst.ancestors(p):
                if a.type == "while_statement":
                    cond = a.child_by_field_name("condition") or (named(a)[0] if named(a) else None)
                    if cond is not None and cond.start_byte <= p.start_byte < cond.end_byte:
                        other = [c for c in named(p) if c != cur and c.type != "operator"]
                        if other and strip_parens(other[0]).type == "identifier" and self.t(strip_parens(other[0])) in self.while_ivars(a):
                            lps = self.site_of_node.get(self.key(a)) or self.enclosing_loop_site(a)
                            if lps is not None:
                                return {"use": "loop_bound", "site": lps.id, "lvl": "P1"}
                    break
                if a.type in FUNC_TYPES or a.type in ("compound_statement",):
                    break
        return None

    def range_result(self, s, rng):
        lp = None
        p = rng.parent
        while p is not None and p.type in ("parenthesized_expression", "for_binding", "call_expression", "argument_list"):
            if p.type == "for_binding":
                lp = self.enclosing_loop_site(p)
                break
            p = p.parent
        if lp is not None:
            return {"use": "loop_bound", "site": lp.id, "lvl": "P1"}
        return {"use": "operand", "lvl": "P1"}

    def is_raw_view(self, n):
        n = strip_parens(n)
        if n.type == "call_expression":
            nm, sp, q, nn = callee_parts(self.src, n)
            return nm == "pointer"
        return False

    def enclosing_loop_site(self, n):
        for a in cst.ancestors(n):
            if a.type in LOOP_TYPES:
                s = self.site_of_node.get(self.key(a))
                if s is not None:
                    return s
            if a.type in FUNC_TYPES:
                return None
        return None

    def callee(self, call):
        nm, sp, q, nn = callee_parts(self.src, call)
        c = {"name": sp or nm or self.t(call.children[0]), "lvl": "P1"}
        origin = None
        if nm in self.functions:
            origin = "repo"
        elif nm is not None and (self.table.is_candidate(nm, sp) or nm in KNOWN_FUNCTION_ARGS or
                                 (q in ("Base", "Iterators", "Base.Iterators", "Core"))):
            origin = "std"
        cc = {"name": c["name"], "lvl": "P1"}
        if origin is not None:
            # a definition of that name in the same file, or a name of the table / Base vocabulary:
            # both are visible without name resolution (documented in README, "callee origin")
            cc["origin"] = origin
            cc["known_library"] = origin == "std"
        return cc

    def is_last_expression(self, n):
        """Is `n` the value of its enclosing function body (implicit return)?"""
        cur = n
        while True:
            p = cur.parent
            if p is None:
                return False
            if p.type in ("function_definition", "do_clause", "macro_definition"):
                stmts = [c for c in named(p) if c.type not in ("signature", "argument_list", "line_comment", "block_comment")]
                return bool(stmts) and stmts[-1] == cur
            if p.type == "assignment" and self.is_short_def(p):
                return named(p)[-1] == cur
            if p.type == "arrow_function_expression":
                return named(p)[-1] == cur
            if p.type in ("compound_statement", "let_statement", "block"):
                stmts = [c for c in named(p) if c.type not in ("line_comment", "block_comment")]
                if not stmts or stmts[-1] != cur:
                    return False
                cur = p
                continue
            if p.type in ("if_statement", "else_clause", "elseif_clause", "ternary_expression"):
                if p.type == "ternary_expression" and named(p)[0] == cur:
                    return False
                if p.type in ("if_statement", "elseif_clause"):
                    stmts = [c for c in named(p) if c.type not in ("line_comment", "block_comment", "else_clause", "elseif_clause")]
                    if p.child_by_field_name("condition") == cur:
                        return False
                    if not stmts or stmts[-1] != cur:
                        return False
                if p.type == "else_clause":
                    stmts = [c for c in named(p) if c.type not in ("line_comment", "block_comment")]
                    if not stmts or stmts[-1] != cur:
                        return False
                cur = p if p.type != "else_clause" and p.type != "elseif_clause" else p.parent
                continue
            if p.type == "binary_expression":
                op, _ = cst.op_text(self.src, p)
                if op in ("&&", "||") and named(p)[-1] == cur:
                    cur = p
                    continue
            if p.type == "parenthesized_expression":
                cur = p
                continue
            if p.type == "macro_argument_list":
                cur = p.parent
                continue
            return False

    def binding_uses(self, name, assign_node, sc, site):
        b = {"name": name, "id": f"{sc.id}#{name}", "lvl": "P1"}
        later = [a for a in sc.assigns.get(name, []) if a[0] > assign_node.start_byte]
        b["reassigned"] = bool(later)
        stop = later[0][0] if later else None
        uses = []
        root = sc.node if sc.node is not None else self.src.root
        for n in cst.walk(root):
            if n.type != "identifier" or self.t(n) != name or n.start_byte <= assign_node.end_byte:
                continue
            if stop is not None and n.start_byte >= stop:
                continue
            p = n.parent
            if p is not None and p.type == "assignment" and named(p)[0] == n:
                continue
            if p is not None and p.type == "field_expression" and named(p)[-1] == n and named(p)[0] != n:
                continue
            u = self.classify_use(n, site)
            if u is not None:
                uses.append(u)
        b["uses"] = uses
        return b

    def classify_use(self, n, site):
        """Kind of one later use of a bound local (ir.md section 11, binding uses)."""
        cur = n
        p = n.parent
        while p is not None and p.type == "parenthesized_expression":
            cur, p = p, p.parent
        if p is None:
            return None
        # source of another candidate: argument/receiver of a chain stage, iterated by a loop, operand of a broadcast
        for a in cst.ancestors(n):
            s = self.site_of_node.get(self.key(a))
            if s is not None and s is not site:
                if s.construct == "loop":
                    fb = self.loop_iterable(a)
                    if fb is not None and fb.start_byte <= n.start_byte < fb.end_byte:
                        if self.int_range_kind(fb) is not None and not self.is_range_source(fb, n):
                            return {"kind": "loop_bound", "site": s.id, "lvl": "P1"}
                        return {"kind": "source_of", "site": s.id, "lvl": "P1"}
                    if self.loop_bound_mentions(a, n):
                        return {"kind": "loop_bound", "site": s.id, "lvl": "P1"}
                    if self.ivar_init_of(a, n):
                        return {"kind": "ivar_init", "site": s.id, "lvl": "P1"}
                    # used in the loop body
                    break
                if s.construct == "chain":
                    if a.type == "call_expression" and callee_parts(self.src, a)[0] in ("first", "last") and \
                            a.parent is not None and a.parent.type == "binary_expression" and cst.op_text(self.src, a.parent)[0] in CMP_OPS:
                        # `first(r1) < first(r2)`: the found range is compared by order (R-POS-2 observation)
                        u = {"kind": "compared_order", "lvl": "P1"}
                        other = [c for c in named(a.parent) if c != a and c.type != "operator"]
                        if other:
                            os_ = self.producing_site(other[0])
                            if os_:
                                u["site"] = os_
                        return u
                    role = self.arg_role_in_chain(a, n)
                    if role == "position":
                        return {"kind": "position_arg", "site": s.id, "lvl": "P1"}
                    if role == "source":
                        return {"kind": "source_of", "site": s.id, "lvl": "P1"}
                    if role == "index":
                        return {"kind": "index_expr", "site": s.id, "lvl": "P1"}
                    break
                if s.construct in ("comprehension", "broadcast"):
                    return {"kind": "source_of", "site": s.id, "lvl": "P1"}
            if a.type in FUNC_TYPES:
                break
        # a loop that starts after the binding and uses it in its header
        ty = p.type
        if ty == "binary_expression":
            op, _ = cst.op_text(self.src, p)
            other = [c for c in named(p) if c != cur and c.type != "operator"]
            if op in ("===", "!==", "==", "!=") and other and self.t(other[0]) in ("nothing", "missing"):
                return {"kind": "absence_test", "lvl": "P1"}
            if op in CMP_OPS:
                u = {"kind": "compared_order", "lvl": "P1"}
                if other:
                    os_ = self.producing_site(other[0])
                    if os_:
                        u["site"] = os_
                return u
            if op in ("&&", "||"):
                return {"kind": "operand", "lvl": "P1"}
            return {"kind": "number", "lvl": "P1"}
        if ty == "argument_list":
            call = p.parent
            if call is not None and call.type == "call_expression":
                nm, sp, q, nn = callee_parts(self.src, call)
                if nm in ("isnothing", "ismissing", "something"):
                    return {"kind": "absence_test", "lvl": "P1"}
                if nm in ("first", "last") and call.parent is not None and call.parent.type == "binary_expression":
                    op, _ = cst.op_text(self.src, call.parent)
                    if op in CMP_OPS:
                        u = {"kind": "compared_order", "lvl": "P1"}
                        other = [c for c in named(call.parent) if c != call and c.type != "operator"]
                        if other:
                            os_ = self.producing_site(other[0])
                            if os_:
                                u["site"] = os_
                        return u
                return {"kind": "passed", "callee": self.callee(call), "lvl": "P1"}
        if ty == "return_statement" or self.is_last_expression(cur):
            return {"kind": "returned", "lvl": "P1"}
        if ty in ("open_tuple", "tuple_expression") and p.parent is not None and \
                (p.parent.type == "return_statement" or self.is_last_expression(p)):
            return {"kind": "returned", "lvl": "P1"}
        if ty == "assignment" and named(p)[-1] == cur:
            lhs = named(p)[0]
            if lhs.type in ("field_expression", "index_expression"):
                return {"kind": "stored", "lvl": "P1"}
            return {"kind": "operand", "lvl": "P1"}
        if ty == "vector_expression" and p.parent is not None and p.parent.type == "index_expression":
            s = self.root_site_at(p.parent)
            if s is not None:
                return {"kind": "position_arg", "site": s.id, "lvl": "P1"}
            lp = self.enclosing_loop_site(p)
            if lp is not None:
                return {"kind": "index_expr", "site": lp.id, "lvl": "P1"}
            return {"kind": "index_expr", "lvl": "P1"}
        if ty in ("range_expression",):
            lp = None
            for a in cst.ancestors(p):
                if a.type == "for_binding":
                    lp = self.enclosing_loop_site(a)
                    break
            if lp is not None:
                return {"kind": "loop_bound", "site": lp.id, "lvl": "P1"}
            return {"kind": "number", "lvl": "P1"}
        if ty in ("compound_assignment_expression", "unary_expression"):
            return {"kind": "number", "lvl": "P1"}
        return {"kind": "operand", "lvl": "P1"}

    def producing_site(self, e):
        """Id of the candidate site whose result the expression holds (`r2`, `first(r2)`), if any."""
        e = strip_parens(e)
        if e.type == "call_expression" and callee_parts(self.src, e)[0] in ("first", "last"):
            pos, kw, do = call_args(self.src, e)
            if pos:
                e = strip_parens(pos[0])
        rs = self.root_site_at(e)
        if rs is not None:
            return rs.id
        if e.type == "identifier":
            b, info = self.binding_for(e, e)
            init = (b or {}).get("init") or {}
            if init.get("kind") == "site_result":
                return init["site"]
        return None

    def arg_role_in_chain(self, chain_node, n):
        """'source' | 'position' | 'index' | None: how identifier `n` enters the chain rooted at chain_node."""
        # walk up from n to the nearest stage node inside the chain
        cur = n
        for a in cst.ancestors(n):
            sn = self.stage_name(a) if a.type in ("call_expression", "index_expression", "binary_expression", "macrocall_expression") else None
            if sn is not None:
                name, sp, q, nn, syn = sn
                if syn == "subscript":
                    nm = named(a)
                    if nm and strip_parens(nm[0]) == strip_parens(cur):
                        return "source"
                    return "position" if not self.is_range_index(nm[1] if len(nm) > 1 else None) else "index"
                if syn == "call":
                    pos, kw, do = call_args(self.src, a)
                    for i, x in enumerate(pos):
                        if x.start_byte <= n.start_byte < x.end_byte:
                            pa = POSITION_ARG.get(name)
                            if pa is None:
                                pa = self.table.position_arg(name) if name in MUTATORS else None
                            if pa is not None and i == pa:
                                return "position"
                            return "source"
                    return "source"
                return "source"
            if a == chain_node:
                break
            cur = a
        return "source"

    def is_range_source(self, rng, n):
        """In `eachindex(a)` / `axes(a, d)` the argument is the indexed source, not a bound."""
        r = strip_parens(rng)
        if r.type == "call_expression":
            nm, sp, q, nn = callee_parts(self.src, r)
            if nm in ("eachindex", "axes", "LinearIndices", "reverse"):
                return True
        return False

    def loop_iterable(self, loop):
        if loop.type == "for_statement":
            fbs = cst.children_of_type(loop, "for_binding")
            if fbs:
                nm = named(fbs[0])
                return nm[-1] if len(nm) >= 2 else None
        return None

    def loop_bound_mentions(self, loop, n):
        if loop.type == "while_statement":
            cond = loop.child_by_field_name("condition") or (named(loop)[0] if named(loop) else None)
            return cond is not None and cond.start_byte <= n.start_byte < cond.end_byte
        if loop.type == "for_statement":
            for fb in cst.children_of_type(loop, "for_binding"):
                if fb.start_byte <= n.start_byte < fb.end_byte:
                    return True
        return False

    def ivar_init_of(self, loop, n):
        return False

    # ------------------------------------------------------------------ args (ir.md 6.2)
    def arg_obj(self, s, a, stages=None):
        a0 = a
        a = strip_parens(a)
        ty = a.type
        if ty == "named_argument":
            nm = named(a)
            inner = self.arg_obj(s, nm[-1], stages) if len(nm) > 1 else {"kind": "other", "text": self.t(a)}
            return {"kind": "keyword", "keyword": self.t(nm[0]), "arg": inner}
        if ty in ("arrow_function_expression",):
            return {"kind": "closure", "closure": self.closure_obj(a)}
        if ty == "splat_expression" and named(a):
            # `xs...` passed as an argument (IR 2 argument kind `splat`, R-CANON-19)
            return {"kind": "splat", "value": s.vid_for(named(a)[0])}
        if ty in ("string_literal", "character_literal", "prefixed_string_literal") and self.pattern_call(a) is not None:
            # a literal pattern operand of a string operation (FE-julia-pattern-arg, IR 2 F3): a value whose literal
            # type is known, with its literal kind; the engine decides pattern versus constant operand
            vid = s.vid_for(a)
            out = {"kind": "value", "value": vid,
                   "literal_kind": "char" if ty == "character_literal" else
                   ("regex" if ty == "prefixed_string_literal" and self.t(a).startswith("r") else
                    ("string" if ty == "string_literal" else "other")),
                   "operand_role": "pattern", "x_literal": self.t(a)}
            return out
        if ty in LITERALS and ty not in ("string_literal",) or (ty == "string_literal" and not child_of_type(a, "string_interpolation")):
            out = {"kind": "literal", "literal": self.t(a)}
            lk = {"integer_literal": "integer", "float_literal": "float", "string_literal": "string",
                  "character_literal": "char", "boolean_literal": "bool", "prefixed_string_literal": "other"}.get(ty)
            if lk:
                out["literal_kind"] = lk
            return out
        if ty == "quote_expression" and named(a) and named(a)[0].type == "identifier":
            return {"kind": "literal", "literal": self.t(a), "literal_kind": "symbol"}
        if ty == "unary_expression" and self.is_scalar_literal(a):
            return {"kind": "literal", "literal": self.t(a)}
        if ty == "operator":
            return {"kind": "function", "name": self.t(a)}
        if ty == "call_expression":
            f = a.children[0]
            pos, kw, do = call_args(self.src, a)
            if f.type == "operator" and len(pos) == 1 and not kw:
                return {"kind": "function", "name": self.t(f), "curried": True}
            nm, sp, q, nn = callee_parts(self.src, a)
            if nm in CURRYING_FUNS and len(pos) == 1 and not kw and self.looks_function_position(a):
                # `filter(endswith(".md"), xs)`: a curried predicate (Base.Fix2) passed as the function argument
                # (FE-curried-predicate); the `endswith(".md")` call stays its own candidate site
                out = {"kind": "function", "name": nm, "curried": True}
                rs = self.root_site_at(a)
                if rs is not None:
                    out["x_site"] = rs.id
                return out
            if nm in ("Returns", "Fix1", "Fix2", "Base.Fix1", "Base.Fix2", "ComposedFunction"):
                return {"kind": "function", "name": self.t(a)}
        if ty == "identifier":
            name = self.t(a)
            decl, sc, prm = self.resolve(name, a)
            if decl is None and (name in self.functions or name in KNOWN_FUNCTION_ARGS or
                                 (name not in self.globals and not name[:1].isupper() and self.looks_function_position(a))):
                return {"kind": "function", "name": name}
        if ty == "unary_expression":
            op, _ = cst.op_text(self.src, a)
            inner = named(a)[-1] if named(a) else None
            if op == "!" and inner is not None and inner.type == "identifier" and self.resolve(self.t(inner), inner)[0] is None:
                return {"kind": "function", "name": self.t(a)}
        if ty == "binary_expression":
            op, _ = cst.op_text(self.src, a)
            if op == "∘":
                return {"kind": "function", "name": self.t(a)}
            if op == "=>":
                # a Pair written as an argument (`Dict(:a => 1, ...)`): one element, not a sequence operand
                return {"kind": "other", "text": self.t(a)[:80], "x_pair": True}
            if op in ("+", "-", "*", "÷", "%", "<<", ">>", "/", "^"):
                # arithmetic without dots is not a sequence operation (R-EXCL-9 is the engine's); a number here
                return {"kind": "variable", "name": self.t(a), "constant": False}
        if ty == "unary_expression":
            op, _ = cst.op_text(self.src, a)
            if op == "-":
                return {"kind": "variable", "name": self.t(a), "constant": False}
        return {"kind": "value", "value": s.vid_for(a)}

    def pattern_call(self, a):
        """The string-operation call whose pattern operand `a` is (`endswith(s, ".json")`, `occursin("ab", s)`,
        `startswith(".md")` curried), or None."""
        p = a.parent
        if p is None or p.type != "argument_list" or p.parent is None or p.parent.type != "call_expression":
            return None
        nm, sp, q, _ = callee_parts(self.src, p.parent)
        if nm not in PATTERN_FUNS:
            return None
        pos, kw, _ = call_args(self.src, p.parent)
        if a not in pos:
            return None
        i = pos.index(a)
        slot = PATTERN_FUNS[nm]
        if len(pos) == 1 and nm in CURRYING_FUNS:     # curried form: the only argument is the pattern
            return p.parent
        return p.parent if i == slot else None

    def looks_function_position(self, a):
        """An unbound lower-case identifier as the first of several positional arguments
        (`count(iseven, v)`, `map(f, v)`): Julia's convention for function arguments."""
        p = a.parent
        if p is None or p.type != "argument_list":
            return False
        pos = [c for c in named(p) if c.type not in ("named_argument",)]
        return len(pos) >= 2 and pos[0] == a

    def closure_obj(self, a, do_block=False):
        params, body = [], None
        if a.type == "arrow_function_expression":
            p = a.children[0]
            if p.type == "identifier":
                params = [self.t(p)]
            elif p.type in ("tuple_expression", "parenthesized_expression", "argument_list"):
                params = [self.t(x) for x in named(p)]
            body = named(a)[-1]
        elif a.type == "do_clause":
            al = child_of_type(a, "argument_list")
            params = [self.t(x) for x in named(al)] if al is not None else []
            stmts = [c for c in named(a) if c.type not in ("argument_list",)]
            body = stmts[-1] if len(stmts) == 1 else None
        c = {"params": len(params), "shape": self.shape(body, params), "lvl": "P1"}
        inner = []
        for x in cst.walk(a):
            s = self.site_of_node.get(self.key(x))
            if s is not None:
                inner.append(s.id)
        if inner:
            c["body_sites"] = inner
        # captured variables written in the closure body
        wrote = False
        for x in cst.walk(a):
            if x.type in ("assignment", "compound_assignment_expression") and named(x):
                lhs = named(x)[0]
                if lhs.type == "identifier" and self.t(lhs) not in params:
                    decl, sc, prm = self.resolve(self.t(lhs), lhs)
                    if sc is not None and sc.node is not a:
                        wrote = True
        if wrote:
            c["captures_mutable"] = True
        return c

    def shape(self, body, params):
        if body is None:
            return {"kind": "other"}
        b = strip_parens(body)
        P = set(params)
        if b.type == "identifier" and self.t(b) in P and len(params) == 1:
            return {"kind": "identity"}
        if b.type == "binary_expression" and len(params) == 2:
            op, _ = cst.op_text(self.src, b)
            ops = [c for c in named(b) if c.type != "operator"]
            if len(ops) == 2 and [self.t(x) for x in ops] == params:
                return {"kind": "binop", "op": op}
            if op in ("<", ">", "isless") and all(x.type == "field_expression" for x in ops):
                return {"kind": "key_compare"}
        if b.type == "call_expression" and len(params) == 2:
            nm, sp, q, nn = callee_parts(self.src, b)
            pos, kw, do = call_args(self.src, b)
            if [self.t(x) for x in pos] == params and nm in ("min", "max", "+", "*", "vcat", "union", "intersect"):
                return {"kind": "binop", "op": nm}
        if len(params) == 1:
            p0 = params[0]
            if b.type == "field_expression" and named(b) and self.t(named(b)[0]) == p0:
                return {"kind": "projection"}
            if b.type == "index_expression" and named(b) and self.t(named(b)[0]) == p0:
                return {"kind": "projection"}
            if b.type == "unary_expression":
                op, _ = cst.op_text(self.src, b)
                inner = strip_parens(named(b)[-1]) if named(b) else None
                if op == "!" and inner is not None and inner.type == "call_expression":
                    nm, _, _, _ = callee_parts(self.src, inner)
                    if nm in ("isnothing", "ismissing"):
                        return {"kind": "has_value"}
                if op == "!":
                    return {"kind": "predicate"}
            if b.type == "binary_expression":
                op, _ = cst.op_text(self.src, b)
                if op in CMP_OPS | EQ_OPS | {"&&", "||", "in", "∈", "isa", "<:"}:
                    if op in ("!==", "!=") and any(self.t(x) == "nothing" for x in named(b)):
                        return {"kind": "has_value"}
                    return {"kind": "predicate"}
            if b.type == "call_expression":
                nm, sp, q, nn = callee_parts(self.src, b)
                pos, kw, do = call_args(self.src, b)
                if nm == "something":
                    return {"kind": "deref"}
                if nm and PRED_FUNS.match(nm):
                    return {"kind": "predicate"}
                if len(pos) == 1 and self.t(strip_parens(pos[0])) == p0:
                    return {"kind": "projection"}
        return {"kind": "other"}

    # ------------------------------------------------------------------ chains (ir.md section 6)
    def build_chain(self, s):
        if (s.extra or {}).get("pattern"):
            lhs, rhs = named(s.node)[0], named(s.node)[-1]
            op, on = cst.op_text(self.src, s.node)
            rs = strip_parens(rhs)
            stages = []
            recv = self.chain_stages(s, rs, stages) if self.stage_name(rs) is not None else s.vid_for(rs)
            stages.append({"name": "=", "spelled": self.t(s.node)[:80], "syntax": "pattern", "receiver": recv,
                           "args": [], "arity": len(named(lhs)), "anchor": self.src.anchor(on), "lvl": "P1"})
            s.stage_anchor_nodes = getattr(s, "stage_anchor_nodes", []) + [on]
            s.fact["chain"] = {"stages": stages, "lvl": "P1"}
            s.anchor_node = on
            s.fact["result"] = {"use": "bound", "lvl": "P1",
                                "binding": {"name": ",".join(self.t(x) for x in named(lhs)), "lvl": "P1"}}
            return
        if (s.extra or {}).get("swap"):
            lhs = named(s.node)[0]
            L = named(lhs)
            obj = named(L[0])[0]
            v = s.vid_for(obj)
            args = [{"kind": "index", "value": v, "index": self.index_nf(s, named(named(x)[1])[0], {}, None), "lvl": "P1"} for x in L]
            br = named(L[0])[1].children[0]
            s.fact["chain"] = {"stages": [{"name": "=", "spelled": self.t(s.node), "syntax": "operator", "args": args,
                                           "arity": 2, "anchor": self.src.anchor(br), "lvl": "P1", "x_tuple_swap": True}],
                               "lvl": "P1"}
            s.anchor_node = br
            s.fact["result"] = {"use": "discarded" if not self.is_last_expression(s.node) else "returned", "lvl": "P1"}
            return
        stages = []
        out = self.chain_stages(s, s.node, stages)
        s.fact["chain"] = {"stages": stages, "lvl": "P1"}
        last = stages[-1] if stages else None
        if last is not None:
            s.anchor_node = s.stage_anchor_nodes[-1]
        s.fact["result"] = self.result_of(s, s.node)
        g = self.guarded_access(s, stages)
        if g is not None:
            # IR 2 F9: the size query only guards an access of the same source by the same index
            s.fact["result"] = {"use": "guard", "site": g, "lvl": "P1"}
        into = self.into_p2(s, stages)
        if into is not None:
            s.fact["result"]["into"] = into

    def chain_stages(self, s, n, stages):
        """Append the stages of the chain ending at candidate `n` (data-flow order); return its ref."""
        if not hasattr(s, "stage_anchor_nodes"):
            s.stage_anchor_nodes = []
        n = strip_parens(n)
        sn = self.stage_name(n)
        if sn is None:
            if self.is_generator(n) or self.is_bare_generator_args(n):
                return self.generator_stage(s, n, stages)
            return s.vid_for(n)
        name, sp, q, nn, syn = sn
        st = {"name": name, "spelled": sp or name, "syntax": syn, "lvl": "P1"}
        if q:
            st["qualifier"] = q
        if syn == "subscript":
            obj, vec = named(n)[0], named(n)[1]
            recv = self.chain_stages(s, obj, stages) if self.flows_into(strip_parens(obj), n) else s.vid_for(obj)
            st["receiver"] = recv
            items = named(vec)
            st["args"] = [self.subscript_arg(s, x, recv) for x in items]
            st["arity"] = len(items)
            if self.subscript_is_assign_target(n):
                st["mode"] = "readwrite" if n.parent.type == "compound_assignment_expression" else "write"
        elif syn == "pipe":
            lhs = named(n)[0]
            recv = self.chain_stages(s, lhs, stages) if self.flows_into(strip_parens(lhs), n) else s.vid_for(lhs)
            st["receiver"] = recv
            st["args"] = []
            st["arity"] = 0
        elif syn == "operator":
            ops = [c for c in named(n) if c.type != "operator"]
            args = []
            if name == "*" and self.string_concat_level(n) == "P2":
                s.fact["lvl"] = "P2"            # the candidate is only visible with type facts
            for i, x in enumerate(ops):
                if (i == len(ops) - 1 or name == "*") and self.flows_into(strip_parens(x), n):
                    args.append({"kind": "stage", "stage": self.chain_stages(s, x, stages)})
                else:
                    args.append(self.arg_obj(s, x))
            st["args"] = args
            st["arity"] = len(ops)
        elif syn == "macro":
            ma = macro_args(n)
            target = ma[0] if ma else None
            if target is not None and target.type == "index_expression":
                obj, vec = named(target)[0], named(target)[1]
                recv = self.chain_stages(s, obj, stages) if self.flows_into(strip_parens(obj), target) else s.vid_for(obj)
                st["receiver"] = recv
                st["args"] = [self.subscript_arg(s, x, recv) for x in named(vec)]
                st["arity"] = len(named(vec))
            else:
                st["args"] = [self.arg_obj(s, x) for x in ma]
                st["arity"] = len(ma)
        elif n.type in ("vector_expression", "matrix_expression"):
            args = []
            for e in self.literal_elements(n):
                inner = strip_parens(named(e)[0]) if e.type == "splat_expression" and named(e) else strip_parens(e)
                if self.flows_into(inner, n):
                    a = {"kind": "stage", "stage": self.chain_stages(s, inner, stages)}
                    if e.type == "splat_expression":
                        a["x_splat"] = True
                    args.append(a)
                elif e.type == "splat_expression":
                    args.append({"kind": "splat", "value": s.vid_for(inner)})
                elif n.type == "vector_expression":
                    # an element of `[xs..., y]` is an element, not a sequence source (R-CANON-19)
                    args.append({"kind": "other", "text": self.t(e)[:80], "x_element": True})
                else:
                    args.append(self.arg_obj(s, e))
            st["args"] = args
            st["arity"] = len(args)
            st["x_literal"] = "[...]" if n.type == "vector_expression" else "[;]"
        elif name == "ccall" and syn == "call" and self.ccall_conversions(n):
            conv = {self.key(a): ts for a, ts in self.ccall_conversions(n)}
            pos, kw, do = call_args(self.src, n)
            args = []
            for x in pos[3:]:
                xs = strip_parens(x)
                a = self.arg_obj(s, x)
                if self.key(xs) in conv:
                    if a.get("kind") != "value":
                        a = {"kind": "value", "value": s.vid_for(xs)}
                    a["implicit_conversion"] = {"to": "pointer", "param_type": conv[self.key(xs)],
                                                "anchor": self.src.anchor(xs, self.t(xs).split("(")[0][:40])}
                args.append(a)
            st["args"] = args
            st["arity"] = len(pos)
            st["x_ccall_target"] = self.t(pos[0])[:80] if pos else None
        else:
            pos, kw, do = call_args(self.src, n)
            args = []
            if do is not None:
                args.append({"kind": "closure", "closure": self.closure_obj(do, True), "x_do_block": True})
            pslot = POSITION_ARG.get(name)
            for i_arg, x in enumerate(pos):
                xs = strip_parens(x)
                if pslot is not None and i_arg == pslot:
                    args.append(self.position_arg(s, xs))
                    continue
                if self.flows_into(xs, n):
                    args.append({"kind": "stage", "stage": self.chain_stages(s, xs, stages)})
                elif self.is_generator(xs) or self.is_bare_generator_args(xs):
                    args.append(self.generator_arg(s, xs, stages))
                else:
                    args.append(self.arg_obj(s, x))
            al = child_of_type(n, "argument_list")
            if al is not None and self.is_bare_generator_args(al):
                args.append(self.generator_arg(s, al, stages))
            for kname, kv in kw:
                inner = self.arg_obj(s, kv) if kv is not None else {"kind": "other", "text": kname}
                args.append({"kind": "keyword", "keyword": kname, "arg": inner})
            st["args"] = args
            st["arity"] = len(pos) + (1 if do is not None else 0)
        st["anchor"] = self.src.anchor(nn)
        if syn in ("call", "pipe", "constructor"):
            # IR 2 stage.decl (F6): a callee defined in this file (P1) or imported by name from a module (P2)
            org = self.callee_origin(name, q)
            if org and org.get("origin") in ("repo", "third_party", "std") and (org.get("origin") != "std" or q is None):
                d = {"qualified": sp or name, "origin": org["origin"], "kind": "function",
                     "lvl": org.get("x_lvl", "P1")}
                if org["origin"] == "repo" and q is None and name in self.own_defs and "x_via" not in org:
                    d["path"] = self.src.path
                    d["line"] = self.own_defs[name]
                if org.get("module"):
                    d["module"] = org["module"]
                if org.get("x_via"):
                    d["x_via"] = org["x_via"]
                st["decl"] = d
        stages.append(st)
        s.stage_anchor_nodes.append(nn)
        return f"stage:{len(stages) - 1}"

    ONE_D_EAGER = {"collect", "diff", "vcat", "map", "filter", "sort", "reverse", "unique", "accumulate", "cumsum", "cumprod",
                   "circshift", "Vector", "Array"}

    def into_p2(self, s, stages):
        """Container a materialising chain produces, by local inference at P2: `collect` of anything,
        and the eager Base operations of ONE_D_EAGER over a one-dimensional input, yield a Vector."""
        last = stages[-1] if stages else None
        if last is None or last.get("name") not in self.ONE_D_EAGER:
            return None
        if last["name"] in ("collect", "Vector"):
            t = self.type_fact("Vector{Any}", "inference")
            t.pop("element", None)
            return t
        # the principal input: first value argument or the previous stage's chain origin
        for a in last.get("args", []):
            if a.get("kind") == "value":
                v = next((x for x in s.values if x["vid"] == a["value"]), None)
                for t in (v or {}).get("types", []):
                    h, _ = jtypes.head_params(t.get("canonical", ""))
                    if h in ("Vector", "UnitRange", "StepRange", "Base.OneTo", "OneTo", "BitVector"):
                        el = jtypes.element(t.get("canonical", "")) if last["name"] not in ("map",) else None
                        tt = self.type_fact(f"Vector{{{el}}}" if el else "Vector{Any}", "inference")
                        if not el:
                            tt.pop("element", None)
                        return tt
                break
        return None

    def generator_arg(self, s, gen, stages):
        ref = self.generator_stage(s, gen, stages)
        a = {"kind": "stage", "stage": ref}
        cs = self.site_of_node.get(self.key(gen))
        if cs is not None:
            a["x_comprehension"] = cs.id
        return a

    def generator_stage(self, s, gen, stages):
        """A generator argument of a call: its header stages, then a comprehension_clause stage."""
        fcs = cst.children_of_type(gen, "for_clause")
        ref = None
        elem = None
        for c in named(gen):
            if c.type not in ("for_clause", "if_clause"):
                elem = c
                break
        params = []
        for fc in fcs:
            for fb in cst.children_of_type(fc, "for_binding"):
                nm = named(fb)
                if len(nm) >= 2:
                    params += [x for x, _ in self.lhs_names(nm[0])]
                    it = strip_parens(nm[-1])
                    if self.stage_name(it) is not None:
                        ref = self.chain_stages(s, it, stages)
                    else:
                        ref = s.vid_for(it)
        filters = sum(len(cst.children_of_type(fc, "if_clause")) for fc in fcs) + len(cst.children_of_type(gen, "if_clause"))
        forkw = fcs[0].children[0] if fcs else gen
        ifs = [ic for fc in fcs for ic in cst.children_of_type(fc, "if_clause")] + cst.children_of_type(gen, "if_clause")
        for ic in ifs:
            cond = named(ic)[0] if named(ic) else None
            stages.append({"name": "if", "syntax": "comprehension_clause", "receiver": ref, "lvl": "P1",
                           "args": [{"kind": "closure", "closure": {"params": len(params), "shape": self.shape(cond, params) if cond is not None else {"kind": "other"}, "lvl": "P1"}}],
                           "anchor": self.src.anchor(ic.children[0])})
            s.stage_anchor_nodes.append(ic.children[0])
            ref = f"stage:{len(stages) - 1}"
        st = {"name": "for", "syntax": "comprehension_clause", "receiver": ref, "lvl": "P1",
              "args": [{"kind": "closure", "closure": {"params": len(params), "shape": self.shape(elem, params), "lvl": "P1"}}],
              "anchor": self.src.anchor(forkw), "x_filters": filters}
        cs = self.site_of_node.get(self.key(gen))
        if cs is not None:
            st["comprehension_of"] = cs.id
        stages.append(st)
        s.stage_anchor_nodes.append(forkw)
        return f"stage:{len(stages) - 1}"

    def position_arg(self, s, x):
        """A position argument of insert!/deleteat!/splice!: `position` when it holds another site's
        result, else an index in normal form."""
        if x.type == "identifier":
            b, info = self.binding_for(x, x)
            init = (b or {}).get("init") or {}
            if init.get("kind") == "site_result":
                return {"kind": "position", "site": init["site"], "value": self.t(x), "lvl": "P1"}
            # a position destructured out of another site's result (`partix, ix = ua.ix_to_partix[i]`;
            # FE-held-position-destructure)
            decl, sc, prm = self.resolve(self.t(x), x)
            if decl == "local" and sc is not None:
                asg = [a for a in sc.assigns.get(self.t(x), []) if a[0] < x.start_byte]
                if asg and asg[-1][3].type in ("open_tuple", "tuple_expression") and asg[-1][2] is not None:
                    rs = self.root_site_at(asg[-1][2])
                    if rs is not None:
                        return {"kind": "position", "site": rs.id, "value": self.t(x), "lvl": "P1",
                                "x_destructured": True}
        rs = self.root_site_at(x)
        if rs is not None:
            return {"kind": "position", "site": rs.id, "lvl": "P1"}
        return {"kind": "index", "index": self.index_nf(s, x, {}, None), "lvl": "P1"}

    def subscript_arg(self, s, x, recv):
        x = strip_parens(x)
        if x.type == "range_expression" or (x.type == "operator" and self.t(x) == ":"):
            base = recv if not str(recv).startswith("stage:") else None
            d = self.range_arg(s, x, base)
            out = {"kind": "range", "lvl": "P1"}
            if base:
                out["value"] = base
            out.update(d)
            return out
        base = recv if not str(recv).startswith("stage:") else None
        ivs = set(getattr(s, "all_ivars", None) or ()) if s.construct == "loop" else set()
        if ivs and self.mentions_ivar(x, ivs):
            # a loop-header subscript by a variable of the enclosing loop (`for x in m[i]`): normal form in it
            return {"kind": "index", "index": self.index_nf(s, x, ivs, None)}
        key = self.literal_key(x)
        if key is not None:
            # a non-integer literal key (`d[:x]`, `d["k"]`): IR 2 index `key`, never reduced to {var: true}
            return {"kind": "index", "index": {"key": key, "x_spelled": self.t(x)}, "lvl": "P1"}
        if x.type == "identifier" and self.t(x) in ("begin",):
            d = {"kind": "index", "index": {"terms": [], "const": 0, "k": "literal"}}
        else:
            d = {"kind": "index", "index": self.index_nf(s, x, {}, None)}
        if x.type in ("identifier", "field_expression") and self.t(x) not in ("end", "begin") and \
                d["index"].get("var") and not d["index"].get("constant"):
            # the index expression's value, so that its type (String key versus integer position) is known
            d["index"]["value"] = s.vid_for(x)
        return d

    def literal_key(self, x):
        x = strip_parens(x)
        if x.type in ("string_literal", "prefixed_string_literal"):
            return "string"
        if x.type == "quote_expression":
            return "symbol"
        if x.type == "character_literal":
            return "char"
        if x.type in ("float_literal", "boolean_literal"):
            return "other"
        return None

    def pos_spec(self, s, e, base_vid, upper):
        """bound_spec of a range end: {base, offset, k} relative to the subscripted value."""
        e = strip_parens(e)
        if e.type == "integer_literal":
            k = int(self.t(e).replace("_", ""), 0)
            return {"base": "start", "offset": (k if upper else k - 1), "k": "literal"}
        if e.type == "identifier" and self.t(e) in ("end",):
            return {"base": "end", "offset": 0, "k": "literal"}
        if e.type == "identifier" and self.t(e) == "begin":
            return {"base": "start", "offset": 0, "k": "literal"}
        if e.type == "binary_expression":
            op, _ = cst.op_text(self.src, e)
            ops = [c for c in named(e) if c.type != "operator"]
            if op in ("+", "-") and len(ops) == 2 and strip_parens(ops[1]).type == "integer_literal":
                k = int(self.t(strip_parens(ops[1])))
                k = k if op == "+" else -k
                inner = strip_parens(ops[0])
                if inner.type == "identifier" and self.t(inner) == "end":
                    return {"base": "end", "offset": k, "k": "literal"}
                if inner.type == "identifier" and self.t(inner) == "begin":
                    return {"base": "start", "offset": k + (1 if upper else 0), "k": "literal"}
                if self.is_size_of(inner, None):
                    return {"base": "end", "offset": k, "k": "literal"}
        if self.is_size_of(e, None):
            return {"base": "end", "offset": 0, "k": "literal"}
        k = "variable"
        if e.type == "identifier":
            decl, sc, prm = self.resolve(self.t(e), e)
            if decl == "global" and self.t(e).isupper():
                k = "constant"
        return {"base": "var", "k": k}

    def range_parts(self, x):
        """[lo, hi] or [lo, step, hi] of a range expression (`a:s:b` parses as `(a:s):b`)."""
        parts = named(x)
        if len(parts) == 2 and strip_parens(parts[0]).type == "range_expression" and parts[0].type == "range_expression":
            inner = named(parts[0])
            if len(inner) == 2:
                return [inner[0], inner[1], parts[1]]
        return parts

    def range_arg(self, s, x, base):
        x = strip_parens(x)
        if x.type == "operator":   # a bare colon: the whole dimension
            return {"lo": {"base": "start", "offset": 0, "k": "literal"}, "hi": {"base": "end", "offset": 0, "k": "literal"},
                    "x_colon": True}
        parts = self.range_parts(x)
        if len(parts) == 2:
            return {"lo": self.pos_spec(s, parts[0], base, False), "hi": self.pos_spec(s, parts[1], base, True)}
        if len(parts) == 3:
            step = strip_parens(parts[1])
            if step.type == "integer_literal" or (step.type == "unary_expression" and self.is_scalar_literal(step)):
                sp = {"base": "absent", "offset": int(self.t(step).replace(" ", "")), "k": "literal"}
            else:
                sp = {"base": "var", "k": "variable"}
            return {"lo": self.pos_spec(s, parts[0], base, False), "hi": self.pos_spec(s, parts[2], base, True), "step": sp}
        return {"lo": {"base": "var", "k": "variable"}, "hi": {"base": "var", "k": "variable"}}

    def is_size_of(self, e, of_name):
        """`length(x)`, `lastindex(x)`, `size(x, d)`, `size(x)[d]`, or a local initialised from one."""
        e = strip_parens(e)
        if e.type == "call_expression":
            nm, sp, q, nn = callee_parts(self.src, e)
            pos, kw, do = call_args(self.src, e)
            if nm in ("length", "lastindex", "size", "ncodeunits") and pos:
                return of_name is None or self.t(strip_parens(pos[0])) == of_name
        return False

    def size_target(self, e):
        """The node whose size `e` measures (length(a) -> a), following one local `n = length(a)`."""
        e = strip_parens(e)
        if e.type == "call_expression":
            nm, sp, q, nn = callee_parts(self.src, e)
            pos, kw, do = call_args(self.src, e)
            if nm in ("length", "lastindex", "size", "ncodeunits") and pos:
                return strip_parens(pos[0]), None
        if e.type == "identifier":
            name = self.t(e)
            decl, sc, prm = self.resolve(name, e)
            if decl == "local" and sc is not None:
                asg = [a for a in sc.assigns.get(name, []) if a[0] < e.start_byte]
                if len(asg) == 1 and asg[0][2] is not None and asg[0][1].type == "assignment":
                    rhs = strip_parens(asg[0][2])
                    t, _ = self.size_target(rhs)
                    if t is not None:
                        return t, name
                    # `ncols = length(colptr) - 1` (FE-bound-local-size): size plus a constant offset
                    if rhs.type == "binary_expression" and cst.op_text(self.src, rhs)[0] in ("+", "-"):
                        ops = [c for c in named(rhs) if c.type != "operator"]
                        if len(ops) == 2 and strip_parens(ops[1]).type == "integer_literal":
                            t, _ = self.size_target(ops[0])
                            if t is not None and strip_parens(ops[0]).type == "call_expression":
                                return t, name
        return None, None

    def size_local_rhs(self, e):
        """For a local initialised once from a size plus a constant (`n = length(a) - 1`): its defining expression."""
        name = self.t(e)
        decl, sc, prm = self.resolve(name, e)
        if decl != "local" or sc is None:
            return None
        asg = [a for a in sc.assigns.get(name, []) if a[0] < e.start_byte]
        if len(asg) == 1 and asg[0][2] is not None and asg[0][1].type == "assignment" and \
                len(sc.assigns.get(name, [])) == 1:
            rhs = strip_parens(asg[0][2])
            if rhs.type == "binary_expression":
                return rhs
        return None

    # ------------------------------------------------------------------ index normal form (ir.md 7.4)
    def linear(self, e, ivars):
        """Linear form of an index expression: (terms {ivar: coef}, const, end_count, ok, size_targets)."""
        e = strip_parens(e)
        if e.type == "integer_literal":
            return {}, int(self.t(e).replace("_", "")), 0, True, []
        if e.type == "identifier":
            nm = self.t(e)
            if nm in ivars:
                return {nm: 1}, 0, 0, True, []
            if nm == "end":
                return {}, 0, 1, True, []
            if nm == "begin":
                return {}, 1, 0, True, []
            t, via = self.size_target(e)
            if t is not None:
                srhs = self.size_local_rhs(e)
                if srhs is not None and getattr(self, "_subst_depth", 0) < 4:
                    self._subst_depth = getattr(self, "_subst_depth", 0) + 1
                    try:
                        r = self.linear(srhs, ivars)
                    finally:
                        self._subst_depth -= 1
                    if r[3]:
                        return r
                return {}, 0, 1, True, [t]
            der = getattr(self, "_cur_derived", None) or {}
            if nm not in der and getattr(self, "_lin_invariants", None) is not None and nm not in ("end", "begin"):
                # a loop-invariant variable offset (`D[r-j+2]`, FE-index-nf-variable-base): kept out of the terms
                # and reported in x_offset_vars; the shape in the induction variables stays visible
                self._lin_invariants.append(nm)
                return {}, 0, 0, True, []
            if nm in der and getattr(self, "_subst_depth", 0) < 4:
                # substitute a single-assignment local derived from induction variables (R-UNIT-3b)
                self._subst_depth = getattr(self, "_subst_depth", 0) + 1
                try:
                    return self.linear(der[nm], ivars)
                finally:
                    self._subst_depth -= 1
            return None, 0, 0, False, []
        if self.is_size_of(e, None):
            t, _ = self.size_target(e)
            return {}, 0, 1, True, [t] if t is not None else []
        if e.type == "unary_expression":
            op, _ = cst.op_text(self.src, e)
            inner = named(e)[-1] if named(e) else None
            if op == "-" and inner is not None:
                tr, c, en, ok, st = self.linear(inner, ivars)
                if ok:
                    return {k: (-v if isinstance(v, int) else v) for k, v in tr.items()}, -c, -en, True, st
            return None, 0, 0, False, []
        if e.type == "binary_expression":
            op, _ = cst.op_text(self.src, e)
            ops = [c for c in named(e) if c.type != "operator"]
            if len(ops) != 2:
                return None, 0, 0, False, []
            if op in ("+", "-"):
                t1, c1, e1, ok1, s1 = self.linear(ops[0], ivars)
                t2, c2, e2, ok2, s2 = self.linear(ops[1], ivars)
                if not (ok1 and ok2):
                    return None, 0, 0, False, []
                sg = 1 if op == "+" else -1
                tr = dict(t1)
                for k, v in t2.items():
                    if isinstance(v, int) and isinstance(tr.get(k, 0), int):
                        tr[k] = tr.get(k, 0) + sg * v
                    else:
                        tr[k] = "var"
                return tr, c1 + sg * c2, e1 + sg * e2, True, s1 + s2
            if op == "*":
                for a, b in ((ops[0], ops[1]), (ops[1], ops[0])):
                    a = strip_parens(a)
                    tb, cb, eb, okb, sb = self.linear(b, ivars)
                    if a.type == "integer_literal" and okb:
                        k = int(self.t(a))
                        return {x: (k * v if isinstance(v, int) else v) for x, v in tb.items()}, k * cb, k * eb, True, sb
                    if okb and tb and not self.mentions_ivar(a, ivars):
                        return {x: "var" for x in tb}, 0, 0, True, sb
        return None, 0, 0, False, []

    def mentions_ivar(self, n, ivars):
        return any(x.type == "identifier" and self.t(x) in ivars for x in cst.walk(n))

    def index_nf(self, s, e, ivars, mids):
        nf = self._index_nf(s, e, ivars, mids)
        # IR 2 section 16.3: the index kind as written
        if "terms" in nf and not nf["terms"]:
            nf.setdefault("k", "literal")
        elif nf.get("var"):
            names = self.const_names(e)
            if names:
                nf.update(constant=True, names=names, k="constant")
            else:
                nf.setdefault("k", "variable")
        return nf

    def reads_element_via_local(self, e, ivars):
        """The index reads an element through a derived local (`a[ki+i]` with `ki = kdiag[i] - i`): a
        data-dependent position (FE-index-nf-indirect-local)."""
        if not ivars:
            return False
        der = getattr(self, "_cur_derived", None) or {}
        for x in cst.walk(e):
            if x.type == "identifier" and self.t(x) in der:
                if any(y.type == "index_expression" for y in cst.walk(der[self.t(x)])):
                    return True
        return False

    def const_names(self, e):
        """Names of Julia `const` globals of this file that make up an index expression (with literals and
        arithmetic only), or None."""
        e = strip_parens(e)
        names = []
        for x in cst.walk(e):
            if x.type == "identifier":
                nm = self.t(x)
                if nm not in self.consts or self.resolve(nm, x)[0] not in ("global", None):
                    return None
                names.append(nm)
            elif x.is_named and x.type not in ("integer_literal", "binary_expression", "operator", "parenthesized_expression",
                                               "unary_expression"):
                return None
        return names or None

    def _index_nf(self, s, e, ivars, mids):
        e = strip_parens(e)
        if mids:
            if e.type == "identifier" and self.t(e) in mids:
                return {"midpoint": mids[self.t(e)]}
        inv = None
        if ivars and self.mentions_ivar(e, ivars) and not any(x.type == "index_expression" for x in cst.walk(e)):
            self._lin_invariants = []
        try:
            tr, c, en, ok, targets = self.linear(e, ivars)
        finally:
            inv = self.__dict__.pop("_lin_invariants", None)
        if ok and inv and not tr:
            ok = False
        if ok and inv:
            nf = {"terms": [{"ivar": k, "coef": v} for k, v in tr.items() if v != 0], "const": c - (1 if en == 0 else en),
                  "x_offset_vars": sorted(set(inv))}
            if en > 0:
                nf["base"] = "end"
            return nf
        if ok:
            nf = {"terms": [{"ivar": k, "coef": v} for k, v in tr.items() if v != 0], "const": c}
            if en > 0:
                nf["base"] = "end"
                nf["const"] = c - en          # lastindex = end - 1
            elif not tr and en == 0:
                nf["const"] = c - 1           # 1-based literal index k is offset k-1 from the start
                if not nf["terms"]:
                    return nf
            return nf
        if self.mentions_ivar(e, ivars) or self.reads_element_via_local(e, ivars):
            for x in cst.walk(e):
                if x.type == "index_expression":
                    return {"indirect": True}
            if self.reads_element_via_local(e, ivars):
                return {"indirect": True}
            return {"unknown": True}
        return {"var": True}

    # ------------------------------------------------------------------ loops (ir.md section 7)
    def int_range_kind(self, it):
        """If `it` is an integer range over the positions of a source (or a counting range), return a
        descriptor dict; else None."""
        it = strip_parens(it)
        if it.type == "range_expression":
            parts = self.range_parts(it)
            if len(parts) == 2:
                return {"lo": parts[0], "hi": parts[1], "step": None, "node": it}
            if len(parts) == 3:
                return {"lo": parts[0], "hi": parts[2], "step": parts[1], "node": it}
            return None
        if it.type == "call_expression":
            nm, sp, q, nn = callee_parts(self.src, it)
            pos, kw, do = call_args(self.src, it)
            if nm in ("eachindex", "LinearIndices", "keys") and pos and nm != "keys":
                return {"of": strip_parens(pos[0]), "all": [strip_parens(p) for p in pos], "node": it}
            if nm == "axes" and pos:
                return {"of": strip_parens(pos[0]), "dim": self.t(pos[1]) if len(pos) > 1 else None, "node": it}
            if nm in ("reverse", "Iterators.reverse") or sp in ("Iterators.reverse",):
                if pos:
                    inner = self.int_range_kind(pos[0])
                    if inner is not None:
                        inner = dict(inner)
                        inner["reversed"] = True
                        inner["node"] = it
                        return inner
            if nm in ("eachrow", "eachcol"):
                return None
        if it.type == "identifier":
            name = self.t(it)
            decl, sc, prm = self.resolve(name, it)
            if decl == "local" and sc is not None:
                asg = [a for a in sc.assigns.get(name, []) if a[0] < it.start_byte]
                if len(asg) == 1 and asg[0][2] is not None and strip_parens(asg[0][2]).type == "range_expression":
                    return self.int_range_kind(asg[0][2])
        return None

    def loop_ivar_names(self, loop_root, at=None):
        names = set()
        for x in cst.walk(loop_root):
            if x.type == "for_statement":
                for fb in cst.children_of_type(x, "for_binding"):
                    nm = named(fb)
                    if len(nm) >= 2 and self.int_range_kind(nm[-1]) is not None:
                        names |= {a for a, _ in self.lhs_names(nm[0])}
                    elif len(nm) >= 2:
                        it = strip_parens(nm[-1])
                        if it.type == "call_expression" and callee_parts(self.src, it)[0] in ("enumerate", "pairs"):
                            first = strip_parens(nm[0])
                            if first.type in ("tuple_expression", "open_tuple", "parenthesized_expression") and named(first):
                                names.add(self.t(named(first)[0]))
            elif x.type == "while_statement":
                names |= set(self.while_ivars(x).keys())
            if x.type in LOOP_TYPES:
                names |= set(self.cursor_vars(x).keys())
        # names destructured from an induction variable (`mm, nn = k.I`): loop variables (R-UNIT-3a, IR 2 F4)
        for d in self.destructured(loop_root, names):
            names |= set(d["names"])
        return names

    def destructured(self, loop_root, ivars=None):
        """IR 2 `element.destructured` of the loop statement `loop_root`: names bound by destructuring an
        induction or element variable (`mm, nn = k.I`, `(a, b) = x`, `i, j = Tuple(k)`) in a statement of the
        body that is not inside a nested loop."""
        cache = self.__dict__.setdefault("_destr", {})
        key = self.key(loop_root)
        if key in cache:
            return cache[key]
        cache[key] = []
        if loop_root.type != "for_statement":
            return []
        loopvars = set()
        for fb in cst.children_of_type(loop_root, "for_binding"):
            nm = named(fb)
            if nm:
                loopvars |= {a for a, _ in self.lhs_names(nm[0])}
        out = []
        body = [c for c in named(loop_root) if c.type != "for_binding"]
        for st in body:
            if st.type != "assignment" or len(named(st)) < 2:
                continue
            lhs, rhs = named(st)[0], strip_parens(named(st)[-1])
            if lhs.type not in ("open_tuple", "tuple_expression"):
                continue
            src = rhs
            how = "tuple"
            if src.type == "field_expression" and len(named(src)) == 2 and self.t(named(src)[1]) == "I":
                src, how = named(src)[0], "cartesian"
            elif src.type == "call_expression" and callee_parts(self.src, src)[0] in ("Tuple",):
                pos, _, _ = call_args(self.src, src)
                src, how = (pos[0], "cartesian") if pos else (src, how)
            src = strip_parens(src)
            if src.type == "identifier" and self.t(src) in loopvars:
                out.append({"names": [a for a, _ in self.lhs_names(lhs)], "from": self.t(src), "how": how})
        cache[key] = out
        return out

    def elem_derived(self, loop_node, seeds):
        """Locals assigned in the loop body from expressions that read the element or induction variables, directly
        or through other such locals (transitive; any number of assignments)."""
        cache = self.__dict__.setdefault("_ederived", {})
        key = (self.key(loop_node), frozenset(seeds))
        if key in cache:
            return cache[key]
        asg = []
        for x in cst.walk(loop_node):
            if x.type in ("assignment", "compound_assignment_expression") and len(named(x)) >= 2 and not self.is_short_def(x):
                names = [a for a, _ in self.lhs_names(named(x)[0])]
                if names:
                    asg.append((names, named(x)[-1]))
        known = set(seeds)
        out = set()
        changed = True
        while changed:
            changed = False
            for names, rhs in asg:
                if all(nm in known for nm in names):
                    continue
                if any(y.type == "identifier" and self.t(y) in known for y in cst.walk(rhs)):
                    for nm in names:
                        if nm not in known:
                            known.add(nm)
                            out.add(nm)
                            changed = True
        cache[key] = out
        return out

    def derived_locals(self, loop_root, ivars):
        """Single-assignment locals of the loop body whose defining expression reads an induction variable
        (`i = n + 2 - it`, `ki = kdiag[i] - i`): name -> defining expression (IR 2 loop `locals`)."""
        sc = self.scope_of(loop_root)
        out = {}
        changed = True
        known = set(ivars)
        cands = []
        for x in cst.walk(loop_root):
            if x.type == "assignment" and len(named(x)) >= 2 and named(x)[0].type == "identifier" and \
                    not self.is_short_def(x):
                cands.append(x)
        while changed:
            changed = False
            for x in cands:
                nm = self.t(named(x)[0])
                if nm in out or nm in ivars:
                    continue
                if sum(1 for y in cands if self.t(named(y)[0]) == nm) != 1:
                    continue
                if any(a[0] > loop_root.end_byte or a[0] < loop_root.start_byte for a in sc.assigns.get(nm, [])
                       if a[1].type != "assignment"):
                    continue
                rhs = named(x)[-1]
                if any(y.type == "identifier" and self.t(y) in known for y in cst.walk(rhs)):
                    out[nm] = rhs
                    known.add(nm)
                    changed = True
        return out

    def cursor_vars(self, loop):
        """Variables that index a source in the loop body and are stepped by the body (`a[w] = ...;
        w += 1`): induction variables without a bound of their own."""
        if not hasattr(self, "_cv"):
            self._cv = {}
        k = self.key(loop)
        if k in self._cv:
            return self._cv[k]
        self._cv[k] = {}
        declared = set()
        if loop.type == "for_statement":
            for fb in cst.children_of_type(loop, "for_binding"):
                nm = named(fb)
                if nm:
                    declared |= {a for a, _ in self.lhs_names(nm[0])}
        else:
            declared |= set(self.while_ivars(loop).keys())
        idx_names = set()
        for x in cst.walk(loop):
            if x.type == "index_expression" and len(named(x)) > 1 and not self.is_typed_literal(x):
                for it in named(named(x)[1]):
                    it = strip_parens(it)
                    if it.type == "identifier":
                        idx_names.add(self.t(it))
                    elif it.type == "binary_expression" and cst.op_text(self.src, it)[0] in ("+", "-"):
                        a = strip_parens(named(it)[0])
                        if a.type == "identifier":
                            idx_names.add(self.t(a))
        out = {}
        for x in cst.walk(loop):
            if x.type in ("compound_assignment_expression", "assignment") and named(x):
                lhs = named(x)[0]
                if lhs.type != "identifier":
                    continue
                nm = self.t(lhs)
                if nm in declared or nm not in idx_names:
                    continue
                d = self.update_delta(x, nm, {})
                if isinstance(d, int):
                    out.setdefault(nm, []).append(x)
        # only variables initialised before the loop
        out = {nm: us for nm, us in out.items() if self.init_before(loop, nm) is not None}
        self._cv[k] = out
        return out

    def element_names(self, loop_root):
        names = set()
        for x in cst.walk(loop_root):
            if x.type == "for_statement":
                for fb in cst.children_of_type(x, "for_binding"):
                    nm = named(fb)
                    if len(nm) >= 2 and self.int_range_kind(nm[-1]) is None:
                        names |= {a for a, _ in self.lhs_names(nm[0])}
        return names

    def while_ivars(self, w):
        """Variables of a while loop's condition that the body updates: {name: [update nodes]}."""
        if not hasattr(self, "_wiv"):
            self._wiv = {}
        k = self.key(w)
        if k in self._wiv:
            return self._wiv[k]
        cond = w.child_by_field_name("condition")
        if cond is None:
            nm = named(w)
            cond = nm[0] if nm else None
        out = {}
        if cond is None:
            self._wiv[k] = out
            return out
        cnames = {self.t(x) for x in cst.walk(cond) if x.type == "identifier"}
        for x in cst.walk(w):
            if x.start_byte < cond.end_byte:
                continue
            if x.type in ("compound_assignment_expression", "assignment") and named(x):
                lhs = named(x)[0]
                for name, _ in self.lhs_names(lhs):
                    if name in cnames:
                        out.setdefault(name, []).append(x)
        self._wiv[k] = out
        return out

    def build_loop(self, s):
        s.all_ivars = self.loop_ivar_names(s.node)
        self._cur_derived = {}
        for x in cst.walk(s.node):
            if x.type in LOOP_TYPES:
                self._cur_derived.update(self.derived_locals(x, s.all_ivars))
        try:
            loop = self.loop_obj(s, s.node, outer=True)
        finally:
            der = self._cur_derived
            self._cur_derived = None
        loop.setdefault("accesses", []).extend(loop.pop("_bubble", []))
        destr = self.destructured(s.node)
        if destr:
            loop.setdefault("element", {})["destructured"] = destr
        idx_names = {self.t(y) for x in cst.walk(s.node) if x.type == "index_expression" and len(named(x)) > 1
                     for y in cst.walk(named(x)[1]) if y.type == "identifier"}
        der = {k: v for k, v in der.items() if k in idx_names}
        if der:
            loop["locals"] = [{"name": nm, "assigned_once": True, "before_loop": False, "expr": self.t(rhs)[:200],
                               "reads": sorted({self.t(y) for y in cst.walk(rhs) if y.type == "identifier" and
                                                self.t(y) in s.all_ivars}),
                               **({"index": self.index_nf(s, rhs, s.all_ivars, None)} if True else {})}
                              for nm, rhs in sorted(der.items())]
        s.fact["loop"] = loop
        s.anchor_node = s.node.children[0]
        # sites in the body (informative)
        body = []
        for x in cst.walk(s.node):
            o = self.site_of_node.get(self.key(x))
            if o is not None and o is not s:
                body.append(o.id)
        if body:
            loop["body_sites"] = body

    def loop_obj(self, s, node, outer=False, binding_index=0, ctx=None):
        """Loop object for a for/while statement (or the k-th binding of a multi-range for)."""
        ctx = ctx if ctx is not None else {"ivars": {}, "mids": {}, "elems": set()}
        lp = {"lvl": "P1"}
        kw = node.children[0]
        if not outer or binding_index > 0:
            lp["anchor"] = self.src.anchor(kw if binding_index == 0 else cst.children_of_type(node, "for_binding")[binding_index])
        ctx = {"ivars": dict(ctx["ivars"]), "mids": dict(ctx["mids"]), "elems": set(ctx["elems"]),
               "counters": set(ctx.get("counters", set())), "elem_types": dict(ctx.get("elem_types", {}))}
        if node.type == "for_statement":
            fbs = cst.children_of_type(node, "for_binding")
            if len(fbs) > 1 and binding_index == 0:
                lp["syntax"] = "for_multi"
            else:
                lp["syntax"] = "for_in"
            fb = fbs[binding_index]
            nm = named(fb)
            target, it = (nm[0], strip_parens(nm[-1])) if len(nm) >= 2 else (None, None)
            names = [a for a, _ in self.lhs_names(target)] if target is not None else []
            rk = self.int_range_kind(it) if it is not None else None
            if rk is not None and len(names) == 1:
                iv = self.range_ivar(s, names[0], rk, node, ctx)
                lp["induction"] = [iv]
                ctx["ivars"][names[0]] = iv
            elif it is not None:
                # for-each over a value or a pipeline
                if self.stage_name(it) is not None or self.is_generator(it):
                    stages = []
                    holder = Site.__new__(Site)
                    ref = self.header_chain(s, it, stages)
                    lp["header"] = {"stages": stages, "lvl": "P1"}
                    lp["iterates"] = ref
                else:
                    lp["iterates"] = s.vid_for(it)
                binding = "destructure" if target is not None and target.type in ("tuple_expression", "open_tuple", "parenthesized_expression") else "value"
                lp["element"] = {"names": names, "binding": binding}
                ctx["elems"] |= set(names)
                et = self.iter_element_type(it)
                if it.type == "call_expression" and callee_parts(self.src, it)[0] in ("enumerate", "pairs") and names:
                    ctx["counters"].add(names[0])
                    ctx["elems"].discard(names[0])
                    for nm_ in names[1:]:
                        ctx.setdefault("elem_types", {})[nm_] = et
                elif len(names) == 1:
                    ctx.setdefault("elem_types", {})[names[0]] = et
                elif et and et.startswith("Pair{"):
                    _, ps = jtypes.head_params(et)
                    for nm_, t_ in zip(names, ps):
                        ctx.setdefault("elem_types", {})[nm_] = t_
            if len(fbs) > binding_index + 1:
                inner = self.loop_obj(s, node, outer=False, binding_index=binding_index + 1, ctx=ctx)
                lp["loops"] = [inner]
                self.take_bubbles(lp, [inner])
                return lp
            body = [c for c in named(node) if c.type not in ("for_binding", "line_comment", "block_comment")]
            self.add_cursor_ivars(s, lp, node, ctx)
            self.analyse_body(s, lp, body, ctx, node)
        else:   # while
            lp["syntax"] = "while"
            cond = node.child_by_field_name("condition") or (named(node)[0] if named(node) else None)
            ivs, creads = self.while_induction(s, node, cond, ctx)
            if ivs:
                lp["induction"] = ivs
                for iv in ivs:
                    ctx["ivars"][iv["name"]] = iv
            if creads:
                lp["condition_reads"] = creads
            ce = self.empty_tested(cond)
            if ce is not None:
                # `while !isempty(st)`: a worklist / draining loop over st (IR 2 R-UNIT-3f)
                lp["condition_tests_empty"] = s.vid_for(ce)
            body = [c for c in named(node) if c != cond and c.type not in ("line_comment", "block_comment")]
            self.add_cursor_ivars(s, lp, node, ctx)
            if "element" in creads:
                deps = sorted(self.expr_depends(cond, ctx["elems"], set(ctx["ivars"]) | set(ctx["mids"])) & {"element"}) or ["element"]
                lp["_cond_exit"] = {"kind": "condition", "depends": deps, "lvl": "P1"}
            # condition accesses belong to the loop too
            self.analyse_body(s, lp, body, ctx, node, cond=cond)
            if "_cond_exit" in lp:
                lp["exits"].insert(0, lp.pop("_cond_exit"))
        return lp

    def add_cursor_ivars(self, s, lp, node, ctx):
        for name, ups in self.cursor_vars(node).items():
            if name in ctx["ivars"]:
                continue
            iv = {"name": name, "kind": "integer", "lvl": "P1"}
            src = self.indexed_source(node, name)
            of = s.vid_for(src) if src is not None else None
            iv["init"] = self.pos_of(s, self.init_before(node, name), of, ctx, as_bound=False)
            iv["bound"] = {"kind": "none"}
            us = []
            for u in ups:
                d = self.update_delta(u, name, {})
                uo = {"delta": d}
                if self.is_conditional(u, node):
                    uo["conditional"] = True
                us.append(uo)
            iv["updates"] = us
            lp.setdefault("induction", []).append(iv)
            ctx["ivars"][name] = iv

    def header_chain(self, s, it, stages):
        if self.is_generator(it):
            return self.generator_stage(s, it, stages)
        save = getattr(s, "stage_anchor_nodes", None)
        s.stage_anchor_nodes = []
        ref = self.chain_stages(s, it, stages)
        s.stage_anchor_nodes = save if save is not None else []
        return ref

    def range_ivar(self, s, name, rk, loop_node, ctx):
        iv = {"name": name, "kind": "integer", "lvl": "P1"}
        src = self.indexed_source(loop_node, name)
        of = s.vid_for(src) if src is not None else None
        if "of" in rk:
            target = rk["of"]
            ofv = s.vid_for(target)
            iv["range"] = s.vid_for(rk["node"])
            if rk.get("reversed"):
                iv["init"] = {"kind": "end", "of": ofv, "offset": -1}
                iv["bound"] = {"kind": "start", "of": ofv, "offset": 0, "inclusive": True}
                iv["updates"] = [{"delta": -1}]
            else:
                iv["init"] = {"kind": "start", "of": ofv, "offset": 0}
                iv["bound"] = {"kind": "end", "of": ofv, "offset": 0}
                iv["updates"] = [{"delta": 1}]
            if rk.get("dim"):
                iv["x_dim"] = rk["dim"]
            return iv
        lo, hi, step = rk["lo"], rk["hi"], rk["step"]
        iv["range"] = s.vid_for(rk["node"])
        delta = 1
        if step is not None:
            st = strip_parens(step)
            if st.type == "integer_literal":
                delta = int(self.t(st))
            elif st.type == "unary_expression" and self.is_scalar_literal(st):
                delta = int(self.t(st).replace(" ", ""))
            else:
                delta = "var"
        rev = rk.get("reversed")
        if rev:
            lo, hi = hi, lo
            delta = -delta if isinstance(delta, int) else delta
        if isinstance(delta, int) and delta < 0:
            iv["init"] = self.pos_of(s, lo, of, ctx, as_bound=False)
            iv["bound"] = self.pos_of(s, hi, of, ctx, as_bound=True, descending=True)
        else:
            iv["init"] = self.pos_of(s, lo, of, ctx, as_bound=False)
            iv["bound"] = self.pos_of(s, hi, of, ctx, as_bound=True)
        # IR 2 F2 (R-LOOP-4.2): the bound and initial expressions as written
        iv["bound"]["tokens"] = self.t(strip_parens(hi))[:200]
        iv["init"]["tokens"] = self.t(strip_parens(lo))[:200]
        iv["updates"] = [{"delta": delta}]
        return iv

    def indexed_source(self, loop_node, name):
        """The first source subscripted by `name` in the loop (positions are relative to it)."""
        for x in cst.walk(loop_node):
            if x.type == "index_expression" and not self.is_typed_literal(x):
                nm = named(x)
                if len(nm) >= 2 and any(y.type == "identifier" and self.t(y) == name for y in cst.walk(nm[1])):
                    return nm[0]
            if x.type == "call_expression":
                nm_, sp, q, nn = callee_parts(self.src, x)
                if nm_ in POSITION_ARG:
                    pos, kw, do = call_args(self.src, x)
                    pa = POSITION_ARG[nm_]
                    if len(pos) > pa and any(y.type == "identifier" and self.t(y) == name for y in cst.walk(pos[pa])):
                        return pos[0]
        return None

    def pos_of(self, s, e, of, ctx, as_bound, descending=False):
        """ivar_pos of a loop-range end or initial value, normalised relative to a source (ir.md 7.1)."""
        e = strip_parens(e)
        tr, c, en, ok, targets = self.linear(e, set(ctx["ivars"].keys()))
        if ok and tr and len(tr) == 1 and en == 0:
            (k, coef), = tr.items()
            if coef == 1:
                return {"kind": "ivar", "ivar": k, "offset": c}
        if ok and not tr:
            tgt = targets[0] if targets else None
            via = None
            if e.type == "identifier":
                t2, via = self.size_target(e)
            ofv = s.vid_for(tgt) if tgt is not None else of
            if en == 1:
                # lastindex-based: as a position `end - 1 + c`; as an inclusive upper bound `end + c`
                if as_bound and not descending:
                    d = {"kind": "end", "of": ofv, "offset": c}
                else:
                    d = {"kind": "end", "of": ofv, "offset": c - 1}
                    if descending:
                        d["inclusive"] = True
                if via:
                    d["via_local"] = via
                return d
            if en == 0:
                if of is not None or ofv is not None:
                    ofx = ofv or of
                    if as_bound and not descending:
                        return {"kind": "const", "value": c} if True else None
                    d = {"kind": "start", "of": ofx, "offset": c - 1}
                    if descending:
                        d["inclusive"] = True
                    return d
                return {"kind": "const", "value": c}
        if e.type == "identifier":
            return {"kind": "var", "name": self.t(e)}
        return {"kind": "var"}

    def while_induction(self, s, w, cond, ctx):
        ivs, creads = [], []
        if cond is None:
            return ivs, creads
        # iterate() cursor: `next = iterate(v)` before; `while next !== nothing` / `while (y = iterate(v, st)) !== nothing`
        it_call = None
        for x in cst.walk(w):
            if x.type == "call_expression" and callee_parts(self.src, x)[0] == "iterate":
                it_call = x
                break
        cond_ids = [x for x in cst.walk(cond) if x.type == "identifier"]
        if it_call is not None and any(self.t(x) == "nothing" for x in cond_ids):
            pos, kw, do = call_args(self.src, it_call)
            if pos:
                srcv = s.vid_for(pos[0])
                st = self.t(pos[1]) if len(pos) > 1 else "state"
                iv = {"name": st, "kind": "state", "of": srcv, "init": {"kind": "start", "of": srcv, "offset": 0},
                      "bound": {"kind": "end", "of": srcv, "offset": 0}, "updates": [{"delta": 1}], "lvl": "P1"}
                ivs.append(iv)
                creads.append("traversal")
                ctx.setdefault("cursor", {})[st] = srcv
                # destructured element names
                for x in cst.walk(w):
                    if x.type == "assignment" and named(x) and named(x)[0].type in ("tuple_expression", "parenthesized_expression", "open_tuple"):
                        names = [a for a, _ in self.lhs_names(named(x)[0])]
                        if st in names:
                            ctx["elems"] |= {a for a in names if a != st}
                            ctx["x_cursor_elems"] = [a for a in names if a != st]
                            et = self.iter_element_type(pos[0])
                            for a_ in names:
                                if a_ != st:
                                    ctx.setdefault("elem_types", {})[a_] = et
                return ivs, creads
        upd = self.while_ivars(w)
        names = list(upd.keys())
        # midpoints: assignments in the body of the form mid = lo + (hi - lo) ÷ 2 / (lo + hi) ÷ 2
        for x in cst.walk(w):
            if x.type == "assignment" and named(x) and named(x)[0].type == "identifier":
                rhs = strip_parens(named(x)[-1])
                ids = [self.t(y) for y in cst.walk(rhs) if y.type == "identifier"]
                txt = self.t(rhs)
                if ("÷ 2" in txt or "÷2" in txt or ">> 1" in txt or ">>> 1" in txt or "div(" in txt or "/ 2" in txt) and \
                        len([n for n in names if n in ids]) == 2:
                    pair = [n for n in names if n in ids]
                    ctx["mids"][self.t(named(x)[0])] = pair
        mids = ctx["mids"]
        for name in names:
            iv = {"name": name, "kind": "integer", "lvl": "P1"}
            src = self.indexed_source(w, name)
            of = s.vid_for(src) if src is not None else None
            init_node = self.init_before(w, name)
            if init_node is not None:
                iv["init"] = self.pos_of(s, init_node, of, ctx, as_bound=False)
            else:
                iv["init"] = {"kind": "param"} if self.resolve(name, w)[0] == "param" else {"kind": "var"}
            ups = []
            for u in upd[name]:
                d = self.update_delta(u, name, mids)
                if d is None:
                    continue
                uo = {"delta": d}
                if self.is_conditional(u, w):
                    uo["conditional"] = True
                ups.append(uo)
            iv["updates"] = ups
            iv["bound"] = self.while_bound(s, cond, name, of, ctx, ups)
            ivs.append(iv)
        for m, pair in mids.items():
            ivs.append({"name": m, "kind": "integer", "derived": {"kind": "midpoint", "of": pair}, "lvl": "P1"})
        # what the condition reads besides induction variables
        ivn = set(names) | set(mids)
        reads_elem = False
        for x in cst.walk(cond):
            if x.type == "index_expression" and not self.is_typed_literal(x):
                reads_elem = True
        if reads_elem:
            creads.append("element")
        else:
            others = [x for x in cond_ids if self.t(x) not in ivn and self.t(x) not in ("nothing", "true", "false")]
            calls = [x for x in cst.walk(cond) if x.type == "call_expression" and callee_parts(self.src, x)[0] not in ("length", "lastindex", "size")]
            if calls or (others and not ivs):
                creads.append("other")
        return ivs, creads

    def init_before(self, w, name):
        """Right-hand side assigned to `name` by the last statement before loop `w` in the same block."""
        blk = w.parent
        if blk is None:
            return None
        best = None
        for c in named(blk):
            if c.start_byte >= w.start_byte:
                break
            if c.type == "assignment":
                nm = named(c)
                lhs, rhs = nm[0], nm[-1]
                if lhs.type == "identifier" and self.t(lhs) == name:
                    best = rhs
                elif lhs.type in ("open_tuple", "tuple_expression") and rhs.type in ("open_tuple", "tuple_expression"):
                    ln = named(lhs)
                    rn = named(rhs)
                    for a, b in zip(ln, rn):
                        if a.type == "identifier" and self.t(a) == name:
                            best = b
        return best

    def update_delta(self, u, name, mids):
        nm = named(u)
        if u.type == "compound_assignment_expression":
            op, _ = cst.op_text(self.src, u)
            rhs = strip_parens(nm[-1])
            if op in ("+=", "-="):
                sg = 1 if op == "+=" else -1
                if rhs.type == "integer_literal":
                    return sg * int(self.t(rhs))
                if rhs.type == "identifier":
                    return "var"
                return "data"
            return "data"
        if u.type == "assignment":
            rhs = strip_parens(nm[-1])
            if rhs.type == "identifier" and self.t(rhs) in mids:
                return "midpoint"
            if rhs.type == "binary_expression":
                op, _ = cst.op_text(self.src, rhs)
                ops = [c for c in named(rhs) if c.type != "operator"]
                if len(ops) == 2 and op in ("+", "-"):
                    a, b = strip_parens(ops[0]), strip_parens(ops[1])
                    if a.type == "identifier" and self.t(a) in mids:
                        return "midpoint"
                    if a.type == "identifier" and self.t(a) == name:
                        sg = 1 if op == "+" else -1
                        if b.type == "integer_literal":
                            return sg * int(self.t(b))
                        if b.type == "identifier":
                            return "var"
                        return "data"
            if rhs.type == "call_expression":
                return "call"
            return "data"
        return None

    def is_conditional(self, n, loop):
        for a in cst.ancestors(n):
            if a == loop:
                return False
            if a.type in ("if_statement", "elseif_clause", "else_clause", "ternary_expression", "try_statement"):
                return True
            if a.type == "binary_expression" and cst.op_text(self.src, a)[0] in ("&&", "||"):
                return True
        return False

    def while_bound(self, s, cond, name, of, ctx, ups):
        decreasing = any(isinstance(u["delta"], int) and u["delta"] < 0 for u in ups)
        for x in cst.walk(cond):
            if x.type != "binary_expression":
                continue
            op, _ = cst.op_text(self.src, x)
            if op not in CMP_OPS:
                continue
            a, b = [c for c in named(x) if c.type != "operator"][:2]
            a, b = strip_parens(a), strip_parens(b)
            if a.type == "identifier" and self.t(a) == name:
                lhs, rhs, o = a, b, op
            elif b.type == "identifier" and self.t(b) == name:
                flip = {"<": ">", ">": "<", "<=": ">=", ">=": "<=", "≤": "≥", "≥": "≤"}
                lhs, rhs, o = b, a, flip[op]
            else:
                continue
            ivn = set(ctx["ivars"]) | set(self.while_ivars_names_cache(cond))
            if rhs.type == "identifier" and self.t(rhs) in ivn and self.t(rhs) != name:
                if o in ("<",):
                    return {"kind": "ivar", "ivar": self.t(rhs), "offset": 0}
                if o in ("<=", "≤"):
                    return {"kind": "ivar", "ivar": self.t(rhs), "offset": 1}
                return {"kind": "none"}
            if o in ("<", "<=", "≤"):
                p = self.pos_of(s, rhs, of, ctx, as_bound=True)
                if o == "<" and p.get("kind") in ("end", "start", "const") and isinstance(p.get("offset", p.get("value")), int):
                    if "offset" in p:
                        p = dict(p, offset=p["offset"] - 1)
                    elif p.get("kind") == "const":
                        p = dict(p, value=p["value"] - 1)
                return p
            if o in (">", ">=", "≥"):
                p = self.pos_of(s, rhs, of, ctx, as_bound=False, descending=True)
                if p.get("kind") == "start" and o == ">":
                    p = dict(p, offset=p["offset"] + 1)
                if p.get("kind") in ("start", "end"):
                    p["inclusive"] = True
                return p
        return {"kind": "none"}

    def while_ivars_names_cache(self, cond):
        w = cond.parent
        return self.while_ivars(w).keys() if w is not None and w.type == "while_statement" else []

    # ------------------------------------------------------------------ loop bodies
    def analyse_body(self, s, lp, stmts, ctx, loop_node, cond=None):
        accesses, calls, exits, effects, loops = [], [], [], [], []
        if not hasattr(s, "all_ivars"):
            s.all_ivars = self.loop_ivar_names(s.node)
        all_ivars = s.all_ivars
        ivars = set(ctx["ivars"]) | set(ctx.get("cursor", {}).keys())
        mids = ctx["mids"]
        elems = ctx["elems"]
        counters = ctx.get("counters", set())
        ivar_names_all = ivars | set(mids)

        def access_of(x, mode):
            nm = named(x)
            obj, vec = nm[0], nm[1]
            items = named(vec)
            v = s.vid_for(obj)
            ivs_for_nf = (ivar_names_all | all_ivars) - set(mids)
            if len(items) == 1:
                ix = self.index_nf(s, items[0], ivs_for_nf, mids)
                subs = None
            else:
                subs = [self.index_nf(s, it, ivs_for_nf, mids) for it in items]
                ix = self.linearise(subs)
            a = {"value": v, "index": ix, "mode": mode, "syntax": "subscript",
                 "anchor": self.src.anchor(vec.children[0]), "lvl": "P1"}
            if subs is not None:
                a["subscripts"] = subs
            return a

        def visit(n, conditional, in_cond=False):
            ty = n.type
            if ty in ("arrow_function_expression", "do_clause", "function_definition"):
                return
            if ty in LOOP_TYPES:
                inner = self.loop_obj(s, n, outer=False, ctx=ctx)
                loops.append(inner)
                return
            if ty in ("if_statement", "elseif_clause"):
                c = n.child_by_field_name("condition")
                for ch in named(n):
                    visit(ch, True, in_cond=(ch == c))
                return
            if ty == "ternary_expression":
                nm = named(n)
                if nm:
                    visit(nm[0], conditional, True)
                for ch in nm[1:]:
                    visit(ch, True)
                return
            if ty == "binary_expression":
                op, _ = cst.op_text(self.src, n)
                nm = [c for c in named(n) if c.type != "operator"]
                if op in ("&&", "||") and len(nm) == 2:
                    visit(nm[0], conditional, True)
                    visit(nm[1], True)
                    return
            if ty in ("break_statement",) or (ty == "identifier" and self.t(n) == "break"):
                exits.append(self.exit_obj("break", n, loop_node, ctx, conditional))
                return
            if ty == "return_statement":
                exits.append(self.exit_obj("return", n, loop_node, ctx, conditional))
                for ch in named(n):
                    visit(ch, conditional)
                return
            if ty == "call_expression":
                nm_, sp, q, nn = callee_parts(self.src, n)
                if nm_ in ("throw", "error", "rethrow"):
                    exits.append(self.exit_obj("throw", n, loop_node, ctx, conditional))
                    return
                if nm_ in MUTATORS:
                    pos, kw, do = call_args(self.src, n)
                    if pos:
                        c = {"value": s.vid_for(pos[0]), "name": nm_, "spelled": sp or nm_, "anchor": self.src.anchor(nn),
                             "syntax": "call", "lvl": "P1"}
                        pa = POSITION_ARG.get(nm_)
                        c["position"] = self.index_nf(s, pos[pa], ivar_names_all - set(mids), mids) if pa is not None and len(pos) > pa else None
                        others = [p for i, p in enumerate(pos) if i != 0 and i != pa]
                        # a value built from the element over several statements counts (FE-sink-derivation)
                        ederived = self.elem_derived(loop_node, elems | ivars | all_ivars)
                        c["args_from_elements"] = any(self.reads_elements(p, elems | ederived, ivars) for p in others)
                        par = n.parent
                        if par is not None and par.type == "assignment" and named(par)[-1] == n and named(par)[0].type == "identifier" \
                                and self.t(named(par)[0]) in ivars:
                            c["result_to_ivar"] = self.t(named(par)[0])
                        else:
                            c["result_to_ivar"] = None
                        if conditional or self.is_conditional(n, loop_node):
                            c["conditional"] = True
                        calls.append(c)
                    for p in pos[1:]:
                        visit(p, conditional)
                    return
            if ty == "index_expression" and not self.is_typed_literal(n):
                if self.uses_any(named(n)[1], ivar_names_all | counters | all_ivars | set(self._cur_derived or {})) or (self.subscript_is_assign_target(n) and self.uses_any(n, ivar_names_all | elems)):
                    mode = "read"
                    if self.subscript_is_assign_target(n):
                        mode = "readwrite" if n.parent.type == "compound_assignment_expression" else "write"
                    accesses.append(access_of(n, mode))
                    for ch in named(named(n)[1]):
                        visit(ch, conditional)
                    if named(n)[0].type == "index_expression":
                        visit(named(n)[0], conditional)
                    return
            if ty in ("assignment", "compound_assignment_expression") and named(n):
                lhs = named(n)[0]
                rhs = named(n)[-1]
                names = [a for a, _ in self.lhs_names(lhs)]
                if lhs.type == "index_expression":
                    visit(lhs, conditional)
                    visit(rhs, conditional)
                    return
                if any(nmx in ivars or nmx in mids or nmx in all_ivars for nmx in names):
                    visit(rhs, conditional)
                    return
                if ctx.get("cursor") and strip_parens(rhs).type == "call_expression" and callee_parts(self.src, strip_parens(rhs))[0] == "iterate":
                    return
                if names and lhs.type in ("identifier", "typed_expression"):
                    effects.append(self.effect_obj(n, names[0], rhs, ctx, conditional))
                    visit(rhs, conditional)
                    return
                if lhs.type in ("tuple_expression", "parenthesized_expression", "open_tuple") and ctx.get("x_cursor_elems"):
                    return
                visit(rhs, conditional)
                return
            if ty == "call_expression" and n.parent is not None and n.parent.type in ("compound_statement", "for_statement", "while_statement", "if_statement", "else_clause", "elseif_clause", "block"):
                nm_, sp, q, nn = callee_parts(self.src, n)
                if self.root_site_at(n) is None:
                    eff = {"kind": "call", "callee": sp or nm_ or self.t(n.children[0]), "lvl": "P1"}
                    pos, kw, do = call_args(self.src, n)
                    eff["args_from_elements"] = any(self.reads_elements(p, elems, ivars) for p in pos)
                    if conditional:
                        eff["conditional"] = True
                    effects.append(eff)
            for ch in n.children:
                if ch.is_named:
                    visit(ch, conditional, in_cond)

        if cond is not None:
            visit(cond, False, True)
        for st in stmts:
            visit(st, False)
        for st_name, srcv in (ctx.get("cursor") or {}).items():
            accesses.insert(0, {"value": srcv, "index": {"terms": [{"ivar": st_name, "coef": 1}], "const": 0}, "mode": "read",
                                "syntax": "call", "lvl": "P1"})
            if ctx.get("x_cursor_elems"):
                lp["element"] = {"names": ctx["x_cursor_elems"], "binding": "destructure"}
        # accesses that use only induction variables of enclosing loops belong to those loops (R-UNIT-3)
        own = {iv["name"] for iv in lp.get("induction", [])}
        keep, bubble = [], []
        for a in accesses:
            used = self.nf_ivars(a.get("index", {}))
            if used and not (used & own) and loop_node is not s.node:
                bubble.append(a)
            else:
                keep.append(a)
        accesses = keep
        if bubble:
            lp["_bubble"] = bubble
        self.take_bubbles(lp, loops, accesses)
        lp["accesses"] = accesses
        lp["calls"] = calls
        lp["exits"] = exits
        lp["effects"] = effects
        if loops:
            lp["loops"] = loops
        # foreach element writes through the element binding do not exist in Julia (values)

    def nf_ivars(self, nf):
        out = {t["ivar"] for t in nf.get("terms", []) or []}
        out |= set(nf.get("midpoint", []) or [])
        return out

    def take_bubbles(self, lp, inner_loops, accesses=None):
        own = {iv["name"] for iv in lp.get("induction", [])}
        target = accesses if accesses is not None else lp.setdefault("accesses", [])
        for inner in inner_loops:
            for a in inner.pop("_bubble", []):
                if self.nf_ivars(a.get("index", {})) & own:
                    target.append(a)
                else:
                    lp.setdefault("_bubble", []).append(a)

    def linearise(self, subs):
        """Column-major linear normal form of a multi-dimensional subscript `A[i, j]`: the first index
        has the unit stride, later indices a non-constant stride (Julia arrays are column-major)."""
        terms = []
        for k, nf in enumerate(subs):
            if "terms" not in nf:
                return {"unknown": True}
            for t in nf["terms"]:
                terms.append({"ivar": t["ivar"], "coef": t["coef"] if k == 0 else "var"})
        if not terms:
            return {"var": True}
        c = subs[0].get("const", 0) if subs else 0
        return {"terms": terms, "const": c}

    def reads_elements(self, n, elems, ivars):
        for x in cst.walk(n):
            if x.type == "identifier" and self.t(x) in elems:
                return True
            if x.type == "index_expression" and len(named(x)) > 1 and self.uses_any(named(x)[1], ivars):
                return True
        return False

    def cond_depends(self, n, loop_node, ctx):
        """What the conditions guarding `n` (inside the loop) read: element / ivar / other."""
        deps = set()
        elems, ivars = ctx["elems"], set(ctx["ivars"]) | set(ctx["mids"])
        conds = []
        cur = n
        for a in cst.ancestors(n):
            if a == loop_node:
                break
            if a.type in ("if_statement", "elseif_clause"):
                c = a.child_by_field_name("condition")
                if c is not None and not (c.start_byte <= n.start_byte < c.end_byte):
                    conds.append(c)
            elif a.type == "binary_expression" and cst.op_text(self.src, a)[0] in ("&&", "||"):
                first = named(a)[0]
                if not (first.start_byte <= n.start_byte < first.end_byte):
                    conds.append(first)
            elif a.type == "ternary_expression":
                conds.append(named(a)[0])
        for c in conds:
            deps |= self.expr_depends(c, elems, ivars)
        return sorted(deps), bool(conds)

    def expr_depends(self, c, elems, ivars):
        deps = set()
        stack = [c]
        while stack:
            x = stack.pop()
            if x.type == "index_expression" and len(named(x)) > 1 and not self.is_typed_literal(x):
                if self.uses_any(named(x)[1], ivars):
                    deps.add("element")
                    continue
                deps.add("other")
                continue
            if x.type == "identifier":
                nm = self.t(x)
                if nm in elems:
                    deps.add("element")
                elif nm in ivars:
                    deps.add("ivar")
                elif nm not in ("nothing", "missing", "true", "false") and not (x.parent is not None and x.parent.type == "call_expression" and x.parent.children[0] == x):
                    deps.add("other")
                continue
            stack.extend(ch for ch in x.children if ch.is_named)
        return deps

    def exit_obj(self, kind, n, loop_node, ctx, conditional):
        deps, has = self.cond_depends(n, loop_node, ctx)
        e = {"kind": kind, "depends": deps, "conditional": bool(conditional or has), "lvl": "P1"}
        if kind == "return":
            nm = named(n)
            val = strip_parens(nm[0]) if nm else None
            e["returns"] = self.value_kind(val, ctx) if val is not None else "none"
        return e

    def value_kind(self, v, ctx):
        if v is None:
            return "none"
        if v.type in LITERALS or self.t(v) in ("nothing", "true", "false"):
            return "const"
        if v.type == "identifier" and self.t(v) in ctx["elems"]:
            return "element"
        if v.type == "identifier" and self.t(v) in ctx["ivars"]:
            return "position"
        if v.type == "index_expression" and len(named(v)) > 1 and self.uses_any(named(v)[1], set(ctx["ivars"])):
            return "element"
        return "other"

    def effect_obj(self, n, var, rhs, ctx, conditional):
        elems, ivars, counters = ctx["elems"], set(ctx["ivars"]) | set(ctx["mids"]), ctx.get("counters", set())
        rk = self.rhs_kind(rhs, elems, ivars | counters)
        eff = None
        if n.type == "compound_assignment_expression":
            op, _ = cst.op_text(self.src, n)
            eff = {"kind": "update", "var": var, "op": op[:-1], "rhs": rk}
        else:
            r = strip_parens(rhs)
            if r.type == "binary_expression":
                op, _ = cst.op_text(self.src, r)
                ops = [c for c in named(r) if c.type != "operator"]
                if len(ops) == 2 and strip_parens(ops[0]).type == "identifier" and self.t(strip_parens(ops[0])) == var:
                    eff = {"kind": "update", "var": var, "op": op, "rhs": self.rhs_kind(ops[1], elems, ivars | counters)}
                elif len(ops) == 2 and strip_parens(ops[1]).type == "identifier" and self.t(strip_parens(ops[1])) == var and op in ("+", "*"):
                    eff = {"kind": "update", "var": var, "op": op, "rhs": self.rhs_kind(ops[0], elems, ivars | counters)}
                elif any(y.type == "identifier" and self.t(y) == var for y in cst.walk(r)):
                    eff = {"kind": "update", "var": var, "op": "other", "rhs": rk}
            elif r.type == "call_expression":
                nm, sp, q, nn = callee_parts(self.src, r)
                pos, kw, do = call_args(self.src, r)
                if nm in ("max", "min") and len(pos) == 2 and any(strip_parens(p).type == "identifier" and self.t(strip_parens(p)) == var for p in pos):
                    other = [p for p in pos if not (strip_parens(p).type == "identifier" and self.t(strip_parens(p)) == var)]
                    eff = {"kind": "update", "var": var, "op": nm, "rhs": self.rhs_kind(other[0], elems, ivars | counters) if other else rk}
                elif any(y.type == "identifier" and self.t(y) == var for y in cst.walk(r)):
                    eff = {"kind": "update", "var": var, "op": "other", "rhs": rk}
            if eff is None:
                ak = rk if rk in ("element", "const") else ("position" if r.type == "identifier" and self.t(r) in ivars else "other")
                eff = {"kind": "assign", "var": var, "rhs": ak}
        if conditional:
            eff["conditional"] = True
        vt = self.var_type(var, n, rhs, ctx) if eff["kind"] == "update" else None
        eff["lvl"] = "P1"
        if vt is not None:
            # boxed so that the update stays visible at P1 while its type needs P2 (ir.md section 15)
            eff["var_type"] = {"value": vt[0], "lvl": vt[1]}
        return eff

    ELEMENT_PRESERVING = {"reverse", "filter", "take", "drop", "takewhile", "dropwhile", "rest", "cycle", "sort", "unique",
                          "view", "@view", "collect", "copy", "Iterators.reverse", "Iterators.filter", "partition"}

    def iter_element_type(self, it):
        """P2 element type of what a for-each iterates (declared/literal types through element-preserving stages)."""
        it = strip_parens(it)
        sn = self.stage_name(it)
        if sn is not None:
            name, sp, q, nn, syn = sn
            if name in ("enumerate", "pairs", "skipmissing") or name in self.ELEMENT_PRESERVING or syn == "subscript":
                if syn == "subscript":
                    inner = named(it)[0]
                elif syn == "macro":
                    ma = macro_args(it)
                    inner = named(ma[0])[0] if ma and ma[0].type == "index_expression" else None
                else:
                    pos, kw, do = call_args(self.src, it)
                    seq = [p for p in pos if not (p.type == "identifier" and self.resolve(self.t(p), p)[0] is None) and
                           p.type not in ("arrow_function_expression",) and not (p.type == "call_expression" and
                                                                                 p.children[0].type == "operator")]
                    inner = seq[-1] if name in ("filter", "Iterators.filter") and seq else (seq[0] if seq else None)
                if inner is None:
                    return None
                if name == "partition":
                    return None
                et = self.iter_element_type(inner)
                if syn == "subscript" and not self.is_range_index(named(it)[1] if len(named(it)) > 1 else None):
                    # `m[i]` with a scalar index is one element of m; iterating it yields the element's elements
                    el = jtypes.element(et) if et else None
                    return jtypes.canonical(el) if el else None
                if et and name == "skipmissing" and et.startswith("Union{"):
                    _, ps = jtypes.head_params(et)
                    rest = [p for p in ps if p not in ("Missing", "Nothing")]
                    return rest[0] if len(rest) == 1 else None
                return et
            return None
        for t in self.expr_type_facts(it):
            el = jtypes.element(t.get("canonical", ""))
            if el:
                return jtypes.canonical(el)
        return None

    def rhs_element_types(self, e, ctx):
        """Element types (P2) of the elements an expression reads, or None if any is unknown."""
        out = set()
        stack = [e]
        while stack:
            x = stack.pop()
            if x.type == "index_expression" and len(named(x)) > 1 and not self.is_typed_literal(x):
                t = self.iter_element_type(named(x)[0])
                if not t:
                    return None
                out.add(t)
                continue
            stack.extend(c for c in x.children if c.is_named)
            if x.type == "identifier" and self.t(x) in ctx["elems"]:
                t = ctx.get("elem_types", {}).get(self.t(x))
                if not t:
                    return None
                out.add(t)
            elif x.type == "identifier" and (self.t(x) in ctx["ivars"] or self.t(x) in ctx.get("counters", set())):
                out.add("Int64")
            elif x.type == "float_literal":
                out.add("Float64")
        return out

    def var_type(self, var, at, rhs=None, ctx=None):
        """Type of an accumulator at P2: its declaration, or (Julia is dynamically typed) the type of its
        literal initialiser combined with the element types it is updated with."""
        decl, sc, prm = self.resolve(var, at)
        if sc is None:
            return None
        asg = [a for a in sc.assigns.get(var, []) if a[0] < at.start_byte and a[1].type == "assignment"]
        if not asg:
            return None
        byte, anode, rhs0, lhs, annot = asg[0]
        if annot:
            return jtypes.canonical(annot), "P2"
        r = strip_parens(rhs0) if rhs0 is not None else None
        if r is not None and r.type in ("integer_literal", "float_literal", "boolean_literal"):
            init = jtypes.literal_type(r.type, self.t(r))
            if init in ("Float64", "Float32"):
                return init, "P2"
            if rhs is None or ctx is None:
                return None
            ets = self.rhs_element_types(rhs, ctx)
            if ets is None:
                return None
            ints = set(jtypes.ALIASES.values()) | {"Int8", "Int16", "Int32", "Int64", "Int128", "UInt8", "UInt16", "UInt32", "UInt64", "Bool"}
            if all(t in ints for t in ets):
                return ("Bool" if init == "Bool" and all(t == "Bool" for t in ets) else "Int64"), "P2"
            if any(t in ("Float64", "Float32") for t in ets):
                return "Float64", "P2"
            return None
        if r is not None and r.type == "call_expression":
            nm, sp, q, nn = callee_parts(self.src, r)
            pos, kw, do = call_args(self.src, r)
            if nm in ("zero", "one", "typemin", "typemax") and pos:
                return jtypes.canonical(self.t(pos[0])), "P2"
        return None

    def rhs_kind(self, e, elems, ivars):
        e = strip_parens(e)
        if e.type == "identifier" and self.t(e) in elems:
            return "element"
        if e.type == "index_expression" and len(named(e)) > 1 and self.uses_any(named(e)[1], ivars):
            return "element"
        if e.type in LITERALS or (e.type == "unary_expression" and self.is_scalar_literal(e)):
            return "const"
        reads_e, reads_i = False, False
        for x in cst.walk(e):
            if x.type == "identifier" and self.t(x) in elems:
                reads_e = True
            elif x.type == "index_expression" and len(named(x)) > 1 and self.uses_any(named(x)[1], ivars):
                reads_e = True
        # ivars read outside a subscript
        for x in cst.walk(e):
            if x.type == "identifier" and self.t(x) in ivars:
                inside = False
                for a in cst.ancestors(x):
                    if a == e:
                        break
                    if a.type == "vector_expression" and a.parent is not None and a.parent.type == "index_expression":
                        inside = True
                        break
                if not inside:
                    reads_i = True
        if reads_i:
            return "index"
        if reads_e:
            return "elements"
        return "other"

    # ------------------------------------------------------------------ comprehensions (ir.md section 8)
    def build_comprehension(self, s):
        n = s.node
        br = n.children[0] if n.type != "argument_list" else n.children[0]
        comp = {"bracket": self.t(br) if br.type in ("[", "(", "{") else "(", "lvl": "P1"}
        gens = []
        params = []
        elem = None
        for c in named(n):
            if c.type not in ("for_clause", "if_clause"):
                elem = c
                break
        filters = 0
        for fc in cst.children_of_type(n, "for_clause"):
            filters += len(cst.children_of_type(fc, "if_clause"))
            for fb in cst.children_of_type(fc, "for_binding"):
                nm = named(fb)
                if len(nm) < 2:
                    continue
                vars_ = [a for a, _ in self.lhs_names(nm[0])]
                params += vars_
                it = strip_parens(nm[-1])
                g = {"vars": vars_}
                if self.stage_name(it) is not None:
                    stages = []
                    ref = self.header_chain(s, it, stages)
                    g["header"] = {"stages": stages, "lvl": "P1"}
                    g["iterates"] = ref
                else:
                    g["iterates"] = s.vid_for(it)
                gens.append(g)
        filters += len(cst.children_of_type(n, "if_clause"))
        comp["generators"] = gens
        comp["filters"] = filters
        cvars = self.comprehension_vars(n)
        if cvars and elem is not None:
            accs = []
            for x in cst.walk(elem):
                if x.type == "index_expression" and not self.is_typed_literal(x) and len(named(x)) > 1 and \
                        self.comprehension_owner(x) is not None and self.key(self.comprehension_owner(x)) == self.key(n):
                    items = named(named(x)[1])
                    subs = [self.index_nf(s, it, cvars, None) for it in items]
                    a = {"value": s.vid_for(named(x)[0]), "index": subs[0] if len(subs) == 1 else self.linearise(subs),
                         "mode": "read", "syntax": "subscript", "anchor": self.src.anchor(named(x)[1].children[0]),
                         "lvl": "P1"}
                    if len(subs) > 1:
                        a["subscripts"] = subs
                    accs.append(a)
            if accs:
                # IR has no comprehension accesses yet (ir-requests.md R12): same shape as loop accesses
                comp["x_accesses"] = accs
        comp["element_shape"] = {"params": len(params), "shape": self.shape(elem, params) if elem is not None else {"kind": "other"}}
        if n.type == "comprehension_expression":
            gcount = sum(len(cst.children_of_type(fc, "for_binding")) for fc in cst.children_of_type(n, "for_clause"))
            spelled = "Vector{Any}" if gcount <= 1 else "Array{Any, " + str(gcount) + "}"
            t = self.type_fact(spelled, "literal")
            t.pop("element", None)
            comp["into"] = t
            s.comp_into = t
        drv = (s.extra or {}).get("driver") if s.extra else None
        if drv is not None:
            ds = self.root_site_at(drv) or self.chain_root_site(drv)
            if ds is not None:
                comp["driver_call"] = ds.id
        s.fact["comprehension"] = comp
        s.anchor_node = br if n.type != "argument_list" else (cst.children_of_type(n, "for_clause")[0].children[0] if cst.children_of_type(n, "for_clause") else n)
        if n.type == "argument_list":
            s.fact["anchor"] = self.src.anchor(s.anchor_node)
        s.fact["result"] = self.result_of(s, n) if drv is None else {"use": "iterated", "lvl": "P1"}
        if getattr(s, "comp_into", None) is not None:
            s.fact["result"]["into"] = dict(s.comp_into)
        # element variables of the comprehension used by sites in the element expression
        for x in cst.walk(elem) if elem is not None else []:
            o = self.site_of_node.get(self.key(x))
            if o is not None:
                o.element_links = getattr(o, "element_links", {})
                for g_i, g in enumerate(gens):
                    for vname in g["vars"]:
                        o.element_links[vname] = (s.id, 0 if "header" in g else None)

    def chain_root_site(self, n):
        cur = n
        while cur is not None:
            s = self.site_of_node.get(self.key(cur))
            if s is not None:
                return s
            fp = self.flow_parent(cur)
            if fp is None:
                return None
            cur = fp
        return None

    # ------------------------------------------------------------------ broadcasts (ir.md section 9)
    def build_broadcast(self, s):
        n = s.node
        operands, dotted = [], []
        target, in_place, macro = None, False, False
        anchor = None
        if n.type == "macrocall_expression":
            macro = True
            mn, mi = macro_name(self.src, n)
            anchor = mi.children[0] if mi.children else mi
            body = macro_args(n)
            inner = body[0] if body else None
            if inner is not None and inner.type in ("assignment", "compound_assignment_expression"):
                lhs, rhs = named(inner)[0], named(inner)[-1]
                target = s.vid_for(lhs)
                in_place = True
                op, _ = cst.op_text(self.src, inner)
                dotted.append((inner.start_byte, op.lstrip(".")))
                operands_nodes = self.bc_operands(rhs, dotted, all_dotted=True)
                operands_nodes.append(lhs) if op != "=" else None
            else:
                operands_nodes = self.bc_operands(inner, dotted, all_dotted=True) if inner is not None else []
        else:
            if n.type == "compound_assignment_expression":
                lhs, rhs = named(n)[0], named(n)[-1]
                op, on = cst.op_text(self.src, n)
                target = s.vid_for(lhs)
                in_place = True
                dotted.append((on.start_byte, op[1:]))
                anchor = on
                operands_nodes = self.bc_operands(rhs, dotted)
                if op != ".=":
                    operands_nodes.append(lhs)
            else:
                anchor = self.bc_anchor(n)
                operands_nodes = self.bc_operands(n, dotted)
        ops = []
        for o in operands_nodes:
            vid = s.vid_for(o)
            if vid not in ops:
                ops.append(vid)
        if target is not None and target not in ops:
            ops.append(target)
        b = {"operands": ops, "in_place": in_place, "dotted": [d for _, d in sorted(dotted, key=lambda x: x[0])], "macro": macro,
             "lvl": "P1"}
        if target is not None:
            b["target"] = target
        s.fact["broadcast"] = b
        s.anchor_node = anchor if anchor is not None else n
        s.fact["anchor"] = self.src.anchor(s.anchor_node, token="@" if macro else ".")
        s.fact["result"] = self.result_of(s, n) if not in_place else {"use": "discarded", "lvl": "P1"} if not self.is_last_expression(n) else {"use": "returned", "lvl": "P1"}
        # a fused broadcast that is a sequence argument of a candidate call (`all(y .== yg)`): the call consumes it
        # (FE-broadcast-arg-not-split); `site` names the consumer, which lists the broadcast's value with x_site_result
        if not in_place:
            p = n.parent
            while p is not None and p.type == "parenthesized_expression":
                p = p.parent
            if p is not None and p.type == "argument_list" and p.parent is not None and p.parent.type == "call_expression":
                cs = self.root_site_at(p.parent) or self.chain_root_site(p.parent)
                if cs is not None and cs is not s and cs.construct == "chain":
                    r = s.fact["result"]
                    r["use"] = "iterated"
                    r["site"] = cs.id

    def bc_anchor(self, n):
        if n.type == "broadcast_call_expression":
            for c in n.children:
                if c.type == ".":
                    return c
        on = cst.operator_child(n)
        return on if on is not None else n

    def bc_operands(self, n, dotted, all_dotted=False):
        n = strip_parens(n)
        if n is None:
            return []
        if n.type == "broadcast_call_expression":
            nm, sp, q, nn = callee_parts(self.src, n)
            dotted.append((n.start_byte, sp or nm or "?"))
            pos, kw, do = call_args(self.src, n)
            out = []
            for p in pos:
                out += self.bc_operands(p, dotted, all_dotted)
            return out
        if n.type in ("binary_expression", "unary_expression"):
            op, _ = cst.op_text(self.src, n)
            if op and ((op.startswith(".") and len(op) > 1) or all_dotted) and op not in (":", "=>", "&&", "||"):
                on = cst.operator_child(n)
                dotted.append((on.start_byte if on is not None else n.start_byte, op.lstrip(".") if op.startswith(".") else op))
                out = []
                for c in named(n):
                    if c.type != "operator":
                        out += self.bc_operands(c, dotted, all_dotted)
                return out
        if all_dotted and n.type == "call_expression":
            nm, sp, q, nn = callee_parts(self.src, n)
            if nm is not None and not self.table.is_candidate(nm, sp):
                dotted.append((n.start_byte, sp or nm))
                pos, kw, do = call_args(self.src, n)
                out = []
                for p in pos:
                    out += self.bc_operands(p, dotted, all_dotted)
                return out
        return [n]

    # ------------------------------------------------------------------ recursion (ir.md section 10)
    def build_recursion(self, s):
        d = s.node
        call = s.extra["call"]
        _, info = self.rec_sites[self.key(d)]
        pname = info[0][2][0]
        sc = self.scopes[self.key(d)]
        prm = sc.param(pname)
        pv = s.add_value(pname, binding={"name": pname, "id": f"{sc.id}#{pname}", "decl": "param", "reassigned": False, "lvl": "P1"})
        tf = self.param_type_facts(prm, sc)
        if tf:
            s.values[-1]["types"] = tf
        calls = []
        for x, i, (pn, rng, copies) in info:
            calls.append({"anchor": self.src.anchor(callee_parts(self.src, x)[3]), "derivation": self.rec_derivation(rng, pn),
                          "copies": copies})
        rec = {"param": pv, "calls": calls, "base_case": self.base_case(d, pname), "lvl": "P1"}
        comb = self.combine(info)
        if comb:
            rec["combine"] = comb
        s.fact["recursion"] = rec
        s.anchor_node = callee_parts(self.src, call)[3]
        s.fact["result"] = {"use": "returned", "lvl": "P1"}

    def rec_derivation(self, rng, pname):
        if rng is None:
            return {"kind": "other"}
        if rng.type != "range_expression":
            return {"kind": "other"}
        parts = named(rng)
        if len(parts) != 2:
            return {"kind": "other"}
        lo, hi = self.pos_spec(None, parts[0], None, False), self.pos_spec(None, parts[1], None, True)
        if lo["base"] == "start" and hi["base"] == "end" and hi.get("offset") == 0 and lo.get("offset", 0) > 0:
            return {"kind": "drop_front", "k": lo["offset"]}
        if lo["base"] == "start" and lo.get("offset") == 0 and hi["base"] == "end" and hi.get("offset", 0) < 0:
            return {"kind": "drop_back", "k": -hi["offset"]}
        mid_like = lambda e: "÷" in self.t(e) or "div" in self.t(e) or "mid" in self.t(e) or ">>" in self.t(e)
        if lo["base"] == "start" and lo.get("offset") == 0 and hi["base"] == "var":
            return {"kind": "split_first", "at": "midpoint" if mid_like(parts[1]) else "var"}
        if lo["base"] == "var" and hi["base"] == "end":
            return {"kind": "split_second", "at": "midpoint" if mid_like(parts[0]) else "var"}
        return {"kind": "other"}

    def base_case(self, d, pname):
        for x in cst.walk(d):
            if x.type == "call_expression":
                nm, sp, q, nn = callee_parts(self.src, x)
                pos, kw, do = call_args(self.src, x)
                if nm == "isempty" and pos and self.t(strip_parens(pos[0])) == pname:
                    return "empty"
            if x.type == "binary_expression":
                op, _ = cst.op_text(self.src, x)
                ops = [c for c in named(x) if c.type != "operator"]
                if len(ops) == 2 and op in ("==", "<=", "<", "≤") and self.is_size_of(ops[0], pname):
                    k = self.t(strip_parens(ops[1]))
                    if (op == "==" and k == "0") or (op == "<" and k == "1"):
                        return "empty"
                    if (op == "==" and k == "1") or (op in ("<=", "≤") and k == "1") or (op == "<" and k == "2"):
                        return "size_le_1"
        return "other"

    def combine(self, info):
        calls = [x for x, _, _ in info]
        if not calls:
            return None
        c0 = calls[0]
        p = c0.parent
        while p is not None and p.type in ("parenthesized_expression", "argument_list"):
            if p.type == "argument_list":
                call = p.parent
                nm, sp, q, nn = callee_parts(self.src, call)
                if nm in ("max", "min", "+", "*", "vcat", "merge", "append!", "union"):
                    return {"params": 2, "shape": {"kind": "binop", "op": nm}}
                return {"params": 2, "shape": {"kind": "other"}}
            p = p.parent
        if p is not None and p.type == "binary_expression":
            op, _ = cst.op_text(self.src, p)
            return {"params": 2, "shape": {"kind": "binop", "op": op}}
        return None

    # ------------------------------------------------------------------ file fact
    def file_fact(self):
        heads = []
        for n in cst.walk(self.src.root):
            if n.type in ("line_comment", "block_comment") and n.start_point[0] < 20:
                heads.append(self.t(n))
        f = {"fact": "file", "path": self.src.path, "language": "julia", "lvl": "P0", "head_comments": heads,
             "is_submodule": self.submodule}
        if self.included_by:
            f["included_by"] = sorted(self.included_by)
        if self.imports:
            f["imports"] = {"value": sorted(set(self.imports)), "lvl": "P2"}
        f["x_parse"] = {"error_nodes": self.stats["error_nodes"], "parser": "tree-sitter-julia", "lvl": "P1"}
        # IR 2 section 16.4: size, line count and the in-scope code lines (non-blank, not only comment)
        f["size_bytes"] = len(self.src.data)
        f["line_count"] = self.src.data.count(b"\n") + (0 if self.src.data.endswith(b"\n") or not self.src.data else 1)
        # IR 2 correction: run-length form [[first, count], ...]
        f["code_lines_rle"] = [[a, b - a + 1] for a, b in code_line_ranges(self.src)]
        f["analysed"] = True
        return f

    # ------------------------------------------------------------------ function facts (IR 2 section 16.5)
    def function_facts(self):
        """One `function` fact per function-like definition (long and short form functions, macros, anonymous
        functions, do-blocks), whether or not it holds a candidate. Ids equal the site facts' `function.id`."""
        out = []
        for key, sc in sorted(self.scopes.items(), key=lambda kv: kv[0][0]):
            n = sc.node
            if n is None:
                continue
            if n.type == "function_definition":
                kind = "function"
            elif n.type == "macro_definition":
                kind = "macro"
            elif n.type == "assignment":
                kind = "short_form"
            else:
                kind = "closure"
            par = sc.parent
            while par is not None and par.kind == "toplevel":
                par = par.parent
            end_line, end_col = n.end_point[0] + 1, n.end_point[1]
            if end_col == 0 and end_line > 1:      # a node ending at a line break: its last token is on the line before
                end_line -= 1
                lines = self.src.data.split(b"\n")
                end_col = len(lines[end_line - 1]) if end_line - 1 < len(lines) else 1
            f = {"fact": "function", "id": sc.id, "path": self.src.path, "kind": kind,
                 "name": sc.name if kind != "closure" else ("do" if n.type == "do_clause" else "->"),
                 "start": {"line": n.start_point[0] + 1, "col": n.start_point[1] + 1},
                 "end": {"line": end_line, "col": max(1, end_col)},
                 "parent": par.id if par is not None else None, "outermost": par is None, "lvl": "P1"}
            if kind in ("function", "short_form", "macro"):
                call, _ = self.signature_call(n)
                if call is not None:
                    nm, sp, q, _ = callee_parts(self.src, call)
                    if sp and sp != nm:
                        f["qualified"] = sp
            ptype = None
            for a in cst.ancestors(n):
                if a.type in ("struct_definition", "module_definition"):
                    th = child_of_type(a, "type_head") if a.type == "struct_definition" else None
                    if a.type == "module_definition":
                        nm2 = [c for c in named(a) if c.type == "identifier"]
                        ptype = self.t(nm2[0]) if nm2 else None
                    elif th is not None:
                        ptype = self.t(th)
                    break
                if a.type in FUNC_TYPES:
                    break
            if ptype and par is None:
                f["parent_type"] = ptype
            out.append(f)
        return out


def code_line_ranges(src):
    """In-scope code lines of a parsed file (region frame section 1.1): non-blank lines that are not only
    comment, as inclusive 1-based ranges [[first, last], ...]. Comment bytes come from the tree's comment nodes."""
    data = src.data
    mask = bytearray(len(data))
    stack = [src.root]
    while stack:
        n = stack.pop()
        if n.type in ("line_comment", "block_comment"):
            mask[n.start_byte:n.end_byte] = b"\x01" * (n.end_byte - n.start_byte)
            continue
        stack.extend(n.children)
    ranges = []
    pos = 0
    line = 1
    for raw in data.split(b"\n"):
        end = pos + len(raw)
        code = False
        for i in range(pos, end):
            if not mask[i] and data[i] not in b" \t\r\f\v":
                code = True
                break
        if code:
            if ranges and ranges[-1][1] == line - 1:
                ranges[-1][1] = line
            else:
                ranges.append([line, line])
        pos = end + 1
        line += 1
    return ranges


def finish_links(fa):
    """Second pass over built facts: element_of links of values inside comprehension elements."""
    for s in fa.sites:
        links = getattr(s, "element_links", None)
        if not links:
            continue
        for v in s.values:
            b = v.get("binding") or {}
            nm = b.get("name") or v.get("expr")
            if nm in links:
                site_id, stage = links[nm]
                eo = {"site": site_id, "lvl": "P1"}
                if stage is not None:
                    eo["stage"] = stage
                v["element_of"] = eo


def analyse_file(path, data, table, file_no, submodule=False, included_by=(), project_name=None):
    fa = FileAnalysis(path, data, table, file_no, submodule, included_by)
    fa.project_name = project_name
    facts = fa.run()
    finish_links(fa)
    return facts, fa
