// Case 10: Rust str. Instructions executed (callgrind) per operation.
use std::hint::black_box;
static mut S: String = String::new();
#[no_mangle] #[inline(never)] pub extern "C" fn probe_chars_nth() -> u32 { let s = unsafe { &*std::ptr::addr_of!(S) }; black_box(s.chars().nth(black_box(s.len() / 6)).unwrap() as u32) }
#[no_mangle] #[inline(never)] pub extern "C" fn probe_byte_slice() -> u32 { let s = unsafe { &*std::ptr::addr_of!(S) }; let mut b = black_box(s.len() / 2); while !s.is_char_boundary(b) { b += 1; } black_box(s[b..].chars().next().unwrap() as u32) }
#[no_mangle] #[inline(never)] pub extern "C" fn probe_chars_count() -> usize { let s = unsafe { &*std::ptr::addr_of!(S) }; black_box(s.chars().count()) }
#[no_mangle] #[inline(never)] pub extern "C" fn probe_len() -> usize { let s = unsafe { &*std::ptr::addr_of!(S) }; black_box(s.len()) }
fn main() {
    let n: usize = std::env::args().nth(1).unwrap().parse().unwrap();
    unsafe { S = "a\u{E9}".repeat(n / 2); }
    probe_chars_nth(); probe_byte_slice(); probe_chars_count(); probe_len();
}
