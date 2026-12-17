#!/usr/bin/env bash
set -euo pipefail
umask 077
repo_root="$(cd "$(dirname "$0")/../../.." && pwd)"
artifacts="$(mktemp -d /tmp/herd-observer-benchmark.XXXXXX)"
mkdir -p "$artifacts/toolchain" "$artifacts/downloads" "$artifacts/rust" "$artifacts/dotnet-fdd" "$artifacts/dotnet-scd"
fetch_install() {
  local name="$1" hash="$2"
  local archive="$artifacts/downloads/$name" component="$artifacts/toolchain/${name%.tar.xz}"
  curl -fsSLo "$archive" "https://static.rust-lang.org/dist/2025-11-10/$name"
  echo "$hash  $archive" | sha256sum -c -
  tar -xf "$archive" -C "$artifacts/toolchain"
  "$component/install.sh" --prefix="$artifacts/prefix" --disable-ldconfig
}
fetch_install rustc-1.91.1-x86_64-unknown-linux-gnu.tar.xz 4b4c596fc5268435c310a79c2e231a5a3567572c930ac0740ef9e147e83baf4e
fetch_install rust-std-1.91.1-x86_64-unknown-linux-gnu.tar.xz 2023ed689529516d7bd5533738ca6d205b2561f8d51947dabeeb39dd51a024c9
"$artifacts/prefix/bin/rustc" --version
"$artifacts/prefix/bin/rustc" --edition=2021 -C opt-level=3 -C lto=thin -C strip=symbols "$repo_root/run/benchmarks/node-observer/main.rs" -o "$artifacts/rust/observer"
dotnet publish "$repo_root/run/benchmarks/node-observer/dotnet/Observer.csproj" -c Release -o "$artifacts/dotnet-fdd" -p:UseAppHost=false
dotnet publish "$repo_root/run/benchmarks/node-observer/dotnet/Observer.csproj" -c Release -o "$artifacts/dotnet-scd" -r linux-x64 --self-contained true
printf 'ARTIFACT_ROOT=%s\n' "$artifacts"
