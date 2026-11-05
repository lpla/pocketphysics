# World Removal Ownership Acceptance

The selected application now preserves scene ownership while removing bodies,
pins, active drags, and deferred boundary work. The [study](../../../docs/world-removal-study.md)
describes the canonical transform and the shared host/ARM9 matrix. Historical
source and the frozen modern branch retain their separate behavior.

## Host Acceptance

Clean macOS and Linux source suites each pass 163 unit tests in 27 suites,
284 dialog cases, 534 saver cases, 183 transactional-loader cases plus three
controls, and seventeen removal cases plus three pinned pre-repair controls.
Linux leak detection is enabled. The [macOS](macos/results.json) and
[Linux](linux/results.json) manifests retain commands, compiler identities,
source/dependency hashes, and complete removal output. Shared application,
fixture, and dependency hashes match across hosts.

The pre-repair controls are built from `8dd4667`. They independently diagnose
full-capacity array access, dragged-body destruction, and stale deferred work.
All selected cases pass without sanitizer diagnostics. Cases cover first,
middle, and last full-capacity removal; direct pins; triangle/background pin
graphs; pins before their endpoints; unrelated drags; queued deletion;
duplicate/full-capacity notifications; foreign-world pointers; reset; and
24 repeated graph lifecycles. Callers retain ownership of the requested
removed object; the world destroys and deletes its attached pins.

## Native Acceptance

All seventeen cases pass in each of three clean melonDS 1.1 repetitions,
using actual ARM9 fixed-point application and physics methods after the ordinary
interaction replay. The [native report](runtime/native-removal.json) verifies
ordered case identity, equal retained allocator usage before/after every case,
repeat agreement, and full runtime gates. Every case returns to 288,940
allocator bytes; this is not a transient heap peak or a comparison of allocator
usage across different instrumentation layouts.

The full runtime checks include input/lifecycle/dragging replay, display
capture, raw state and trace gates, the positive 19,662-case length boundary,
and eight arithmetic-preemption cases. All [3,528 recorded interaction body
states](trajectory-comparison.json) match the preceding selected specimen.
Hidden manifolds, complete joint parameters, and cross-role physics equivalence
remain outside this comparison.

## Source and Build Identity

Removal code and clean host/native acceptance use `612d875`. The later
`2f3b14e` change permits explicit reuse of an immutable local historical
build image; it does not change the application or physics source. Earlier
result directories remain immutable checkpoints.

The [validation manifest](validation.json) records independently matching
complete ROM/ELF builds for the uninstrumented release and native protocol.
The release is 821,248 bytes, ROM SHA-256
`be5796037a7514cfe959036533fa7b44b525e7ec38a3b44a6af3026297e5394c`;
the native removal ROM is 799,744 bytes, SHA-256
`7e935bc48b432cdad74880989e9d156ce544bb5f352dde0c4d6c64cf1c77b04e`.

## Direct Timing Refresh

The [four-role comparison](direct/) adds twelve complete runs at clean
`2f3b14e`: three historical, three modern floating-point, three matched
fixed-point modern, and three improved. All 276 records pass the analyzer's
role-specific gates with zero timing spread. The three frozen controls retain
their preceding complete ROM identities. Improved ROM SHA-256 is
`af9a14ddc8abd71b53cc6a0633f6a40e6fda47c102024e8fd3c545957b07d689`.

The improved per-run mean is 111,133 ticks for physics and 556,976 for the
complete frame; hit-test retained growth is zero and no interval exceeds the
1% cadence tolerance or reaches two frames. This direct workload does not
execute the dedicated removal matrix. Small differences from the preceding
layout are not attributed to removal-call execution or generalized beyond
these specimens. The [result index](../README.md) retains the numerical-mode
confound and synchronization-floor limits.

The historical source rebuild reproduces release ROM
`9e0f44b5bc817ea0c91ab889abcbc64c0f09f2439208679f67542a77bce4de64`,
including fresh runtime and object-identity checks. Two snapshot-index fetches
were interrupted after stalling; their logs are retained. The successful
rebuild uses the explicitly selected [immutable local image](historical-image.json),
with all toolchain archive and output identity gates unchanged. This is a
recorded build environment, not a claim of a fresh successful snapshot fetch.

```sh
tools/repro/test_source_patches.sh
tools/repro/test_v06_perf.sh
REPEATS=3 tools/repro/test_world_removal_native.sh
REPEATS=3 tools/repro/test_v06_inrom.sh
```

The [native checker](../../../tools/repro/check_world_removal_native.py) can
reanalyze the archived runtime files without rerunning the emulator:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/repro/check_world_removal_native.py \
  research/results/world-removal/runtime --repeats 3
```

Complete GUI pointer lifetimes, allocation-failure recovery, transient heap
peaks, gravity serialization, broader workloads, complete physics equivalence,
public development-loop CI, and physical Nintendo DS validation remain on the
[worklist](../../../docs/research-worklist.md).
