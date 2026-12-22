#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET="${1:-all}"

if [[ "$TARGET" == "pio" ]]; then
    echo "=== Running PlatformIO ESP32-S3 Build ==="
    if command -v python3 >/dev/null 2>&1 && python3 -m platformio --version >/dev/null 2>&1; then
        python3 -m platformio run -d "$ROOT"
    elif command -v python >/dev/null 2>&1 && python -m platformio --version >/dev/null 2>&1; then
        python -m platformio run -d "$ROOT"
    else
        pio run -d "$ROOT"
    fi
    exit $?
fi

CXX_BIN="${CXX:-g++}"
if ! command -v "$CXX_BIN" >/dev/null 2>&1; then
    echo "ERROR: C++ compiler '$CXX_BIN' not found." >&2
    exit 2
fi

BUILD_TMP="$(mktemp -d)"
trap 'rm -rf "$BUILD_TMP"' EXIT

"$CXX_BIN" -std=c++17 -O2 -Wall -Wextra -Werror -Wno-missing-field-initializers \
    -I"$ROOT/include" \
    "$ROOT/tests_host/test_core_suite.cpp" \
    -o "$BUILD_TMP/test_core_suite"

"$BUILD_TMP/test_core_suite" "$TARGET"
