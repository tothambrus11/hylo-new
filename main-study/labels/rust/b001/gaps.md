# Gaps, batch rust/b001 (labeller L-m-rust-b001)

1. **Tb55065fa3591**, `hardviz/.../board_profile.rs:229:26` (`strip_prefix`), field `stages.op`.
   Readings: `compare` (a prefix test like `starts_with`), `trim` with `ends: start` (R-CANON-22 lists
   `trim_start_matches`), or `slice`. I chose `compare`: `strip_prefix` removes at most one literal
   prefix and the test is its result. `str::strip_prefix`/`strip_suffix` are not in the operation
   table or the canonical forms. Rules I looked at: R-OP compare, R-CANON-22, R-SCOPE-TEXT; tagged
   R-FALLBACK, confidence low.
2. **T3d6c6a5d9f34**, `src/server/handler/exec.rs:248:45` (`std::env::join_paths`), fields `stages.op`,
   `sources.inner_required`. Readings: `flatten` (a join with a separator, R-CANON-15), or no site
   because the elements are `PathBuf`, a non-sequence in the tables. I chose `flatten`, confidence low.
   I also read `std::env::split_paths` as `split` (lines 201, 210, 231); it is std but not in the table.
3. **T900aad31773b / T3d6c6a5d9f34**, I/O transfers between a buffer and a stream
   (`Read::read_exact(&mut buf[..n])`, `Write::write_all(&data)`). Readings: a `copy` site (the R-OP
   `copy` row names a `Write` sink of class `io`), or no site (an I/O call that receives the container,
   with any spelled slice an access site by R-UNIT-9). I chose no copy site. Rules I looked at: R-OP copy,
   R-UNIT-9, R-CANON-23.
4. **Te030d80e7bae**, `benches/json.rs:50:27` (`flat_map`) and `:51:31` (`map`), field `consumption.mode`.
   A lazy pipeline that a closure returns to the enclosing library stage (nested `flat_map`/`map`).
   R-UNIT-4 makes it a separate site. `lazy_escape` needs `escapes: true`, but the pipeline does not
   leave the function and its consumer is a known library stage. `view` is defined for slices only.
   I recorded `unknown`, confidence low.
5. **Third-party libraries not in `spec/tables/`** (each candidate recorded `undetermined`):
   `goblin` (`Elf` fields `section_headers`, `dynsyms`, `program_headers`; Te0fcb7d5da14),
   `cgmath` (`Matrix4::as_ptr`; T7fb532e5d1ac), `specs` (`WriteStorage` / `Join::join`;
   Tb3a9df0537af), `once_cell` (`Lazy` around repository `Vec`/`HashMap` statics; Te47e67c6115b).
6. **T7fb532e5d1ac / T2f4a3d315976**, std `CStr`/`CString` (`as_ptr`, `CString::new`), field
   `sources.structure.class`. They are std C-string types with no row in schema §7.2 or the tables. I
   classed them `string` with `element_unit: byte`, by analogy with the C++ `const char*` row; confidence medium.
7. **Tc4f04d2888d8**, `macro_rules!` metavariables (`$val:expr`) used as receivers in a macro body
   defined in the repository. `status_basis` has no value for a macro parameter. I used
   `generic_unconstrained`, the closest case (an untyped parameter). Each arm of the macro got its own
   `function` string so that the separate expansions are not grouped for retraversal.
