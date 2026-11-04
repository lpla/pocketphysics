#!/usr/bin/env bash
set -euo pipefail

ROOT="$(git rev-parse --show-toplevel)"
PROFILE="${BUILD_PROFILE:-repro}"
if [ -z "${OUT:-}" ]; then
    case "$PROFILE" in
        repro) OUT="$ROOT/research-artifacts/build/v06-blocksds" ;;
        *) OUT="$ROOT/research-artifacts/build/$PROFILE" ;;
    esac
fi
DOWNLOADS="${DOWNLOADS:-$ROOT/research-artifacts/downloads}"
DEPS_CACHE="${DEPS_CACHE:-$ROOT/research-artifacts/deps}"
CONVEX_CACHE="$DEPS_CACHE/convex-decomposition-original"
PACKAGE_CACHE="${BLOCKSDS_PACKAGE_CACHE:-$DOWNLOADS/blocksds-packages}"
PACKAGE_LOCK="$ROOT/tools/repro/blocksds-packages.lock"
IMAGE="${BLOCKSDS_IMAGE:-skylyrac/blocksds@sha256:67f6bf754734018e2f6e97b35f6a83f818a4690aa1c2abe86a07042ce9c36ce8}"

source "$ROOT/tools/repro/fetch_locked.sh"

rm -rf "$OUT"
mkdir -p "$OUT" "$DOWNLOADS" "$DEPS_CACHE" "$CONVEX_CACHE" "$PACKAGE_CACHE"
export PYTHONPYCACHEPREFIX="$OUT/pycache"

SRC="$OUT/src"
DEPS="$OUT/deps"
mkdir -p "$SRC" "$DEPS"

echo "Extracting Pocket Physics v0.6 source from git commit e9b621e"
git -C "$ROOT" archive e9b621e | tar -x -C "$SRC"

echo "Backfilling v0.6 source files that were present in later source-tree repair commit 3e538e0"
git -C "$ROOT" show 3e538e0:arm9/source/PPBoundaryListener.h > "$SRC/arm9/source/PPBoundaryListener.h"
git -C "$ROOT" show 3e538e0:arm9/source/PPBoundaryListener.cpp > "$SRC/arm9/source/PPBoundaryListener.cpp"
for icon in icon_back icon_delete_file icon_load icon_move icon_save; do
    git -C "$ROOT" show "3e538e0:arm9/data/${icon}.raw" > "$SRC/arm9/data/${icon}.raw"
done

case "$PROFILE" in
    bench-*)
        echo "Adding in-ROM benchmark source for profile: $PROFILE"
        cp "$ROOT/tools/repro/benchmark_source/pp_benchmark."* "$SRC/arm9/source/"
        cp "$ROOT/tools/repro/benchmark_source/pp_polygon_validation.h" "$SRC/arm9/source/"
        ;;
    runtime-*)
        cp "$ROOT/tools/repro/runtime_source/pp_runtime_replay."* "$SRC/arm9/source/"
        cp "$ROOT/tools/repro/runtime_source/pp_runtime_script.h" "$SRC/arm9/source/"
        cp "$ROOT/tools/repro/runtime_source/pp_runtime_math_cases.h" "$SRC/arm9/source/"
        cp "$ROOT/tools/repro/runtime_source/pp_world_load_validation.h" "$SRC/arm9/source/"
        cp "$ROOT/tools/repro/runtime_source/pp_world_removal_validation.h" "$SRC/arm9/source/"
        cp "$ROOT/tools/repro/benchmark_source/pp_length_validation.h" "$SRC/arm9/source/"
        cp "$ROOT/tools/repro/benchmark_source/pp_signed_length_validation.h" "$SRC/arm9/source/"
        cp "$ROOT/tools/repro/benchmark_source/pp_polygon_validation.h" "$SRC/arm9/source/"
        ;;
esac

echo "Fetching pinned third-party source archives"
fetch \
    "https://snapshot.debian.org/file/868397d39d1a842b252454ba44c475cd2eb14d49" \
    "$DEPS_CACHE/box2d_2.0.1+dfsg1.orig.tar.gz" \
    "ff35fa514b6a7bcdfd1d83c499d57cdd4dfec7adb1b42aeaeb8dbedfb069fdb0"

