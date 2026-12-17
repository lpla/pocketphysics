#!/usr/bin/env bash
set -euo pipefail
ROOT="$(git rev-parse --show-toplevel)"
OUT="${OUT:-$ROOT/research-artifacts/benchmarks/runtime-fat}"
REPEATS="${REPEATS:-3}"
DURATION="${MELONDS_FAT_DURATION:-45}"
LABEL="${LABEL:-runtime-improved}"
IMAGE="${BENCH_IMAGE:-pocketphysics-melonds:1.1}"
CONFIG="${MELONDS_CONFIG:-$ROOT/tools/repro/emulators/melonds/melonDS.toml}"
if [[ -z "${CONTROL_ROM:-}" ]]; then
    BUILD_PROFILE=runtime-improved OUT="$ROOT/research-artifacts/build/runtime-fat" \
        "$ROOT/tools/repro/build_v06_blocksds.sh"
    CONTROL_ROM="$ROOT/research-artifacts/build/runtime-fat/pocketphysics-v0.6-blocksds.nds"
fi
OUT="$(python3 -c 'from pathlib import Path; import sys; print(Path(sys.argv[1]).resolve())' "$OUT")"
CONTROL_ROM="$(python3 -c 'from pathlib import Path; import sys; print(Path(sys.argv[1]).resolve())' "$CONTROL_ROM")"
if [[ ! -s "$CONTROL_ROM" || ! -f "$CONTROL_ROM" ]]; then
    echo "Missing or empty FAT test ROM: $CONTROL_ROM" >&2
    exit 1
fi
case "$OUT" in "$ROOT"/*) container_out="/workspace/${OUT#$ROOT/}" ;; *) exit 1 ;; esac
case "$CONTROL_ROM" in "$ROOT"/*) container_rom="/workspace/${CONTROL_ROM#$ROOT/}" ;; *) exit 1 ;; esac
mkdir -p "$OUT/logs" "$OUT/runs"
if [[ -n "${MELONDS_IMAGE_ID:-}" ]]; then
    if [[ ! "$MELONDS_IMAGE_ID" =~ ^sha256:[0-9a-f]{64}$ ]] ||
       [[ "$(docker image inspect "$MELONDS_IMAGE_ID" --format '{{.Id}}')" != "$MELONDS_IMAGE_ID" ]]; then
        echo "MELONDS_IMAGE_ID must be the full ID of an available local image" >&2
        exit 1
    fi
    IMAGE="$MELONDS_IMAGE_ID"
else
    docker build --platform linux/amd64 -q -t "$IMAGE" "$ROOT/tools/repro/emulators/melonds" > /dev/null
fi
for iteration in $(seq 1 "$REPEATS"); do
    run="$OUT/runs/$LABEL.$iteration"
    mkdir "$run"
    container_run="$container_out/runs/$LABEL.$iteration"
    python3 - "$CONFIG" "$run/seed.toml" "$container_run/card.bin" <<'PY'
from pathlib import Path
import sys
source=Path(sys.argv[1]).read_text()
old='[DLDI]\nEnable = false'
assert source.count(old)==1
new='[DLDI]\nEnable = true\nImagePath = "'+sys.argv[3]+'"\nImageSize = 1\nReadOnly = false\nFolderSync = false\nFolderPath = ""'
Path(sys.argv[2]).write_text(source.replace(old,new))
PY
    docker run --rm --platform linux/amd64 --entrypoint bash -e SDL_VIDEODRIVER=dummy \
        -e PP_BUILD_UID="$(id -u)" -e PP_BUILD_GID="$(id -g)" \
        -e FAT_RUN="$container_run" -e FAT_OUT="$container_out" -e FAT_ROM="$container_rom" \
        -e FAT_LABEL="$LABEL" -e FAT_ITERATION="$iteration" -e FAT_DURATION="$DURATION" \
        -v "$ROOT":/workspace -w /workspace "$IMAGE" \
        tools/repro/container_output_build.sh "$container_out" bash -c '
            set -euo pipefail
            source tools/repro/emulators/melonds/prepare_run.sh
            prepare_melonds_run "$FAT_RUN" "$FAT_RUN/seed.toml" /opt/melonds/usr/bin/portable
            set +e
            xvfb-run -a -- timeout --signal=INT --kill-after=10s "${FAT_DURATION}s" \
                stdbuf -oL -eL /opt/melonds/AppRun --boot always "$FAT_ROM" \
                > "$FAT_OUT/logs/$FAT_LABEL.$FAT_ITERATION.stdout.log" \
                2> "$FAT_OUT/logs/$FAT_LABEL.$FAT_ITERATION.stderr.log"
            status=$?
            set -e
            printf "%s\n" "$status" > "$FAT_RUN/exit-status.txt"
            cp "$FAT_RUN/emulator-state/melonDS.toml" "$FAT_RUN/melonDS.final.toml"
            case "$status" in 0|124) ;; *) exit 1 ;; esac
        '
done
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/analyze_runtime_fat.py" \
    "$OUT" "$CONTROL_ROM" --repeats "$REPEATS" --label "$LABEL" --graceful-shutdown
python3 - "$OUT" "$CONTROL_ROM" "$REPEATS" "$DURATION" "$IMAGE" "$CONFIG" <<'PY'
from pathlib import Path
import hashlib,json,subprocess,sys
out,rom=map(Path,sys.argv[1:3])
r=dict(schema=2,protocol='runtime-fat',git_commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
       working_tree_dirty=bool(subprocess.check_output(['git','status','--porcelain'],text=True).strip()),
       emulator='melonds',repeats=int(sys.argv[3]),duration_limit_seconds=int(sys.argv[4]),
       docker_image=sys.argv[5],docker_image_id=subprocess.check_output(['docker','image','inspect',sys.argv[5],'--format','{{.Id}}'],text=True).strip(),
       configuration_seed_sha256=hashlib.sha256(Path(sys.argv[6]).read_bytes()).hexdigest(),
       rom_sha256=hashlib.sha256(rom.read_bytes()).hexdigest(),rom_size_bytes=rom.stat().st_size,
       configuration='Independent FAT image and fully seeded DLDI configuration per repetition; no folder synchronization.',
       termination='SIGINT requests normal Qt frontend shutdown; Xvfb remains alive until the emulator exits; SIGKILL fallback after ten seconds is rejected.')
(out/'metadata.json').write_text(json.dumps(r,indent=2)+'\n')
PY
