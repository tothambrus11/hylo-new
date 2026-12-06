use std::collections::HashMap;
fn de<I: DoubleEndedIterator>(_: &I) {}
fn es<I: ExactSizeIterator>(_: &I) {}
fn main() {
    // 1. A Clone iterator whose clone does not replay the original's elements.
    use std::cell::Cell; use std::rc::Rc;
    let shared = Rc::new(Cell::new(0));
    let s2 = shared.clone();
    let it = std::iter::from_fn(move || { let n = s2.get(); if n < 3 { s2.set(n + 1); Some(n + 1) } else { None } });
    let c = it.clone();
    let from_clone: Vec<_> = c.collect();
    let from_orig: Vec<_> = it.collect();
    println!("clone yields {:?}, original then yields {:?}", from_clone, from_orig);
    // 2. repeat is double-ended; RangeFrom is not tested here (negative).
    let r = std::iter::repeat(7); de(&r);
    let mut r2 = std::iter::repeat(7).take(3); println!("repeat.take(3).next_back = {:?}", r2.next_back());
    // 3. filter.rev() on a single-pass double-ended source (a consuming vec::IntoIter)
    let v = vec![1, 2, 3, 4, 5, 6];
    let rev: Vec<_> = v.into_iter().filter(|x| x % 2 == 0).rev().collect();
    println!("into_iter.filter.rev = {:?}", rev);
    // 4. stateful predicate: last() vs next_back() disagree
    let data = [(1,'a'),(2,'a'),(2,'b')];
    let mut seen = 0; let a = data.iter().filter(|_| { seen += 1; seen <= 2 }).last();
    let mut seen2 = 0; let b = data.iter().filter(|_| { seen2 += 1; seen2 <= 2 }).next_back();
    println!("filter.last = {:?}, filter.next_back = {:?}", a, b);
    let h: HashMap<i32,i32> = HashMap::new(); es(&h.iter());
    let r32 = 0..10i32; es(&r32);
}
