//! rsfacts-driver: a rustc driver for the Rust P3/F front end.
//!
//! It runs the real compiler (rustc 1.97.0 internals) and, after type checking, writes one
//! JSON-lines file of *compiler facts* per compiled crate: expression types (unadjusted and
//! after auto-deref/auto-ref adjustments), the resolved definition of every method call and
//! path call (trait methods included, through auto-deref), whether a method receiver
//! implements `Iterator`, the generic arguments of calls to generic functions defined in the
//! crate (instantiations), the types of local bindings, and the macro expansion each span
//! comes from. Positions are spelling locations (line, byte column) in local source files,
//! so the Python front end can attach the facts to the syntax-tree nodes it already has.
//!
//! The driver makes no codebook decisions; it only reports what the compiler resolved.
//!
//! Invocation:
//!   * as `RUSTC_WORKSPACE_WRAPPER` under cargo (level F): argv = [driver, rustc, args...];
//!   * directly (level P3): argv = [driver, args...] with guessed flags.
//! Environment: RSFACTS_OUT (directory for the output files; required to extract),
//! RSFACTS_MODE (`F`: continue compilation so dependants can build; `P3`: stop after analysis).
#![feature(rustc_private)]

extern crate rustc_driver;
extern crate rustc_hir;
extern crate rustc_infer;
extern crate rustc_interface;
extern crate rustc_middle;
extern crate rustc_span;
extern crate rustc_trait_selection;

use std::collections::hash_map::DefaultHasher;
use std::collections::BTreeSet;
use std::fmt::Write as _;
use std::hash::{Hash, Hasher};
use std::io::Write as _;

use rustc_driver::Compilation;
use rustc_hir::def::{DefKind, Res};
use rustc_hir::intravisit::{self, Visitor};
use rustc_hir::{Expr, ExprKind, Pat, PatKind, QPath};
use rustc_interface::interface::Compiler;
use rustc_middle::hir::nested_filter;
use rustc_middle::ty::{self, Ty, TyCtxt, TypeVisitableExt};
use rustc_span::{ExpnKind, FileName, MacroKind, Span, sym};
use rustc_trait_selection::infer::{InferCtxtExt, TyCtxtInferExt};

fn esc(s: &str) -> String {
    let mut o = String::with_capacity(s.len() + 2);
    o.push('"');
    for c in s.chars() {
        match c {
            '"' => o.push_str("\\\""),
            '\\' => o.push_str("\\\\"),
            '\n' => o.push_str("\\n"),
            '\r' => o.push_str("\\r"),
            '\t' => o.push_str("\\t"),
            c if (c as u32) < 0x20 => {
                let _ = write!(o, "\\u{:04x}", c as u32);
            }
            c => o.push(c),
        }
    }
    o.push('"');
    o
}

struct Callbacks {
    mode: String,
    out_dir: Option<String>,
}

impl rustc_driver::Callbacks for Callbacks {
    /// Extraction runs right after name resolution and macro expansion, type-checking each body
    /// on demand: unlike `after_analysis`, this is reached even when the crate has errors
    /// (P3: missing dependencies; F: a target that fails), so the facts of the bodies that do
    /// type-check are kept and errors become error types.
    fn after_expansion<'tcx>(&mut self, _compiler: &Compiler, tcx: TyCtxt<'tcx>) -> Compilation {
        if let Some(dir) = &self.out_dir {
            let mut ex = Extractor::new(tcx);
            ex.run();
            ex.write(dir, &self.mode);
        }
        if self.mode == "F" { Compilation::Continue } else { Compilation::Stop }
    }
}

/// Position of a span's start and end in a local, real source file.
struct Pos {
    file: String,
    l0: usize,
    c0: usize,
    l1: usize,
    c1: usize,
}

struct Extractor<'tcx> {
    tcx: TyCtxt<'tcx>,
    lines: Vec<String>,
    files: BTreeSet<String>,
    iter_trait: Option<rustc_hir::def_id::DefId>,
    cur_owner: Option<rustc_hir::def_id::LocalDefId>,
    typeck: Option<&'tcx ty::TypeckResults<'tcx>>,
    failed_bodies: usize,
}

impl<'tcx> Extractor<'tcx> {
    fn new(tcx: TyCtxt<'tcx>) -> Self {
        Extractor {
            tcx,
            lines: Vec::new(),
            files: BTreeSet::new(),
            iter_trait: tcx.get_diagnostic_item(sym::Iterator),
            cur_owner: None,
            typeck: None,
            failed_bodies: 0,
        }
    }

