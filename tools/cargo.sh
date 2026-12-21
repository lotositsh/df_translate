#!/bin/sh
# Runs the project-local Rust toolchain: tools/cargo.sh test | build --release
root="$(cd "$(dirname "$0")/.." && pwd -W 2>/dev/null || pwd)"
export RUSTUP_HOME="$root/.toolchain/rustup" CARGO_HOME="$root/.toolchain/cargo"
cd "$(dirname "$0")/../hook" && exec "$CARGO_HOME/bin/cargo.exe" "$@"
