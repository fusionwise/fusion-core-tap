#!/usr/bin/env bash
set -euo pipefail
: "${OHOS_NDK_HOME:?Set OHOS_NDK_HOME to the native SDK directory}"
manifest=${1:?Provide the Cargo.toml of a trusted, pinned source checkout}
clang="$OHOS_NDK_HOME/llvm/bin/aarch64-unknown-linux-ohos-clang"
[[ -x "$clang" ]] || { printf 'Missing OHOS linker: %s\n' "$clang" >&2; exit 1; }
export CARGO_TARGET_AARCH64_UNKNOWN_LINUX_OHOS_LINKER="$clang"
printf 'Building OHOS target from %s\n' "$manifest" >&2
cargo build --manifest-path "$manifest" --locked --release --target aarch64-unknown-linux-ohos
