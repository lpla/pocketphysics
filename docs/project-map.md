# What this fork is trying to do

The three builds answer different questions. Their names describe a purpose,
not a sequence of releases by the original author. The date tag
`research-2026-12-17` identifies this fork's snapshot. For a first game,
[download the kit and draw a ball](play.md).

| Question | Build | Decision |
| --- | --- | --- |
| Can we rebuild the March 2008 game from source? | Historical | Yes. Preserve the bytes, including quirks. Keep gameplay fixes elsewhere. |
| Can we build it on a newer, reproducible stack? | Modern | Yes. Freeze this floating-point port so comparisons have a stable reference. |
| Which changes should players try? | Improved | Ship one candidate with selected fixes. Collect physical DS feedback before making hardware claims. |

## If you are reviewing the source

1. Start with a **full clone** or the Git bundle on the release page.
   The automatic GitHub source ZIP lacks the earlier commits used by the
   scripts. The root Makefile, source directory and old TODO are historical
   context. Editing those files alone will not change these builds.
2. The [historical build](../tools/repro/build_v06_exact.sh) extracts
   the v0.6 tree and applies the [reconstruction corpus](../research/reconstruction/v06/).
   Read [how identity is checked](reverse-engineering.md) and the
   [byte inventory](executable-source-coverage.md). A repack of the release
   binary checks packaging only. The normal reconstruction compiles the code.
3. The [modern build](../tools/repro/build_v06_blocksds.sh) extracts
   `e9b621e` and restores missing material from `3e538e0`. The improved
   build uses the same pipeline with the `perf` profile. Inspect the
   [profile selection](../tools/repro/container_build_v06.sh),
   [application changes](../tools/repro/patch_v06_source.py) and
   [physics changes](../tools/repro/patch_box2d_source.py).
   Exact commands and hashes are in the [build guide](build-guide.md).
4. Compare the modern fixed-point control against the improved profile to
   isolate changes beyond switching number formats. A benchmark build
   includes recording code, so identify it by the hash in its own dataset.
   A result in a directory called “final” refers to that experiment's date.
   [Exploratory results](experiments/) and [selected evidence](../research/results/)
   are indexed separately.

## What changed for a player?

| Observation | Outcome and evidence |
| --- | --- |
| A bad file could clear the current scene. | [Validate a replacement before switching worlds](world-load-study.md). |
| A crossed loop could save and then fail to open. | [Reject the invalid loop before inserting it](../research/results/stroke-validation/). This can drop a stroke. |
| Saving, previews and the pen loop had visible or audible faults. | [Check overwrite, recovery, preview and audio behavior](../research/results/storage-roundtrip/). An interrupted write may still require manual recovery. |
| Deleting linked objects or dragging could leave invalid references. | [Repair object ownership and removal](world-removal-study.md). |
| Two fixed-point versions moved differently. | [Switching sine and cosine lookup in both directions](../research/results/angle-trajectory/) isolated the difference in one replay. Keep the historical values. |

## What should happen next?

1. **Physical test first.** [Five minutes on a DS](real-hardware.md) can
   reveal real stylus, sound, storage and restart problems. Preserve the
   game hash and the failing sketch. Follow the optional measurement section
   only if you want to collect timings.
2. **Reproduce concrete differences.** Use [melonDS 1.1 and the pinned
   development build](../research/results/storage-roundtrip/) on separate
   virtual cards. The newer build corrected the square-root probe but
   reported SD write warnings. Both passed [independent readback](../research/results/stroke-validation/).
   [Two DeSmuME versions](experiments/desmume-comparison/) give an additional
   behavior check. No emulator establishes DS timing or power-loss safety.
3. **Keep the preservation boundary.** Every linked implementation is
   accounted for. The [last compression object](../research/results/deflate-study/)
   matches in assembly and contributes no game bytes. New library source
   evidence could help recover C. This work need not delay play testing.
4. **Defer extra variants.** Broader workloads, historical full-loop
   instrumentation, low-storage and interruption tests have explicit
   [research criteria](research-worklist.md). They do not create extra
   player versions. Preserve failed controls alongside successful ones.

The original history remains available on master. The wiki branch is an old
import. The [inputs](https://github.com/lpla/pocketphysics/releases/tag/reproducibility-inputs-v1)
and [original release archive](https://github.com/lpla/pocketphysics/releases/tag/historical-input-v0.6)
support reproduction. The [C recovery checkpoint](https://github.com/lpla/pocketphysics/releases/tag/source-recovery-c22)
records an earlier stage.
