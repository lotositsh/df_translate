#!/bin/sh
# Translates each line of a file offline with the data/ files (the test probe), prints OK/MISS per line.
# Usage: sh tools/probe.sh <file> [why]   (why: also the rows that translated each line)
f="$(cd "$(dirname "$1")" && pwd -W 2>/dev/null || pwd)/$(basename "$1")"
[ "$2" = why ] && export PROBE_WHY=1
PROBE="$f" CARGO_TARGET_DIR="$(cd "$(dirname "$0")/.." && pwd -W)/hook/target_lead" \
  sh "$(dirname "$0")/cargo.sh" test --release probe -- --nocapture 2>/dev/null | grep -E "^(OK|MISS|WHY)"
