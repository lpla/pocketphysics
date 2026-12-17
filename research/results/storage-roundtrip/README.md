# Sketch storage, pen sound and emulator comparison

Tests on 17 December 2026 used the improved source at
`757e4dbc44e9a784d7876e538961208c7f5817a3`. The two independent builds
and the ordinary build of the game agreed on the complete ROM and ELF.

| Specimen | SHA-256 |
| --- | --- |
| Improved game, 824,320 bytes | `e1dbdb29ed9b4957dae4a1e243c71afac974257425a3aa7a52e504bd3d4ea6c8` |
| Improved ELF | `efac500be237a316ce7c51c7ffc88cda8d98a7b479248efe158c408abd2632a1` |
| Instrumented loader ROM | `12286df10ac37aa31834594e2194b1bf3bc6bee40d5d2cfdab20cf64bef0ac99` |

The isolated builds used the same transforms, flags and object order with
parallel compilation in temporary directories. The GUI trials used the
candidate game before its source was committed. The ordinary build at the
recorded commit then reproduced those exact game bytes.

## What the player sees

Eleven fresh [melonDS 1.1](https://github.com/melonDS-emu/melonDS/releases/tag/1.1)
processes exercised the ordinary game with isolated virtual cards and DLDI
folder sync. The [file inventory](gui/results.json) includes the observed
filenames, hashes and counts of distinct 16-bit pixel values. Each case keeps
its input when present. The deletion case has no output sketch.

| Trial | Observed outcome |
| --- | --- |
| save, reopen | Loaded the supplied sideways-gravity circle, cancelled one Save dialog and accepted the overwrite. Repeated from the first output in a fresh emulator. The two outputs match byte for byte, including the 64 by 48 preview with 175 colors. |
| blank, short | Missing image element and four-character image both allowed loading and resaving. Both outputs matched the first circle save. |
| new | Entered two letters with the on-screen keyboard and created `pp.pp`. |
| decline | Declining overwrite left the supplied file byte-identical. |
| canceldelete, delete | Cancelling preserved the sketch. Cancelling and then confirming deletion in a separate run removed it. |
| ordinary | Reopened the [sketch](gui/ordinary/loaded.png), overwrote it and checked the [preview in Load](gui/ordinary/reopened.png). |
| badload | Damaged XML produced [load failed](gui/badload/error.png). Dismissing it allowed a new save while the damaged file remained unchanged. |
| blocksave | A pre-existing backup containing `untouched` produced [save failed](gui/blocksave/error.png). The original and backup survived. Appending a letter to the prefilled name produced a separate valid circle sketch. |

The old reopen test produced 3,072 black pixels. The selected capture waits
for the renderer, temporarily maps VRAM C for CPU reads and restores its
previous mapping before scaling. The overview makes small objects tiny.
The circle appears near (6, 6) in the scaled image.

The [first driver](gui/run.sh) and [additional driver](gui/more.sh) give the
exact taps for a 256-pixel-wide window. Mount a fresh directory at `/gui`
with the tested game named `PocketPhysics-improved.nds`, the drivers,
[prepare_run.sh](../../../tools/repro/emulators/melonds/prepare_run.sh) and
the extracted [Debian packages](gui/packages.sha256) in `tools/`.
For each case, set `GUI_CASE` to the directory name, create empty `run/`
and `media/data/pocketphysics/sketches/` inside it, copy any input to the
latter as `gravity.pp` and replace `/gui/save/` in [seed.toml](gui/seed.toml)
with the case path. Seed the backup for blocksave. Use Xvfb with
`-screen 0 640x480x24 -fbdir /gui/$GUI_CASE` for the additional driver.
Its PNGs preserve the top-left 256 by 403 window of the Xvfb framebuffer.
The drivers are recordings of these specific runs. Compare files after
graceful exit since host folder updates can lag the DS write.

## Host regression checks

Run `tools/repro/test_source_patches.sh` on each host. The
[Linux](hosts/linux/) and [macOS](hosts/macos/) records retain 300 dialog,
624 save and 15 preview cases, 184 guarded loader cases plus three controls,
and 17 removal cases plus three controls per host. Paths in the host records
use HOST for the generated source tree and REPO for the checkout.
Linux enabled leak detection. The tests include failed saves, failed
thumbnail allocation and malformed input. They do not simulate power loss.

The [pen test](../../../tools/repro/test_pen_audio.py) uses the real PCM
assets and application methods with a stub channel backend. It verifies
all 14,023 reverse samples, the 779-word repeat point, 56,092 loop bytes,
one-shot effects, channel stop and low-memory fallback. The pinned libnds
[ARM9 code](https://github.com/blocksds/libnds/blob/v1.8.0-blocks/source/arm9/sound.c#L71-L96)
and [ARM7 code](https://github.com/blocksds/libnds/blob/v1.8.0-blocks/source/arm7/audio.c#L83-L92)
pass the repeat point in words and convert byte length to words.
The port still uses 16,381 Hz and immediate stop. The historical note lookup
and stop fade differ. Actual sound, touch, timing and card reliability need
[console testing](../../../docs/real-hardware.md).

## Stable and development emulators

The [stable records](stable/) and [December records](development/) use
the same independently rebuilt instrumented ROM. Each includes three
fresh virtual cards, input and final configs, debug logs, readback and
the loader assertions. Folder sync was disabled for these six runs.
Each run passed 16 loader cases including gravity, 16 polygon API cases,
and the normal 960-frame replay. Retained heap stayed at 290,080 bytes.
This measures retained memory only.

The [body comparison](comparison.json) found zero differences in 3,528
aligned records in the first repetitions. The repeated traces matched
within each emulator. Body, frame and final-state CSV files match across
emulators. Interrupt and timing records differ. The December build emitted
1,311 incomplete SD write warnings per run despite the independently
verified file readbacks. Keep 1.1 for longitudinal timing and use the newer
build as a second check. Earlier archived timing datasets keep their own ROMs.

The [official development build](https://github.com/melonDS-emu/melonDS/actions/runs/48582025648)
used revision `068ef39083b4983819ee4ee25c748ff4be59f049` from 10 December.
The [image recipe](sqrt/Dockerfile) expects the AppImage bytes of artifact
`16422816502` saved as `artifact.zip` and verifies their hash. CI artifacts
can expire. For a new run, set `MELONDS_IMAGE_ID` to the full local image ID
and `MELONDS_CONFIG` to the matching seed from the first run directory,
then run `tools/repro/test_world_load_native.sh` in a fresh output directory.

The [integer square root fix](https://github.com/melonDS-emu/melonDS/pull/2795)
matters for some 64-bit inputs. The separate [probe](sqrt/sqrt.c) writes
the DS registers and prints 15 hexadecimal pairs. Comparing each output
to Python's exact integer square root found two off-by-one results on 1.1
and none on the December build. See the [values](sqrt/results.json) and
the raw [stable](sqrt/stable.stdout.log) and [development](sqrt/development.stdout.log)
logs. This bounded test does not rank overall emulator accuracy or show
that the game's recorded scene encountered either edge case.
