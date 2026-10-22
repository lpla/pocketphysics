#!/usr/bin/env bash
set -euo pipefail
ROOT="$(git rev-parse --show-toplevel)"
OUT="${OUT:-$ROOT/research-artifacts/benchmarks/signed-length-native}"
REPEATS="${REPEATS:-3}"
DURATION="${MELONDS_SIGNED_DURATION:-45}"
manifest="$ROOT/research-artifacts/test/signed-native-independent-builds.csv"
mkdir -p "$(dirname "$manifest")"
printf 'profile,rom_sha256,elf_sha256,independent_match\n' > "$manifest"
for profile in runtime-modern-fixed-ds-signed runtime-improved-signed runtime-improved-signed-control; do
    first="$ROOT/research-artifacts/build/$profile"
    second="$ROOT/research-artifacts/build/$profile-independent"
    BUILD_PROFILE="$profile" OUT="$first" "$ROOT/tools/repro/build_v06_blocksds.sh"
    BUILD_PROFILE="$profile" OUT="$second" "$ROOT/tools/repro/build_v06_blocksds.sh"
    cmp "$first/pocketphysics-v0.6-blocksds.nds" "$second/pocketphysics-v0.6-blocksds.nds"
    cmp "$first/pocketphysics-v0.6-blocksds.elf" "$second/pocketphysics-v0.6-blocksds.elf"
    printf '%s,%s,%s,1\n' "$profile" \
        "$(shasum -a 256 "$first/pocketphysics-v0.6-blocksds.nds" | awk '{print $1}')" \
        "$(shasum -a 256 "$first/pocketphysics-v0.6-blocksds.elf" | awk '{print $1}')" >> "$manifest"
done
INROM_PROTOCOL=runtime EMULATOR=melonds REPEATS="$REPEATS" DURATION="$DURATION" OUT="$OUT" \
    "$ROOT/tools/repro/benchmark_inrom.sh" \
    "runtime-modern-fixed-ds-signed=$ROOT/research-artifacts/build/runtime-modern-fixed-ds-signed/pocketphysics-v0.6-blocksds.nds" \
    "runtime-improved-signed=$ROOT/research-artifacts/build/runtime-improved-signed/pocketphysics-v0.6-blocksds.nds"
cp "$manifest" "$OUT/independent-builds.csv"
set +e
INROM_PROTOCOL=runtime EMULATOR=melonds REPEATS=1 DURATION="$DURATION" OUT="$OUT/legacy-negative-control" \
    "$ROOT/tools/repro/benchmark_inrom.sh" \
    "runtime-improved-signed-control=$ROOT/research-artifacts/build/runtime-improved-signed-control/pocketphysics-v0.6-blocksds.nds" \
    > "$OUT/legacy-negative-control.driver.log" 2>&1
status="$?"
set -e
if [[ "$status" != 1 ]]; then
    echo "Expected signed legacy-control rejection, got $status" >&2
    exit 1
fi
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/check_signed_length_native.py" "$OUT" --repeats "$REPEATS"
