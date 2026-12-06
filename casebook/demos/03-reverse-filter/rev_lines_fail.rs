use std::io::BufRead;
fn main() { let c = std::io::Cursor::new("a\nb\n"); let _ = c.lines().rev(); }
