# Build environment for the C++ semantic levels (P3, F)

Fixed on 2026-12-06 **before** the C++ pilot builds (pilot/run-protocol.md section 3, decision D-012).
Everything below is generic and rule-based; no unit gets a manual fix.

## 1. Toolchain

Ubuntu 24.04 (noble), x86-64. clang/clang++ 18.1.3 (compiler for every build, `CC=clang CXX=clang++`),
libclang 18 (`/usr/lib/llvm-18/lib/libclang.so.1`, Python bindings `libclang==18.1.1`), clang-tidy 18.1.3,
CMake 3.28.3, Ninja 1.11.1, GNU Make 4.3, Autoconf 2.71 (+ automake, libtool), Meson 1.3.2,
pkg-config 1.8.1, git 2.43.0, Conan 2.32.0 (own `CONAN_HOME` under
`/home/user/research-work/analyzers-cpp/tools/conan-home`, profile from `conan profile detect` with clang 18),
vcpkg from the frame's snapshot of the vcpkg repository (`/home/user/research-work/sampling-cpp/data/vcpkg`,
copied and bootstrapped under `/home/user/research-work/analyzers-cpp/tools/vcpkg`).

## 2. System development packages, installed once for all units

**Rule.** Take the C++ registry frames' dependents table
(`/home/user/research-work/sampling-cpp/dependents.tsv`, sha256
`aba3201bb94446128f163dd03512b3723a685d0ba68dedf94093d96dece7b4c4`, 1 773 rows: number of Conan Center and
vcpkg packages that depend on each package), merge the per-module `boost-*` entries into one `boost`, and
keep every package with **at least 19 dependents** (the count falls from 20 to a tie of nine packages at 19
and then to 18, so 19 is the natural break). Map each kept name to its Ubuntu 24.04 development package;
drop names that have no Ubuntu development package or are covered by another entry (`libiconv`: part of
glibc; `aws-c-common`: not packaged; `mozjpeg`: covered by `libjpeg-dev`; `xorg-macros`, `xproto`:
pulled in by `libx11-dev`; `nlohmann_json`/`nlohmann-json`, `eigen`/`eigen3`, `libjpeg`/`libjpeg-turbo`,
`curl`/`libcurl`, `qt`/`qtbase`/`qt5-base`, `tiff`/`libtiff`, `xz_utils`/`liblzma`, `onetbb`: one package each).
The ranking with counts is reproduced by `pilot-runs/build_env_ranking.py`.

**List (62 packages, `apt-get install --no-install-recommends`, 2026-12-06):**

| From the ranking (dependents) | Ubuntu package(s) |
|---|---|
| boost (2 631, all modules) | libboost-all-dev |
| zlib (369) | zlib1g-dev |
| openssl (271) | libssl-dev |
| qtbase, qt5-base, qt (231) | qtbase5-dev, qt6-base-dev |
| fmt (103) | libfmt-dev |
| libpng (92) | libpng-dev |
| ecm (87) | extra-cmake-modules |
| glib (82) | libglib2.0-dev |
| zstd (82) | libzstd-dev |
| nlohmann-json, nlohmann_json (111) | nlohmann-json3-dev |
| libjpeg-turbo, libjpeg, mozjpeg (135) | libjpeg-dev |
| libxml2 (63) | libxml2-dev |
| freetype (62) | libfreetype-dev |
| sqlite3 (59) | libsqlite3-dev |
| opengl (58) | libgl-dev, libglu1-mesa-dev |
| libcurl, curl (101) | libcurl4-openssl-dev |
| expat (56) | libexpat1-dev |
| eigen3, eigen (102) | libeigen3-dev |
| bzip2 (54) | libbz2-dev |
| protobuf (53) | libprotobuf-dev, protobuf-compiler |
| lz4 (50) | liblz4-dev |
| xorg, libx11 (67) | libx11-dev |
| asio (40) | libasio-dev |
| rapidjson (39) | rapidjson-dev |
| spdlog (39) | libspdlog-dev |
| qt5-tools (37) | qttools5-dev |
| libtiff, tiff (53) | libtiff-dev |
| abseil (34) | libabsl-dev |
| gmp (29) | libgmp-dev |
| hdf5 (28) | libhdf5-dev |
| libusb (28) | libusb-1.0-0-dev |
| pugixml (28) | libpugixml-dev |
| fontconfig (27) | libfontconfig-dev |
| libwebp (27) | libwebp-dev |
| libuv (26) | libuv1-dev |
| pcre2 (26) | libpcre2-dev |
| qt5-declarative, qtdeclarative (47) | qtdeclarative5-dev |
| icu (25) | libicu-dev |
| stb (24) | libstb-dev |
| vulkan-headers (24) | libvulkan-dev |
| xz_utils, liblzma (40) | liblzma-dev |
| openjpeg (23) | libopenjp2-7-dev |
| cairo (22) | libcairo2-dev |
| gflags (21) | libgflags-dev |
| glog (21) | libgoogle-glog-dev |
| mbedtls (20) | libmbedtls-dev |
| libpq (19) | libpq-dev |
| libuuid (19) | uuid-dev |
| minizip (19) | libminizip-dev |
| opencv (19) | libopencv-dev |
| snappy (19) | libsnappy-dev |
| tinyxml2 (19) | libtinyxml2-dev |
| yaml-cpp (19) | libyaml-cpp-dev |
| onetbb (19) | libtbb-dev |
| (build tools, not libraries) | meson, autoconf, automake, libtool |

