use std::cell::Cell;
fn main() {
    let f = Cell::new(0u64);
    println!("transformation calls, full traversal, half pass");
    for n in [1000, 10000, 100000] {
        let v: Vec<i64> = (0..n).collect(); let mut s = 0;
        f.set(0); for x in v.iter().map(|x| { f.set(f.get() + 1); x * x }).filter(|x| x % 2 == 0) { s += x; } let a = f.get();
        f.set(0); for x in v.iter().map(|x| { f.set(f.get() + 1); x * x }).filter(|x| x % 2 == 0).rev() { s += x; }
        println!("   N={n}: for loop={a}; reversed={}  [{s}]", f.get());
    }
}
