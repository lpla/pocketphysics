#!/usr/bin/env bash
# Build the two lookup methods into a small ARM9 diagnostic.
set -euo pipefail
ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"
OUT="${OUT:-$ROOT/research-artifacts/test/angle-probe}"
IMAGE="skylyrac/blocksds@sha256:67f6bf754734018e2f6e97b35f6a83f818a4690aa1c2abe86a07042ce9c36ce8"
PACKAGES="${BLOCKSDS_PACKAGE_CACHE:-$ROOT/research-artifacts/downloads/blocksds-packages}"
mkdir -p "$(dirname "$OUT")"
mkdir "$OUT"
OUT="$(cd "$OUT" && pwd)"
cp research/results/angle-trajectory/probe/angles.c tools/repro/emulators/melonds/{melonDS.toml,prepare_run.sh} "$OUT/"
source tools/repro/fetch_locked.sh
mkdir "$OUT/packages"
while IFS='|' read -r filename expected url mirror; do
    case "$filename" in ''|'#'*) continue ;; esac
    fetch "$url" "$PACKAGES/$filename" "$expected" "$mirror"
    cp "$PACKAGES/$filename" "$OUT/packages/"
done < tools/repro/blocksds-packages.lock

build=(docker run --rm --network none --platform linux/amd64 -v "$OUT":/probe
       -v "$ROOT/tools/repro/compat":/compat:ro -w /probe
       -v "$ROOT/tools/repro/container_output_build.sh":/return.sh:ro
       -e PP_BUILD_UID="$(id -u)" -e PP_BUILD_GID="$(id -g)")
"${build[@]}" "$IMAGE" bash /return.sh /probe bash -c '
    set -eu
    b=/opt/wonderful/thirdparty/blocksds/core
    export PATH="/opt/wonderful/toolchain/gcc-arm-none-eabi/bin:$PATH"
    wf-pacman -U --noconfirm /probe/packages/*.pkg.tar.xz
    arm-none-eabi-gcc -O3 -mthumb -mcpu=arm946e-s+nofp -DARM9 -D__NDS__ -D__BLOCKSDS__ \
        -I/compat -I"$b/libs/libnds/include" -specs="$b/sys/crts/ds_arm9.specs" angles.c \
        -L"$b/libs/libnds/lib" -Wl,--start-group -lnds9 -lc -Wl,--end-group -o angles.elf
    "$b/tools/ndstool/ndstool" -c angles.nds -7 "$b/sys/default_arm7/arm7.elf" -9 angles.elf
' > "$OUT/build.log" 2>&1
shasum -a 256 "$OUT/angles.nds"
emulator="${BENCH_IMAGE:-pocketphysics-melonds:1.1}"
if [[ -z "${BENCH_IMAGE:-}" ]]; then
    docker build --platform linux/amd64 -q -t "$emulator" tools/repro/emulators/melonds
fi
"${build[@]}" --entrypoint bash "$emulator" /return.sh /probe bash -c '
    set -eu
    source prepare_run.sh
    prepare_melonds_run /probe /probe/melonDS.toml /opt/melonds/usr/bin/portable
    xvfb-run -a -- timeout -s INT -k 8 20 /opt/melonds/AppRun --boot always /probe/angles.nds \
        >stdout.log 2>stderr.log || test "$?" = 124
    grep PPANGLEEND stdout.log
'
PYTHONPATH="$ROOT/tools/repro" python3 -B - "$OUT/stdout.log" <<'PY'
from pathlib import Path
import sys
from check_angle_trajectory import check_probe
print(check_probe(Path(sys.argv[1])))
PY
