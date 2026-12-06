// Case 07: Rust Flatten keeps a front and a back inner iterator; no positions.
use std::cell::Cell;
fn make(m: usize) -> Vec<Vec<i32>> { let mut v = vec![vec![]; m]; v.push(vec![1, 2, 3]); v.push(vec![]); v.push(vec![4]); v }
fn main() {
    let outer = Cell::new(0u64);
    println!("A. M leading empty inner vectors: outer reads to obtain the first element, 5 fresh traversals");
    for m in [1000, 10000, 100000] {
        let vv = make(m); outer.set(0);
        for _ in 0..5 { let _ = vv.iter().inspect(|_| outer.set(outer.get() + 1)).flatten().next(); }
        println!("   M={m}: {}", outer.get());
    }
    println!("B. reverse pass: outer reads");
    for m in [1000, 10000, 100000] {
        let vv = make(m); outer.set(0);
        let s: i32 = vv.iter().inspect(|_| outer.set(outer.get() + 1)).flatten().rev().sum();
        println!("   M={m}: {} outer reads (sum {s})", outer.get());
    }
    let vv = make(3);
    let mut it = vv.iter().flatten();
    println!("C. size_hint of flatten over Vec<Vec>: {:?}; mixed ends: next()={:?} next_back()={:?} next()={:?}",
             vv.iter().flatten().size_hint(), it.next(), it.next_back(), it.next());
}
