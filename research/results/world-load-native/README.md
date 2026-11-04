# ARM9 Fixed-Point Sketch Loading Through Emulated FAT

This is the initial native loader checkpoint. Its build omitted the selected
convex-decomposition `--polygon-guard` transform, despite enabling the compiler
macro. These fifteen loader cases remain bounded evidence for that earlier
profile. The [guarded checkpoint](../world-load-native-guarded/) matches all four
selected decomposition files and repeats these cases plus sixteen compiled
polygon API controls. Raw files here retain their original identities.

The `runtime-improved-world-load` profile runs the ordinary interaction replay,
then calls the actual fixed-point `World::load`, saver, reset, and step methods
on an independently created scene. All file operations use melonDS 1.1's
isolated DLDI/FAT image. The application methods and physics library are not
replaced by fixture implementations.

Fifteen cases pass in each of three clean-source repetitions: missing and
damaged input, empty worlds, ID 50, saved pins, forward pin references, invalid
IDs/radii/gravity, out-of-world shapes, dangling pins, open and closed polygons,
crossing outlines, and 50-body scenes. Successful cases repeat reset/step and
real saver/load round trips three times. Rejected input must preserve the
observed physics/object pointers, body transforms and velocities, gravity,
mouse-joint presence, and pin ownership.

The [native acceptance report](native-loader.json) requires every case and
summary in the independently read FAT file to match debug output. It also
requires the DS-side successful `fclose` marker after the summary. Missing,
duplicate, reordered, failed, or foreign case records and retained-heap changes
are rejected by the [protocol checker](../../../tools/repro/check_world_load_native.py).

All case observations retain 290,080 allocator bytes, equal to their starting
value. This measures retained allocator usage after each case; transient heap
peaks during staging remain unmeasured. The dense case includes replacement
of an already loaded 50-body scene during its saver/load repetitions.

The [independent build manifest](independent-builds.csv) verifies complete ROM
and ELF identity. The instrumented ROM is
`4bb26c4c37cdf91e9649267cee0a25c8300b2c5ebe73c7a085c39235796781cf`.
The uninstrumented selected release retains its preceding complete ROM and ELF;
its ROM remains `63333ea6766fa07f330fae0eff5e01c219ab8bfda428a730d203b4709a911696`.
The interaction timings belong to this instrumentation layout and exclude the
subsequent loader protocol; they do not measure load/save performance.
All [3,528 recorded interaction body states](trajectory-comparison.json) also
match the preceding selected runtime specimen.

## Persisted Image Acceptance

The rejected [SIGTERM trial](rejected-sigterm/) emitted all fifteen successful
case markers, but its first persisted log still had a zero-size/zero-cluster
directory entry. The independent FAT reader rejected the complete dataset.
Those debug markers were insufficient to establish persisted file contents.

The current runner requests the pinned Qt frontend's normal SIGINT shutdown
while Xvfb remains alive. This allows the emulator to close its buffered host
files before the image is inspected. Statuses, configurations, raw sparse card
files, complete logs, payload hashes, and source/build provenance are retained.
The [metadata](metadata.json) separates
the execution checkpoint from the later shutdown-configuration checker refinement.
All three independently read logs are 483,096 bytes, SHA-256
`7f9883a1060476479634886706ec3ec3c0519f8680185e31ec155afef5ac1977`.
Earlier datasets retain their original termination method and identities.

```sh
REPEATS=3 tools/repro/test_world_load_native.sh
```

The full suite includes this protocol, and CI uses one repetition. GUI
save/load/overwrite/cancel, thumbnails, failure feedback, dependency/XML
allocation failures, transient heap peaks, material/gravity persistence, and
physical flashcart behavior remain on the [worklist](../../../docs/research-worklist.md).
