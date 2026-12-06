// Case 12: VecDeque (ring buffer, up to two contiguous segments) versus Vec.
use std::collections::VecDeque;
use std::hint::black_box;
static mut D: Option<VecDeque<i64>> = None;
static mut V: Option<Vec<i64>> = None;
fn d() -> &'static VecDeque<i64> { unsafe { (*std::ptr::addr_of!(D)).as_ref().unwrap() } }
fn v() -> &'static Vec<i64> { unsafe { (*std::ptr::addr_of!(V)).as_ref().unwrap() } }
#[no_mangle] #[inline(never)] pub extern "C" fn probe_deque_next() -> i64 { let mut s = 0; let mut it = d().iter(); while let Some(x) = black_box(&mut it).next() { s += x; } s }
#[no_mangle] #[inline(never)] pub extern "C" fn probe_deque_sum() -> i64 { d().iter().sum() }
#[no_mangle] #[inline(never)] pub extern "C" fn probe_deque_slices() -> i64 { let (a, b) = d().as_slices(); a.iter().sum::<i64>() + b.iter().sum::<i64>() }
#[no_mangle] #[inline(never)] pub extern "C" fn probe_vec_next() -> i64 { let mut s = 0; let mut it = v().iter(); while let Some(x) = black_box(&mut it).next() { s += x; } s }
#[no_mangle] #[inline(never)] pub extern "C" fn probe_vec_sum() -> i64 { v().iter().sum() }
fn main() {
    let n: usize = std::env::args().nth(1).unwrap().parse().unwrap();
    let mut dq: VecDeque<i64> = (0..n as i64 / 2).collect();
    for i in 0..n as i64 / 2 { dq.push_front(i); }          // wrap around: two segments
    let (a, b) = dq.as_slices(); let segs = (a.len(), b.len());
    unsafe { D = Some(dq); V = Some((0..n as i64).collect()); }
    black_box((probe_deque_next(), probe_deque_sum(), probe_deque_slices(), probe_vec_next(), probe_vec_sum()));
    if std::env::args().count() > 2 { println!("segments {:?}", segs); }
}
