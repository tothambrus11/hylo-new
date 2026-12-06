// Case 08: Rust Chain. Heterogeneous iterator types with one Item type; no ExactSizeIterator.
use std::collections::{LinkedList, VecDeque};
fn main() {
    let v = vec![1, 2]; let l: LinkedList<i32> = [3].into(); let d: VecDeque<i32> = [4, 5].into();
    let c = v.iter().chain(l.iter()).chain(d.iter());
    println!("A. chain(vec, list, deque): size_hint={:?}, rev={:?}, size_of iterator={} bytes",
             c.size_hint(), c.clone().rev().collect::<Vec<_>>(), std::mem::size_of_val(&c));
    let big = (0..usize::MAX).chain(0..10);
    println!("B. (0..usize::MAX).chain(0..10).size_hint() = {:?} (lower bound saturates, upper unknown)", big.size_hint());
    println!("   nth(usize::MAX) on that chain (skips the whole first part in one step): {:?}", (0..usize::MAX).chain(0..10).nth(usize::MAX));
}
