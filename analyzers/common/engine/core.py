"""The shared engine: links facts, builds site units and writes records (codebook v2, schema version 2)."""
import copy
import json

from .caps import U, AXES, BASE, base, delta, vmax, ax_max, ge, unknown_vec, req_min, is_unknown
from .common import (Res, TypeInfo, type_info, element_kind, values_by_vid, binding_id, FUNC_OPS, COMMUTATIVE_OPS,
                     NON_TRAVERSAL_OPS)
from .chain import (Stage, Source, Mapper, fold_op_of, has_key_arg, k_kind, FILTERLIKE, ORDER_SEQ_LAZY, SHORT_CIRCUIT,
                    EXHAUSTIVE_TERMINALS)
from .context import build_context
from .facts import lv, lmax, RANK
from .tables import Table
from . import loops as L
from . import v2 as V2

VERSION = "2"
ANALYZER_NAME = "common-engine"

ABSORB_USES = {"loop_bound", "ivar_init", "index_expr", "arg_with_raw_view", "guard", "last_element_test"}
COMM = {"+", "*", "min", "max", "&", "|", "^", "&&", "||"}


def anchor_of(a):
    return {k: a[k] for k in ("path", "line", "col", "token", "ordinal") if k in a}


class Unit:
    """One site record under construction."""

    def __init__(self, eng, site, anchor):
        self.eng, self.site, self.anchor = eng, site, anchor
        self.res = Res(eng.level)
        self.rules = set()
        self.kind = None
        self.family = None
        self.stages = []
        self.uses = []
        self.sources = {}        # key -> Source
        self.order = []          # source keys in order of first appearance
        self.req = {}            # key -> required vector
        self.reqmin_override = {}
        self.inner = {}
        self.used = {}
        self.access_pattern = {}
        self.consumption = {"mode": U, "into": None}
        self.early = U
        self.execution = "sequential"
        self.escapes = False
        self.escape_kinds = []
        self.idiom = None
        self.nest_depth = None
        self.joint = None
        self.text_op = False
        self.retrav = None
        self.write_behind = set()
        self.raw_view = False
        self.function = (site.get("function") or {})
        self.generic = None
        self.notes = []
        self.extra_exact = set()
        self.instantiations = []
        self.pos_used = False
        self.pos_compared = False

    def add_source(self, key, value, ti):
        if key not in self.sources:
            self.sources[key] = Source(key, value, ti, self.site["id"])
            self.order.append(key)
        return self.sources[key]


