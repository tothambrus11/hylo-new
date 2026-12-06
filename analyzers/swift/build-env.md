# Swift build environment for P3 and F (pilot, fixed before the runs)

Written 2026-12-06 before the pilot runs (`pilot/run-protocol.md` §3); the scheme rule was refined once during the runs (see `pilot/runs/swift/README.md`, deviations), and every macOS unit was then re-run with the refined rule. Everything below is
generic and rule-based; no unit gets a manual fix. A unit that does not build under these rules
is a build failure, and that is the measurement (decision D-012).

## Toolchains

| Where | OS | Swift | Build tools |
|---|---|---|---|
| Linux (the shared machine, 4 cores) | Ubuntu 24.04.5 LTS, x86_64 | Swift 6.3.2 (`swift-6.3.2-RELEASE`, download.swift.org Ubuntu 24.04 tarball) at `/home/user/research-work/toolchains/swift/usr/bin` | SwiftPM of that toolchain; no system packages are installed for Swift units |
| macOS (GitHub runner image `macos-26`) | macOS 26.7.2 (25G332), arm64, 3 cores | Apple Swift 6.3.3 (swiftlang-6.3.3.1.3) from Xcode 26.6 (17F113) | `swift build`, `xcodebuild` of that Xcode; iOS, tvOS and watchOS simulator SDKs of the image |

Python 3 with `analyzers/swift/requirements.txt` (tree-sitter 0.27.0, tree-sitter-swift 0.7.4)
runs the front end on both. Versions as reported by `sw_vers`, `swift --version` and
`xcodebuild -version` on the runner (artifact `env.txt`) and by `swift --version` locally.

## Build platform (decision D-009)

`swiftfe/platform.py` scans **every** `.swift` file of the checkout for `import` declarations
(including `@testable`, `@_exported` and `import struct X.Y` forms). A unit needs an Apple platform
when any import names a framework from the fixed Apple-only list in that file (UIKit, AppKit,
Cocoa, SwiftUI, Combine, Darwin, os, CoreData, …; Foundation, Dispatch, XCTest and Testing are
not on it because the Linux toolchain ships them), or when it has an Xcode project or workspace
and no `Package.swift`. Such units get F on macOS; all others on Linux. The package manifest is not
consulted for the decision.

## Generic procedure

Common to both platforms: the checkout is copied into a scratch directory (`.git`, `.build` and
`DerivedData` left out) and built there; nothing is written into the checkout. Limits: 20 minutes
for the build, 10 minutes per module for the extraction (typed-AST dump), two parallel compile
jobs on Linux (`-j 2`), three on the runner. Submodules are not fetched.

**SwiftPM packages** (a `Package.swift` at the root):

1. Linux, and macOS when no iOS-only framework (UIKit, WatchKit, MessageUI, CarPlay, ARKit,
   SafariServices, WidgetKit) is imported: `swift build -v --build-tests` with the package's
   default configuration; dependencies resolved by SwiftPM (network used, recorded). If that
   fails, `swift build -v` without tests; success then is outcome `partial`.
2. macOS, iOS-only imports, or step 1 failed on macOS: `xcodebuild` in package mode (a
   `.xcodeproj`/`.xcworkspace` at the root of the copy is moved aside so that the package is
   built), schemes and destination as below.
3. macOS: if the package contains a nested Xcode project (example or demo app), it is built as
   well when at most 60% of the time budget is used; its failure makes the outcome `partial`.

**Xcode-project-only repositories** (macOS only): the top-most `.xcworkspace` that is not a
project's own, else the top-most `.xcodeproj` (directories `Pods`, `Carthage`, `DerivedData`,
`build` and hidden ones are skipped).

- Schemes: `xcodebuild -list -json`; ordered: the scheme named like the project or workspace,
  then schemes named like one of the project's targets (package dependencies also appear as
  schemes), then the rest; within each group library/app schemes before demo/example schemes
  before test schemes, then by name. At most three are tried; the first success that compiled a
  module of the checkout ends the attempt (a success that compiled only dependencies counts as a
  failure of that scheme). If the first scheme failed and a later one succeeded, the outcome is
  `partial`. Without shared schemes: `-alltargets` with the SDK below.
- Destination: from the scheme name (`macOS`/`OSX`/`Mac` → `generic/platform=macOS`; `tvOS` →
  tvOS Simulator; `watchOS`/`Watch` → watchOS Simulator), else from the imports (AppKit, Cocoa,
  ServiceManagement, IOKit, ScreenCaptureKit without iOS-only imports → macOS), else
  `generic/platform=iOS Simulator`.
- Settings: `CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CODE_SIGN_IDENTITY=
  COMPILER_INDEX_STORE_ENABLE=NO SWIFT_COMPILATION_MODE=singlefile`, `-skipPackagePluginValidation
  -skipMacroValidation`, derived data in the scratch directory. Swift package dependencies of the
  project are resolved by xcodebuild.

**CocoaPods and Carthage are not supported**: `pod install` and `carthage bootstrap` are not run.
A unit with a `Podfile` or `Cartfile` whose build fails is recorded as `dependency-failure` with
the build's first error.

**Extraction** (F): every `swiftc` driver invocation in the verbose log (`swift build -v`,
`builtin-SwiftDriver --` lines of xcodebuild) whose sources lie in the copy is replayed with
`-dump-ast -dump-ast-format json` (frontend mode, same module name, search paths, SDK, target,
Swift version, defines, features, plugin paths; its own module cache). See README.md.

**P3** uses no build: a byte-preserving copy with imports of unavailable modules blanked, modules
guessed from the directory layout, type-checked against the standard library and the toolchain's
core libraries (Linux for every unit).

## Outcomes

Closed list of the analyzer contract, first error kept: `ok`, `partial`, `dependency-failure`
(SwiftPM resolution failed, or CocoaPods/Carthage present and the build failed),
`toolchain-mismatch` (tools version or `SWIFT_VERSION` not supported, destination not available),
`platform-unsupported` (Apple platform needed and the run is on Linux), `build-script-failure`
(compile errors, missing build inputs, failing script phases), `timeout`, `other`.

## Amendments frozen with D-023 (repair round, 2026-12-06)

- **Platform rule** (`swiftfe/platform.py`): an import inside a branch of `#if` whose condition, or an earlier
  branch condition of the same `#if`, tests `canImport(...)`, `os(...)`, `targetEnvironment(...)` or `arch(...)`
  is platform-guarded and does not by itself send a unit to macOS; guarded imports are listed separately in the
  scan (`guarded_apple_imports`). An Xcode project without any `Package.swift` (searched below the root too)
  still means macOS.
- **Manifests below the root**: when the root has no `Package.swift`, the shallowest one below it (outside
  `.build`/checkouts) is the package F builds.
- **Limits per unit** (hard, for the whole unit): P1 and P2 together 5 minutes; P3 15 minutes including its
  syntax part (modules not started in time are skipped, outcome `timeout` or `partial`); F build 20 minutes.
- **File cap**: files above 1 MB and generated files (R-CTX-GEN as the engine decides it) are not analysed and
  are recorded with a `file` fact (`analysed: false`, `reason`).
- **Coverage at P3/F**: per file `x_typechecked`; run.json `files_typechecked`, `typed_share`, `reach`. At F a build
  that type-checked none of the unit's files is outcome `other` (`build_outcome_raw` keeps the build's own result).
