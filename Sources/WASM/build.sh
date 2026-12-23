#!/usr/bin/env bash
# Builds the npm package in `js/`. See README.md.
set -euo pipefail
cd "$(dirname "$0")/../.."

# The LLVM package is built with this version of Swift, which has to match.
SDK=swift-6.3.2-RELEASE_wasm
LLVM=llvm-23.1.0-wasm32-unknown-wasip1-swift6.3.2-MinSizeRel
LLVM_URL=https://github.com/hylo-lang/llvm-build/releases/download/llvm-23.1.0-1/$LLVM.tar.zst
LLVM_SHA256=b4e015b6bed6f8fbdfd27260c50a1ec0898a8a38129c246b76368dd71993a1fc
BINARYEN=binaryen-version_132
BINARYEN_URL=https://github.com/WebAssembly/binaryen/releases/download/version_132/$BINARYEN-x86_64-linux.tar.gz
BINARYEN_SHA256=195ddc94f9bc89f45abdabb0b9eea86023d727ba90eac8b35b80f2544fc30572

DEPENDENCIES=$PWD/.build/wasm-dependencies
LIB=$PWD/Sources/WASM/js/lib
mkdir -p "$DEPENDENCIES" "$LIB"

# Unpacks the archive at $2, whose SHA-256 is $3 and which contains a directory $1.
fetch() {
  [[ -d $DEPENDENCIES/$1 ]] && return
  curl -fsSL --retry 3 -o "$DEPENDENCIES/archive" "$2"
  echo "$3  $DEPENDENCIES/archive" | sha256sum -c -
  tar -xf "$DEPENDENCIES/archive" -C "$DEPENDENCIES"
}
fetch "$LLVM" "$LLVM_URL" "$LLVM_SHA256"
fetch "$BINARYEN" "$BINARYEN_URL" "$BINARYEN_SHA256"

# The compiler.
export HYLO_WASM_LLVM=$DEPENDENCIES/$LLVM
export PKG_CONFIG_PATH=$HYLO_WASM_LLVM/pkgconfig
FLAGS=(--build-system native -c release --swift-sdk "$SDK"
  --toolset foundation-essentials.toolset.json
  -Xswiftc -Osize -Xswiftc -gnone -Xcxx -fno-exceptions)
swift build "${FLAGS[@]}" --product hylo-wasm
swift build "${FLAGS[@]}" --target StandardLibrary
BIN=$(swift build "${FLAGS[@]}" --show-bin-path)
"$DEPENDENCIES/$BINARYEN/bin/wasm-opt" -Oz --strip-debug --strip-producers --enable-bulk-memory \
  --enable-sign-ext --enable-mutable-globals --enable-nontrapping-float-to-int \
  "$BIN/hylo-wasm.wasm" -o "$LIB/hylo-wasm.wasm"

# The C library and the shims that the Hylo standard library calls.
CONFIGURATION=$(swift sdk configure --show-configuration "$SDK" wasm32-unknown-wasip1)
SYSROOT=$(sed -n 's/^sdkRootPath: //p' <<<"$CONFIGURATION")
RESOURCES=$(sed -n 's/^swiftStaticResourcesPath: //p' <<<"$CONFIGURATION")/clang
STDLIB=$(echo "$BIN"/*_StandardLibrary.resources)
clang --target=wasm32-unknown-wasip1 --sysroot="$SYSROOT" -resource-dir "$RESOURCES" -Os \
  -c "$STDLIB/Sources/shims.c" -o "$LIB/shims.o"
cp "$SYSROOT/lib/wasm32-wasip1/"{crt1-command.o,libc.a} \
  "$RESOURCES/lib/wasip1/libclang_rt.builtins-wasm32.a" "$LIB"

# The Hylo standard library, compiled by the compiler that was just built, and the JavaScript.
cd Sources/WASM/js
npm ci --no-audit --no-fund
node build-stdlib.ts "$STDLIB"
npm run build
ls -l "$LIB"
