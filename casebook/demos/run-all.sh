#!/usr/bin/env bash
# Runs every casebook demonstration; each writes NN-name/output.txt.
# Prerequisites: common/fetch-deps.sh has been run once; valgrind installed.
set -uo pipefail
cd "$(dirname "$0")"
for d in [0-9][0-9]-*/; do
  echo "=== $d"; ( "./$d/run.sh" > /dev/null 2>&1 ) || echo "    run.sh exited with status $?"
done
