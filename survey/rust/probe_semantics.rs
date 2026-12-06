// Semantics probe for rust.md (run: rustc --edition 2024 probe_semantics.rs && ./probe_semantics).
// Recorded output with rustc 1.97.0 (2d8144b78): "[1, 2, 3] []", "Some((2, 'a')) Some((2, 'b'))", "10".
fn main() {
  // Clone of an iterator need not replay the same sequence
  use std::cell::Cell;
  let n = Cell::new(0);
  let it = std::iter::from_fn(|| { n.set(n.get()+1); if n.get() <= 3 { Some(n.get()) } else { None } });
  let a: Vec<_> = it.clone().collect();
  let b: Vec<_> = it.collect();
  println!("{:?} {:?}", a, b);
  // DoubleEndedIterator on filter: last() vs next_back() differ when predicate is stateful
  let v = [(1,'a'),(1,'b'),(2,'a'),(2,'b')];
  let mk = || { let mut seen = std::collections::HashSet::new(); v.iter().copied().filter(move |x| seen.insert(x.0)) };
  println!("{:?} {:?}", mk().last(), mk().next_back());
  // Range<u32> ExactSizeIterator vs Range<u64>
  println!("{}", (0u32..10).len());
}
