#!/usr/bin/env bash
# Fetch the pinned third-party code the demonstrations use (outside the repository).
set -euo pipefail
W=${CASEBOOK_WORK:-/home/user/research-work/casebook}; D=${CASEBOOK_DEPS:-$W/deps}; mkdir -p "$D"
clone_at() { # dir url commit
  [ -d "$D/$1" ] || git clone -q "$2" "$D/$1"; git -C "$D/$1" checkout -q "$3"; echo "$1 $(git -C "$D/$1" rev-parse HEAD)"; }
clone_at flux-v0.4.0      https://github.com/tcbrindle/flux        43c09af5cc2e89e32b98ddc3507247f593ec2642  # tag v0.4.0
clone_at range-v3         https://github.com/ericniebler/range-v3  5ba39112d2eafbb3c851a16a537f29b445022998
clone_at swift-algorithms https://github.com/apple/swift-algorithms 8fdd7fe21dc07a4538d6b3b7c873f497ab4d60fe
clone_at rs-stl           https://github.com/RishabhRD/rs-stl       3ae8e0f7c689bcfe855634a6b5adb5548026a621
clone_at swift-collections https://github.com/apple/swift-collections 1fafba0208bc3daf47ecd707fc41d2f40c4337e7
# Julia packages: DataStructures 0.19.7 into a private depot and environment.
export JULIA_DEPOT_PATH=${JULIA_DEPOT_PATH:-$W/julia-depot}
${JULIA:-/home/user/research-work/toolchains/julia/bin/julia} -e "using Pkg; Pkg.activate(\"$W/julia-env\"); Pkg.add(name=\"DataStructures\", version=\"0.19.7\")"
# Rust crates (itertools 0.14) are fetched by cargo from crates.io when a demo needs them.
