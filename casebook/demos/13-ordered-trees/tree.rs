// Case 13: BTreeMap/BTreeSet. Iteration, nth (count jump), range (key jump), len.
use std::collections::BTreeSet;
use std::hint::black_box;
static mut S: Option<BTreeSet<u64>> = None;
fn s() -> &'static BTreeSet<u64> { unsafe { (*std::ptr::addr_of!(S)).as_ref().unwrap() } }
#[no_mangle] #[inline(never)] pub extern "C" fn probe_traverse() -> u64 { s().iter().sum() }
#[no_mangle] #[inline(never)] pub extern "C" fn probe_nth_half() -> u64 { *s().iter().nth(black_box(s().len() / 2)).unwrap() }
#[no_mangle] #[inline(never)] pub extern "C" fn probe_range_half() -> u64 { *s().range(black_box(s().len() as u64 / 2)..).next().unwrap() }
#[no_mangle] #[inline(never)] pub extern "C" fn probe_len() -> usize { black_box(s().len()) }
fn main() {
    let n: u64 = std::env::args().nth(1).unwrap().parse().unwrap();
    unsafe { S = Some((0..n).collect()); }
    black_box((probe_traverse(), probe_nth_half(), probe_range_half(), probe_len()));
}
