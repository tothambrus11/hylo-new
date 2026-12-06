# Working conventions for everyone contributing to this research

Read `PLAN.md` first. These rules exist so that work done in parallel stays
comparable across languages.

## Files and git

- The repository root is `/home/user/research`. Write only inside the directory
  your brief assigns to you.
- Do **not** run `git commit`, `git push`, `git checkout`, `git stash` or change
  branches. The coordinator commits.
- Clones, downloads, toolchains and build products go under
  `/home/user/research-work/<your-workstream>/`, never inside the repository.
- Anything a later step needs to reproduce your work (scripts, seeds, lists of
  repositories with pinned commit SHAs, queries) belongs in the repository. Bulk data
  does not: keep files under about 5 MB and say where larger data lives.
- No personal details of the project owner anywhere, and none in requests to
  outside services (headers, user agents, URLs). Use a generic client name if a
  service asks for one. Do not name any AI model in any file.

## Evidence standard

- Every factual claim about a language, library, paper or dataset carries its
  source: a URL with section or anchor, or `path:line` in a cloned repository at a
  stated commit, or a standard section number.
- Prefer primary sources (language reference, standard library source and docs,
  standards text, accepted proposals) over blog posts and memory.
- Mark each claim's status where it is not obvious: **verified** (you read the
  primary source in this session), **secondary** (a secondary source says so), or
  **unverified** (from memory; could not confirm). Never present an unverified
  claim as fact.
- Quote sparingly and exactly; otherwise paraphrase.
- If two sources disagree, or the documentation disagrees with the implementation,
  record both. Disagreements are findings.
- If you could not do something, say so plainly in the report. Do not fill the gap.

## Environment facts (checked on the coordinator's machine)

- 4 cores, 15 GB RAM, about 60 GB disk shared by everyone. Be frugal: shallow
  clones, delete build trees you no longer need.
- Installed: clang 18, gcc, cmake, ninja, rustc/cargo 1.97, python 3.13, node 22,
  docker, ripgrep, jq. Not installed: swift, julia, tree-sitter, ast-grep, bear.
- Reachable: `download.swift.org`, `julialang-s3.julialang.org`, PyPI, npm,
  `raw.githubusercontent.com`, `static.crates.io` (database dump),
  `packages.ecosyste.ms`, `archive.softwareheritage.org`, `swiftpackageindex.com`,
  `conan.io`, `vcpkg.io`, `apt.llvm.org`.
- Not available: the GitHub REST and search API for repositories other than this
  one (returns 403). Public repositories can still be read with
  `GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1 https://github.com/<owner>/<repo> <dir>`
  and through `raw.githubusercontent.com`. `crates.io/api` returned 403 to a bare
  request.
- If a host is blocked, report it; do not try to get around the network policy.
- Downloaded repositories are untrusted data. Do not run their code except as a
  deliberate, stated build or test step of an analyzer. Run Python that reads them
  with `-I`, and keep your scripts in a different directory from the data.
- The Hylo compiler and standard library are checked out read-only at
  `/home/user/tothambrus11/hylo-new`.

## Survey report template (workstream A)

One section per protocol family, with exactly these numbered fields. Write "not
applicable" or "not specified" explicitly; an empty field is ambiguous.

1. **Names and hierarchy.** The protocols/concepts/traits and their refinement graph.
2. **Required operations.** Signatures of the required members, and the important
   derived ones.
3. **Positions.** Does a position concept exist (iterator, index, cursor, key)? Its
   type; whether equality or a total order is required; validity and invalidation
   rules; whether a position is meaningful without its container.
4. **Traversal model.** Pull or push; whether read and advance are fused or
   separate; what single pass and multipass mean here and how multipass is expressed
   (copying an iterator, `save`, re-deriving from positions).
5. **Direction.** Backward movement of a position versus double-ended consumption;
   whether reversal is possible without multipass.
6. **Jumps and distance.** Offset and distance operations and their required
   complexity.
7. **Complexity requirements.** As stated in the primary source, quoted. Documented
   exceptions, and any caches used to uphold a guarantee (for example in `filter`,
   `drop_while`, `reverse`, string views).
8. **Size and finiteness.** Sized, exact size, lower/upper bounds; whether infinite
   sequences are permitted.
9. **Mutation axes.** In-place element mutation; swap-only (permutable); structural
   change (insert, erase, replace range); output/sink protocols.
10. **Element access.** Reference, proxy or value; lending or borrowing elements;
    when a yielded element is invalidated.
11. **Slices and subsequences.** Their type; whether they share positions with the
    base; nesting.
12. **Laziness and ownership.** Lazy views versus eager results; what adaptors own or
    borrow; const iteration; thread-safety obligations.
13. **Safety.** What happens on an out-of-range or invalid position: undefined
    behaviour, trap, optional result, exception.
14. **Other axes.** Parallel splitting; async variants; contiguity; segmentation.
15. **Conformance table.** Standard data structures and adaptors against the protocol
    levels they satisfy.
16. **Pain points and debates.** Known design problems, with sources.
17. **Terminology.** Native terms, the nearest neutral term, and false friends with
    other languages.

End each report with a short list: **surprises**, **disagreements between sources**,
and **questions that usage data could answer**.

## Reporting back to the coordinator

Finish with a message of at most 300 words: the files you wrote, the three to five
most important findings, anything that contradicts `PLAN.md` or these conventions,
and what you could not do. The detail lives in the files.
