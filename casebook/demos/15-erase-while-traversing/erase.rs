// Case 15: Rust. The borrow checker forbids structural change during iteration; retain and
// extract_if do it in one pass. Instructions (callgrind) for remove(i)-in-a-loop versus retain.
use std::hint::black_box;
#[no_mangle] #[inline(never)] pub extern "C" fn probe_remove_loop(n: usize) -> usize { let mut v: Vec<u64> = (0..n as u64).collect(); let mut i = 0; while i < v.len() { if v[i] % 2 == 0 { v.remove(i); } else { i += 1; } } black_box(v.len()) }
#[no_mangle] #[inline(never)] pub extern "C" fn probe_retain(n: usize) -> usize { let mut v: Vec<u64> = (0..n as u64).collect(); v.retain(|x| x % 2 != 0); black_box(v.len()) }
fn main() {
    let a: Vec<String> = std::env::args().collect();
    let n: usize = a[1].parse().unwrap();
    if a[2] == "loop" { probe_remove_loop(n); } else { probe_retain(n); }
}
