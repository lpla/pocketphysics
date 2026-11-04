#!/usr/bin/env bash
set -euo pipefail
ROOT="$(git rev-parse --show-toplevel)"
OUT="${OUT:-$ROOT/research-artifacts/benchmarks/world-removal-native}"
REPEATS="${REPEATS:-3}"
LABEL=runtime-improved-removal
first="$ROOT/research-artifacts/build/$LABEL"
second="$ROOT/research-artifacts/build/$LABEL-independent"
BUILD_PROFILE="$LABEL" OUT="$first" "$ROOT/tools/repro/build_v06_blocksds.sh"
BUILD_PROFILE="$LABEL" OUT="$second" "$ROOT/tools/repro/build_v06_blocksds.sh"
cmp "$first/pocketphysics-v0.6-blocksds.nds" "$second/pocketphysics-v0.6-blocksds.nds"
cmp "$first/pocketphysics-v0.6-blocksds.elf" "$second/pocketphysics-v0.6-blocksds.elf"
INROM_PROTOCOL=runtime EMULATOR=melonds REPEATS="$REPEATS" DURATION="${MELONDS_REMOVAL_DURATION:-45}" OUT="$OUT" \
    "$ROOT/tools/repro/benchmark_inrom.sh" "$LABEL=$first/pocketphysics-v0.6-blocksds.nds"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/check_world_removal_native.py" "$OUT" --repeats "$REPEATS"
printf 'profile,rom_sha256,elf_sha256,independent_match\n%s,%s,%s,1\n' "$LABEL" \
    "$(shasum -a 256 "$first/pocketphysics-v0.6-blocksds.nds" | awk '{print $1}')" \
    "$(shasum -a 256 "$first/pocketphysics-v0.6-blocksds.elf" | awk '{print $1}')" > "$OUT/independent-builds.csv"
