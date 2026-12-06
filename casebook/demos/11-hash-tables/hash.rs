// Case 11: Rust HashMap (hashbrown). Cost of iter().next() after mass removal (capacity kept).
use std::collections::HashMap;
use std::hint::black_box;
static mut M: Option<HashMap<u64, u64>> = None;
#[no_mangle] #[inline(never)] pub extern "C" fn probe_first() -> u64 { let m = unsafe { (*std::ptr::addr_of!(M)).as_ref().unwrap() }; black_box(*m.iter().next().unwrap().0) }
#[no_mangle] #[inline(never)] pub extern "C" fn probe_iterate() -> u64 { let m = unsafe { (*std::ptr::addr_of!(M)).as_ref().unwrap() }; black_box(m.keys().sum()) }
fn main() {
    let n: u64 = std::env::args().nth(1).unwrap().parse().unwrap();
    let mut m = HashMap::new();
    for i in 0..n { m.insert(i * 7919, i); }
    for i in 0..n - 1 { m.remove(&(i * 7919)); }
    let cap = m.capacity();
    unsafe { M = Some(m); }
    probe_first(); probe_iterate();
    println!("capacity={cap}");
}
