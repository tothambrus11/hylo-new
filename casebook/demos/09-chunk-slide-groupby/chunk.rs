// Case 09: Rust. Slice methods need contiguous storage; on plain iterators, itertools buffers.
use itertools::Itertools;
use std::cell::Cell;
fn main() {
    let p = Cell::new(0u64);
    println!("A. slice::chunk_by predicate calls for a full traversal (groups of 100)");
    for n in [1000i64, 10000, 100000] {
        let v: Vec<i64> = (0..n).collect(); p.set(0);
        let groups = v.chunk_by(|a, b| { p.set(p.get() + 1); a / 100 == b / 100 }).count();
        println!("   N={n}: {groups} groups, {} predicate calls", p.get());
    }
    let pulls = Cell::new(0u64);
    println!("B. itertools chunk_by on a single-pass source: consume the LAST group first");
    for n in [1000i64, 10000, 100000] {
        pulls.set(0);
        let src = (0..n).inspect(|_| pulls.set(pulls.get() + 1));
        let cb = src.chunk_by(|x| x / 100);
        let groups: Vec<_> = cb.into_iter().collect();          // group handles, nothing consumed yet
        let before = pulls.get();
        let last = groups.last().unwrap().1.clone();             // placeholder to keep types simple
        let _ = last;
        let mut it = groups.into_iter();
        let (_, g_last) = it.next_back().unwrap();
        let first_of_last: Vec<i64> = g_last.take(1).collect();
        println!("   N={n}: pulls when handles were collected={before}; pulls to read the last group's first element={} ({} elements buffered for earlier groups)",
                 pulls.get(), pulls.get() - 1);
        let _ = first_of_last; let _ = it;
    }
    println!("C. windows of 3: slice::windows reads in place; itertools tuple_windows clones into a buffer");
    for n in [1000i64, 10000, 100000] {
        pulls.set(0);
        let s: i64 = (0..n).inspect(|_| pulls.set(pulls.get() + 1)).tuple_windows::<(i64, i64, i64)>().map(|(a, b, c)| a + b + c).sum();
        println!("   N={n}: tuple_windows pulled {} source elements (sum {s})", pulls.get());
    }
}
