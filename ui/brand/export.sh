#!/usr/bin/env bash
# Raster exports from the exact production SVGs. Inkscape 1.4 was used for this kit.
set -euo pipefail
cd "$(dirname "$0")"
command -v inkscape >/dev/null
node build.mjs
mkdir -p png
for name in herd-logo herd-logo-dark; do
  inkscape "$name.svg" --export-filename="png/$name.png" --export-width=1248
done
for name in herd-mark herd-mark-dark; do
  inkscape "$name.svg" --export-filename="png/$name.png" --export-width=512
done
inkscape favicon.svg --export-filename=png/favicon-32.png --export-width=32
inkscape favicon.svg --export-filename=png/apple-touch-icon.png --export-width=180
inkscape brand-board.svg --export-filename=brand-board.png --export-width=1120
