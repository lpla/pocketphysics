# Can I open what I just drew?

The original test of a crossed loop produced a file that the improved loader
refused. At commit 368df8e the drawing path checks the same geometry before
creating the body. The player loses that invalid stroke, but can reopen the
sketch. This does not repair old files. Work on a copy.

| Earlier improved build | Improved at 368df8e | Repeated points | Long zigzag |
| --- | --- | --- | --- |
| ![Load failed](gui/before/reopened.png) | ![Loop dropped](gui/crossed/reopened.png) | ![Rectangle reopened](gui/repeated/reopened.png) | ![Long line reopened](gui/long/reopened.png) |

## Ordinary game

The standard build and two separate builds agreed on the NDS and ELF.
The faster independent builds kept the compilation inputs and link order
and used parallel compilation and temporary storage.

- NDS (824,320 bytes) `f27bcb90321f36f9b3336f4867edfed7073499c16dc3d6607be8ceb3418ecd9b`
- ELF `ac7793fc53d5c0e515bacc68cc26ba08ac91a27ff5ae8ed6026dec900c5d67a0`

The [GUI cases](gui/results.json) include the eleven [earlier storage
workflows](../storage-roundtrip/) repeated on this build and seven new
strokes in melonDS 1.1. The earlier failed control is the extra row
`before`. Each new case starts with a blank sketch. Draw in freehand mode,
save as pp on a disposable volume, then load it. The [input sequence](gui/strokes.sh)
records coordinates and waits for the 256-pixel-wide emulator window.
The scripts in gui are records of the container session and depend on its
launcher, virtual display, mounted tools and card paths.

- Crossed, tiny, fast, flat and narrow inputs left no shape in these runs.
  An empty result alone cannot distinguish debounce from a geometry check.
- Repeating corners left a closed rectangle with four vertices.
- A long zigzag reopened with 63 vertices. Compare the saved XML beside
  each picture. These are individual examples, without a claim about all
  drawing speeds, stylus hardware or frame schedules.

## Instrumented game and host tests

Run `tools/repro/test_world_load_native.sh` from the repository root.
This separate ROM exercises the loader and physics with virtual storage.
See [build hashes](stable/independent-builds.csv), [stable checks](stable/native-loader.json),
[December checks](development/native-loader.json) and the [comparison](comparison.json).
Both emulator versions passed three accepted runs with 16 loader cases,
FAT readback and replay. All 3,528 shared body states agree in the compared
replay. Timing and actual SD writes on a DS are separate questions.
See the [emulator setup and limitations](../storage-roundtrip/).

An earlier development attempt failed the window configuration check.
The [persisted Qt geometry](rejected/melonDS.final.toml) stayed empty.
We excluded the attempt and repeated the full set without relaxing the check.
The reason for the missing setting is unknown.

The [Linux](hosts/linux/) and [macOS](hosts/macos/) loader and removal
regressions were rerun with existing dependency builds. They include a
direct check that an invalid loop creates no physical body. Host paths
in the records use placeholders. For clean builds run
`tools/repro/test_source_patches.sh`.
