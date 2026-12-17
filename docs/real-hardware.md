# Physical Nintendo DS Validation

## Start with one short play test

Unzip the [DS test kit](https://github.com/lpla/pocketphysics/releases/download/research-2026-12-17/PocketPhysics-DS-test-kit.zip) and open `START-HERE.txt`. A five-minute
play test is enough for the first report. Use a DS and a flashcart or launcher
that already runs homebrew. Back up the card. Copy only
`PocketPhysics-improved.nds` to it, eject it and launch that game as usual.
The [build guide](build-guide.md#selected-improved-port) gives the checksum
and the packaging command. See the [control guide and sample report](play.md)
if you have never played before.

1. Draw a long, slow line. Listen for a steady sound until you lift the
   stylus. Make a solid platform and a movable shape above it. Press **Play**,
   check the collision, pause and drag, then press **Stop** to reset.
2. Tap **Save** on the right, type `pp` or another unused name and accept.
   Draw an extra shape. Save to the same name and choose **No**. Tap **Load**,
   check the preview and open your sketch. The extra shape should be gone.
3. Add a shape again. Save to your test name and choose **Yes**. Wait for
   saving to finish. Power off, restart and load your sketch. Check that the
   preview has color and that the extra shape is there.
4. Send the DS model, flashcart or launcher and version, and a short note
   on each step. If anything fails, stop and note the last tap. Keep the
   sketch and any `.pp.bak` or `.pp.tmp` files together. A photo helps.

For an optional gravity check, copy `optional/gravity.pp` to the same folder
as your save. This is usually `data/pocketphysics/sketches/` or the older
`pocketphysics/sketches/`. Skip this if the file already exists. Eject
the card and open **gravity** in **Load**. The supplied preview is blank.
The circle should move right on **Play**. Press **Stop**, save under a
fresh name, restart and load the copy. Look for a color preview and the
same movement to the right.

## Optional developer measurements

melonDS is the pre-hardware baseline, but it cannot establish Nintendo DS cache,
bus, flashcart, firmware, or display behavior. The benchmark ROMs therefore
write the same in-ROM records to FAT for physical collection.

These specimens measure the directly sequenced touch/physics/canvas integration
harness. They do not run the normal full-GUI VBlank handler and foreground
audio/input loop. Physical collection of this harness validates its hardware
timings, not whole-application input latency or IRQ safety. The separate
[runtime-loop acceptance work](research-frontier.md) and
[measurement boundary](benchmarking.md#runtime-boundary) remain necessary.

The additional [normal-loop protocol](runtime-loop-study.md) now provides
GUI-driven replay ROMs and post-measurement FAT logs. It covers the modern ports,
not yet the historical normal loop, and has not been run on a physical console.
Preserve `pp-runtime-<profile>.log` separately from the direct-harness CSV files.
The ingestion command below is for the direct protocol only; runtime logs need
a distinct console ingestion and variable-timing policy before formal acceptance.

## Build Specimens

```sh
tools/repro/build_v06_exact_benchmark.sh
BUILD_PROFILE=bench-modern \
  OUT="$PWD/research-artifacts/build/bench-modern" \
  tools/repro/build_v06_blocksds.sh
BUILD_PROFILE=bench-improved \
  OUT="$PWD/research-artifacts/build/bench-improved" \
  tools/repro/build_v06_blocksds.sh
```

The historical specimen is instrumented from the hash-identical source build;
the release ROM is not a benchmark input. The three ROMs are generated under
`research-artifacts/build`. Record their SHA-256 hashes before copying them to
media. The two modern builds have the same default filename. Rename the
**copies** on the card to `modern-test.nds` and `improved-test.nds`, and the
historical copy to `historical-test.nds`. Keep the originals in their build
directories for the import step. The ordinary games on the release page do
not emit the measurement files.

## Collection Protocol

1. Use one console, charger state, flashcart, microSD, flashcart firmware, and
   launch method for all builds.
2. Disable flashcart CPU boosts, cheats, save-state hooks, and per-ROM patches
   other than required DLDI access.
3. Power-cycle before each run.
4. Run historical, modern, and improved in rotating order to reduce order bias.
5. These automatic ROMs wait indefinitely at the end. Look for the last
   `overall_pass` row where a console is visible. Give the card time to
   finish writing. Power off before removing storage. A zero on the two
   older builds can be an expected result of the original hit-test leak.
   Keep the file even when a check fails.
6. Preserve at least three raw CSV files per role without editing them.
7. Record console model, region, firmware, flashcart, microSD, and any launch
   patches in the ingestion metadata.

Output filenames are:

```text
ppbench-historical.csv
ppbench-bench-modern.csv
ppbench-bench-improved.csv
```

After each run, find the CSV by filename on the card and copy it to a
`hardware` folder at the root of your checkout. Do this before the next
run can overwrite it. Use these names and this rotation.

| Round | First | Second | Third |
| --- | --- | --- | --- |
| 1 | historical.1.csv | modern.1.csv | improved.1.csv |
| 2 | modern.2.csv | improved.2.csv | historical.2.csv |
| 3 | improved.3.csv | historical.3.csv | modern.3.csv |

If there is no CSV or it ends before `overall_pass`, keep any partial
output, note the console and launcher, and report the last visible line.
Do not reuse a previous file to fill the gap.

## Normalize and Validate

Use the current importer on master, a new output directory and your own
hardware details. The first December snapshot predates the output-directory
safeguard. Its importer replaces an existing output tree. Keep the nine
source CSVs outside the output directory. Record the build commit separately
if the importing checkout differs from the one used to compile the ROMs.

```sh
tools/repro/ingest_hardware_results.py \
  --rom bench-historical=research-artifacts/build/bench-historical/pocketphysics-bench-historical.nds \
  --rom bench-modern=research-artifacts/build/bench-modern/pocketphysics-v0.6-blocksds.nds \
  --rom bench-improved=research-artifacts/build/bench-improved/pocketphysics-v0.6-blocksds.nds \
  --csv bench-historical=hardware/historical.1.csv \
  --csv bench-historical=hardware/historical.2.csv \
  --csv bench-historical=hardware/historical.3.csv \
  --csv bench-modern=hardware/modern.1.csv \
  --csv bench-modern=hardware/modern.2.csv \
  --csv bench-modern=hardware/modern.3.csv \
  --csv bench-improved=hardware/improved.1.csv \
  --csv bench-improved=hardware/improved.2.csv \
  --csv bench-improved=hardware/improved.3.csv \
  --output research/results/hardware-console-id \
  --hardware-model "Nintendo DS Lite USG-001" \
  --flashcart "model and firmware" \
  --firmware "console/launcher details"
```

The tool hashes every ROM and raw CSV, archives the raw files, assigns run
indexes, generates normalized results and summaries, and runs the same
correctness/leak/performance assertions used for emulators. Its default physical
timing-spread limit is 5%; use a different value only with a documented reason.

## Publication Rule

A hardware result directory should be committed unchanged with its metadata and
raw files. Do not replace emulator evidence or average emulator and hardware
ticks together. Report each console/flashcart configuration as its own dataset.

No physical Nintendo DS dataset has yet been published in this repository.
