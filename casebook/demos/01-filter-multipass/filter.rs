// Case 01: Rust has no positions; re-traversal means cloning the iterator (or re-borrowing the source).
use std::cell::Cell;
fn make(p: usize) -> Vec<i32> { let mut v = vec![0; p]; v.extend(std::iter::repeat(1).take(10)); v }
fn main() {
    let calls = Cell::new(0u64);
    let odd = |x: &&i32| { calls.set(calls.get() + 1); **x % 2 != 0 };
    println!("A. predicate calls for 5 x f.clone().next() (the analogue of repeated begin)");
    for p in [1000, 10000, 100000] {
        let v = make(p); calls.set(0);
        let f = v.iter().filter(odd);
        for _ in 0..5 { let _ = f.clone().next(); }
        println!("   P={p}: {}", calls.get());
    }
    println!("B. emptiness test then loop, with Peekable (one cached element) vs a cloned iterator");
    for p in [1000, 10000, 100000] {
        let v = make(p); let mut s = 0;
        calls.set(0); let mut f = v.iter().filter(odd).peekable();
        if f.peek().is_some() { for x in f { s += x; } }
        let a = calls.get();
        calls.set(0); let f = v.iter().filter(odd);
        if f.clone().next().is_some() { for x in f { s += x; } }
        println!("   P={p}: peekable={a} (=N+{}), clone={} (=N+{})  [{s}]", a as usize - (p + 10), calls.get(), calls.get() as usize - (p + 10));
    }
}
