# The compiler on WebAssembly

This directory builds `@hylo-lang/hylo-wasm`, an npm package that compiles and runs Hylo programs in
a browser or in Node:

```js
import { load, run } from "@hylo-lang/hylo-wasm";

const compiler = await load();
const { diagnostics, artifacts, executable } = await compiler.compile({
  files: { "main.hylo": "public fun main() -> Int32 { 42 }" },
  emit: ["ir", "llvm", "assembly", "executable"],
});
const { exitCode } = await run(executable);
```

`js/src/types.ts` documents requests and results. Compiling and running block the thread, so pages
should do both in a worker, which they can also terminate if a program doesn't.

## Building

You need Linux on x86-64, Node 24, and Swift 6.3.2 with its [WebAssembly SDK][sdk].

```sh
Sources/WASM/build.sh
cd Sources/WASM/js && npm run check && npm test
```

Other versions of Swift don't work: the compiler links a prebuilt LLVM from
[llvm-build][llvm-build], which has to be compiled against the same libc++ as the Swift runtime.

## How it works

`hylo-wasm.wasm` contains the front end, the back end, LLVM and lld. It exports one function,
`compile`, which reads a request from `/tmp/request.json` and writes the response and the executable
next to it. These files are in memory: [browser_wasi_shim][shim] implements the system calls.

`build.sh` uses the compiler it has just built to compile the standard library, and the package
contains the result. The first request loads it, which takes about a second. Later ones start from a
copy of the loaded program and take about 50 ms. If the compiler crashes, `js/src/compiler.ts`
replaces the instance.

## Pitfalls

- `Int` has 32 bits here, unlike on any other host we support. Compute sizes and constants of the
  target in `Int64` or `BigInt`.
- Only FoundationEssentials is available. The rest of Foundation would add 34 MB of ICU data, so
  `foundation-essentials.toolset.json` turns any use of it into a link error.

[sdk]: https://www.swift.org/install/linux/
[llvm-build]: https://github.com/hylo-lang/llvm-build
[shim]: https://github.com/bjorn3/browser_wasi_shim