fetch \
    "https://snapshot.debian.org/file/cba3f50dd657cb1434674a03b21394df9913d764" \
    "$DEPS_CACHE/tinyxml_2.6.2.orig.tar.gz" \
    "15bdfdcec58a7da30adc87ac2b078e4417dbe5392f3afb719f9ba6d062645593"

rm -rf "$DEPS/box2d-2.0.1" "$DEPS/tinyxml-2.6.2"
mkdir -p "$DEPS/convex-decomposition-original"
tar -xzf "$DEPS_CACHE/box2d_2.0.1+dfsg1.orig.tar.gz" -C "$DEPS"
mv "$DEPS/Box2D" "$DEPS/box2d-2.0.1"
tar -xzf "$DEPS_CACHE/tinyxml_2.6.2.orig.tar.gz" -C "$DEPS"
mv "$DEPS/tinyxml" "$DEPS/tinyxml-2.6.2"

echo "Fetching pinned convex decomposition utility"
CONVEX_BASE="https://raw.githubusercontent.com/91Act/box2d_fixed/893e0d71a0fbffdbb3ccbd61c166311525be5ada/Contributions/Utilities/ConvexDecomposition"
fetch "$CONVEX_BASE/b2Polygon.cpp" "$CONVEX_CACHE/b2Polygon.cpp" "a0f64105be21e827b48dc14a084bcde21fb8c5f88cbe3e683256118f778ad490"
fetch "$CONVEX_BASE/b2Polygon.h" "$CONVEX_CACHE/b2Polygon.h" "215bf5f4217f8fa50a900dff339a905cf086356440844cb0d8787586e1e3d5e8"
fetch "$CONVEX_BASE/b2Triangle.cpp" "$CONVEX_CACHE/b2Triangle.cpp" "fa8896a7b252cb233502a9698ca6a706a717d4ad5a62b17bad9f6a67ae8b03ee"
fetch "$CONVEX_BASE/b2Triangle.h" "$CONVEX_CACHE/b2Triangle.h" "689bd29eea223e6f73365f1b46456fd55d5313d3959b6baeff60cd3d54626bf1"
for convex_file in b2Polygon.cpp b2Polygon.h b2Triangle.cpp b2Triangle.h; do
    cp "$CONVEX_CACHE/$convex_file" "$DEPS/convex-decomposition-original/$convex_file"
done

echo "Fetching checksum-pinned BlocksDS package archives"
while IFS='|' read -r filename expected url mirror; do
    case "$filename" in
        ''|'#'*) continue ;;
    esac
    fetch "$url" "$PACKAGE_CACHE/$filename" "$expected" "$mirror"
done < "$PACKAGE_LOCK"

CONVEX_TRANSFORM_FLAGS=()
case "$PROFILE" in
    perf|bench-improved|bench-improved-polygon-guard|bench-improved-polygon-validation|bench-improved-query-itcm|runtime-improved|runtime-improved-*)
        CONVEX_TRANSFORM_FLAGS+=(--polygon-guard)
        ;;
esac
python3 "$ROOT/tools/repro/transform_convex_decomposition.py" \
    "$DEPS/convex-decomposition-original" \
    "$DEPS/convex-decomposition" "${CONVEX_TRANSFORM_FLAGS[@]}"

python3 "$ROOT/tools/repro/patch_box2d_source.py" "$DEPS/box2d-2.0.1"
python3 "$ROOT/tools/repro/patch_v06_source.py" "$SRC"
case "$PROFILE" in
    runtime-*) python3 "$ROOT/tools/repro/patch_runtime_source.py" "$SRC" ;;
esac

echo "Building in Docker image: $IMAGE"
OUT_REL="${OUT#$ROOT/}"
docker run --rm \
    --platform linux/amd64 \
    -e BUILD_PROFILE="$PROFILE" \
    -e LOCKED_PACKAGES_DIR=/locked-packages \
    -e PP_BUILD_UID="$(id -u)" \
    -e PP_BUILD_GID="$(id -g)" \
    -v "$ROOT":/workspace \
    -v "$PACKAGE_CACHE":/locked-packages:ro \
    -w /workspace \
    "$IMAGE" \
    bash tools/repro/container_output_build.sh "/workspace/$OUT_REL" \
    bash tools/repro/container_build_v06.sh "/workspace/$OUT_REL"

echo
echo "Built ROM: $OUT/pocketphysics-v0.6-blocksds.nds"
sha256_file "$OUT/pocketphysics-v0.6-blocksds.nds" | sed "s#^#SHA256: #"