    fn run(&mut self) {
        let tcx = self.tcx;
        // Every local file the compiler loaded (for files-seen counts and build roles).
        for sf in tcx.sess.source_map().files().iter() {
            if sf.is_imported() {
                continue;
            }
            if let FileName::Real(r) = &sf.name {
                if let Some(p) = r.local_path() {
                    self.files.insert(p.display().to_string());
                }
            }
        }
        let owners: Vec<_> = tcx.hir_body_owners().collect();
        for def_id in owners {
            if tcx.is_typeck_child(def_id.to_def_id()) {
                continue; // closures and inline consts are visited inside their root body
            }
            // Anonymous constants (array lengths, const generic arguments) hold no traversal
            // sites, and type-checking them before analysis can hit a compiler assertion
            // (`type_of` on a const argument's anon const, seen on vigna/card-est-array-rs).
            if matches!(tcx.def_kind(def_id), DefKind::AnonConst) {
                continue;
            }
            // A body whose type checking raises a fatal error (rustc aborts the session on some
            // error paths) is skipped and counted; the other bodies are still extracted.
            let before = self.lines.len();
            let r = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
                let typeck = tcx.typeck(def_id);
                self.typeck = Some(typeck);
                self.cur_owner = Some(def_id);
                self.fn_fact(def_id);
                let body = tcx.hir_body_owned_by(def_id);
                for p in body.params {
                    self.visit_pat(p.pat);
                }
                self.visit_expr(body.value);
            }));
            if r.is_err() {
                self.lines.truncate(before);
                self.failed_bodies += 1;
            }
        }
    }

    fn pos(&self, sp: Span) -> Option<Pos> {
        if sp.is_dummy() {
            return None;
        }
        let sm = self.tcx.sess.source_map();
        let lo = sm.lookup_line(sp.lo()).ok()?;
        let hi = sm.lookup_line(sp.hi()).ok()?;
        if lo.sf.is_imported() || !std::sync::Arc::ptr_eq(&lo.sf, &hi.sf) {
            return None;
        }
        let file = match &lo.sf.name {
            FileName::Real(r) => r.local_path()?.display().to_string(),
            _ => return None,
        };
        let c0 = (sp.lo() - lo.sf.line_bounds(lo.line).start).0 as usize;
        let c1 = (sp.hi() - hi.sf.line_bounds(hi.line).start).0 as usize;
        Some(Pos { file, l0: lo.line + 1, c0, l1: hi.line + 1, c1 })
    }

    fn pos_json(p: &Pos) -> String {
        format!("{},\"s\":[{},{},{},{}]", esc(&p.file), p.l0, p.c0, p.l1, p.c1)
    }

    /// Macro / desugaring origin of a span (outermost expansion that produced it).
    fn mac_json(&self, sp: Span) -> String {
        if !sp.from_expansion() {
            return String::new();
        }
        let data = sp.ctxt().outer_expn_data();
        let (kind, name) = match data.kind {
            ExpnKind::Macro(MacroKind::Bang, n) => ("bang", n.to_string()),
            ExpnKind::Macro(MacroKind::Attr, n) => ("attr", n.to_string()),
            ExpnKind::Macro(MacroKind::Derive, n) => ("derive", n.to_string()),
            ExpnKind::Desugaring(d) => ("desugar", format!("{:?}", d)),
            ExpnKind::AstPass(_) => ("astpass", String::new()),
            ExpnKind::Root => return String::new(),
        };
        let local_def = data.macro_def_id.map(|d| d.is_local()).unwrap_or(false);
        format!(",\"mac\":{{\"k\":{},\"n\":{},\"local\":{}}}", esc(kind), esc(&name), local_def)
    }

    fn ty_str(&self, t: Ty<'tcx>) -> String {
        rustc_middle::ty::print::with_no_trimmed_paths!(t.to_string())
    }

    fn def_str(&self, d: rustc_hir::def_id::DefId) -> String {
        rustc_middle::ty::print::with_no_trimmed_paths!(self.tcx.def_path_str(d))
    }

    fn origin(&self, d: rustc_hir::def_id::DefId) -> (&'static str, String) {
        let tcx = self.tcx;
        if d.is_local() {
            return ("local", tcx.crate_name(d.krate).to_string());
        }
        let cn = tcx.crate_name(d.krate).to_string();
        let o = match cn.as_str() {
            "std" | "core" | "alloc" | "proc_macro" | "test" => "std",
            _ => "dep",
        };
        (o, cn)
    }

    fn implements_iterator(&self, t: Ty<'tcx>) -> Option<bool> {
        let iter = self.iter_trait?;
        let owner = self.cur_owner?;
        if t.references_error() || t.has_infer() {
            return None;
        }
        let t = self.tcx.erase_and_anonymize_regions(t);
        let typing_env = ty::TypingEnv::post_analysis(self.tcx, owner.to_def_id());
        let (infcx, param_env) = self.tcx.infer_ctxt().build_with_typing_env(typing_env);
        Some(infcx.type_implements_trait(iter, [t], param_env).must_apply_modulo_regions())
    }

    /// `<T as Iterator>::Item`, normalized, when `t` implements `Iterator`.
    fn iter_item(&self, t: Ty<'tcx>) -> Option<String> {
        let item = self.tcx.get_diagnostic_item(sym::IteratorItem)?;
        let owner = self.cur_owner?;
        if self.implements_iterator(t) != Some(true) {
            return None;
        }
        let t = self.tcx.erase_and_anonymize_regions(t);
        let proj = Ty::new_projection(self.tcx, item, [t]);
        let typing_env = ty::TypingEnv::post_analysis(self.tcx, owner.to_def_id());
        self.tcx
            .try_normalize_erasing_regions(typing_env, ty::Unnormalized::new(proj))
            .ok()
            .map(|x| self.ty_str(x))
    }

    fn fn_fact(&mut self, def_id: rustc_hir::def_id::LocalDefId) {
        let tcx = self.tcx;
        if !matches!(tcx.def_kind(def_id), DefKind::Fn | DefKind::AssocFn) {
            return;
        }
        let Some(ident) = tcx.opt_item_ident(def_id.to_def_id()) else { return };
        let Some(p) = self.pos(ident.span) else { return };
        let generics = tcx.generics_of(def_id);
        let n_ty = generics.own_params.iter().filter(|g| matches!(g.kind, ty::GenericParamDefKind::Type { .. })).count();
        let line = format!(
            "{{\"k\":\"fn\",\"f\":{},\"def\":{},\"own_type_params\":{}}}",
            Self::pos_json(&p),
            esc(&self.def_str(def_id.to_def_id())),
            n_ty
        );
        self.lines.push(line);
    }

    fn call_generic_fact(&mut self, callee: rustc_hir::def_id::DefId, at: Span, args: ty::GenericArgsRef<'tcx>) {
        // A call to a generic function or method defined in this crate: one instantiation fact.
        let tcx = self.tcx;
        if !callee.is_local() {
            return;
        }
        let generics = tcx.generics_of(callee);
        let own: Vec<_> = generics.own_params.iter().filter(|g| matches!(g.kind, ty::GenericParamDefKind::Type { .. })).collect();
        if own.is_empty() {
            return;
        }
        let Some(ident) = tcx.opt_item_ident(callee) else { return };
        let (Some(dp), Some(ap)) = (self.pos(ident.span), self.pos(at)) else { return };
        let mut targs = Vec::new();
        for g in &own {
            if let Some(a) = args.get(g.index as usize) {
                if let Some(t) = a.as_type() {
                    targs.push(format!("[{},{}]", esc(g.name.as_str()), esc(&self.ty_str(t))));
                }
            }
        }
        let line = format!(
            "{{\"k\":\"inst\",\"def\":{{\"f\":{}}},\"at\":{{\"f\":{}}},\"callee\":{},\"type_args\":[{}]}}",
            Self::pos_json(&dp),
            Self::pos_json(&ap),
            esc(&self.def_str(callee)),
            targs.join(",")
        );
        self.lines.push(line);
    }

    fn write(&self, dir: &str, mode: &str) {
        let tcx = self.tcx;
        let crate_name = tcx.crate_name(rustc_hir::def_id::LOCAL_CRATE).to_string();
        let types: Vec<String> = tcx.crate_types().iter().map(|t| esc(&format!("{:?}", t))).collect();
        let is_test = tcx.sess.opts.test;
        let errors = tcx.dcx().err_count();
        let mut h = DefaultHasher::new();
        std::env::args().collect::<Vec<_>>().hash(&mut h);
        let path = format!("{}/{}-{:016x}.jsonl", dir, crate_name, h.finish());
        let Ok(mut f) = std::fs::File::create(&path) else { return };
        let files: Vec<String> = self.files.iter().map(|s| esc(s)).collect();
        let root = tcx
            .sess
            .local_crate_source_file()
            .and_then(|r| r.local_path().map(|p| p.display().to_string()))
            .unwrap_or_default();
        let _ = writeln!(
            f,
            "{{\"k\":\"crate\",\"name\":{},\"root\":{},\"types\":[{}],\"test\":{},\"edition\":{},\"mode\":{},\"errors\":{},\"failed_bodies\":{},\"files\":[{}]}}",
            esc(&crate_name),
            esc(&root),
            types.join(","),
            is_test,
            esc(&tcx.sess.edition().to_string()),
            esc(mode),
            errors,
            self.failed_bodies,
            files.join(",")
        );
        for l in &self.lines {
            let _ = writeln!(f, "{}", l);
        }
    }

    fn expr_fact(&mut self, e: &'tcx Expr<'tcx>) {
        let Some(typeck) = self.typeck else { return };
        let ek = match e.kind {
            ExprKind::MethodCall(..) => "method",
            ExprKind::Call(..) => "call",
            ExprKind::Index(..) => "index",
            ExprKind::Path(..) => "path",
            ExprKind::Field(..) => "field",
            ExprKind::Closure(..) => "closure",
            ExprKind::Lit(..) => "lit",
            ExprKind::AddrOf(..) => "addr",
            ExprKind::Unary(..) => "unary",
            ExprKind::Struct(..) => "struct",
            ExprKind::Array(..) | ExprKind::Repeat(..) => "array",
            ExprKind::Cast(..) => "cast",
            ExprKind::Binary(..) => "binary",
            _ => return,
        };
        let Some(p) = self.pos(e.span) else { return };
        let mut s = format!("{{\"k\":\"e\",\"ek\":{},\"f\":{}", esc(ek), Self::pos_json(&p));
        if let Some(t) = typeck.expr_ty_opt(e) {
            let _ = write!(s, ",\"ty\":{}", esc(&self.ty_str(t)));
            if matches!(e.kind, ExprKind::MethodCall(..) | ExprKind::Call(..) | ExprKind::Path(..) | ExprKind::Field(..)) {
                if let Some(it) = self.iter_item(t.peel_refs()) {
                    let _ = write!(s, ",\"item\":{}", esc(&it));
                }
            }
            let at = typeck.expr_ty_adjusted(e);
            if at != t {
                let _ = write!(s, ",\"aty\":{}", esc(&self.ty_str(at)));
            }
        }
        s.push_str(&self.mac_json(e.span));
        match e.kind {
            ExprKind::MethodCall(seg, recv, _args, _) => {
                if let Some(np) = self.pos(seg.ident.span) {
                    let _ = write!(s, ",\"name\":{},\"ns\":[{},{}]", esc(seg.ident.as_str()), np.l0, np.c0);
                }
                if let Some(rt) = typeck.expr_ty_opt(recv) {
                    let _ = write!(s, ",\"rty\":{}", esc(&self.ty_str(rt)));
                    let rat = typeck.expr_ty_adjusted(recv);
                    if rat != rt {
                        let _ = write!(s, ",\"raty\":{}", esc(&self.ty_str(rat)));
                    }
                    let peeled = rt.peel_refs();
                    if let Some(b) = self.implements_iterator(peeled) {
                        let _ = write!(s, ",\"riter\":{}", b);
                    }
                }
                if let Some(d) = typeck.type_dependent_def_id(e.hir_id) {
                    let (o, cn) = self.origin(d);
                    let _ = write!(s, ",\"def\":{},\"origin\":{},\"krate\":{}", esc(&self.def_str(d)), esc(o), esc(&cn));
                    if let Some(tr) = self.tcx.trait_of_assoc(d) {
                        let _ = write!(s, ",\"trait\":{}", esc(&self.def_str(tr)));
                    } else if let Some(imp) = self.tcx.impl_of_assoc(d) {
                        if let Some(tr) = self.tcx.impl_opt_trait_ref(imp) {
                            let _ = write!(s, ",\"trait\":{}", esc(&self.def_str(tr.skip_binder().def_id)));
                        }
                    }
                    let args = typeck.node_args(e.hir_id);
                    self.call_generic_fact(d, seg.ident.span, args);
                }
            }
            ExprKind::Call(callee, _) => {
                if let ExprKind::Path(ref qp) = callee.kind {
                    let res = typeck.qpath_res(qp, callee.hir_id);
                    if let Res::Def(kind, d) = res {
                        let (o, cn) = self.origin(d);
                        let _ = write!(
                            s,
                            ",\"def\":{},\"dk\":{},\"origin\":{},\"krate\":{}",
                            esc(&self.def_str(d)),
                            esc(&format!("{:?}", kind)),
                            esc(o),
                            esc(&cn)
                        );
                        if matches!(kind, DefKind::Fn | DefKind::AssocFn) {
                            let args = typeck.node_args(callee.hir_id);
                            let at = match qp {
                                QPath::Resolved(_, path) => path.segments.last().map(|sg| sg.ident.span).unwrap_or(callee.span),
                                QPath::TypeRelative(_, sg) => sg.ident.span,
                            };
                            self.call_generic_fact(d, at, args);
                        }
                    }
                }
            }
            ExprKind::Path(ref qp) => {
                let res = typeck.qpath_res(qp, e.hir_id);
                match res {
                    Res::Local(hid) => {
                        if let Some(bp) = self.pos(self.tcx.hir_span(hid)) {
                            let _ = write!(s, ",\"local\":[{},{}]", bp.l0, bp.c0);
                        }
                    }
                    Res::Def(kind, d) => {
                        let (o, _) = self.origin(d);
                        let _ = write!(s, ",\"def\":{},\"dk\":{},\"origin\":{}", esc(&self.def_str(d)), esc(&format!("{:?}", kind)), esc(o));
                    }
                    _ => {}
                }
            }
            ExprKind::Field(base, _) => {
                if let Some(bt) = typeck.expr_ty_opt(base) {
                    let _ = write!(s, ",\"bty\":{}", esc(&self.ty_str(bt)));
                }
            }
            _ => {}
        }
        s.push('}');
        self.lines.push(s);
    }

    fn pat_fact(&mut self, p: &'tcx Pat<'tcx>) {
        let Some(typeck) = self.typeck else { return };
        if let PatKind::Binding(_, _, ident, _) = p.kind {
            let Some(pp) = self.pos(ident.span) else { return };
            let Some(t) = typeck.node_type_opt(p.hir_id) else { return };
            let mut s = format!(
                "{{\"k\":\"l\",\"f\":{},\"name\":{},\"ty\":{}",
                Self::pos_json(&pp),
                esc(ident.as_str()),
                esc(&self.ty_str(t))
            );
            s.push_str(&self.mac_json(ident.span));
            s.push('}');
            self.lines.push(s);
        }
    }
}

