#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
npm run verify:foundation
npm run verify:factory
npm run verify:product
npm run verify:architecture
npm run verify:specs
npm run verify:secrets
./run/check_node_observer.sh
npm run verify:runtime
