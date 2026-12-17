#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

# Keep local and hosted evidence on the toolchain selected for this experiment.
cargo --version | awk '$1 == "cargo" && $2 == "1.91.1" { found=1 } END { exit !found }'
rustc --version | awk '$1 == "rustc" && $2 == "1.91.1" { found=1 } END { exit !found }'
manifest=run/prototypes/node-observer/Cargo.toml
cargo test --locked --manifest-path "$manifest"
cargo build --release --locked --manifest-path "$manifest"
