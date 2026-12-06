// Case 03: Rust. rev() needs only DoubleEndedIterator (no multipass); Filter::next_back is rfind.
use std::cell::Cell;
use std::fs::File;
use std::io::{Read, Seek, SeekFrom, Write};

/// Lines of a seekable file, consumable from both ends; single pass (not Clone). Counts bytes read.
struct Lines { f: File, front: u64, back: u64, read: u64 }
impl Lines {
    fn open(p: &str) -> Lines { let mut f = File::open(p).unwrap(); let n = f.seek(SeekFrom::End(0)).unwrap(); Lines { f, front: 0, back: n, read: 0 } }
    fn chunk(&mut self, at: u64, len: u64) -> Vec<u8> { let mut b = vec![0; len as usize]; self.f.seek(SeekFrom::Start(at)).unwrap(); self.f.read_exact(&mut b).unwrap(); self.read += len; b }
}
impl Iterator for Lines {
    type Item = String;
    fn next(&mut self) -> Option<String> {
        if self.front >= self.back { return None; }
        let mut line = Vec::new();
        while self.front < self.back {
            let len = (self.back - self.front).min(256); let b = self.chunk(self.front, len);
            if let Some(i) = b.iter().position(|&c| c == b'\n') { line.extend_from_slice(&b[..i]); self.front += i as u64 + 1; return Some(String::from_utf8(line).unwrap()); }
            line.extend_from_slice(&b); self.front += len;
        }
        Some(String::from_utf8(line).unwrap())
    }
}
impl DoubleEndedIterator for Lines {
    fn next_back(&mut self) -> Option<String> {
        if self.front >= self.back { return None; }
        let mut end = self.back; // skip the newline that terminates the last line
        if self.chunk(end - 1, 1)[0] == b'\n' { end -= 1; }
        let mut start = end;
        loop {
            if start == self.front { break; }
            let len = (start - self.front).min(256); let b = self.chunk(start - len, len);
            if let Some(i) = b.iter().rposition(|&c| c == b'\n') { start = start - len + i as u64 + 1; break; }
            start -= len;
        }
        let s = String::from_utf8(self.chunk(start, end - start)).unwrap();
        self.back = start; // just after the newline that ends the previous line
        Some(s)
    }
}

fn main() {
    let calls = Cell::new(0u64);
    let sel = |x: &&i32| { calls.set(calls.get() + 1); **x % 10 == 0 };
    println!("A. full traversal, 1 in 10 passes: predicate calls forward / reversed");
    for n in [1000, 10000, 100000] {
        let v: Vec<i32> = (1..=n).collect(); let mut s = 0;
        calls.set(0); for x in v.iter().filter(sel) { s += x; } let a = calls.get();
        calls.set(0); for x in v.iter().filter(sel).rev() { s += x; }
        println!("   N={n}: fwd={a} rev={}  [{s}]", calls.get());
    }
    println!("B. last line containing 'needle' in a file of L lines, via a single-pass double-ended iterator");
    for l in [1000, 10000, 100000] {
        let p = std::env::temp_dir().join(format!("cb03_{l}.txt")); let p = p.to_str().unwrap().to_string();
        { let mut f = File::create(&p).unwrap(); for i in 0..l { writeln!(f, "line {i}{}", if i == l - 3 { " needle" } else { "" }).unwrap(); } }
        let size = std::fs::metadata(&p).unwrap().len();
        let mut it = Lines::open(&p);
        let hit = it.by_ref().rev().find(|s| s.contains("needle")).unwrap();
        println!("   L={l}: file {size} bytes, read {} bytes, found {:?}", it.read, hit);
        let all: Vec<String> = Lines::open(&p).collect(); let allr: Vec<String> = Lines::open(&p).rev().collect();
        assert_eq!(all.len(), l); assert!(all.iter().eq(allr.iter().rev()));
        std::fs::remove_file(&p).unwrap();
    }
}
