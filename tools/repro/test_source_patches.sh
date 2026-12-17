#!/usr/bin/env bash
set -euo pipefail

ROOT="$(git rev-parse --show-toplevel)"
OUT="${OUT:-$ROOT/research-artifacts/test/source-patches}"
DEPS_CACHE="${DEPS_CACHE:-$ROOT/research-artifacts/deps}"
BOX2D_ARCHIVE="$DEPS_CACHE/box2d_2.0.1+dfsg1.orig.tar.gz"
BOX2D_SHA="ff35fa514b6a7bcdfd1d83c499d57cdd4dfec7adb1b42aeaeb8dbedfb069fdb0"
BOX2D_URL="https://snapshot.debian.org/file/868397d39d1a842b252454ba44c475cd2eb14d49"

sha256_file() {
    shasum -a 256 "$1" | awk '{print $1}'
}

rm -rf "$OUT"
mkdir -p "$OUT"
export PYTHONPYCACHEPREFIX="$OUT/pycache"
git -C "$ROOT" archive e9b621e | tar -x -C "$OUT"
git -C "$ROOT" show 3e538e0:arm9/source/PPBoundaryListener.h > "$OUT/arm9/source/PPBoundaryListener.h"
git -C "$ROOT" show 3e538e0:arm9/source/PPBoundaryListener.cpp > "$OUT/arm9/source/PPBoundaryListener.cpp"

mkdir -p "$DEPS_CACHE" "$OUT/deps"
if [ ! -f "$BOX2D_ARCHIVE" ] || [ "$(sha256_file "$BOX2D_ARCHIVE")" != "$BOX2D_SHA" ]; then
    rm -f "$BOX2D_ARCHIVE"
    curl -L --fail --retry 3 --retry-delay 2 "$BOX2D_URL" -o "$BOX2D_ARCHIVE"
fi
if [ "$(sha256_file "$BOX2D_ARCHIVE")" != "$BOX2D_SHA" ]; then
    echo "Box2D source archive checksum mismatch" >&2
    exit 1
fi
tar -xzf "$BOX2D_ARCHIVE" -C "$OUT/deps"
mv "$OUT/deps/Box2D" "$OUT/deps/box2d-2.0.1"

python3 "$ROOT/tools/repro/patch_v06_source.py" "$OUT"
python3 "$ROOT/tools/repro/test_pen_audio.py" "$OUT" "$OUT/pen-audio"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_storage_dialogs.py" "$OUT" "$OUT/storage-dialogs"
source "$ROOT/tools/repro/fetch_locked.sh"
fetch \
    "https://snapshot.debian.org/file/cba3f50dd657cb1434674a03b21394df9913d764" \
    "$DEPS_CACHE/tinyxml_2.6.2.orig.tar.gz" \
    "15bdfdcec58a7da30adc87ac2b078e4417dbe5392f3afb719f9ba6d062645593"
python3 "$ROOT/tools/repro/test_world_save.py" "$OUT" "$OUT/world-save" \
    --tinyxml-archive "$DEPS_CACHE/tinyxml_2.6.2.orig.tar.gz"
python3 "$ROOT/tools/repro/test_storage_previews.py" "$OUT" "$OUT/storage-previews"
python3 "$ROOT/tools/repro/patch_box2d_source.py" "$OUT/deps/box2d-2.0.1"
CONVEX_CACHE="$DEPS_CACHE/convex-decomposition-original"
mkdir -p "$CONVEX_CACHE"
CONVEX_BASE="https://raw.githubusercontent.com/91Act/box2d_fixed/893e0d71a0fbffdbb3ccbd61c166311525be5ada/Contributions/Utilities/ConvexDecomposition"
fetch "$CONVEX_BASE/b2Polygon.cpp" "$CONVEX_CACHE/b2Polygon.cpp" "a0f64105be21e827b48dc14a084bcde21fb8c5f88cbe3e683256118f778ad490"
fetch "$CONVEX_BASE/b2Polygon.h" "$CONVEX_CACHE/b2Polygon.h" "215bf5f4217f8fa50a900dff339a905cf086356440844cb0d8787586e1e3d5e8"
fetch "$CONVEX_BASE/b2Triangle.cpp" "$CONVEX_CACHE/b2Triangle.cpp" "fa8896a7b252cb233502a9698ca6a706a717d4ad5a62b17bad9f6a67ae8b03ee"
fetch "$CONVEX_BASE/b2Triangle.h" "$CONVEX_CACHE/b2Triangle.h" "689bd29eea223e6f73365f1b46456fd55d5313d3959b6baeff60cd3d54626bf1"
python3 "$ROOT/tools/repro/transform_convex_decomposition.py" \
    "$CONVEX_CACHE" "$OUT/deps/convex-decomposition" --polygon-guard