class Engine:
    def __init__(self, lang, level, repo, commit, name=ANALYZER_NAME, version=VERSION):
        self.lang, self.level, self.repo, self.commit = lang, level, repo, commit
        self.name, self.version = name, version
        self.table = Table(lang)
        self._mapped_cache = {}
        self._pipe_memo = {}

    # ------------------------------------------------------------------ helpers
    def value_is_pipeline(self, v):
        b = (v or {}).get("binding") or {}
        init = b.get("init") or {}
        if init.get("kind") != "site_result" or not init.get("site"):
            return False
        sid = init["site"]
        if sid in self._pipe_memo:
            return self._pipe_memo[sid]
        self._pipe_memo[sid] = False
        p = self.sites.get(sid)
        if p is None or p.get("construct") not in ("chain", "comprehension"):
            return False
        if p.get("construct") == "comprehension":
            self._pipe_memo[sid] = (p.get("comprehension") or {}).get("bracket") == "("
            return self._pipe_memo[sid]
        ms = self.map_site(p)
        lazy, lazyseq = None, False
        ops_ = [(k, e, st) for k, e, st in ms if k == "op" and e["op"] != "view"]
        if ops_ and (ops_[-1][1]["op"] in ("slice", "drop", "drop_last") or
                     (ops_[-1][2].get("syntax") == "subscript" and
                      any(a.get("kind") == "range" for a in ops_[-1][2].get("args") or []))):
            return False      # R-UNIT-2 v2: a slice bound to a local is its own access site (R-UNIT-9)
        for k, e, st in ms:
            if k != "op":
                continue
            if st.get("name") == "lazy":
                lazyseq = True
            elif e.get("lazy_if_lazy_receiver"):
                lazyseq = lazyseq and True
            lazy = e["form"] == "lazy" or bool(e.get("lazy_if_lazy_receiver") and lazyseq)
        lazy = bool(lazy)
        self._pipe_memo[sid] = lazy
        return lazy

    def map_site(self, site):
        if site["id"] in self._maps:
            return self._maps[site["id"]]
        vals = values_by_vid(site)
        mp = Mapper(self, site, vals)
        out = []
        terminal_at = set()
        for i, st in enumerate((site.get("chain") or {}).get("stages", []) or []):
            r = st.get("receiver")
            if r and r.startswith("stage:") and int(r.split(":")[1]) in terminal_at:
                out.append(("none", None, st))     # e.g. Option::map after find(): not a sequence operation
                terminal_at.add(i)
                continue
            kind, e = mp.map(st)
            if kind == "op" and e["form"] == "terminal" and e["op"] in (
                    "find", "find_last", "min_max", "fold", "count", "contains", "any_all", "binary_search", "is_empty",
                    "size", "compare", "is_sorted", "search_subseq"):
                terminal_at.add(i)     # the result is a scalar or an optional (index_read/front/back may be a row)
            out.append((kind, e, st))
            if kind == "op":
                s = Stage(e["op"], e["form"], raw=st, entry=e)
                self._mapped_cache[(site["id"], i)] = s
        self._maps[site["id"]] = out
        return out

    # ------------------------------------------------------------------ run
    def run(self, files, sites, run_fact=None, functions=None):
        """Apply the codebook to all site facts. Never loses a site to an exception: a failure becomes a record whose
        affected fields are unknown, with a machine-readable note, counted in self.summary."""
        import collections
        import traceback
        self.files = files
        self.run_fact = run_fact or {}
        self.functions = {f.get("id"): f for f in (functions or []) if f.get("id")}
        self.status = V2.StatusDecider(self)
        self.sites = {}
        for i, s_ in enumerate(sites):
            if not s_.get("id"):
                s_["id"] = f"__anon{i}"
            self.sites.setdefault(s_["id"], s_)
        self._maps = {}
        self.summary = {"sites_in": len(sites), "records_out": 0, "site_records": 0, "instantiation_records": 0,
                        "file_records": 0, "absorbed": collections.Counter(), "rejected": collections.Counter(),
                        "internal_errors": 0, "errors": [], "site_status": collections.Counter(),
                        "status_basis": collections.Counter(), "access_class": collections.Counter(),
                        "outside_population_sites": 0}
        # R-LANG: language per file; sites in files outside the population are not analysed
        self.file_lang = {}
        rhc = self.run_fact.get("repo_has_c_files")
        paths = set(files) | {(s_.get("anchor") or {}).get("path") for s_ in sites if (s_.get("anchor") or {}).get("path")}
        for pth in paths:
            self.file_lang[pth] = V2.file_language(pth, files.get(pth), rhc)
        kept = []
        for s_ in sites:
            pth = (s_.get("anchor") or {}).get("path")
            if pth and self.file_lang.get(pth, (self.lang,))[0] not in V2.POPULATION:
                self.summary["outside_population_sites"] += 1
                continue
            if ((s_.get("context") or {}).get("compiled")) is False:
                self.summary["rejected"]["R-CTX-COND-not-compiled"] += 1
                continue
            kept.append(s_)
        sites = kept
        try:
            self.status.collect(sites)
        except Exception as ex:
            self.summary["errors"].append({"stage": "status-evidence", "error": f"{type(ex).__name__}: {ex}"})
        self.absorbed = {}        # site id -> reason
        self.merge_into = {}      # consumer id -> producer id
        self.multi_uses = {}      # producer id -> [consumer ids]
        self.size_exact_for = {}  # target site id -> set of binding ids (R-UNIT-5 into index expressions)

        def err(site, stage, ex):
            self.summary["internal_errors"] += 1
            if len(self.summary["errors"]) < 200:
                self.summary["errors"].append({"site": (site or {}).get("id"), "stage": stage,
                                               "error": f"{type(ex).__name__}: {ex}",
                                               "where": traceback.format_exc(limit=-1).strip().splitlines()[-2:]})
        failed = set()
        for s_ in sites:
            if s_.get("construct") == "chain":
                try:
                    self.map_site(s_)
                except Exception as ex:
                    err(s_, "map", ex)
                    failed.add(s_["id"])
                    self._maps[s_["id"]] = []
        self._link_err = lambda site, ex: err(site, "link", ex)
        try:
            self._link()
        except Exception as ex:       # linking is an optimisation of record count; on failure every fact stands alone
            err(None, "link", ex)
            self.absorbed, self.merge_into, self.multi_uses, self.size_exact_for = {}, {}, {}, {}
        units = []
        for s_ in sites:
            if s_["id"] in self.absorbed:
                self.summary["absorbed"][self.absorbed[s_["id"]]] += 1
                continue
            self._reject_rule = None
            try:
                if s_["id"] in failed:
                    raise RuntimeError("operation mapping failed")
                got = self.build(s_)
                if not got:
                    self.summary["rejected"][self._reject_rule or "no-record"] += 1
                units += got
            except Exception as ex:
                err(s_, "build", ex)
                units.append(("error", s_, f"{type(ex).__name__}: {ex}"))
        # site status (R-STATUS-1..4): rejected candidates (not_site) are not written
        kept_units = []
        for u in units:
            if isinstance(u, tuple):
                kept_units.append(u)
                continue
            try:
                stt, basis, checked, _ = self.status.decide(u)
            except Exception as ex:
                err(u.site, "status", ex)
                stt, basis, checked = "undetermined", ("declaration_not_read" if RANK[self.level] < RANK["P3"]
                                                       else "external_type"), ["tables"]
            if stt == "not_site":
                self.summary["rejected"]["R-STATUS-2"] += 1
                continue
            u.site_status, u.status_basis, u.status_checked = stt, basis, checked
            kept_units.append(u)
        units = kept_units
        try:
            self._retraversal([u for u in units if not isinstance(u, tuple)])
        except Exception as ex:
            err(None, "retraversal", ex)
        recs = []
        for u in units:
            if isinstance(u, tuple):
                recs.append(self.error_record(u[1], u[2]))
                continue
            try:
                recs += self.records(u)
            except Exception as ex:
                err(u.site, "records", ex)
                recs.append(self.error_record(u.site, f"{type(ex).__name__}: {ex}"))
        # R-ANCHOR-6: sites sharing an anchor are numbered by ordinal (several facts reported on one token)
        seen = {}
        dup = 0
        for r in recs:
            if r["record_type"] != "site":
                continue
            an = r["anchor"]
            key = (an["path"], an["line"], an["col"])
            used = seen.setdefault(key, set())
            o = an.get("ordinal", 0)
            if o in used:
                o = max(used) + 1
                an["ordinal"] = o
                dup += 1
                note = {"duplicate_anchor": True}
                r["notes"] = (r.get("notes", "") + "; " if r.get("notes") else "") + json.dumps(note)
            used.add(o)
        self.summary["duplicate_anchors"] = dup
        # one file record per examined file (schema §3.5, R-LANG)
        # also for files that hold candidates but have no file fact (analysed), so coverage is complete
        for pth in sorted(set(files) | {p for p in self.file_lang if p}):
            lang_, basis_ = self.file_lang.get(pth) or V2.file_language(pth, files.get(pth), rhc)
            recs.append(V2.file_record(self, pth, files.get(pth), lang_, basis_))
        for r in recs:
            if r["record_type"] == "site":
                self.summary["site_status"][r.get("site_status", "site")] += 1
                if r.get("status_basis"):
                    self.summary["status_basis"][r["status_basis"]] += 1
                if r.get("access_class"):
                    self.summary["access_class"][r["access_class"]] += 1
        self.summary["records_out"] = len(recs)
        self.summary["site_records"] = sum(1 for r in recs if r["record_type"] == "site")
        self.summary["file_records"] = sum(1 for r in recs if r["record_type"] == "file")
        self.summary["instantiation_records"] = len(recs) - self.summary["site_records"] - self.summary["file_records"]
        for k in ("absorbed", "rejected", "site_status", "status_basis", "access_class"):
            self.summary[k] = dict(self.summary[k])
        return recs

    def error_record(self, site, message):
        """A schema-valid record for a site the engine failed on: every decided field unknown."""
        a = dict((site or {}).get("anchor") or {})
        anchor = {k: a[k] for k in ("path", "line", "col", "token", "ordinal") if k in a}
        anchor.setdefault("path", "?")
        anchor["line"] = max(1, int(anchor.get("line") or 1))
        anchor["col"] = max(1, int(anchor.get("col") or 1))
        uv = unknown_vec()
        fam = {"loop": "loop", "recursion": "recursion"}.get((site or {}).get("construct"), U)
        lang_, lbasis = (getattr(self, "file_lang", {}) or {}).get(anchor["path"], (self.lang, None))
        if lang_ not in V2.POPULATION:
            lang_ = self.lang
        rec = {"schema_version": "2", "record_type": "site", "anchor": anchor, "repo": self.repo, "commit": self.commit,
               "language": lang_, "analyzer": {"name": self.name, "version": self.version, "level": self.level},
               "site_status": "undetermined", "status_basis": ("declaration_not_read" if RANK[self.level] < RANK["P3"]
                                                               else "external_type"), "status_checked": ["tables"],
               "function": ((site or {}).get("function") or {}).get("name") or "<toplevel>",
               "kind": U, "kind_family": fam, "stages": [{"op": U, "form": U}],
               "sources": [{"id": "s0", "role": U, "structure": {"class": "unknown"}, "provided": uv,
                            "required": copy.deepcopy(uv), "required_min": copy.deepcopy(uv)}],
               "consumption": {"mode": U, "into": None}, "early_exit": U, "mutation": U, "execution": U, "escapes": U,
               "retraversal_group": None,
               "context": {"code_role": U, "macro": U, "vendored": False, "generated": False},
               "resolution": {k: U for k in ("kind", "op", "structure", "provided", "required", "consumption",
                                             "early_exit", "mutation", "execution", "escapes", "context")},
               "retraversal_with": [],
               "rules": ["ENGINE-ERROR"],
               "notes": json.dumps({"engine_error": message, "fact_id": (site or {}).get("id")})}
        try:
            ff = self.files.get(anchor["path"])
            rec["context"] = build_context(site, ff, self.lang, self.table, set(), Res(self.level))
            rec["resolution"]["context"] = "P0"
        except Exception:
            pass
        return rec

    # ------------------------------------------------------------------ linking (R-UNIT-2, -5, R-REC, R-CANON-5)
    def _link(self):
        for s in list(self.sites.values()):
            try:
                res = s.get("result") or {}
                if s.get("construct") in ("chain", "comprehension") and res.get("use") == "bound":
                    b = res.get("binding") or {}
                    if b.get("reassigned"):
                        continue
                    if not self.value_is_pipeline({"binding": {"init": {"kind": "site_result", "site": s["id"]}}}):
                        continue
                    cons = [u["site"] for u in b.get("uses", []) or [] if u.get("kind") == "source_of" and u.get("site") in self.sites]
                    if len(cons) == 1:
                        self.merge_into[cons[0]] = s["id"]
                        self.absorbed[s["id"]] = "R-UNIT-2"
                    elif len(cons) > 1:
                        cons = [c for c in cons if any(k == "op" and e["op"] != "view"
                                                       for k, e, _ in (self._maps.get(c) or self.map_site(self.sites[c])
                                                                       if self.sites[c].get("construct") == "chain" else
                                                                       [("op", {"op": "for_each"}, None)]))]
                        if len(cons) < 2:
                            continue
                        self.multi_uses[s["id"]] = cons
                        for c in cons:
                            self.absorbed[c] = "R-UNIT-2"
            except Exception as ex:   # one malformed fact must not undo the links of the others
                self._link_err(s, ex)
        # a comprehension whose generator is the sole argument of a call is a stage of that call (schema 2.2)
        for s in list(self.sites.values()):
            try:
                c = s.get("comprehension") or {}
                if s.get("construct") == "comprehension" and (c.get("driver_call") or s.get("comprehension_of")):
                    if c.get("driver_call") in self.sites or s.get("comprehension_of"):
                        self.absorbed.setdefault(s["id"], "R-UNIT-1")
            except Exception as ex:   # one malformed fact must not undo the links of the others
                self._link_err(s, ex)
        # R-UNIT-4 exception: destructuring or constant-index access to a tuple-like element of window/zip/enumerate/chunk
        for s in list(self.sites.values()):
            try:
                if s.get("construct") != "chain" or s["id"] in self.absorbed:
                    continue
                stages = (s.get("chain") or {}).get("stages") or []
                if len(stages) != 1 or stages[0].get("syntax") != "subscript":
                    continue
                vals = values_by_vid(s)
                v = vals.get(stages[0].get("receiver"))
                eo = (v or {}).get("element_of") or {}
                if isinstance(eo, str):          # tolerate a bare site id
                    eo = {"site": eo}
                if not isinstance(eo, dict):
                    continue
                prod = self.sites.get(eo.get("site"))
                if not prod:
                    continue
                ix = [a.get("index") or {} for a in stages[0].get("args") or [] if a.get("kind") == "index"]
                const = ix and all(not i.get("terms") and not i.get("var") and not i.get("unknown") and not i.get("midpoint")
                                   and not i.get("indirect") for i in ix)
                pm = self.map_site(prod) if prod.get("construct") == "chain" else []
                k = eo.get("stage", 0)
                if const and k < len(pm) and pm[k][0] == "op":
                    e, pst = pm[k][1], pm[k][2]
                    literal = all(a.get("kind") == "literal" for a in (pst.get("args") or []) if a.get("kind") not in ("closure",)) \
                        or (e.get("args") or {}).get("k") == "literal"
                    if e["op"] in ("zip", "enumerate") or (e["op"] in ("window", "chunk") and literal):
                        self.absorbed[s["id"]] = "R-UNIT-4"
            except Exception as ex:   # one malformed fact must not undo the links of the others
                self._link_err(s, ex)
        # size queries absorbed (R-UNIT-5)
        for s in list(self.sites.values()):
            try:
                if s.get("construct") != "chain" or s["id"] in self.absorbed:
                    continue
                ms = self._maps.get(s["id"], [])
                ops = [e["op"] for k, e, _ in ms if k == "op" and e["op"] != "view"]
                if not (ops and ops[-1] in ("size", "count") and len(ops) == 1 and
                        any(e.get("canon14") for k, e, _ in ms if k == "op")):
                    continue
                res = s.get("result") or {}
                use = res.get("use")
                targets = []
                if use in ABSORB_USES:
                    targets = [(use, res.get("site") or res.get("in_loop_header"))]
                elif use == "bound":
                    uses = (res.get("binding") or {}).get("uses", []) or []
                    if uses and all(u.get("kind") in ABSORB_USES for u in uses):
                        targets = [(u["kind"], u.get("site")) for u in uses]
                elif res.get("in_loop_header"):
                    targets = [("loop_bound", res["in_loop_header"])]
                if targets:
                    self.absorbed[s["id"]] = "R-UNIT-5"
                    for kind, t in targets:
                        if kind in ("index_expr", "guard") and t:
                            bids = {binding_id(v) for v in s.get("values", []) or []}
                            self.size_exact_for.setdefault(t, set()).update(bids)
            except Exception as ex:   # one malformed fact must not undo the links of the others
                self._link_err(s, ex)
        # R-CANON-2 (v2): erase-remove written over two statements
        for s in list(self.sites.values()):
            try:
                if s.get("construct") != "chain" or s["id"] in self.absorbed:
                    continue
                st0 = ((s.get("chain") or {}).get("stages") or [None])[0]
                if not st0 or st0.get("name") != "erase":
                    continue
                for a in st0.get("args") or []:
                    pid = a.get("site") if a.get("kind") == "position" else None
                    p = self.sites.get(pid) if pid else None
                    if not p or p.get("construct") != "chain":
                        continue
                    pm = self._maps.get(pid) or []
                    uses = (((p.get("result") or {}).get("binding") or {}).get("uses") or [])
                    if any(k == "op" and e.get("canon2_partial") for k, e, _ in pm) and uses and \
                            all(x.get("kind") == "position_arg" and x.get("site") == s["id"] for x in uses):
                        self.merge_into[s["id"]] = pid
                        self.absorbed[pid] = "R-CANON-2"
                        self._canon2_pos = getattr(self, "_canon2_pos", {})
                        self._canon2_pos[s["id"]] = pid
            except Exception as ex:
                self._link_err(s, ex)
        # recursion absorbs accesses to its parameter in the same function (R-REC)
        for s in list(self.sites.values()):
            try:
                if s.get("construct") != "recursion":
                    continue
                vals = values_by_vid(s)
                p = vals.get((s.get("recursion") or {}).get("param"))
                pb = binding_id(p)
                fid = (s.get("function") or {}).get("id")
                if not pb or not fid:
                    continue
                for o in self.sites.values():
                    if o is s or o["id"] in self.absorbed or (o.get("function") or {}).get("id") != fid:
                        continue
                    if o.get("construct") != "chain":
                        continue
                    ops = [e["op"] for k, e, _ in self._maps.get(o["id"], []) if k == "op"]
                    vb = {binding_id(v) for v in o.get("values", []) or []}
                    if ops and set(ops) <= {"size", "is_empty", "front", "back", "index_read", "slice", "drop", "drop_last", "count",
                                            "view"} and pb in vb:
                        self.absorbed[o["id"]] = "R-REC"
            except Exception as ex:   # one malformed fact must not undo the links of the others
                self._link_err(s, ex)
        # R-CANON-5: the copy/collect that initialises a reordered local
        for s in list(self.sites.values()):
            try:
                if s.get("construct") != "chain":
                    continue
                ms = self._maps.get(s["id"]) or []
                for v in s.get("values", []) or []:
                    init = ((v.get("binding") or {}).get("init") or {})
                    if not (init.get("kind") in ("copy", "clone", "to_vec", "collect", "convert") and init.get("site") and
                            init.get("first_use_is_this_site") and init.get("site") in self.sites):
                        continue
                    reorder = any(k == "op" and e["op"] in ("sort", "reverse", "partition", "dedup", "shuffle", "rotate")
                                  and e["form"] == "in_place" and st.get("receiver") == v.get("vid")
                                  for k, e, st in ms)
                    if reorder:
                        self.absorbed.setdefault(init["site"], "R-CANON-5")
            except Exception as ex:   # one malformed fact must not undo the links of the others
                self._link_err(s, ex)    # ------------------------------------------------------------------ build
    def build(self, s):
        c = s.get("construct")
        if c == "loop":
            return L.build_loop_units(self, s)
        if c == "recursion":
            return [self.build_recursion(s)]
        if c in ("chain", "comprehension", "broadcast"):
            u = self.build_chain(s)
            return [u] if u else []
        return []

    # ---------------------------------------------------------------- chain units
    def build_chain(self, s, loop_terminal=None):
        """Library-family site (also the header pipeline of a for-each loop when loop_terminal is given)."""
        anchor = s["anchor"]
        producer = self.merge_into.get(s["id"])
        u = Unit(self, s, anchor)
        segs = []
        if producer:
            segs.append(self.sites[producer])
            u.rules.add("R-UNIT-2")
        segs.append(s)
        excluded = None
        pbind = None
        last = None
        for seg in segs:
            r = self._collect_segment(u, seg, pbind, last)
            if r == "excl":
                self._reject_rule = next((x for x in sorted(u.rules) if x.startswith("R-EXCL")), "R-EXCL")
                return None
            if r is None:
                rr = [st_.get("_excl_callee") for st_ in ((seg.get("chain") or {}).get("stages") or []) if st_.get("_excl_callee")]
                if "R-EXCL-12" in u.rules:
                    rr = ["R-EXCL-12"] + rr
                self._reject_rule = rr[0] if rr else "no-sequence-operation"   # no stage maps to an operation of the table
                return None
            last = r
            pbind = ((seg.get("result") or {}).get("binding") or {}).get("id")
        if loop_terminal is not None:
            ft = Stage("for_each", "terminal", syntax="loop")
            ft.lvl = lv(loop_terminal)
            src_ref = loop_terminal.get("iterates")
            if last is not None:
                ft.inputs.append(("stage", last))
            u.stages.append(ft)
        if not u.stages:
            return None
        # a chain whose traversed value the facts do not name (P0: no arguments): one placeholder source of
        # unknown structure, so that the operation rows still decide what they can
        if u.stages and not u.order:
            u.add_source("?", None, TypeInfo())
            for st in u.stages:
                if not any(k == "stage" for k, _ in st.inputs):
                    st.inputs.insert(0, ("src", "?"))
                    break
        # multi_use: uses are the consumers' terminal stages
        if s["id"] in self.multi_uses:
            for cid in self.multi_uses[s["id"]]:
                cs = self.sites[cid]
                for k, e, st in self._maps.get(cid, []):
                    if k == "op" and e["op"] != "view":
                        op, form = e["op"], e["form"]
                        if e.get("canon14"):
                            op = self._canon14_kind(u, len(u.stages) - 1, ("stage", len(u.stages) - 1))
                        stg = Stage(op, form, raw=st, anchor=st.get("anchor"), native=st.get("spelled") or st.get("name"),
                                    syntax=st.get("syntax"), entry=e)
                        stg.args.update(self._stage_args(e, st, u, cs))
                        u.uses.append(stg)
            u.rules.add("R-UNIT-2")
            if not u.uses:
                self.multi_uses.pop(s["id"], None)
        self._canonicalise(u, s)
        if not u.stages:
            self._reject_rule = "R-EXCL-12" if "R-EXCL-12" in u.rules else "R-CANON-0"
            return None       # only identity adaptors (R-CANON-0): nothing traverses here
        if loop_terminal is None and len(u.stages) == 1 and u.stages[0].op == "collect" and \
                (u.stages[0].raw or {}).get("syntax") == "constructor":
            # R-EXCL-3 v2 boundary: a conversion of a named value to the same class and element unit
            raw = u.stages[0].raw
            args = [a for a in raw.get("args") or [] if a.get("kind") == "value"]
            rt = type_info({"types": [{"canonical": raw.get("spelled") or raw.get("name")}]}, self.table)
            ins = [x for k, x in u.stages[0].inputs if k == "src"]
            if len(args) == 1 and len(ins) == 1 and rt.known and u.sources[ins[0]].ti.known and \
                    u.sources[ins[0]].ti.cls == rt.cls and (u.sources[ins[0]].ti.unit or None) == (rt.unit or None):
                self._reject_rule = "R-EXCL-3"
                return None
        if loop_terminal is None and len(u.stages) == 1 and u.stages[0].op == "for_each" and u.order and \
                all(u.sources[k].ti.cls == "integer_range" for k in u.order):
            self._reject_rule = "R-EXCL-8"      # R-EXCL-8 v2: a counting for_each over an integer range
            return None
        self._kind_chain(u, s)
        self._result(u, s)
        self._requirements_chain(u, s)
        return u

    def _stage_args(self, e, st, u, site):
        a = {}
        ea = dict(e.get("args") or {})
        if e.get("args_by_name", {}).get(st.get("name")):
            ea.update(e["args_by_name"][st["name"]])
        for k in ("stable", "commutative", "hashed", "dims", "ends", "unordered"):
            if k in ea:
                a[k] = ea[k]
        if e.get("parallel"):
            u.execution = "parallel"
            u.rules.add("R-PAR")
        kk = k_kind(e, st)
        if kk:
            a["k"] = kk
        if e["op"] in ("sort", "partition", "min_max", "select"):
            a["key"] = has_key_arg(e, st)
        if e["op"] == "fold":
            fo = fold_op_of(e, st)
            a["_fold_op"] = fo
            if fo in COMM or ea.get("commutative"):
                pass
        for k in ("ends_with", "at_back", "merge_kind", "relinks", "k_value"):
            if k in ea:
                a["_" + k] = ea[k]
        if any(x.get("kind") == "keyword" and x.get("keyword") == "dims" for x in st.get("args") or []):
            a["dims"] = True
        return a

    def _collect_segment(self, u, seg, pbind, plast):
        """Map one site's stages into u.stages; returns index of its last stage, 'excl', or None."""
        vals = values_by_vid(seg)
        ms = self._maps.get(seg["id"]) if seg.get("construct") == "chain" else None
        if seg.get("construct") == "comprehension":
            return self._collect_comprehension(u, seg, vals, pbind, plast)
        if seg.get("construct") == "broadcast":
            return self._collect_broadcast(u, seg, vals)
        if ms is None:
            ms = self.map_site(seg)
        local = {}
        local_src = {}
        local_lazy = set()      # raw stage indices whose output is lazy (for lazy_if_lazy_receiver)
        any_op = False
        for i, (kind, e, st) in enumerate(ms):
            if kind == "excl":
                u.rules.add(e)
                if not any_op:
                    return "excl"
                continue
            rt0 = st.get("result_type")
            if rt0 and kind in ("op", "ambiguous", "none") and \
                    type_info({"types": [rt0]}, self.table).cls in ("io", "generator"):
                kind = "none"     # a producer of an I/O or generator sequence (reader.lines(), eachline(io))
            if kind == "none":
                # not a sequence operation (as_ref, lines on a reader, unwrap_or): pass-through wiring, or a new
                # source when the stage's result type is a sequence type of the table
                r = st.get("receiver")
                rt = st.get("result_type")
                if not rt and not st.get("_excl_callee"):
                    lr = self.table.library_return(st.get("name"), st.get("arity"))
                    if lr and isinstance(lr.get("returns"), dict) and "$" not in (lr["returns"].get("canonical") or "$"):
                        rt = dict(lr["returns"], via="library_return", _lvl="P2")    # P2: the fixed table of returns
                rv = vals.get(r) if r and not r.startswith("stage:") else None
                generic_recv = bool(rv and any(t.get("generic_param") for t in rv.get("types", []) or []))
                rt_cls = type_info({"types": [rt]}, self.table).cls if rt else None
                if generic_recv and rt_cls in ("io", "generator"):
                    generic_recv = False   # a producer of a new sequence (reader.lines()): its class is its own
                if rt and not generic_recv and rt_cls not in (None, "not_a_sequence"):
                    sv = {"vid": f"{seg['id']}:stage{i}", "expr": st.get("spelled") or st.get("name"), "types": [rt],
                          "_lvl": lv(rt)}
                    local_src[i] = self._src(u, seg, sv, Stage(None, None))
                elif r and r.startswith("stage:") and int(r.split(":")[1]) in local:
                    local[i] = local[int(r.split(":")[1])]
                elif r and r.startswith("stage:") and int(r.split(":")[1]) in local_src:
                    local_src[i] = local_src[int(r.split(":")[1])]
                elif r and r in vals and not any_op:
                    local_src[i] = self._src(u, seg, vals[r], Stage(None, None))
                elif r and r in vals and generic_recv:
                    local_src[i] = self._src(u, seg, vals[r], Stage(None, None))
                continue
            any_op = True
            if kind == "ambiguous":
                e = {"op": U, "form": U, "names": [st.get("name")], "status": "ambiguous", "source": ""}
                u.rules.add("ENGINE-OP-AMBIGUOUS")
            stg = Stage(e["op"], e["form"], raw=st, anchor=st.get("anchor"), native=st.get("spelled") or st.get("name"),
                        syntax=st.get("syntax"), entry=e)
            u.res.use("op", lv(st))
            # R-SCOPE-TEXT (v1): find vs search_subseq is decided by the argument's kind
            pattern = None
            if e["op"] in ("find", "search_subseq", "contains") and (e.get("subseq_if_literal_string") or
                                                                   e.get("find_char_is_find") or e["op"] in ("search_subseq",
                                                                                                            "contains")):
                kind_ = None
                rx = any(a.get("kind") == "literal" and (a.get("literal_kind") or V2.literal_kind(a.get("literal"))) == "regex"
                         for a in st.get("args") or [])
                for a in ([] if rx else (st.get("args") or [])):
                    k = a.get("kind")
                    if k == "literal":
                        lt = str(a.get("literal", ""))
                        lk = a.get("literal_kind") or V2.literal_kind(lt)
                        if lk == "regex":
                            kind_, pattern = "regex", None      # regex matching: search_subseq, haystack only (J8)
                            break
                        kind_ = "seq" if lk == "string" else ("elem" if lk == "char" else None)
                        pattern = a if kind_ == "seq" else None
                        break
                    if k in ("closure", "function"):
                        kind_ = "elem"
                        break
                    if k in ("value", "variable") and a.get("value") in vals:
                        ti_ = type_info(vals[a["value"]], self.table)
                        if ti_.known:
                            kind_ = "seq" if ti_.cls == "string" else "elem"
                            pattern = a if kind_ == "seq" else None
                        break
                    if k == "variable" and e.get("find_char_is_find"):
                        kind_ = "elem"
                        break
                if rx:
                    kind_, pattern = "regex", None
                recv_string = False
                r_ = st.get("receiver")
                if r_ and r_.startswith("stage:"):
                    j_ = int(r_.split(":")[1])
                    recv_string = j_ in local_src and u.sources[local_src[j_]].ti.cls == "string"
                elif r_ in vals:
                    recv_string = type_info(vals[r_], self.table).cls == "string"
                if kind_ == "regex":
                    stg.op = "search_subseq"
                    u.rules.add("R-SCOPE-TEXT")
                elif kind_ == "seq" and (e["op"] != "contains" or recv_string or e.get("subseq_if_literal_string")):
                    stg.op = "search_subseq"
                    u.rules.add("R-SCOPE-TEXT")
                elif kind_ == "elem" and e["op"] == "search_subseq" and (e.get("find_char_is_find") or
                                                                       e.get("subseq_if_literal_string")):
                    stg.op = "find"
                if stg.op != "search_subseq":
                    pattern = None
            mode = st.get("mode")
            if st.get("syntax") == "subscript" and stg.op == "index_read" and (
                    (seg.get("result") or {}).get("use") == "assignment_target" or mode in ("write", "readwrite")):
                stg.op, stg.form = "index_write", "in_place"
                if mode == "readwrite" or (seg.get("result") or {}).get("compound_op"):
                    stg.flags["readwrite"] = True
            r0 = st.get("receiver")
            if e.get("lazy_if_lazy_receiver") and r0 and r0.startswith("stage:") and int(r0.split(":")[1]) in local_lazy:
                stg.form = "lazy"
            stg.args.update(self._stage_args(e, st, u, seg))
            if e.get("text_op") or (e.get("text_op_if_string")):
                stg.flags["text_op"] = e.get("text_op", False) or "if_string"
            pre = []      # implicit stages before this one
            inputs = []
            # receiver
            r = st.get("receiver")
            if r:
                if r.startswith("stage:"):
                    j = int(r.split(":")[1])
                    if j in local:
                        inputs.append(("stage", local[j]))
                    elif j in local_src:
                        inputs.append(("src", local_src[j]))
                else:
                    v = vals.get(r)
                    if v is not None and pbind and binding_id(v) == pbind and plast is not None:
                        inputs.append(("stage", plast))
                    elif v is not None and v.get("literal_list"):
                        for mv in v["literal_list"]:
                            if mv in vals:
                                inputs.append(("src", self._src(u, seg, vals[mv], stg)))
                        stg.flags["literal_list"] = True
                    elif v is not None and (e.get("receiver_is_sink") or e.get("sink_receiver")):
                        key = self._src(u, seg, v, stg)          # copy_from_slice: the receiver is the sink
                        u.sources[key].sink_kind = "structural" if e.get("sink_receiver") else "assign"
                        stg.flags.setdefault("outputs", []).append(key)
                    elif v is not None:
                        inputs.append(("src", self._src(u, seg, v, stg)))
            # arguments
            iters = []
            for a in st.get("args") or []:
                k = a.get("kind")
                if k == "range" and not a.get("value") and r and r in vals:
                    a = dict(a, value=r)
                    inputs = [x for x in inputs if x != ("src", binding_id(vals[r]) or f"{seg['id']}:{r}")]
                if k == "stage" and a.get("stage"):
                    j = int(a["stage"].split(":")[1])
                    if j in local:
                        inputs.append(("stage", local[j]))
                elif k == "keyword" and (a.get("arg") or {}).get("kind") in ("value", "stage"):
                    pass
                elif k == "index" and not (a.get("value") in vals and a.get("value") != r and r):
                    # ir.md 6.2 / IR 2 16.3: the index argument names no value; its normal form is in `index`
                    if a.get("value") in vals and not r:
                        inputs.append(("src", self._src(u, seg, vals[a["value"]], stg)))
                    stg.flags.setdefault("index", []).append(a.get("index") or {"unknown": True})
                elif k == "literal" and (st.get("syntax") == "subscript" or e["op"] in ("index_read", "index_write", "nth")) \
                        and V2.literal_kind(a.get("literal")) in ("integer", "string", "symbol", "char") \
                        and e["op"] not in ("search_subseq", "find", "contains"):
                    stg.flags.setdefault("index", []).append(V2.index_from_literal(a))
                elif k == "variable" and e["op"] in ("index_read", "index_write", "nth", "insert", "erase", "swap_elements"):
                    stg.flags.setdefault("index", []).append({"var": True, "constant": bool(a.get("constant")),
                                                              "_lvl": lv(a)})
                elif k in ("value", "range", "index") and a.get("value") in vals:
                    v = vals[a["value"]]
                    if pbind and binding_id(v) == pbind and plast is not None:
                        inputs.append(("stage", plast))
                        continue
                    ti = type_info(v, self.table)
                    if k == "value" and (ti.cls == "not_a_sequence" or v.get("is_scalar")):
                        continue
                    if k == "value" and not ti.known and not (v.get("literal_list") or e["op"] in
                                                             ("zip", "concat", "append", "merge", "set_algebra", "compare",
                                                              "collect", "product", "flatten", "search_subseq", "copy") or
                                                             not r):
                        continue
                    if k == "value" and e["op"] in ("contains", "find", "count", "binary_search", "fill", "append", "insert",
                                                    "index_write") and r and not ti.known:
                        continue
                    if k == "value" and e["op"] in ("contains", "binary_search", "count", "find", "index_read") and \
                            not r and ti.cls is None and e.get("container_arg") is not None and \
                            (st.get("args") or []).index(a) != e["container_arg"]:
                        continue
                    if k == "value" and v.get("literal_list"):
                        for mv in v["literal_list"]:
                            if mv in vals:
                                inputs.append(("src", self._src(u, seg, vals[mv], stg)))
                        stg.flags["literal_list"] = True
                        continue
                    if k == "value" and e["op"] == "search_subseq" and r:
                        continue
                    key = self._src(u, seg, v, stg)
                    if k == "range":
                        pre += self._range_stages(a, key, st)
                        inputs.append(("src", key))
                    elif k == "index":
                        inputs.append(("src", key))
                        stg.flags.setdefault("index", []).append(a.get("index") or {"unknown": True})
                    else:
                        inputs.append(("src", key))
                elif k == "iter" and a.get("value") in vals:
                    iters.append(a)
                elif k == "inserter" and a.get("value") in vals:
                    key = self._src(u, seg, vals[a["value"]], stg)
                    u.sources[key].sink_kind = "append"
                    stg.flags.setdefault("outputs", []).append(key)
                elif k == "position" and plast is not None and a.get("site") and \
                        getattr(self, "_canon2_pos", {}).get(seg["id"]) == a.get("site"):
                    inputs.append(("stage", plast))       # R-CANON-2 v2: the merged remove_if/unique result
                elif k == "position" and a.get("value") in vals and e["op"] in ("merge", "set_algebra", "zip", "concat",
                                                                                 "compare", "append", "search_subseq") \
                        and type_info(vals[a["value"]], self.table).known:
                    inputs.append(("src", self._src(u, seg, vals[a["value"]], stg)))   # a sequence reported as a position
                elif k == "position":
                    if a.get("site") and a.get("site") in self.sites:
                        stg.flags["held_position"] = a.get("site")   # R-UNIT-6 v2 / R-POS-0: offsets are not held
                    else:
                        stg.flags.setdefault("index", []).append({"var": True, "_lvl": lv(a)})
                    u.res.use("required", lv(a))
                elif k == "exec_policy":
                    if a.get("name") in self.table.t.get("parallel_markers", []) or \
                            (a.get("name") or "").split("::")[-1] in ("par", "par_unseq"):
                        u.execution = "parallel"
                        u.rules.add("R-PAR")
                elif k == "literal" and e["op"] == "search_subseq":
                    pass
            if e["op"] == "replace" and stg.form != "in_place" and pattern is None:
                # R-OP replace (eager, v2): a sequence pattern is a source (as search_subseq)
                pa = next((a for a in st.get("args") or [] if a.get("kind") in ("literal", "value")), None)
                if pa is not None and ((pa.get("kind") == "literal" and (pa.get("literal_kind") or V2.literal_kind(pa.get("literal"))) == "string")
                                       or (pa.get("kind") == "value" and pa.get("value") in vals and
                                           type_info(vals[pa["value"]], self.table).cls == "string")):
                    pattern = pa
                    stg.flags["seq_pattern"] = True
            if e.get("set_arg") and pattern is None:
                # find with a set argument (R-OP v2): the set is a source, scanned again for every element
                sa = next((a for a in st.get("args") or [] if a.get("kind") in ("literal", "value")), None)
                if sa is not None and (sa.get("kind") == "literal" or sa.get("value") in vals):
                    if sa.get("kind") == "literal":
                        lt = self.table.t.get("string_literal_type")
                        sv = {"vid": f"{seg['id']}:set{i}", "expr": sa.get("literal"),
                              "types": [{"canonical": lt, "via": "literal", "_lvl": lv(sa)}] if lt else [], "_lvl": lv(sa)}
                    else:
                        sv = vals[sa["value"]]
                    sk = self._src(u, seg, sv, stg)
                    u.sources[sk].flags["set"] = True
                    inputs = [x for x in inputs if x != ("src", sk)] + [("src", sk)]
            if pattern is not None:
                if pattern.get("kind") == "literal":
                    lt = self.table.t.get("string_literal_type")
                    pv = {"vid": f"{seg['id']}:pattern{i}", "expr": pattern.get("literal"),
                          "types": [{"canonical": lt, "via": "literal", "_lvl": lv(pattern)}] if lt else [], "_lvl": lv(pattern)}
                else:
                    pv = vals[pattern["value"]]
                pk = self._src(u, seg, pv, stg)
                u.sources[pk].flags["pattern"] = True
                inputs = [x for x in inputs if x != ("src", pk)] + [("src", pk)]
            # iterator arguments: ranges [b, e) and lone output/position iterators
            used = set()
            for i1, a in enumerate(iters):
                if i1 in used:
                    continue
                if a.get("pos") in ("begin", "rbegin", "data"):
                    for i2 in range(i1 + 1, len(iters)):
                        b = iters[i2]
                        if i2 not in used and b.get("value") == a.get("value") and (
                                b.get("pos") in ("end", "rend") or (b.get("pos") == "begin" and (b.get("offset") or {}))):
                            used.update({i1, i2})
                            v = vals[a["value"]]
                            if pbind and binding_id(v) == pbind and plast is not None:
                                inputs.append(("stage", plast))
                            else:
                                key = self._src(u, seg, v, stg)
                                pre += self._iter_pair_stages(a, b, key, st)
                                inputs.append(("src", key))
                            break
            for i1, a in enumerate(iters):
                if i1 in used:
                    continue
                v = vals[a["value"]]
                key = self._src(u, seg, v, stg)
                if e.get("output_arg"):
                    stg.flags.setdefault("outputs", []).append(key)
                elif e["op"] in ("insert", "erase", "rotate", "append"):
                    stg.flags["iter_position"] = a
                else:
                    inputs.append(("src", key))
            if stg.op == "copy" and stg.flags.get("outputs"):
                outs_ = [u.sources[k_] for k_ in stg.flags["outputs"]]
                if not all(o.sink_kind == "append" and ((o.value or {}).get("binding") or {}).get("decl") == "local"
                           for o in outs_):
                    stg.form = "in_place"      # writes into existing storage of a sink (schema §3.1)
            # expansion (R-CANON-6) and implicit stages (R-CANON-7, reverse iterators)
            exp = e.get("expand")
            if e.get("expand_if_function_arg") and any(x.get("kind") in ("closure", "function") for x in st.get("args") or []):
                exp = e["expand_if_function_arg"]
            seq = []
            if exp:
                u.rules.add("R-CANON-6")
                for j, (op, form) in enumerate(exp):
                    x = Stage(op, form, raw=st, anchor=st.get("anchor") if j == len(exp) - 1 else None,
                              native=st.get("spelled") or st.get("name"), syntax=st.get("syntax"), entry=e)
                    x.args = dict(stg.args)
                    if op == "window":
                        x.args["k"] = "literal"
                    x.flags = dict(stg.flags) if j == len(exp) - 1 else {}
                    seq.append(x)
            else:
                seq.append(stg)
            # implicit stages apply to the first source input (the range they delimit)
            if pre:
                srcin = next((y for y in inputs if y[0] == "src"), None)
                prevref = srcin
                for p in pre:
                    p.inputs = [prevref] if prevref else []
                    u.stages.append(p)
                    prevref = ("stage", len(u.stages) - 1)
                inputs = [prevref] + [y for y in inputs if y != srcin]
            if st.get("syntax") == "subscript" and not pre and stg.op in ("index_read", "slice") and \
                    any(a.get("kind") == "range" and not a.get("step") for a in st.get("args") or []):
                # whole-range slice `&v[..]`, `v[:]`: the identity adaptor of R-CANON-0 (R-CANON-7 v2)
                srcin = next((y for y in inputs if y[0] == "src"), None)
                if srcin is not None:
                    local_src[i] = srcin[1]
                u.rules.add("R-CANON-0")
                u.rules.add("R-EXCL-12")
                continue
            if (st.get("syntax") == "subscript" or stg.op == "slice") and pre and \
                    any(a.get("kind") == "range" for a in st.get("args") or []):
                seq = []     # v[a..b]: the slice itself is the implicit stages (R-CANON-7)
                u.rules.add("R-CANON-7")
            for j, x in enumerate(seq):
                x.inputs = inputs if j == 0 else [("stage", len(u.stages) - 1)]
                u.stages.append(x)
            local[i] = len(u.stages) - 1
            # Swift-style lazy sequences: `.lazy`, and the stages a lazy receiver made lazy (lazy_if_lazy_receiver)
            if st.get("name") == "lazy" or (e.get("lazy_if_lazy_receiver") and u.stages[-1].form == "lazy") or \
                    (r0 and r0.startswith("stage:") and int(r0.split(":")[1]) in local_lazy and u.stages[-1].form == "lazy"
                     and e["op"] not in ("zip",)):
                local_lazy.add(i)
        if not any_op or not u.stages:
            return None
        return len(u.stages) - 1

    def _src(self, u, seg, v, stg):
        key = binding_id(v) or f"{seg['id']}:{v['vid']}"
        view = None
        # R-CANON-5: a local initialised by a copy of X, first used by an in-place reordering
        init = ((v.get("binding") or {}).get("init") or {})
        vals = values_by_vid(seg)
        if init.get("kind") in ("copy", "clone", "to_vec", "collect", "convert") and init.get("of") in vals and \
                init.get("first_use_is_this_site") and stg.op in ("sort", "reverse", "partition", "dedup", "shuffle", "rotate") \
                and stg.form == "in_place":
            x = vals[init["of"]]
            stg.form = "eager"
            stg.flags["canon5_into"] = type_info(v, self.table).cls
            u.rules.add("R-CANON-5")
            u.res.use("op", lv(v.get("binding")))
            v = x
            key = binding_id(v) or f"{seg['id']}:{v['vid']}"
        ti = type_info(v, self.table)
        src = u.add_source(key, v, ti)
        return key

    def _iter_pair_stages(self, a, b, key, st):
        out = []
        if a.get("pos") == "rbegin" and b.get("pos") == "rend":
            out.append(Stage("reverse", "lazy", native="rbegin/rend", syntax=st.get("syntax"), implicit=True))
        oa, ob = a.get("offset"), b.get("offset")
        if b.get("pos") == "begin" and ob and ob.get("k") in ("literal", "constant") and ob.get("sign") == "+" and \
                (not oa or (oa.get("k") in ("literal", "constant") and oa.get("sign") == "+")):
            if oa:
                x = Stage("drop", "lazy", native="begin()+k", implicit=True)
                x.args["k"] = oa.get("k")
                out.append(x)
            x = Stage("take", "lazy", native="begin()+k", implicit=True)
            x.args["k"] = ob.get("k") if not oa else ("literal" if oa.get("k") == ob.get("k") == "literal" else "constant")
            out.append(x)
            for x in out:
                x.lvl = lv(a)
            return out
        var = (oa and oa.get("k") == "variable") or (ob and ob.get("k") == "variable") or (b.get("pos") == "begin")
        if var:
            x = Stage("slice", "lazy", native="iterator arithmetic", implicit=True)
            x.flags["hi_variable"] = b.get("pos") == "begin" or bool(ob and ob.get("k") == "variable")
            x.flags["lo_variable"] = bool(oa and oa.get("k") == "variable")
            out.append(x)
        else:
            if oa and oa.get("sign") == "+":
                x = Stage("drop", "lazy", native="begin()+k", implicit=True)
                x.args["k"] = "literal" if oa.get("k") == "literal" else "constant"
                out.append(x)
            if ob and ob.get("sign") == "-":
                x = Stage("drop_last", "lazy", native="end()-k", implicit=True)
                x.args["k"] = "literal" if ob.get("k") == "literal" else "constant"
                out.append(x)
        for x in out:
            x.lvl = lv(a)
        return out

    def _range_stages(self, a, key, st):
        """R-CANON-7 for subscript ranges such as v[1..v.len()-1], v[i..j], v[2:end-1], v[1:2:end]."""
        lo, hi, step = a.get("lo") or {}, a.get("hi") or {}, a.get("step")
        out = []
        if step and step.get("k") in ("literal", "constant"):
            x = Stage("step", "lazy", native="range step", implicit=True)
            x.args["k"] = step.get("k")
            out.append(x)
        elif step:
            x = Stage("step", "lazy", native="range step", implicit=True)
            x.args["k"] = "variable"
            out.append(x)
        if lo.get("base") == "var" or hi.get("base") == "var":
            x = Stage("slice", "lazy", native="range", implicit=True)
            x.flags["hi_variable"] = hi.get("base") == "var"
            x.flags["lo_variable"] = lo.get("base") == "var"
            out.append(x)
        else:
            if lo.get("base") == "start" and lo.get("offset"):
                x = Stage("drop", "lazy", native="range lo", implicit=True)
                x.args["k"] = "literal" if lo.get("k", "literal") == "literal" else "constant"
                out.append(x)
            if hi.get("base") == "start" and hi.get("offset") is not None:
                x = Stage("take", "lazy", native="range hi", implicit=True)   # R-CANON-7 v2: two constant bounds
                x.args["k"] = "literal" if hi.get("k", "literal") == "literal" else "constant"
                out.append(x)
            if hi.get("base") == "end" and hi.get("offset"):
                x = Stage("drop_last", "lazy", native="range hi", implicit=True)
                x.args["k"] = "literal"
                out.append(x)
        for x in out:
            x.lvl = lv(a)
        return out

    def _collect_comprehension(self, u, seg, vals, pbind, plast):
        c = seg.get("comprehension") or {}
        last = None
        for g in c.get("generators", []) or []:
            if g.get("header"):
                hs = {"id": seg["id"] + "#gen", "construct": "chain", "chain": g["header"], "values": seg.get("values"),
                      "anchor": seg["anchor"], "_lvl": seg.get("_lvl")}
                self.sites[hs["id"]] = hs
                r = self._collect_segment(u, hs, pbind, plast)
                if isinstance(r, int):
                    last = r
            elif g.get("iterates") in vals:
                key = self._src(u, seg, vals[g["iterates"]], Stage(None, None))
                last = ("src", key)
        def push(op, form):
            nonlocal last
            x = Stage(op, form, native="comprehension", syntax="comprehension")
            x.lvl = lv(c)
            x.inputs = [last] if isinstance(last, tuple) else ([("stage", last)] if last is not None else [])
            u.stages.append(x)
            last = len(u.stages) - 1
        for _ in range(c.get("filters", 0) or 0):
            push("filter", "lazy")
        push("map", "eager" if c.get("bracket") in ("[", "{") else "lazy")
        u.stages[-1].anchor = seg["anchor"]
        return len(u.stages) - 1

    def _collect_broadcast(self, u, seg, vals):
        b = seg.get("broadcast") or {}
        x = Stage("map", "in_place" if b.get("in_place") else "eager", native="broadcast", syntax="broadcast", anchor=seg["anchor"])
        x.lvl = lv(b) if b else seg.get("_lvl", "P0")
        for vid in b.get("operands", []) or []:
            v = vals.get(vid)
            if v is None or v.get("is_scalar"):
                continue
            key = self._src(u, seg, v, x)
            x.inputs.append(("src", key))
        if b.get("target") in vals:
            key = self._src(u, seg, vals[b["target"]], x)
            x.flags.setdefault("outputs", []).append(key)
        if not b:
            x.op, x.form = "map", U
        if len([k for k in x.inputs if k[0] == "src"]) > 1:
            z = Stage("zip", "lazy", native="broadcast", syntax="broadcast")
            z.lvl = x.lvl
            z.inputs, x.inputs = x.inputs, [("stage", len(u.stages))]
            u.stages.append(z)
            u.rules.add("R-CANON-6")
        u.stages.append(x)
        return len(u.stages) - 1

    # ---------------------------------------------------------------- canonical forms
    def _remove_stage(self, u, i):
        """Remove stage i, rewiring consumers to its first input."""
        st = u.stages[i]
        rep = st.inputs[0] if st.inputs else None
        new = []
        for j, x in enumerate(u.stages):
            if j == i:
                continue
            ins = []
            for k in x.inputs:
                if k == ("stage", i):
                    if rep is not None:
                        ins.append(rep)
                    ins += [y for y in st.inputs[1:] if y not in ins]
                elif k[0] == "stage" and k[1] > i:
                    ins.append(("stage", k[1] - 1))
                else:
                    ins.append(k)
            x.inputs = ins
            new.append(x)
        u.stages = new

    def _input_size(self, u, ref):
        """Provided size of a stage input (R-CANON-14)."""
        if ref is None:
            return None
        kind, x = ref
        if kind == "src":
            s = u.sources[x]
            if s.ti.prov:
                return s.ti.prov["size"]
            return None
        st = u.stages[x]
        if st.op == "view":
            return self._input_size(u, st.inputs[0] if st.inputs else None)
        a = self.table.adaptor(st.op)
        if a is None:
            if st.op in ("take", "drop", "drop_last", "enumerate", "map") and st.inputs:
                s = self._input_size(u, st.inputs[0])
                return s if st.op in ("map", "enumerate") else (None if s is None else ("finite" if s != "exact" else None))
            return None
        sz = a["provided"]["size"]
        if sz == "as_base":
            return self._input_size(u, st.inputs[0] if st.inputs else None)
        if sz.startswith("min") or sz == "min":
            return None
        return sz

    def _canon14_kind(self, u, idx, ref):
        sz = self._input_size(u, ref)
        if sz == "exact":
            return "size"
        if sz in ("finite", "none", "infinite"):
            return "count"
        return "size"

    def _canonicalise(self, u, site):
        res = site.get("result") or {}
        # R-CANON-0: identity adaptors (record the element unit they select)
        i = 0
        while i < len(u.stages):
            st = u.stages[i]
            if st.op == "view":
                if st.entry and st.entry.get("selects_unit"):
                    for k, x in st.inputs:
                        if k == "src":
                            u.sources[x].view = st.entry["selects_unit"]
                self._remove_stage(u, i)
                u.rules.add("R-CANON-0")
                continue
            i += 1
        # R-CANON-2: erase(remove_if(...), end) / erase(unique(...), end)
        for i, st in enumerate(list(u.stages)):
            if st.op == "erase" and any(k == "stage" and u.stages[x].entry and u.stages[x].entry.get("canon2_partial")
                                        for k, x in st.inputs):
                j = [x for k, x in st.inputs if k == "stage"][0]
                u.stages[j].form = "in_place"
                self._remove_stage(u, i)
                u.rules.add("R-CANON-2")
                break
        # R-CANON-11: filter(has_value) then map(deref); flatten over optional elements
        i = 0
        while i < len(u.stages) - 1:
            a, b = u.stages[i], u.stages[i + 1]
            sa = self._closure_shape(a)
            sb = self._closure_shape(b)
            if a.op == "filter" and b.op == "map" and sa == "has_value" and sb == "deref" and ("stage", i) in b.inputs:
                a.op = "filter_map"
                if (b.raw or {}).get("result_type"):
                    a.raw = dict(a.raw or {}, result_type=b.raw["result_type"])
                a.form = b.form
                self._remove_stage(u, i + 1)
                u.rules.add("R-CANON-11")
                continue
            i += 1
        for st in u.stages:
            if st.op == "flatten" and st.entry and st.entry.get("filter_map_if_optional_elements"):
                el = self._element_type_into(u, st)
                if el is not None and self.table.is_optional_type(el):
                    st.op = "filter_map"
                    u.rules.add("R-CANON-11")
            if st.op == "filter_map" and self._closure_shape(st) == "identity":
                u.rules.add("R-CANON-11")
        # R-CANON-13: filter then count
        i = 0
        while i < len(u.stages) - 1:
            a, b = u.stages[i], u.stages[i + 1]
            if a.op == "filter" and b.op == "count" and b.entry and b.entry.get("canon14") and ("stage", i) in b.inputs:
                b.inputs = a.inputs
                b.flags["has_predicate"] = True
                self._remove_stage_keep(u, i)
                u.rules.add("R-CANON-13")
                continue
            i += 1
        # R-CANON-14: count/size/len/distance without a predicate
        for i, st in enumerate(u.stages):
            if st.entry and st.entry.get("canon14") and not st.flags.get("has_predicate"):
                ref = st.inputs[0] if st.inputs else None
                sz = self._input_size(u, ref)
                if sz == "exact":
                    st.op = "size"
                elif sz in ("finite", "none", "infinite"):
                    st.op = "count"
                else:
                    st.op = "size"
                    u.rules.add("R-CANON-14-GUESS")
                st.form = "terminal"
                u.rules.add("R-CANON-14")
                u.res.use("op", "P2" if sz else st.lvl)
        # R-CANON-15: insertion at the end with an input range -> append
        for st in u.stages:
            if st.op == "insert":
                ip = st.flags.get("iter_position")
                if ip and ip.get("pos") == "end" and len([x for x in st.inputs if x[0] in ("src", "stage")]) >= 2:
                    st.op = "append"
                    u.rules.add("R-CANON-15")
        # R-CANON-12 (v2): last/first element subscripts, reads and writes; index kinds (R-ACCESS)
        for st in u.stages:
            if st.op in ("index_read", "index_write", "nth", "insert", "erase", "swap_elements") and st.flags.get("index"):
                ixs = st.flags["index"]
                kinds = [V2.index_kind(ix) for ix in ixs]
                k = V2.weakest_kind(kinds)
                if k:
                    st.args["k"] = k
                if any(V2.from_end(ix) for ix in ixs):
                    st.args["from_end"] = True
                u.res.use("op", max((lv(ix, st.lvl) for ix in ixs), key=lambda l: RANK[l]))
                if st.op not in ("index_read", "index_write", "nth") or len(ixs) != 1 or kinds[0] != "literal" or \
                        st.syntax == "pattern":
                    if st.op == "nth" and k in ("literal", "constant"):
                        st.op, st.form = "index_read", "terminal"
                    continue
                ix = ixs[0]
                tgt = None
                if ix.get("base") == "end" and ix.get("const") == -1 and not ix.get("terms"):
                    tgt = "back"
                elif not ix.get("terms") and ix.get("const", 0) == 0 and ix.get("base", "start") == "start":
                    tgt = "front"
                    if self.lang == "julia" and st.syntax == "subscript" and not self._one_based(u, st):
                        tgt = None    # Julia v[1] is front only on a visibly 1-based source (R-CANON-12 v2)
                if tgt:
                    if st.op == "index_write":
                        st.flags["write"] = True
                    st.op = tgt
                    st.form = "in_place" if st.flags.get("write") else "terminal"
                    u.rules.add("R-CANON-12")
                elif st.op == "nth":
                    st.op, st.form = "index_read", "terminal"
            elif st.op in ("front", "back"):
                st.args.setdefault("k", "literal")
                if st.op == "back":
                    st.args["from_end"] = True
            elif st.op in ("insert", "erase", "swap_elements") and "k" not in st.args:
                # index kind of a positional structural operation: at the back (pop) a literal from the end; at a held
                # or iterator position the kind of its offset
                if st.args.get("_at_back"):
                    st.args["k"], st.args["from_end"] = "literal", True
                elif st.flags.get("held_position"):
                    st.args["k"] = "variable"
                elif st.flags.get("iter_position"):
                    ip = st.flags["iter_position"]
                    off = ip.get("offset") or {}
                    st.args["k"] = off.get("k") if off.get("k") in ("literal", "constant", "variable") else "literal"
                    if ip.get("pos") in ("end", "rend"):
                        st.args["from_end"] = True
                elif st.op == "swap_elements":
                    st.args["k"] = "variable"
        # R-CANON-1: find whose result is used only in an absence test
        if not u.stages:
            return
        last = u.stages[-1]
        # R-CANON-14 v2: a size compared with zero is an emptiness test
        if last.op in ("size", "count") and res.get("zero_test") and not last.flags.get("has_predicate"):
            last.op, last.form = "is_empty", "terminal"
            u.rules.add("R-CANON-14")
        # R-UNIT-9: a standalone slice (feeds no other stage) is one access `slice` stage with its bounds
        self._standalone_slice(u, site)
        if not u.stages:
            return
        last = u.stages[-1]
        # R-CANON-1 (v2): never turns a substring search (search_subseq) into contains
        if last.op in ("find",) and res.get("use") == "absence_test" or \
                (last.op in ("find",) and res.get("use") == "bound" and
                 all(x.get("kind") == "absence_test" for x in (res.get("binding") or {}).get("uses", []) or [{"kind": "-"}])):
            pred = any(a.get("kind") in ("closure", "function") for a in (last.raw or {}).get("args") or [])
            last.op = "any_all" if pred else "contains"
            u.rules.add("R-CANON-1")
        # R-CANON-3: zip(a, drop(a, k)) -> window
        for i, st in enumerate(u.stages):
            if st.op == "zip" and len(st.inputs) == 2:
                a, b = st.inputs
                if a[0] == "src" and b[0] == "stage" and u.stages[b[1]].op == "drop" and \
                        u.stages[b[1]].inputs == [a] and u.stages[b[1]].args.get("k") == "literal":
                    st.op = "window"
                    st.args["k"] = "literal"
                    st.inputs = [a]
                    self._remove_stage(u, b[1])
                    u.rules.add("R-CANON-3")
                    break
        # R-CANON-10: concat of a literal list
        for st in u.stages:
            if st.op == "flatten" and st.flags.get("literal_list"):
                st.op = "concat"
                u.rules.add("R-CANON-10")
        # R-CANON-4: lazy stage immediately followed by collect
        i = 0
        while i < len(u.stages):
            st = u.stages[i]
            if st.op == "collect" and st.inputs and st.inputs[0][0] == "stage":
                j = st.inputs[0][1]
                prev = u.stages[j]
                if prev.form == "lazy":
                    prev.form = "eager"
                    if st.anchor and not prev.anchor:
                        prev.anchor = st.anchor
                    prev.flags["collect_into"] = st.flags.get("collect_into")
                    prev.flags["collected"] = True
                    self._remove_stage(u, i)
                    u.rules.add("R-CANON-4")
                    continue
            i += 1

    def _one_based(self, u, st):
        for k, x in st.inputs:
            if k == "src":
                ti = u.sources[x].ti
                c = (ti.canonical or "")
                return bool(ti.known and ti.cls in ("contiguous_growable", "fixed_array", "multidim_array", "string",
                                                    "bit_array") and not c.startswith(("OffsetArray", "Abstract", "SubArray")))
        return False

    def _standalone_slice(self, u, site):
        """R-UNIT-9 / R-CANON-7 v2: slices that feed no stage are `slice` access sites; whole-range slices are identities."""
        if not u.stages or u.uses or site.get("construct") != "chain":
            return
        raw_stages = (site.get("chain") or {}).get("stages") or []
        rng = None
        for st_ in raw_stages:
            for a in st_.get("args") or []:
                if a.get("kind") == "range":
                    rng = a
        slice_like = all(st.implicit and st.op in ("drop", "drop_last", "slice", "step") for st in u.stages) and rng is not None
        explicit = len(u.stages) == 1 and u.stages[0].op in ("slice", "drop", "drop_last") and not u.stages[0].implicit
        if not (slice_like or explicit) and not (rng is not None and len(raw_stages) == 1 and
                                                  raw_stages[0].get("syntax") == "subscript" and not u.stages):
            return
        if (site.get("result") or {}).get("use") in ("iterated",):
            return
        def bk(b):
            if not b or b.get("base") in (None, "absent"):
                return "absent"
            if b.get("base") == "var":
                return b.get("k") if b.get("k") in ("constant",) else "variable"
            if b.get("offset"):
                return b.get("k") or "literal"
            return "absent"
        first = u.stages[0]
        src_in = next((x for st in u.stages for x in st.inputs if x[0] == "src"), None)
        if rng is not None:
            lo, hi = bk(rng.get("lo")), bk(rng.get("hi"))
            if lo == "absent" and hi == "absent" and not rng.get("step"):
                u.stages = []            # whole-range slice: R-CANON-0 identity; R-EXCL-12 when nothing remains
                u.rules.add("R-EXCL-12")
                return
            from_end_hi = (rng.get("hi") or {}).get("base") == "end" and (rng.get("hi") or {}).get("offset")
        else:
            args = [a for a in (first.raw or {}).get("args") or [] if a.get("kind") not in ("closure",)]
            def ak(a):
                if a is None:
                    return "absent"
                if a.get("kind") == "literal":
                    return "literal"
                if a.get("kind") == "variable" and a.get("constant"):
                    return "constant"
                return "variable"
            lo = ak(args[0]) if args else "absent"
            hi = ak(args[1]) if len(args) > 1 else "absent"
            from_end_hi = False
        x = Stage("slice", "lazy" if first.form == "lazy" else first.form, raw=first.raw, anchor=first.anchor or site["anchor"],
                  native=first.native, syntax=first.syntax, entry=first.entry)
        x.args["lo"], x.args["hi"] = lo, hi
        x.flags["standalone"] = True
        x.flags["lo_variable"] = lo == "variable"
        x.flags["hi_from_end_variable"] = bool(from_end_hi and hi == "variable")
        x.inputs = [src_in] if src_in else []
        x.lvl = first.lvl
        u.stages = [x]
        u.rules.add("R-UNIT-9")

    def _remove_stage_keep(self, u, i):
        """Remove stage i whose consumer already took over its inputs."""
        new = []
        for j, x in enumerate(u.stages):
            if j == i:
                continue
            x.inputs = [("stage", k[1] - 1) if k[0] == "stage" and k[1] > i else k for k in x.inputs if k != ("stage", i)]
            new.append(x)
        u.stages = new

    def _closure_shape(self, st):
        for a in (st.raw or {}).get("args") or []:
            if a.get("kind") == "closure":
                return ((a.get("closure") or {}).get("shape") or {}).get("kind")
        return None

    def _element_type_into(self, u, st):
        for k, x in st.inputs:
            if k == "src":
                return u.sources[x].ti.element
            return self._element_type_into(u, u.stages[x])
        return None

    # ---------------------------------------------------------------- kind, result, consumption
    def _kind_chain(self, u, site):
        c = site.get("construct")
        ops = [s.op for s in u.stages]
        u.res.use("kind", site.get("_lvl"))
        if c == "comprehension":
            u.kind = "comprehension"
        elif c == "broadcast":
            u.kind = "broadcast"
        elif len(u.stages) == 1 and not u.uses and ops[0] in V2.ACCESS_TABLE_OPS and \
                len({k for k in u.stages[0].inputs if k[0] in ("src", "stage")}) <= 1 and \
                not u.stages[0].flags.get("outputs") and (ops[0] != "slice" or u.stages[0].flags.get("standalone") or
                                                          not u.stages[0].implicit):
            u.kind = "access"
        elif U in ops:
            u.kind = "call" if len(u.stages) == 1 and not u.uses else "pipeline"
        else:
            u.kind = "call" if len(u.stages) == 1 and not u.uses else "pipeline"
        u.family = {"call": "library", "pipeline": "library", "comprehension": "library", "broadcast": "library",
                    "access": "access"}.get(u.kind, U)

    def _result(self, u, site):
        """consumption, escapes, position results (R-RESULT, R-SCOPE)."""
        res = site.get("result") or {}
        if self.merge_into.get(site["id"]) is None and site["id"] in self.multi_uses:
            pass
        last = u.stages[-1]
        u.res.use("consumption", lv(res) if res else None)
        u.res.use("escapes", lv(res) if res else None)
        use = res.get("use")
        pos_result = bool(last.entry and (last.entry.get("position_result") or
                                          (last.entry.get("position_result_unless_function") and
                                           not any(a.get("kind") in ("closure", "function")
                                                   for a in (last.raw or {}).get("args") or []))))
        if last.op in ("any_all", "contains") and "R-CANON-1" in u.rules:
            pos_result = False
        if pos_result and any(k == "src" and u.sources[x].ti.cls in ("hash_map", "sorted_map", "insertion_ordered_map")
                              for k, x in last.inputs):
            pos_result = False      # J19: a key of a map is a lookup value, not a position
        lazy_result = last.form == "lazy" or (last.op == "raw_view" and not any(
            a.get("kind") == "closure" for a in (last.raw or {}).get("args") or []))
        uses = (res.get("binding") or {}).get("uses", []) or []
        kinds = {x.get("kind") for x in uses}
        u.pos_used = False
        u.pos_compared = False
        if site["id"] in self.multi_uses:
            u.consumption = {"mode": "multi_use", "into": None}
            return
        if not res:
            u.consumption = {"mode": U, "into": None}
            u.escapes = U
            if last.form == "in_place":
                u.consumption = {"mode": "in_place", "into": None}
            return
        if res.get("from_closure") and use == "returned":
            use = "passed"
            res = dict(res, callee={"name": "<closure>", "known_library": True})
        # escapes
        esc = []
        scoped_escape = False
        for a in (last.raw or {}).get("args") or []:
            for pp in ((a.get("closure") or {}).get("passes_param_to") or []):
                if not (pp.get("known_library") or pp.get("origin") == "std"):
                    esc.append("passed_unknown")
                    scoped_escape = True
        if lazy_result or pos_result:
            if use == "returned" or "returned" in kinds:
                esc.append("returned")
            if use == "stored" or "stored" in kinds:
                esc.append("stored")
            callees = [res.get("callee")] if use == "passed" else [x.get("callee") for x in uses if x.get("kind") == "passed"]
            for cal in callees:
                if cal is None:
                    continue
                if cal.get("known_library") or cal.get("origin") == "std":
                    continue
                esc.append("passed_unknown")
        esc = list(dict.fromkeys(esc))
        u.escapes = bool(esc)
        u.escape_kinds = esc
        if esc:
            u.rules.add("R-SCOPE")
        # position result
        if pos_result:
            used_as_pos = use in ("returned", "stored") or kinds & {"position_arg", "returned", "stored"}
            u.pos_compared = use == "compared_order" or "compared_order" in kinds
            if u.pos_compared:
                u.rules.add("R-RESULT")
            if used_as_pos:
                u.pos_used = True
                u.consumption = {"mode": "position", "into": None}
                u.rules.add("R-RESULT")
                return
        if last.op == "raw_view":
            u.consumption = {"mode": "position", "into": None}      # V06: every raw view
            u.rules.add("R-OP-raw_view")
            return
        if last.op == "slice" and last.flags.get("standalone"):
            u.consumption = {"mode": "lazy_escape" if esc else ("view" if last.form == "lazy" else "materialize"),
                             "into": None}
            if last.form != "lazy":
                u.consumption["into"] = next((u.sources[x].ti.cls for k, x in last.inputs if k == "src"), None) or U
            return
        if esc and (lazy_result or scoped_escape):
            u.consumption = {"mode": "lazy_escape", "into": None}
            return
        if last.form == "terminal" and last.flags.get("outputs"):
            # a back-inserted local is materialised (schema v1 §5.4); writes into existing storage are in place
            outs = [u.sources[k] for k in last.flags["outputs"]]
            if outs and all(o.sink_kind == "append" and ((o.value or {}).get("binding") or {}).get("decl") == "local"
                            for o in outs):
                u.consumption = {"mode": "materialize", "into": outs[0].ti.cls or U}
            else:
                u.consumption = {"mode": "in_place", "into": None}
            return
        if last.form == "in_place":
            if last.op == "erase" and use in ("returned", "bound", "operand", "passed", "condition", "stored"):
                u.consumption = {"mode": "scalar", "into": None}      # pop returning the element (codebook §8.7)
            else:
                u.consumption = {"mode": "in_place", "into": None}
            return
        if last.form == "eager":
            into = None
            if res.get("into"):
                into = type_info({"types": [res["into"]]}, self.table).cls
            if into is None and (last.raw or {}).get("result_type"):
                into = type_info({"types": [last.raw["result_type"]]}, self.table).cls
            if into is None and last.entry and last.entry.get("eager_into"):
                into = last.entry["eager_into"]
            if into is None and last.flags.get("canon5_into"):
                into = last.flags["canon5_into"]
            if into is None and not last.flags.get("collected") and last.op not in ("collect",):
                # an eager operation returns the same kind of container as its input
                for k, x in last.inputs:
                    if k == "src":
                        into = u.sources[x].ti.cls
                        break
                if into is None and last.args.get("dims"):
                    into = None
            if into in ("not_a_sequence",):
                into = None
            u.consumption = {"mode": "materialize", "into": into or U}
            return
        if last.op == "for_each" and last.syntax != "loop":
            u.consumption = {"mode": "side_effect", "into": None}
            return
        if last.op == "fold" and last.args.get("dims"):
            u.consumption = {"mode": "materialize", "into": "multidim_array"}
            return
        if use == "discarded":
            u.consumption = {"mode": "discarded", "into": None}
            return
        if use is None or use == "unknown":
            u.consumption = {"mode": U, "into": None}
            return
        u.consumption = {"mode": "scalar", "into": None}

    # ---------------------------------------------------------------- requirements (R-OP, R-PROP)
    def _paths(self, u, key):
        """Stages downstream of a source, cut after the first eager / terminal / in-place stage."""
        starts = [i for i, st in enumerate(u.stages) if ("src", key) in st.inputs]
        if not starts:
            return []
        path = []
        i = starts[0]
        seen = set()
        while i is not None and i not in seen:
            seen.add(i)
            st = u.stages[i]
            path.append(i)
            if st.form in ("eager", "terminal", "in_place", U):
                break
            nxt = [j for j, x in enumerate(u.stages) if ("stage", i) in x.inputs]
            i = nxt[0] if nxt else None
        return path

    def _elem_ti(self, u, st, src):
        """Element type reaching stage st: changed by element-wise stages upstream (their result_type) (R-ORDER-2)."""
        cur = st
        while cur.inputs:
            k, x = cur.inputs[0]
            if k == "src":
                return src.ti
            up = u.stages[x]
            if up.op in ("map", "filter_map", "flat_map", "zip", "enumerate", "scan", "window", "chunk", "group", "flatten"):
                rt = (up.raw or {}).get("result_type") or {}
                if not rt.get("element") and up.op == "filter_map":
                    inner = self._elem_ti(u, up, src).element
                    for pat in self.table.t.get("optional_patterns", []):
                        from .tables import match_pattern
                        env = match_pattern(pat, inner) if inner else None
                        if env and "$T" in env:
                            return TypeInfo(element=env["$T"])
                    return TypeInfo(element=None)
                return TypeInfo(element=rt.get("element"))
            cur = up
        return src.ti

    def _order_fold(self, u, st, src):
        fo = st.args.get("_fold_op")
        if st.args.get("commutative"):
            return "none"
        if fo is None:
            return U
        if fo not in COMM:
            return "sequenced"
        ek = element_kind(self._elem_ti(u, st, src), self.table)
        u.res.use("required", src.ti.lvl or "P2")
        if ek is None:
            u.rules.add("R-ORDER-O6")
            return "sequenced"      # O6: not shown integer/boolean
        return "none" if ek in ("integer", "boolean") else "sequenced"

    def _row(self, u, st, src, is_principal, exhausted_flag):
        """Contribution of one stage to the requirement on a source (partial vector) per R-OP."""
        op, form = st.op, st.form
        r = {}
        prov_acc = src.ti.prov["access"] if src.ti.prov else (src.flags.get("declared_access") or U)
        def jump():
            if prov_acc in ("random", "contiguous"):
                r["access"] = "random"
            elif prov_acc == U:
                r["access"] = "random"
                u.rules.add("R-ACC-CONV")
            u.rules.add("R-ACC")
        if op == U:
            return {ax: U for ax in AXES if ax != "mutation"} | {"mutation": [U]}
        if op == "for_each":
            r["order"] = st.flags.get("order", "sequenced")
        elif op == "fold":
            r["order"] = self._order_fold(u, st, src)
            u.rules.add("R-ORDER-2")
        elif op in ("count", "contains", "any_all"):
            r["order"] = "none"
        elif op == "find":
            r["order"] = "sequenced"
        elif op == "find_last":
            r["order"] = "sequenced"
            u.rules.add("R-RW-13")
        elif op == "min_max":
            if st.args.get("key"):
                r["order"] = "sequenced"
            else:
                ek = element_kind(self._elem_ti(u, st, src), self.table)
                r["order"] = "none" if ek in ("integer", "boolean") else "sequenced"
            u.rules.add("R-ORDER-2")
        elif op == "compare":
            r["order"] = "sequenced"
            if st.args.get("_ends_with"):
                r["direction"] = "reverse_only"
        elif op == "search_subseq":
            r["passes"] = "multi"
            r["order"] = "sequenced"
            u.rules.add("R-PASS")
        elif op == "is_sorted":
            r["order"] = "sequenced"
        elif op in ("nth", "index_read", "index_write"):
            ix = (st.flags.get("index") or [{}])[0]
            const_k = st.args.get("k") in ("literal", "constant") or (st.flags.get("index") and not ix.get("var") and
                                                                       not ix.get("terms") and not ix.get("unknown"))
            if not const_k:
                jump()
            elif st.args.get("from_end"):
                r["direction"] = "reverse_only"   # R-OP index_read v2: a constant offset from the end, as back
                r["size"] = "finite"
                u.rules.add("R-DISJ")
            if op == "index_write":
                r["mutation"] = ["assign"]
        elif op == "front":
            if st.flags.get("write"):
                r["mutation"] = ["assign"]
        elif op == "back":
            pd = src.ti.prov["direction"] if src.ti.prov else U
            if pd == "forward":
                r["size"] = "finite"              # R-DIR-5: back by provided direction
                u.rules.add("R-DIR-5")
            else:
                r["direction"] = "reverse_only"
            if st.flags.get("write"):
                r["mutation"] = ["assign"]
            u.rules.add("R-DISJ")
        elif op == "slice" and st.flags.get("standalone"):
            # R-UNIT-9: R-ACC-1 for a variable lower bound; finite + reverse_only for a variable offset from the
            # back; order none (O3)
            if st.args.get("lo") == "variable":
                jump()
            if st.flags.get("hi_from_end_variable"):
                r["direction"] = "reverse_only"
                u.rules.add("R-DISJ")
        elif op == "slice":
            r["order"] = "sequenced"          # O5
            lo_var = st.flags.get("lo_variable")
            if st.implicit is False and not lo_var:
                a0 = [a for a in (st.raw or {}).get("args") or [] if a.get("kind") not in ("closure",)]
                lo_var = not (a0 and (a0[0].get("kind") == "literal" or
                                      (a0[0].get("kind") == "variable" and a0[0].get("constant"))))
            if lo_var:
                jump()                        # E-SLICE: a constant start is no jump
        elif op == "size":
            r["size"] = "exact"
        elif op == "is_empty":
            pass
        elif op == "raw_view":
            r["access"] = "contiguous"
            r["size"] = "exact"
            r["element"] = "reference"
            u.raw_view = True
            u.reqmin_override[src.key] = "contiguous exact reference"
        elif op in ("map", "filter", "filter_map", "inspect", "enumerate", "take", "take_while", "drop", "drop_while",
                    "intersperse", "split", "flatten", "flat_map", "concat", "step", "zip"):
            if form == "eager" and st is u.stages[-1]:
                into = st.flags.get("collect_into") or (u.consumption or {}).get("into")
                r["order"] = "none" if into in ("hash_set", "hash_map") else "sequenced"
            elif form == "in_place" and op == "map":
                if src.written:
                    r["mutation"] = ["assign"]
                r["order"] = "none"
            if op in ORDER_SEQ_LAZY and not (op == "zip" and self._positional(u)):
                r["order"] = "sequenced"
            if op == "drop" and st.args.get("k") == "variable":
                jump()
            if op == "step" and st.args.get("k") == "variable":
                jump()
            if op == "drop" and form != "eager":
                pass
        elif op == "drop_last":
            r["order"] = "sequenced"          # O5
            if st.args.get("k") == "variable":
                r["direction"] = "reverse_only"
                u.rules.add("R-DISJ")
        elif op in ("chunk", "group"):
            r["order"] = "sequenced"
            u.rules.add("ENGINE-J5-CONSUMED-ONCE")
        elif op == "window":
            r["order"] = "sequenced"
            if st.args.get("k") == "variable":
                r["passes"] = "multi"
            elif st.args.get("k") is None:
                r["passes"] = U
        elif op == "scan":
            r["order"] = "sequenced"
        elif op == "cycle":
            r["passes"] = "restartable"
        elif op == "product":
            if st.inputs and st.inputs.index(("src", src.key)) if ("src", src.key) in st.inputs else 0:
                r["passes"] = "restartable"
        elif op == "dedup":
            if form == "in_place":
                r["mutation"] = ["structural"]
                r["order"] = "sequenced"
            elif st.args.get("hashed"):
                r["order"] = "sequenced"
            else:
                r["order"] = "sequenced"
        elif op == "retain":
            r["mutation"] = ["structural"]
            r["order"] = "none"
        elif op == "collect":
            into = st.flags.get("collect_into") or (u.consumption or {}).get("into")
            r["order"] = "none" if into in ("hash_set", "hash_map") else "sequenced"
        elif op == "append":
            if is_principal:
                r["mutation"] = ["append"]
            else:
                r["order"] = "sequenced"
        elif op in ("insert", "erase"):
            if is_principal:
                r["mutation"] = ["structural"]
                if st.flags.get("held_position"):
                    r["passes"] = "multi"
                    r["position"] = "equality"
                    u.rules.add("R-UNIT-6")
                if st.args.get("_at_back"):
                    r["direction"] = "reverse_only"
                    r["size"] = "finite"          # R-OP insert/erase at the back (v2, R-SIZE-2)
        elif op == "resize":
            r["mutation"] = ["structural"]
        elif op == "trim":
            r["order"] = "sequenced"          # R-OP trim (v2): the end found by a forward scan (R-RW-13)
            if st.args.get("ends", "both") in ("both", "end"):
                r["size"] = "finite"
        elif op == "replace" and form != "in_place":
            r["order"] = "sequenced"          # R-OP replace (eager, v2)
            r["size"] = "finite"
            if st.flags.get("seq_pattern"):
                r["passes"] = "multi"
        elif op in ("fill", "replace"):
            r["mutation"] = ["assign"]
        elif op == "copy":
            if not self._positional(u):
                r["order"] = "sequenced"      # R-OP copy v2: input finite + sequenced unless O2
        elif op == "swap_elements":
            r["passes"] = "multi"
            r["mutation"] = ["swap"]
            ixs = st.flags.get("index") or []
            if not ixs or any(i.get("var") or i.get("terms") or i.get("unknown") for i in ixs) or \
                    (st.raw and st.raw.get("syntax") == "method"):
                jump()
            u.rules.add("R-PASS-5")
        elif op == "reverse":
            if form == "in_place":
                r.update(direction="double_ended", order="sequenced", mutation=["swap"])
                u.reqmin_override[src.key] = "multi finite swap sequenced"
            elif form == "lazy":
                r.update(direction="reverse_only", order="sequenced")
            else:
                r["order"] = "sequenced"
                u.rules.add("R-RW-10")
        elif op == "rotate":
            if form == "in_place":
                r.update(passes="multi", mutation=["swap"], order="sequenced")
            else:
                r["order"] = "sequenced"
        elif op == "partition":
            if form == "in_place":
                if st.args.get("stable"):
                    r.update(passes="multi", mutation=["assign"], order="sequenced")
                else:
                    r.update(passes="multi", mutation=["swap"])
                    u.rules.add("R-DISJ")
            else:
                r["order"] = "sequenced"
        elif op == "sort" or op == "select":
            if form == "in_place":
                if st.args.get("stable") and op == "sort":
                    r.update(passes="multi", mutation=["assign"])
                    if st.args.get("key"):
                        r["order"] = "sequenced"
                    if st.args.get("_relinks"):
                        r["mutation"] = ["structural"]
                    u.reqmin_override[src.key] = "multi finite swap"
                elif st.args.get("stable") is None and op == "sort":
                    return {"passes": "multi", "direction": U, "access": U, "size": U, "mutation": [U]}
                else:
                    r.update(passes="multi", direction="reverse_step", access="random", size="exact", mutation=["swap"])
            else:
                if op == "sort" and st.args.get("stable") and st.args.get("key"):
                    r["order"] = "sequenced"
                u.rules.add("R-RW-10")
        elif op in ("shuffle", "heap"):
            r.update(passes="multi", access="random", size="exact", mutation=["swap"])
        elif op == "binary_search":
            if prov_acc in ("random", "contiguous"):
                r.update(passes="multi", access="random", size="exact", order="sorted")
            elif prov_acc == U:
                r.update(passes="multi", access="random", size="exact", order="sorted")
                u.rules.add("R-ACC-CONV")
            else:
                r["order"] = "sorted"
            u.reqmin_override[src.key] = "sorted"
            u.rules.add("R-ORDER-4")
        elif op == "merge":
            r["order"] = "sorted"
            u.rules.add("R-ORDER-4")
        elif op == "set_algebra":
            r["order"] = "none"
        return r

    def _positional(self, u):
        """O2: every value the site writes goes to the position of the input element(s) it came from."""
        last = u.stages[-1] if u.stages else None
        return bool(last and ((last.op == "map" and last.form == "in_place") or last.flags.get("positional_write")))

    def _exhaustive(self, u, st):
        op, form = st.op, st.form
        if op == U or form == U:
            return None
        if op == "for_each":
            return st.flags.get("exhaustive", True)
        if op in ("find", "contains", "any_all", "search_subseq", "is_sorted", "take_while"):
            return False
        if op == "compare":
            return False if not st.args.get("_ends_with") else True
        if op in ("index_read", "front", "back", "nth", "binary_search", "is_empty", "raw_view", "erase", "insert",
                  "swap_elements", "index_write", "size", "slice", "resize"):
            return False
        if op == "merge":
            return st.args.get("_merge_kind") not in ("intersection", "includes")
        if op == "append":
            return True
        if form in ("eager", "in_place", "terminal"):
            return True
        return None

    def _requirements_chain(self, u, site):
        pos_attr = None
        for key in u.order:
            src = u.sources[key]
            path = self._paths(u, key)
            principal = any(u.stages[i].op in ("sort", "reverse", "rotate", "partition", "shuffle", "heap", "select", "retain",
                                               "dedup", "erase", "insert", "swap_elements", "fill", "replace", "append",
                                               "index_write", "map", "scan", "front", "back", "resize") and
                            u.stages[i].form == "in_place" and
                            ((u.stages[i].inputs[:1] == [("src", key)] and not (u.stages[i].op in ("map", "scan") and
                                                                               u.stages[i].flags.get("outputs")))
                             or key in u.stages[i].flags.get("outputs", []))
                            for i in path) or any(u.stages[i].op in ("append", "insert", "erase", "index_write") and
                                                  u.stages[i].inputs[:1] == [("src", key)] for i in path)
            outputs_of = [i for i, st in enumerate(u.stages) if key in st.flags.get("outputs", [])]
            read = bool(path) and not (principal and (u.stages[path[-1]].op in ("fill", "index_write", "append") or
                                                      u.stages[path[-1]].flags.get("write")) and
                                       u.stages[path[-1]].inputs[:1] == [("src", key)] and
                                       not u.stages[path[-1]].flags.get("readwrite"))
            if outputs_of and not path:
                read = False
            src.written = bool(outputs_of) or (principal and u.stages[path[-1]].op not in ("append",) and
                                               u.stages[path[-1]].op in ("sort", "reverse", "rotate", "partition", "shuffle",
                                                                         "heap", "select", "retain", "dedup", "erase", "insert",
                                                                         "swap_elements", "fill", "replace", "index_write",
                                                                         "map", "scan", "resize", "front", "back"))
            if principal and u.stages[path[-1]].op == "append":
                src.written = True
                read = False
            req = base()
            exhausted = None
            pending_order = False
            if src.flags.get("pattern") and path and u.stages[path[0]].op == "replace":
                req.update(passes="multi", order="sequenced")      # the pattern of an eager replace: as search_subseq
                src.role = "input"
                u.req[key] = req
                continue
            if src.flags.get("set"):
                req["passes"] = "restartable"
                src.role = "input"
                u.req[key] = req
                continue
            if path:
                cut = u.stages[path[-1]]
                exhausted = self._exhaustive(u, cut)
                if cut.form == "lazy":
                    exhausted = False
                for i in reversed(path):
                    st = u.stages[i]
                    if st.op in ("take",) or (st.op == "slice" and st.flags.get("hi_variable")):
                        exhausted = False if exhausted is not None else None
                        if exhausted is None:
                            exhausted = False
                    if st.op in FILTERLIKE and req["access"] == "random":
                        req["access"] = "sequential"
                    rr = self._row(u, st, src, principal and i == path[-1], exhausted)
                    for ax, v in rr.items():
                        if v == "?sequenced":
                            pending_order = True
                            continue
                        req[ax] = ax_max(ax, req[ax], v)
                    u.res.use("required", st.lvl)
                # zip partners (R-ZIP-FIN, R-ZIP-REV)
                for i in path:
                    st = u.stages[i]
                    if st.op == "zip" and len(st.inputs) > 1:
                        u.rules.add("R-ZIP-FIN")
                        partners = [self._input_prov_size(u, x) for x in st.inputs]
                        mine = self._input_prov_size(u, ("src", key)) if ("src", key) in st.inputs else None
                        if mine == "infinite":
                            exhausted = False
                        nxt = [j for j, x in enumerate(u.stages) if ("stage", i) in x.inputs]
                        if nxt and u.stages[nxt[0]].op == "reverse" and u.stages[nxt[0]].form == "lazy":
                            req["direction"] = ax_max("direction", req["direction"], "reverse_only")
                            req["size"] = ax_max("size", req["size"], "exact")
                            u.rules.add("R-ZIP-REV")
            if path and path[-1] != len(u.stages) - 1 and u.stages[path[-1]].form == "eager":
                # R-PROP v1: downstream order dependence passes through an eager intermediate
                j = path[-1]
                seen = {j}
                while True:
                    nxt = [k for k, x in enumerate(u.stages) if ("stage", j) in x.inputs and k not in seen]
                    if not nxt:
                        break
                    j = nxt[0]
                    seen.add(j)
                    o = self._row(u, u.stages[j], src, False, None).get("order")
                    if o:
                        req["order"] = ax_max("order", req["order"], o)
                u.rules.add("R-PROP")
            if pending_order and req["order"] not in ("sequenced", "sorted"):
                req["order"] = U   # R-ORDER-2 needs the element type, which the facts do not give
            if outputs_of:
                for i in outputs_of:
                    st = u.stages[i]
                    if src.sink_kind == "append":
                        req["mutation"] = ax_max("mutation", req["mutation"], ["append"])
                    elif src.sink_kind == "structural":
                        req["mutation"] = ax_max("mutation", req["mutation"], ["structural"])
                    else:
                        req["mutation"] = ax_max("mutation", req["mutation"], ["assign"])
            # R-OP merge v2: sorted difference a - b: b is not exhausted
            if path and u.stages[path[0]].op == "merge" and u.stages[path[0]].args.get("_merge_kind") == "difference" and \
                    u.stages[path[0]].inputs and u.stages[path[0]].inputs[0] != ("src", key):
                exhausted = False
            # R-SIZE-1 v2: a provided-infinite source gets none
            if src.ti.prov and src.ti.prov.get("size") == "infinite":
                exhausted = False
            # size: finite when exhaustive (R-SIZE-1) or when the back end is needed (R-SIZE-2)
            if read or (principal and src.written and u.stages[path[-1]].op not in ("append", "index_write")):
                if exhausted is True:
                    req["size"] = ax_max("size", req["size"], "finite")
                    u.rules.add("R-SIZE-1")
                elif exhausted is None and req["size"] != "exact":
                    req["size"] = U
            if req["direction"] in ("reverse_only", "double_ended"):
                req["size"] = ax_max("size", req["size"], "finite")
                u.rules.add("R-SIZE-2")
            if key in self.size_exact_for.get(site["id"], set()) and not any(
                    u.stages[i].args.get("from_end") and u.stages[i].args.get("k") == "literal" for i in path):
                req["size"] = ax_max("size", req["size"], "exact")
                u.extra_exact.add(key)
                u.rules.add("R-SIZE-3")
                u.rules.add("R-UNIT-5")
            # result-derived requirements (R-RESULT)
            if (u.pos_used or u.pos_compared) and path and path[-1] == len(u.stages) - 1 and read and not src.flags.get("pattern"):
                if u.pos_used:
                    req["passes"] = ax_max("passes", req["passes"], "multi")
                    req["position"] = ax_max("position", req["position"], "equality")
                if u.pos_compared:
                    if req["access"] not in ("random", "contiguous"):
                        req["position"] = ax_max("position", req["position"], "ordered")
                        u.rules.add("R-POS-2")
                u.rules.add("R-PASS-3")
            # element references collected (R-ELEM)
            if (site.get("result") or {}).get("element_refs") and read:
                req["element"] = "reference"
                u.rules.add("R-ELEM")
            if u.execution == "parallel":
                for ax, v in (("passes", "multi"), ("access", "random"), ("size", "exact")):
                    req[ax] = ax_max(ax, req[ax], v)
            if u.consumption.get("mode") == "multi_use" and read:
                req = self._multi_use_req(u, src, req)
            # roles
            if src.written and read:
                role = "inout"
            elif src.written or src.sink_kind:
                role = "sink"
                if not outputs_of and not principal:
                    role = "input"
            else:
                role = "input"
            if principal and u.stages[path[-1]].op in ("fill",):
                role = "sink"
            src.role = role
            if role == "sink":
                req["order"] = "none" if req["order"] != U else U
            u.req[key] = req
            if src.view and src.ti.entry:
                prov, basis, traits, cls, unit, std = __import__("engine.tables", fromlist=["x"]).provided_from_entry(src.ti.entry, src.view) \
                    if False else self._view_prov(src)
            # text op
            for i in path:
                tf = u.stages[i].flags.get("text_op")
                if tf is True or (tf == "if_string" and src.ti.cls == "string"):
                    u.text_op = True
                    u.rules.add("R-SCOPE-TEXT")
            # inner_required for flatten
            for i in path:
                if u.stages[i].op in ("flatten", "flat_map") and not (u.stages[i].entry or {}).get("text_op"):
                    u.inner[key] = delta("finite") if exhausted else base()
                    if req.get("order") == "sequenced" and u.stages[i].form == "eager":
                        u.inner[key]["order"] = "sequenced"     # R-OP flatten v2: the inner order is observable
            # used (R-USED, library column for array inputs)
            self._used_library(u, src, path)
        # early exit (access sites: none)
        u.early = "none" if u.kind == "access" else self._early_chain(u)
        # mutation summary, joint
        if any(st.op == "merge" and st.args.get("_merge_kind") == "intersection" for st in u.stages):
            u.joint = {"finiteness": "any"}
            u.rules.add("R-ZIP-FIN")
            for k in u.order:
                if u.sources[k].role != "sink":
                    u.req[k]["size"] = "none" if u.req[k]["size"] != U else U
        if any(st.op == "compare" and not st.args.get("_ends_with") for st in u.stages) and \
                len([k for k in u.order if u.sources[k].role != "sink"]) > 1:
            u.joint = {"finiteness": "any"}
            for k in u.order:
                u.req[k]["size"] = "none"

    def _view_prov(self, src):
        from .tables import provided_from_entry
        prov, basis, traits, cls, unit, std = provided_from_entry(src.ti.entry, src.view)
        src.ti.prov, src.ti.unit = prov, unit
        return prov, basis, traits, cls, unit, std

    def _input_prov_size(self, u, ref):
        if ref[0] == "src":
            s = u.sources[ref[1]]
            return s.ti.prov["size"] if s.ti.prov else None
        return self._input_size(u, ref)

    def _multi_use_req(self, u, src, req):
        out = copy.deepcopy(req)
        for st in u.uses:
            ex = self._exhaustive(u, st)
            rr = self._row(u, st, src, False, ex)
            for ax, v in rr.items():
                if v == "?sequenced":
                    v = U if out["order"] not in ("sequenced", "sorted") else out["order"]
                out[ax] = ax_max(ax, out[ax], v)
            if ex:
                out["size"] = ax_max("size", out["size"], "finite")
        out["passes"] = ax_max("passes", out["passes"], "restartable")
        u.rules.add("R-PASS-2")
        return out

    def _early_chain(self, u):
        data = count = False
        unknown = False
        for i, st in enumerate(u.stages):
            if st.op in SHORT_CIRCUIT or (st.op == "compare" and not st.args.get("_ends_with")) or st.op == "binary_search" \
                    or (st.op == "merge" and st.args.get("_merge_kind") in ("intersection", "difference", "includes")):
                data = True
            if st.op == "take" or (st.op == "slice" and st.flags.get("hi_variable")):
                count = True
            if st.op == "zip" and len(st.inputs) > 1:
                sizes = [self._input_prov_size(u, x) for x in st.inputs]
                if "infinite" in sizes and any(s not in ("infinite",) for s in sizes):
                    count = True
            if st.op == U:
                unknown = True
            if st.op == "for_each" and st.flags.get("early"):
                e = st.flags["early"]
                if e == U:
                    unknown = True
                data = data or e in ("data", "data_and_count")
                count = count or e in ("count", "data_and_count")
        for st in u.uses:
            if st.op in SHORT_CIRCUIT:
                data = True
        if data and count:
            return "data_and_count"
        if data:
            return "data"
        if count:
            return "count"
        return U if unknown else "none"

    def _used_library(self, u, src, path):
        if not path or not src.ti.known or src.ti.cls not in ("contiguous_growable", "fixed_array", "slice_view"):
            return
        ops = [u.stages[i].op for i in path]
        if any(o in ("reverse", "rotate", "partition", "find_last", "search_subseq", "chunk", "window", U) for o in ops):
            return
        v = copy.deepcopy(u.req[src.key])
        for o in ops:
            if o in ("nth", "index_read", "index_write", "back", "slice", "sort", "shuffle", "heap", "swap_elements",
                     "binary_search", "select", "drop_last"):
                v["access"] = ax_max("access", v["access"], "random")
            if o == "size":
                v["size"] = ax_max("size", v["size"], "exact")
            if o == "raw_view":
                v["access"] = "contiguous"
        u.used[src.key] = v

    # ---------------------------------------------------------------- recursion (R-REC)
    def build_recursion(self, s):
        u = Unit(self, s, s["anchor"])
        u.kind, u.family = "recursion", "recursion"
        rec = s.get("recursion") or {}
        vals = values_by_vid(s)
        st = Stage("for_each", "terminal", syntax="call", anchor=s["anchor"])
        st.lvl = lv(rec) if rec else s.get("_lvl")
        u.stages.append(st)
        u.rules.add("R-REC")
        u.res.use("kind", s.get("_lvl"))
        p = vals.get(rec.get("param"))
        if p is None:
            u.add_source("?", None, TypeInfo())
            u.req["?"] = unknown_vec()
            u.sources["?"].role = U
            u.consumption = {"mode": "scalar" if (s.get("result") or {}) else U, "into": None}
            u.early = U
            self._finish_generic(u)
            return u
        key = self._src(u, s, p, st)
        src = u.sources[key]
        st.inputs = [("src", key)]
        extra = []
        for pv in rec.get("params") or []:
            if pv in vals and pv != rec.get("param"):
                k2 = self._src(u, s, vals[pv], st)
                st.inputs.append(("src", k2))
                extra.append(k2)
        exits = [x for x in rec.get("exits") or [] if x.get("kind") not in ("assert", "panic", "abort")]
        data_exit = any("element" in (x.get("depends") or []) for x in exits)
        req = base()
        calls = rec.get("calls", []) or []
        kinds = {((c.get("derivation") or {}).get("kind")) for c in calls}
        u.res.use("required", lv(rec))
        if not calls:
            req = unknown_vec()
        elif kinds <= {"drop_front"}:
            if rec.get("base_case") in ("empty", "size_le_1") and not data_exit:
                req["size"] = "finite"         # R-REC v2: finite only without a data exit
        elif kinds <= {"drop_back"}:
            req.update(direction="reverse_only", size="finite")
        elif kinds & {"split_first", "split_second"}:
            prov_acc = src.ti.prov["access"] if src.ti.prov else U
            if prov_acc in ("random", "contiguous"):
                req["access"] = "random"
            elif prov_acc == U:
                req["access"] = "random"
                u.rules.add("R-ACC-CONV")
            u.rules.add("R-ACC")
            if {"split_first", "split_second"} <= kinds:
                req["passes"] = "multi"
            req["size"] = "exact"
            u.rules.add("R-SIZE-3")
            req["size"] = ax_max("size", req["size"], "finite")
        else:
            req = unknown_vec()
        comb = rec.get("combine") or {}
        sh = comb.get("shape") or comb
        if sh.get("kind") == "binop":
            ek = element_kind(src.ti, self.table)
            if sh.get("op") in COMM:
                req["order"] = U if ek is None else ("none" if ek in ("integer", "boolean") else "sequenced")
            else:
                req["order"] = "sequenced"
            u.rules.add("R-ORDER-2")
            if kinds <= {"drop_front", "drop_back"}:
                u.idiom = "fold"
                u.rules.add("R-IDIOM")
        elif not sh and not data_exit:
            req["order"] = U
        else:
            req["order"] = "sequenced"
        if data_exit and kinds <= {"drop_front", "drop_back"} and calls:
            # R-IDIOM v2 recursion list: compare (heads of two sequences), find/any_all (return on a matching head)
            u.idiom = "compare" if extra else ("find" if any(x.get("returns") in ("element", "position") for x in exits)
                                               else "any_all")
            u.rules.add("R-IDIOM")
        src.role = "input"
        u.req[key] = req
        for k2 in extra:
            u.req[k2] = copy.deepcopy(req)
            u.sources[k2].role = "input"
            u.used[k2] = copy.deepcopy(req)
        res = s.get("result") or {}
        u.consumption = {"mode": "scalar", "into": None} if res else {"mode": U, "into": None}
        u.early = "data" if data_exit else "none"
        u.used[key] = copy.deepcopy(req)
        self._finish_generic(u)
        return u

    def _finish_generic(self, u):
        pass

    # ---------------------------------------------------------------- retraversal groups (R-PASS-2)
    def _retraversal(self, units):
        """R-PASS-2 P1-P5 (v2): only library, loop and recursion sites and only input/inout sources join groups (E-RETRAV);
        `retraversal_with` names the matched sites; P4: a traversal in a loop body over a source defined outside it is
        re-run (`rerun`, restartable)."""
        by_fn = {}
        body_of = {}
        for u in units:
            if u.site.get("construct") == "loop":
                stack = [u.site.get("loop") or {}]
                while stack:
                    x = stack.pop()
                    for b in x.get("body_sites", []) or []:
                        body_of.setdefault(b, u.site["id"])
                    stack += x.get("loops", []) or []
        for u in units:
            u.retrav_with = []
            if u.family not in ("library", "loop", "recursion") or u.kind == "access":
                continue
            fid = u.function.get("id")
            if not fid:
                continue
            for key in u.order:
                src = u.sources[key]
                if getattr(src, "role", None) not in ("input", "inout") or not binding_id(src.value):
                    continue
                if (src.value.get("binding") or {}).get("reassigned") or src.flags.get("pattern"):
                    continue
                by_fn.setdefault((fid, key), []).append(u)
            # P4: re-run by an enclosing loop
            lid = body_of.get(u.site["id"])
            if lid and lid != u.site["id"]:
                for key in u.order:
                    src = u.sources[key]
                    decl = ((src.value or {}).get("binding") or {}).get("decl")
                    if getattr(src, "role", None) in ("input", "inout") and decl in ("param", "field", "global", "static"):
                        u.req[key]["passes"] = ax_max("passes", u.req[key]["passes"], "restartable")
                        u.rerun = True
                        u.rules.add("R-PASS-2")
        n = {}
        cont = {}
        for u in units:
            if getattr(u, "continues_site", None):
                cont[u.site["id"]] = u.continues_site
        for (fid, key), us in by_fn.items():
            us = list(dict.fromkeys(us))
            # R-PASS-3a: a site that continues another site's cursor is not a retraversal of it; sites in conditional-
            # compilation branches (R-CTX-COND) are not run together
            if len(us) == 2 and (cont.get(us[0].site["id"]) == us[1].site["id"] or cont.get(us[1].site["id"]) == us[0].site["id"]):
                continue
            if len(us) >= 2 and all((x.site.get("context") or {}).get("conditional") for x in us):
                continue
            if len(us) < 2:
                continue
            n[fid] = n.get(fid, 0) + 1
            gid = f"g{n[fid]}"
            for u in us:
                u.retrav = u.retrav or gid
                u.req[key]["passes"] = ax_max("passes", u.req[key]["passes"], "restartable")
                u.rules.add("R-PASS-2")
                u.res.use("retraversal_group", u.function.get("_lvl", "P1"))
                for o in us:
                    if o is not u and anchor_of(o.anchor) not in u.retrav_with:
                        u.retrav_with.append(anchor_of(o.anchor))

    # ---------------------------------------------------------------- records
    def _generic_ctx(self, u):
        """R-CTX-GENERIC: declared, provided = declared, class unknown."""
        fn = u.function or {}
        gps = fn.get("generic_params") or []
        if not gps:
            return None
        gnames = {g["name"]: g for g in gps}
        hit = False
        dyn = False
        for key in u.order:
            src = u.sources[key]
            v = src.value or {}
            gp = None
            for t in v.get("types", []) or []:
                if t.get("generic_param") in gnames:
                    gp = gnames[t["generic_param"]]
            bname = ((v.get("binding") or {}).get("name"))
            if gp is None and bname in gnames and gnames[bname].get("kind") in ("untyped", "abstract"):
                gp = gnames[bname]
            if gp is None:
                continue
            hit = True
            src.generic = gp
            if gp.get("kind") in ("any", "dyn", "untyped", "abstract"):
                dyn = True
        if not hit:
            return None
        u.rules.add("R-CTX-GENERIC")
        g = {"in_generic_definition": True, "type_params": [g["name"] for g in gps]}
        if dyn:
            g["dynamic"] = True
        u.res.use("context", fn.get("_lvl"))
        return g

    def records(self, u):
        site = u.site
        file_fact = self.files.get(site["anchor"]["path"])
        generic = self._generic_ctx(u)
        ctx = build_context(site, file_fact, self.lang, self.table, u.rules, u.res, generic=generic, text_op=u.text_op)
        # execution
        m = ((site.get("context") or {}).get("macro") or {})
        if m.get("name") in self.table.t.get("parallel_markers", []):
            u.execution = "parallel"
            u.rules.add("R-PAR")
        for key in u.order:
            if u.sources[key].ti.entry and u.sources[key].ti.entry.get("async_source"):
                u.execution = "async"
        srcs = []
        idmap = {}
        mut_rank = ["none", "swap", "assign", "append", "structural"]
        msum = "none"
        for i, key in enumerate(u.order):
            idmap[key] = f"s{i}"
        for i, key in enumerate(u.order):
            src = u.sources[key]
            if src.view and src.ti.entry:
                self._view_prov(src)
            req = u.req.get(key, unknown_vec())
            if u.execution == "parallel":
                for ax, v in (("passes", "multi"), ("access", "random"), ("size", "exact")):
                    req[ax] = ax_max(ax, req[ax], v)
            gp = getattr(src, "generic", None)
            ti = src.ti
            d = {"id": idmap[key], "role": getattr(src, "role", U) or U}
            if src.expr:
                d["expr"] = src.expr
            canon = ti.canonical
            if canon:
                d["native_type"] = canon
            elif src.value:
                ts = (src.value.get("types") or [])
                if ts:
                    d["native_type"] = ts[0].get("spelled") or ts[0].get("canonical") or U
            if gp is not None:
                d["structure"] = {"class": "unknown"}
                axes, matched = self.table.protocol_axes(gp.get("constraint") or "unconstrained")
                decl = unknown_vec()
                for ax, v in axes.items():
                    decl[ax] = v
                if self.lang in ("swift", "julia") and matched:
                    decl["element"] = "value"
                d["declared_native"] = gp.get("constraint") or "unconstrained"
                d["declared"] = decl
                d["provided"] = copy.deepcopy(decl)
                d["provided_basis"] = {ax: ("type" if decl[ax] not in (U, [U]) else U) for ax in AXES}
                u.res.use("structure", self.function_lvl(u))
                u.res.use("provided", self.function_lvl(u))
            elif ti.known and ti.cls != "not_a_sequence":
                st = {"class": ti.cls}
                if ti.unit:
                    st["element_unit"] = ti.unit
                ext = next((t.get("extent") for t in ((src.value or {}).get("types") or []) if isinstance(t.get("extent"), int)), None)
                if ext is not None:
                    st["extent"] = ext
                if ti.std is not None:
                    st["std"] = bool(ti.std)
                d["structure"] = st
                prov = copy.deepcopy(ti.prov) if ti.prov else unknown_vec()
                if prov.get("order") == U and ti.entry and ti.entry.get("order_if_positive_step"):
                    pass
                d["provided"] = prov
                b = ti.basis or self.table.default_basis()
                d["provided_basis"] = {ax: (b.get(ax, U) if not is_unknown(prov, ax) else U) for ax in AXES}
                if ti.traits:
                    d["provided_traits"] = copy.deepcopy(ti.traits)
                u.res.use("structure", ti.lvl)
                u.res.use("provided", ti.lvl)
            else:
                d["structure"] = {"class": "unknown"}
                d["provided"] = unknown_vec()
                d["provided_basis"] = {ax: U for ax in AXES}
            d["required"] = req
            if not all(is_unknown(req, ax) for ax in AXES):
                pass
            rearr = any(st.op in ("sort", "partition", "rotate", "reverse", "shuffle", "select", "heap") and st.form == "in_place"
                        and ("src", key) in st.inputs[:1] for st in u.stages)
            semantic = key in u.extra_exact or any(st.op == "size" and ("src", key) in st.inputs for st in u.stages)
            exhaustive = (u.early == "none" and u.kind != "access" and u.consumption.get("mode") != "lazy_escape"
                          and getattr(src, "role", None) != "sink")
            d["required_min"] = req_min(req, key in u.write_behind, u.raw_view, semantic, exhaustive, rearr)
            u.rules.add("R-REQ-MIN")
            if key in u.inner:
                d["inner_required"] = u.inner[key]
            if key in u.used:
                d["used"] = u.used[key]
                u.rules.add("R-USED")
            if key in u.access_pattern:
                d["access_pattern"] = u.access_pattern[key]
            srcs.append(d)
            for f in req["mutation"]:
                if f == U:
                    msum = U
                elif msum != U and mut_rank.index(f) > mut_rank.index(msum):
                    msum = f
        if not srcs:
            srcs = [{"id": "s0", "role": U, "structure": {"class": "unknown"}, "provided": unknown_vec(),
                     "required": unknown_vec(), "required_min": unknown_vec()}]
            msum = U
        lang_, lbasis = getattr(self, "file_lang", {}).get(u.anchor.get("path"), (self.lang, None))
        if lang_ not in V2.POPULATION:
            lang_ = self.lang
        rec = {"schema_version": "2", "record_type": "site", "anchor": anchor_of(u.anchor), "repo": self.repo,
               "commit": self.commit, "language": lang_,
               "analyzer": {"name": self.name, "version": self.version, "level": self.level}}
        if lbasis:
            rec["language_basis"] = lbasis
        stt = getattr(u, "site_status", "site")
        rec["site_status"] = stt
        if stt == "undetermined":
            rec["status_basis"] = u.status_basis
            rec["status_checked"] = u.status_checked
            u.rules.add("R-STATUS-3")
        u.rules.add("R-STATUS-1")
        fn = u.function or {}
        rec["function"] = fn.get("qualified") or fn.get("name") or "<toplevel>"
        rec["kind"] = u.kind or U
        rec["kind_family"] = u.family or U
        if u.family == "access" and u.stages:
            ac = V2.access_class(u.stages[0].op, u.stages[0].args.get("k"))
            if ac is None and u.stages[0].op in ("index_read", "index_write", "swap_elements"):
                ac = "computed_index"
            if ac:
                rec["access_class"] = ac
                u.rules.add("R-ACCESS")
        rec["stages"] = [s.record(idmap) for s in u.stages] or [{"op": U, "form": U}]
        if u.uses:
            rec["uses"] = [s.record(idmap) for s in u.uses]
        rec["sources"] = srcs
        rec["consumption"] = u.consumption
        rec["early_exit"] = u.early
        rec["mutation"] = msum
        rec["execution"] = u.execution
        rec["escapes"] = u.escapes
        if u.escapes is True:
            rec["escape_kinds"] = u.escape_kinds
        if u.family in ("loop", "recursion"):
            rec["idiom"] = u.idiom
        if u.nest_depth:
            rec["nest_depth"] = u.nest_depth
        if u.joint:
            rec["joint"] = u.joint
        rec["retraversal_group"] = u.retrav
        if u.family in ("library", "loop", "recursion"):
            rec["retraversal_with"] = list(getattr(u, "retrav_with", []) or [])
            if getattr(u, "rerun", False):
                rec["rerun"] = True
        if getattr(u, "continues", None):
            rec["continues"] = u.continues
        cond = (site.get("context") or {}).get("conditional")
        if cond:
            ctx["conditional"] = True
            u.rules.add("R-CTX-COND")
        rec["context"] = ctx
        rec["resolution"] = self._resolution(u, rec)
        for sd in rec["sources"]:
            ov = {}
            if rec["resolution"].get("structure") not in (None, U) and sd["structure"]["class"] == U:
                ov["structure"] = U
            if rec["resolution"].get("provided") not in (None, U) and all(is_unknown(sd["provided"], ax) for ax in AXES):
                ov["provided"] = U
            if rec["resolution"].get("required") not in (None, U) and all(is_unknown(sd["required"], ax) for ax in AXES):
                ov["required"] = U
            if ov:
                sd["resolution"] = ov
        rec["rules"] = sorted(u.rules)
        if u.notes:
            rec["notes"] = "; ".join(u.notes)
        out = [rec]
        # instantiation records (R-CTX-GENERIC 4; F only)
        if generic and self.level == "F":
            for inst in site.get("instantiations", []) or []:
                vals = values_by_vid({"values": inst.get("values", [])})
                isrcs = []
                for key in u.order:
                    src = u.sources[key]
                    v = vals.get((src.value or {}).get("vid"))
                    ti = type_info(v, self.table) if v else TypeInfo()
                    e = {"id": idmap[key], "structure": {"class": ti.cls if ti.known and ti.cls != "not_a_sequence" else "unknown"},
                         "provided": copy.deepcopy(ti.prov) if ti.prov else unknown_vec()}
                    if ti.canonical:
                        e["native_type"] = ti.canonical
                    isrcs.append(e)
                ir = {"schema_version": "2", "record_type": "instantiation", "site_anchor": anchor_of(u.anchor),
                      "repo": self.repo, "commit": self.commit, "language": lang_,
                      "analyzer": rec["analyzer"], "type_args": inst.get("type_args", []), "sources": isrcs,
                      "resolution": {"structure": "F", "provided": "F"}}
                if inst.get("at"):
                    ir["instantiated_at"] = anchor_of(inst["at"])
                out.append(ir)
        return out

    def sources_class(self, u, call):
        """Structure class of the receiver of a call in a loop body (hash-set insertion is order-insensitive)."""
        site_vals = values_by_vid(u.site)
        v = site_vals.get(call.get("value"))
        return type_info(v, self.table).cls if v else None

    def function_lvl(self, u):
        return (u.function or {}).get("_lvl", "P1")

    def _resolution(self, u, rec):
        r = {}
        def put(field, value_unknown, default):
            if value_unknown:
                r[field] = U
            else:
                r[field] = u.res.get(field, default)
        put("kind", rec["kind"] == U, u.site.get("_lvl", "P0"))
        ops = [s["op"] for s in rec["stages"]]
        put("op", all(o == U for o in ops), u.site.get("_lvl", "P0"))
        srcs = rec["sources"]
        put("structure", all(s["structure"]["class"] == U for s in srcs), "P2")
        put("provided", all(all(is_unknown(s["provided"], ax) for ax in AXES) for s in srcs), "P2")
        put("required", all(all(is_unknown(s["required"], ax) for ax in AXES) for s in srcs), "P1")
        put("consumption", rec["consumption"]["mode"] == U, "P1")
        put("early_exit", rec["early_exit"] == U, "P1")
        put("mutation", rec["mutation"] == U, u.res.get("required", "P1"))
        put("execution", rec["execution"] == U, u.site.get("_lvl", "P0"))
        put("escapes", rec["escapes"] == U, "P1")
        put("context", False, "P0")
        if "idiom" in rec:
            put("idiom", rec["idiom"] == U, u.res.get("required", "P1"))
        # never above the run level
        for k, v in r.items():
            if v != U and RANK[v] > RANK[self.level]:
                r[k] = self.level
        return r
