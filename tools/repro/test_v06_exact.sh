#!/usr/bin/env bash
set -euo pipefail

ROOT="$(git rev-parse --show-toplevel)"
BASE="${OUT:-$ROOT/research-artifacts/test/v06-exact}"

OUT="$BASE/first" "$ROOT/tools/repro/build_v06_exact.sh"
OUT="$BASE/second" "$ROOT/tools/repro/build_v06_exact.sh"

cmp "$BASE/first/pocketphysics.arm9" "$BASE/second/pocketphysics.arm9"
cmp "$BASE/first/pocketphysics.arm7" "$BASE/second/pocketphysics.arm7"
cmp "$BASE/first/pocketphysics.nds" "$BASE/second/pocketphysics.nds"

cmp "$BASE/first/pocketphysics.base.arm9" "$BASE/second/pocketphysics.base.arm9"
cmp "$BASE/first/pocketphysics.base.arm9.elf" "$BASE/second/pocketphysics.base.arm9.elf"
cmp "$BASE/first/pocketphysics.arm7.elf" "$BASE/second/pocketphysics.arm7.elf"

for role in first second; do
    python3 -B "$ROOT/tools/repro/verify_recovered_objects.py" \
        "$ROOT/research/results/deflate-study/assembly-identity.json" "$BASE/$role/build/zlib"
    PYTHONPYCACHEPREFIX="$BASE/pycache" python3 "$ROOT/tools/repro/audit_executable_provenance.py" \
        "$BASE/$role" "$BASE/$role/executable-provenance.json"
done
cmp "$BASE/first/executable-provenance.json" "$BASE/second/executable-provenance.json"

echo "Two clean source builds are byte-identical to each other and the public v0.6 ROM."
