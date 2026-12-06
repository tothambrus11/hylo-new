// Case 17: Rust collect uses size_hint (and the internal TrustedLen) to reserve.
use std::alloc::{GlobalAlloc, Layout, System};
use std::sync::atomic::{AtomicU64, Ordering::Relaxed};
struct Counting; static ALLOCS: AtomicU64 = AtomicU64::new(0);
unsafe impl GlobalAlloc for Counting {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 { ALLOCS.fetch_add(1, Relaxed); unsafe { System.alloc(l) } }
    unsafe fn dealloc(&self, p: *mut u8, l: Layout) { unsafe { System.dealloc(p, l) } }
    unsafe fn realloc(&self, p: *mut u8, l: Layout, n: usize) -> *mut u8 { ALLOCS.fetch_add(1, Relaxed); unsafe { System.realloc(p, l, n) } }
}
#[global_allocator] static A: Counting = Counting;
fn count<T>(f: impl FnOnce() -> T) -> u64 { let b = ALLOCS.load(Relaxed); let r = f(); let a = ALLOCS.load(Relaxed) - b; drop(r); a }
fn main() {
    println!("allocations (alloc + realloc) to collect N elements into a Vec");
    println!("   N        map (exact)  filter (half)  chain(map,map)  from_fn (no hint)");
    for n in [1000i64, 10000, 100000] {
        let v: Vec<i64> = (0..n).collect();
        let a = count(|| v.iter().map(|x| x + 1).collect::<Vec<_>>());
        let b = count(|| v.iter().filter(|x| *x % 2 == 0).collect::<Vec<_>>());
        let c = count(|| v.iter().map(|x| x + 1).chain(v.iter().map(|x| x + 2)).collect::<Vec<_>>());
        let mut i = 0; let d = count(|| std::iter::from_fn(|| { i += 1; if i <= n { Some(i) } else { None } }).collect::<Vec<_>>());
        println!("   {:<8} {:<12} {:<14} {:<15} {}", n, a, b, c, d);
    }
}
