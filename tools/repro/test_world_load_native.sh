#!/usr/bin/env bash
set -euo pipefail
ROOT="$(git rev-parse --show-toplevel)"
OUT="${OUT:-$ROOT/research-artifacts/benchmarks/world-load-native}"
REPEATS="${REPEATS:-3}"
LABEL=runtime-improved-world-load
first="$ROOT/research-artifacts/build/$LABEL"
second="$ROOT/research-artifacts/build/$LABEL-independent"
BUILD_PROFILE="$LABEL" OUT="$first" "$ROOT/tools/repro/build_v06_blocksds.sh"
BUILD_PROFILE="$LABEL" OUT="$second" "$ROOT/tools/repro/build_v06_blocksds.sh"
cmp "$first/pocketphysics-v0.6-blocksds.nds" "$second/pocketphysics-v0.6-blocksds.nds"
cmp "$first/pocketphysics-v0.6-blocksds.elf" "$second/pocketphysics-v0.6-blocksds.elf"
MELONDS_FAT_DURATION="${MELONDS_NATIVE_LOAD_DURATION:-90}" \
LABEL="$LABEL" REPEATS="$REPEATS" CONTROL_ROM="$first/pocketphysics-v0.6-blocksds.nds" OUT="$OUT" \
    "$ROOT/tools/repro/test_runtime_fat.sh"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/check_world_load_native.py" \
    "$OUT" --label "$LABEL" --repeats "$REPEATS" --require-polygon-guard --require-gravity-roundtrip
printf 'profile,rom_sha256,elf_sha256,independent_match\n%s,%s,%s,1\n' "$LABEL" \
    "$(shasum -a 256 "$first/pocketphysics-v0.6-blocksds.nds" | awk '{print $1}')" \
    "$(shasum -a 256 "$first/pocketphysics-v0.6-blocksds.elf" | awk '{print $1}')" > "$OUT/independent-builds.csv"