Installed versions are listed in `pilot-runs/build-env-versions.tsv`. The installation added 399 packages
and upgraded 24 (security updates of systemd, openssl, ssh, sqlite, icu that the new packages required).
Not in the list, because they fall below the cut: SDL2 (12), GLEW (13), gtest (11), Catch2 (5), BLAS/LAPACK
(17), Python development files (7), ROS 2 and the Arduino core (not packages of these registries).

## 3. The F procedure per unit (in this order)

1. **Copy.** The checkout is copied (with `.git` only when `.gitmodules` exists); the checkout is never
   written. Submodules are fetched in the copy (`git submodule update --init --recursive --depth 1`) and
   recorded as network use.
2. **Registry recipe first, for units from Conan Center or vcpkg** (`frame_source` in units.csv).
   *Conan:* the newest recipe version in `conan-center-index/recipes/<name>/config.yml`; its folder is placed
   next to a copy of the pinned checkout (as the recipe's `src` folder) and
   `conan build . --version <v> --build=missing -s build_type=Release` resolves dependencies (built from
   source when Conan Center has no binary), applies the recipe's patches, and runs the recipe's `build()`;
   a compiler wrapper logs every compile command. *vcpkg:* the port's direct dependencies
   (`ports/<name>/vcpkg.json`, without vcpkg helper ports and without the unit's own sub-ports) are installed
   with vcpkg (`x64-linux`), then step 3 runs with vcpkg's toolchain file. If the recipe does not build,
   step 3 runs in the remaining time; both attempts are recorded in run.json (`registry_attempt`).
3. **The project's own build system with default options**: CMake (`-G Ninja`, `CMAKE_BUILD_TYPE=Debug`,
   compile-commands export), Meson (`meson setup` + ninja, compile database written by Meson), Autotools
   (`./configure` then `make`), plain Makefiles (`make -k`); for Make and Autotools a compiler wrapper logs
   the compile commands. If a CMake project's default build compiles no C++ unit, it is configured again
   with its own `option(...)`s named like TEST/EXAMPLE/SAMPLE/DEMO.
4. **No build system** (none of CMake, Meson, Make, Autotools at the top level, including qmake-only,
   Xcode-only, Arduino-only and ROS packages that need `colcon`): outcome `other`, no F records.

Limits: 20 minutes per unit for the build (all attempts together), 10 minutes for the compiler pass and
extraction (`--extract-budget 600`), two parallel jobs on the machine (an F task occupies both slots of the
pilot scheduler). The build tree and copy are deleted afterwards. The outcome is classified from the build
log into the contract's closed list (`cppfe/semantic.py` `classify_failure`; heuristic).

## 4. P3

P3 runs no project code and installs nothing: guessed standard and include paths (README section 1.4),
with the system packages above visible as ordinary system headers.
