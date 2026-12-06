// Case 11: Rust HashMap (hashbrown). Cost of iter().next() after mass removal (capacity kept).
use std::collections::HashMap;
use std::collections::hash_map::DefaultHasher;
use std::hash::BuildHasherDefault;
type H = BuildHasherDefault<DefaultHasher>;   // fixed keys: deterministic layout
use std::hint::black_box;
static mut M: Option<HashMap<u64, u64, H>> = None;
#[no_mangle] #[inline(never)] pub extern "C" fn probe_first() -> u64 { let m = unsafe { (*std::ptr::addr_of!(M)).as_ref().unwrap() }; black_box(*m.iter().next().unwrap().0) }
#[no_mangle] #[inline(never)] pub extern "C" fn probe_iterate() -> u64 { let m = unsafe { (*std::ptr::addr_of!(M)).as_ref().unwrap() }; black_box(m.keys().sum()) }
fn main() {
    let n: u64 = std::env::args().nth(1).unwrap().parse().unwrap();
    let mut m: HashMap<u64, u64, H> = HashMap::default();
    for i in 0..n { m.insert(i * 7919, i); }
    // keep the key that comes last in iteration order, so the scan for the first element crosses the table
    let keep = *m.keys().last().unwrap();
    let all: Vec<u64> = m.keys().copied().collect();
    for k in all { if k != keep { m.remove(&k); } }
    let cap = m.capacity();
    unsafe { M = Some(m); }
    probe_first(); probe_iterate();
    println!("capacity={cap}");
}