python3 "$ROOT/tools/repro/test_world_load.py" "$OUT" "$OUT/world-load" \
    --box2d "$OUT/deps/box2d-2.0.1" --convex "$OUT/deps/convex-decomposition" \
    --tinyxml "$OUT/world-save/tinyxml"
python3 "$ROOT/tools/repro/test_world_removal.py" "$OUT" "$OUT/world-load" "$OUT/world-removal"
python3 "$ROOT/tools/repro/test_length_threshold.py" "$OUT/deps/box2d-2.0.1" "$OUT/length-threshold"
python3 "$ROOT/tools/repro/test_signed_length.py" "$OUT/deps/box2d-2.0.1" "$OUT/signed-length"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_velocity_gate.py" "$OUT/deps/box2d-2.0.1"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_polygon_guard.py"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_benchmark_paths.py"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_emulator_runs.py"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_markdown_links.py"
OUT="$OUT/melonds-config" "$ROOT/tools/repro/test_melonds_config.sh"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_query_itcm.py"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_instrument_exact.py"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_apply_reconstructed_sections.py"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_verify_recovered_objects.py"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_verify_runtime_objects.py"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_executable_provenance.py"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_verify_polygon_object.py"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_archived_polygon.py"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_archived_solver.py"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_prepare_ulibrary_text.py"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_prepare_ulibrary_png.py"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_alpha_source_recovery.py"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_small_source_recovery.py"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_fetch_locked.py"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_analyze_inrom.py"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_runtime_replay.py"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 "$ROOT/tools/repro/test_emulated_fat.py"
python3 "$ROOT/tools/repro/test_compare_runtime_bodies.py"
python3 -B "$ROOT/tools/repro/test_angle_trajectory.py"
python3 "$ROOT/tools/repro/test_world_load_native.py"
python3 "$ROOT/tools/repro/test_signed_length_native.py"
python3 "$ROOT/tools/repro/test_signed_length_model.py"
python3 "$ROOT/tools/repro/test_world_removal_native.py"
PYTHONPYCACHEPREFIX="$OUT/pycache" python3 -m py_compile "$ROOT"/tools/repro/*.py
python3 "$ROOT/tools/repro/check_markdown_links.py"
bash -n "$ROOT"/tools/repro/*.sh

grep -q 'b2AABB touchAABB;' "$OUT/arm9/source/world.cpp"
grep -q 'PP_PICKING_ITCM' "$OUT/arm9/source/world.cpp"
grep -q 'free(id_table);' "$OUT/arm9/source/world.cpp"
grep -q 'fclose(f);' "$OUT/arm9/source/main.cpp"
grep -q 'char numberstr\[6\];' "$OUT/arm9/source/tobkit/numberslider.cpp"
grep -q 'blocksize - 1' "$OUT/arm9/source/tobkit/tools.cpp"
grep -q 'strncpy(label, _label, 255);' "$OUT/arm9/source/tobkit/checkbox.cpp"
grep -q 'memcpy(text, text_, len);' "$OUT/arm9/source/tobkit/typewriter.cpp"
grep -q 'extern const u32 linear_freq_table\[\];' "$OUT/arm9/source/linear_freq_table.h"
grep -q 'b2Mat22 cached_rotation;' "$OUT/arm9/source/canvas.cpp"
grep -q 'int reciprocal = div32' "$OUT/arm9/source/canvas.cpp"
grep -q 'PP_RENDER_RECIPROCAL_CACHE' "$OUT/arm9/source/canvas.cpp"
grep -q 'PP_RENDER_ITCM' "$OUT/arm9/source/canvas.cpp"
grep -q 'PP_CANVAS_DRAW_ITCM' "$OUT/arm9/source/canvas.cpp"
grep -q 'PP_CANVAS_LINE_ITCM' "$OUT/arm9/source/canvas.cpp"
grep -q 'PP_BOX2D_LENGTH_FIXED_ESTIMATE' "$OUT/deps/box2d-2.0.1/Source/Common/b2Math.h"
grep -q 'PP_BOX2D_VELOCITY_GATE' "$OUT/deps/box2d-2.0.1/Source/Dynamics/b2Island.cpp"
grep -q 'PP_PHYSICS_ITCM' "$OUT/deps/box2d-2.0.1/Source/Dynamics/b2Island.cpp"
grep -q 'pp_cos_bin(idx)' "$OUT/deps/box2d-2.0.1/Source/Common/Fixed.h"
grep -q 'frame_over_1pct_count' "$ROOT/tools/repro/benchmark_source/pp_benchmark.cpp"
grep -q 'frame_over_1pct_count' "$ROOT/tools/repro/exact_overlay/benchmark_overlay.cpp"
grep -q 'bench-improved.*TARGET_IS_NDS' "$ROOT/tools/repro/container_build_v06.sh"
grep -q 'PP_CANVAS_LINE_ITCM.*bench-improved' "$ROOT/tools/repro/container_build_v06.sh"

echo "Historical source transforms and instrumentation unit tests passed."
