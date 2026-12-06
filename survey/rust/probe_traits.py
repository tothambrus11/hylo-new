"""Compile-time probe: which std iterator sources/adaptors implement which traits.

Usage (from any scratch directory, not inside the repository):

    python3 -I probe_traits.py OUTDIR

Writes OUTDIR/traits.rs, compiles it with the installed rustc in check-only mode
(`-Z no-codegen`, enabled on a stable toolchain via RUSTC_BOOTSTRAP=1 so that the
unstable `TrustedLen` trait can be named), and prints a Markdown table. A cell is
"no" when rustc reports an E0277 error for that (source, trait) pair.

Recorded run: rustc 1.97.0 (2d8144b78 2026-07-07), x86_64-unknown-linux-gnu.
Results are in trait-probe-results.md next to this file.
Adaptors are applied to `Vec<i32>::iter()` (a slice iterator, which is
TrustedRandomAccess), so results for adaptors are "given the strongest source".
"""
import json
import os
import re
import subprocess
import sys

ITEMS = {
    "Vec::iter": "v.iter()", "Vec::into_iter": "v.clone().into_iter()",
    "VecDeque::iter": "dq.iter()", "LinkedList::iter": "ll.iter()",
    "HashMap::iter": "hm.iter()", "HashSet::iter": "hs.iter()",
    "BTreeMap::iter": "bm.iter()", "BTreeMap::range": "bm.range(1..)",
    "BinaryHeap::iter": "bh.iter()",
    "str::chars": "s.chars()", "str::char_indices": "s.char_indices()",
    "str::bytes": "s.bytes()", "str::split": "s.split(',')",
    "Range<i32>": "(0i32..10)", "Range<u64>": "(0u64..10)", "Range<i64>": "(0i64..10)",
    "RangeInclusive<i32>": "(0i32..=10)", "RangeFrom<i32>": "(0i32..)",
    "slice::windows": "v.windows(2)", "slice::chunks": "v.chunks(2)",
    "slice::chunk_by": "v.chunk_by(|a,b| a==b)",
    "iter::repeat": "std::iter::repeat(1)", "iter::repeat_n": "std::iter::repeat_n(1,3)",
    "iter::from_fn": "std::iter::from_fn(|| Some(1))",
    "iter::successors": "std::iter::successors(Some(1), |x| Some(x+1))",
    "map": "v.iter().map(|x| x+1)", "filter": "v.iter().filter(|x| **x>1)",
    "filter_map": "v.iter().filter_map(|x| Some(x))", "enumerate": "v.iter().enumerate()",
    "zip": "v.iter().zip(v.iter())", "chain": "v.iter().chain(v.iter())",
    "rev": "v.iter().rev()", "skip": "v.iter().skip(1)", "take": "v.iter().take(1)",
    "step_by": "v.iter().step_by(2)", "skip_while": "v.iter().skip_while(|x| **x<1)",
    "take_while": "v.iter().take_while(|x| **x<1)",
    "map_while": "v.iter().map_while(|x| Some(x))", "peekable": "v.iter().peekable()",
    "fuse": "v.iter().fuse()", "flatten": "vv.iter().flatten()",
    "flat_map": "vv.iter().flat_map(|x| x.iter())",
    "scan": "v.iter().scan(0, |s, x| Some(*s + x))", "inspect": "v.iter().inspect(|_| ())",
    "copied": "v.iter().copied()", "cloned": "v.iter().cloned()", "cycle": "v.iter().cycle()",
    "by_ref (&mut I)": "(&mut v.iter())", "repeat(..).take(n)": "std::iter::repeat(1).take(3)",
    "iter_mut().filter": "vm.iter_mut().filter(|x| **x>0)",
}
TRAITS = ["DoubleEndedIterator", "ExactSizeIterator", "std::iter::TrustedLen",
          "std::iter::FusedIterator", "Clone"]
HDR = ["DoubleEnded", "ExactSize", "TrustedLen", "Fused", "Clone"]


def main(outdir):
    os.makedirs(outdir, exist_ok=True)
    keys = list(ITEMS)
    out = ["#![feature(trusted_len)]", "#![allow(unused)]", "use std::collections::*;"]
    for ti, t in enumerate(TRAITS):
        out.append(f"fn chk{ti}<T: {t}>(_: T) {{}}")
    out.append(
        "fn main() { let v = vec![1i32,2,3]; let mut vm = vec![1i32]; "
        "let vv = vec![vec![1i32]]; let dq: VecDeque<i32> = VecDeque::new(); "
        "let ll: LinkedList<i32> = LinkedList::new(); let hm: HashMap<i32,i32> = HashMap::new(); "
        "let hs: HashSet<i32> = HashSet::new(); let bm: BTreeMap<i32,i32> = BTreeMap::new(); "
        "let bh: BinaryHeap<i32> = BinaryHeap::new(); let s = \"a,b\";")
    for ki, k in enumerate(keys):
        for ti in range(len(TRAITS)):
            out.append(f"  /*K{ki}T{ti}*/ chk{ti}({ITEMS[k]});")
    out.append("}")
    path = os.path.join(outdir, "traits.rs")
    with open(path, "w") as f:
        f.write("\n".join(out))
    env = dict(os.environ, RUSTC_BOOTSTRAP="1")
    r = subprocess.run(["rustc", "--edition", "2024", "--error-format", "short",
                        "-Z", "no-codegen", "--out-dir", outdir, path],
                       env=env, capture_output=True, text=True)
    src = out
    fails = set()
    for line in r.stderr.splitlines():
        m = re.match(r".*traits\.rs:(\d+):", line)
        if m and "error" in line:
            k = re.search(r"K(\d+)T(\d+)", src[int(m.group(1)) - 1])
            if k:
                fails.add((int(k.group(1)), int(k.group(2))))
    print("| source / adaptor | " + " | ".join(HDR) + " |")
    print("|---" * (len(HDR) + 1) + "|")
    for ki, k in enumerate(keys):
        cells = ["no" if (ki, ti) in fails else "yes" for ti in range(len(TRAITS))]
        print(f"| `{k}` | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