impl<'tcx> Visitor<'tcx> for Extractor<'tcx> {
    type NestedFilter = nested_filter::OnlyBodies;

    fn maybe_tcx(&mut self) -> Self::MaybeTyCtxt {
        self.tcx
    }

    fn visit_expr(&mut self, e: &'tcx Expr<'tcx>) {
        self.expr_fact(e);
        intravisit::walk_expr(self, e);
    }

    fn visit_pat(&mut self, p: &'tcx Pat<'tcx>) {
        self.pat_fact(p);
        intravisit::walk_pat(self, p);
    }
}

fn main() -> std::process::ExitCode {
    let mut args: Vec<String> = std::env::args().collect();
    // Under cargo's RUSTC_WORKSPACE_WRAPPER the second argument is the path of rustc itself.
    if args.len() > 1 && (args[1].ends_with("rustc") || args[1].ends_with("rustc.exe")) {
        args.remove(1);
    }
    let mode = std::env::var("RSFACTS_MODE").unwrap_or_else(|_| "F".to_string());
    let out_dir = std::env::var("RSFACTS_OUT").ok();
    // Probes (`-vV`, `--print ...`) and dependency builds are passed through unchanged.
    let probing = args.iter().any(|a| a == "-vV" || a == "-V" || a == "--version" || a.starts_with("--print"));
    let mut cb = Callbacks { mode, out_dir: if probing { None } else { out_dir } };
    // The compiler's exit status is the driver's (non-zero when the crate has errors), so that
    // cargo stops and reports the failure as rustc would.
    rustc_driver::catch_with_exit_code(move || {
        rustc_driver::run_compiler(&args, &mut cb);
    })
}
