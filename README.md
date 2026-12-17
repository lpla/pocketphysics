# Pocket Physics for Nintendo DS

Draw a floor, drop a ball on it, then change the drawing and try again.
[0xtob](https://github.com/0xtob/pocketphysics) made Pocket Physics in 2008.
This independent fork preserves v0.6 and experiments with fixes for the DS.

**[Download the improved game and five-minute test](https://github.com/lpla/pocketphysics/releases/download/research-2026-12-17/PocketPhysics-DS-test-kit.zip)**
· [How to play](docs/play.md)
· [All downloads and checksums](https://github.com/lpla/pocketphysics/releases/tag/research-2026-12-17)

This is a research snapshot. Physical DS validation is pending. Keep a backup
of your sketches and use a new name for each test. No build tools are needed
to play.

![Original Pocket Physics on Nintendo DS](screenshots/pp.png)

## Which version should I choose?

| Download | Who it is for | What changes |
| --- | --- | --- |
| **Improved** (in the kit) | Players and testers | More reliable sketch loading, overwrite recovery, colored previews, corrected pen sound and selected physics and drawing changes. Invalid crossed loops can be discarded. |
| **Historical v0.6** | Anyone wanting the 2008 game or checking the reconstruction | Rebuilds the exact release, including its original bugs. |
| **Modern** | Developers measuring the cost of porting | Keeps a fixed set of newer dependencies and floating-point physics for comparison. Motion can differ. |

The minimal modern **fixed-point** port is a control for comparing the math.
Names beginning with `bench-` or `runtime-` identify measuring instruments.
They can play scripted scenes or write logs. Older downloads labeled
“inputs” supply materials for builds. The [project map](docs/project-map.md)
explains where the code lives, which findings changed the game, and what is open.

## Build Roles

| Role | Purpose | Single Build |
| --- | --- | --- |
| Historical | Reconstruct v0.6 byte for byte from source, preserving historical behavior | `tools/repro/build_v06_exact.sh` |
| Modern | Compatibility port to a locked newer stack, using floating-point Box2D | `tools/repro/build_v06_blocksds.sh` |
| Improved | Selected fixes and optimizations, using fixed-point DS hardware math | `tools/repro/build_v06_perf.sh` |

The [build guide](docs/build-guide.md) gives requirements, commands, output
paths, hashes, numerical modes, and limitations for each role. "Modern" is a
pinned experimental baseline, not a claim to use the newest available packages.
The independent release-payload repack is only a packaging control, not the
historical source build.

The historical ROM's SHA-256 is
`9e0f44b5bc817ea0c91ab889abcbc64c0f09f2439208679f67542a77bce4de64`.
Every linked implementation compiles from C/C++ or genuine low-level assembly;
the ordinary ARM9 link and complete ARM7/ROM match the 2008 release without
executable transcriptions or post-link replacements. The
[source inventory](docs/executable-source-coverage.md) attributes 99.99% of
executable-section bytes to source-built implementations and 80 bytes to linker
output. The [unused zlib member](research/results/deflate-study/) matches in assembly. Its C form is still unresolved. Byte identity
does not establish the author's exact original expressions or bug-free behavior.

## Reproduce

Requirements include full Git history, Bash 4.4 or newer, Docker with `linux/amd64` support, Python 3.11
or later, `curl`, `unzip`, and a host GCC/Clang with AddressSanitizer support.

```sh
git clone https://github.com/lpla/pocketphysics.git
cd pocketphysics
git switch --detach research-2026-12-17
tools/repro/test_all.sh
```

The suite checks independent historical, modern, and improved builds,
the packaging control, source integrity, regression cases, and repeated
touch/physics/render workloads in melonDS 1.1. Public CI uses a single-run
smoke configuration; published comparisons use three repetitions.
DeSmuME is supplemental and does not determine optimization selection.

## Results and Limits

[Published results](research/results/README.md) bind measurements to clean
source revisions, emulator configuration, ROM hashes, raw records, and
machine-checked assertions. The improved build measured in the [four-role study](research/results/world-removal/) removes the
reproduced hit-test leak and reduces measured physics time relative to both
controls in the tested sketch. These figures are in-ROM timings for that checkpoint. The downloadable game
has since received additional fixes. Its [latest tests](research/results/stroke-validation/)
cover sketch handling and replay, without a new speed claim.

The original benchmark directly sequences touch, physics, and canvas operations.
A separate [normal-loop study](docs/runtime-loop-study.md) adds actual GUI
stylus workflows, VBlank/foreground/audio scheduling, body-state traces, display
captures, and a minimal fixed-point modernization control. These layers have
different measurement boundaries. Broader workflows, historical normal-loop
instrumentation, and physical DS validation remain
[open research](docs/research-frontier.md).

- [Build and reproducibility protocol](docs/reproducibility.md)
- [Historical reconstruction and recovery reports](docs/reverse-engineering.md)
- [In-ROM workload and measurement boundary](docs/benchmarking.md)
- [Normal-loop replay and arithmetic ownership](docs/runtime-loop-study.md)
- [Remaining research and acceptance work](docs/research-worklist.md)
- [melonDS configuration and run integrity](docs/emulator-run-integrity.md)
- [Optimization attribution and candidate decisions](docs/optimization-study.md)
- [Physical Nintendo DS collection procedure](docs/real-hardware.md)
- [Input provenance, binary inventory, and licenses](docs/provenance.md)

## License

Pocket Physics is GPLv3; see [gpl-3.0.txt](gpl-3.0.txt). Third-party inputs retain
their licenses and are pinned in the [input lock](research/provenance/input-locks.csv).
