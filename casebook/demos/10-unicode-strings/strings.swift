// Case 10: Swift String. Instructions executed (callgrind) per operation, for n characters.
// Each probe is a non-inlined function; callgrind counts instructions inside it (name pattern).
import Glibc
var s = ""
var sink = 0
@inline(never) func probeCharOffset() { let i = s.index(s.startIndex, offsetBy: s.utf8.count / 4); sink &+= Int(s[i].unicodeScalars.first!.value) }
@inline(never) func probeUTF8Offset() { let u = s.utf8; let i = u.index(u.startIndex, offsetBy: u.count / 2); sink &+= Int(u[i]) }
@inline(never) func probeUTF16First() { let u = s.utf16; let i = u.index(u.startIndex, offsetBy: u.count / 2); sink &+= Int(u[i]) }
@inline(never) func probeUTF16Second() { let u = s.utf16; let i = u.index(u.startIndex, offsetBy: u.count / 2 + 1); sink &+= Int(u[i]) }
@inline(never) func probeCount() { sink &+= s.count }
@inline(never) func probeUTF8Count() { sink &+= s.utf8.count }

@main struct Main { static func main() {
  let n = Int(CommandLine.arguments[1])!
  // 'é' as one precomposed scalar (2 UTF-8 bytes) alternating with ASCII 'a'
  s = String(repeating: "a\u{E9}", count: n / 2)
  s.reserveCapacity(s.utf8.count + 1)       // force native storage
  probeCharOffset(); probeUTF8Offset(); probeUTF16First(); probeUTF16Second(); probeCount(); probeUTF8Count()
  print(sink == 42 ? "" : "", terminator: "")
}}
