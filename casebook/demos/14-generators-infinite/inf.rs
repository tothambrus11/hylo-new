// Case 14: Rust infinite iterators, size knowledge, overflow, and Clone without replay.
use std::cell::Cell;
use std::rc::Rc;
fn main() {
    println!("A. (0..).size_hint() = {:?}; repeat(7).size_hint() = {:?}; repeat(7).rev().next() = {:?}",
             (0..).size_hint(), std::iter::repeat(7).size_hint(), std::iter::repeat(7).rev().next());
    println!("   (0..).take(5).rev() needs DoubleEndedIterator on Take<RangeFrom>: see compile check");
    let r = std::panic::catch_unwind(|| (126i8..).take(4).collect::<Vec<_>>());
    println!("B. (126i8..).take(4): {}", match r { Ok(v) => format!("{:?}", v), Err(_) => "panicked (overflow)".into() });
    let st = Rc::new(Cell::new(0));
    let s2 = st.clone();
    let it = std::iter::from_fn(move || { let v = s2.get(); if v < 3 { s2.set(v + 1); Some(v) } else { None } });
    let c: Vec<_> = it.clone().collect();
    let o: Vec<_> = it.collect();
    println!("C. Clone of a from_fn iterator over shared state: clone yields {:?}, original then yields {:?}", c, o);
    let g = (0..3).map(|x| x * 10);
    println!("   Clone of (0..3).map(..): clone {:?}, original {:?}", g.clone().collect::<Vec<_>>(), g.collect::<Vec<_>>());
}
