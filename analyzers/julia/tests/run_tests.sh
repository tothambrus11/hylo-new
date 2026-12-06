#!/bin/bash
# All tests of the Julia front ends: Python unit tests, Julia probes, and a typer smoke test.
# Usage: analyzers/julia/tests/run_tests.sh   (needs the venv of requirements.txt and Julia 1.13)
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
PY=${JULIA_ANALYZER_PYTHON:-/home/user/research-work/analyzers-julia/venv/bin/python}
JULIA=${JULIA:-/home/user/research-work/toolchains/julia/bin/julia}
export JULIA_DEPOT_PATH=${JULIA_DEPOT_PATH:-/home/user/research-work/analyzers-julia/depot}
"$PY" -m unittest discover -s "$HERE" -p 'test_*.py' -v
"$JULIA" --startup-file=no "$HERE/probes.jl"
"$JULIA" --startup-file=no "$HERE/typer_smoke.jl"
