# Guarded ARM9 Sketch Loading Through Emulated FAT

This checkpoint runs the selected polygon transform, unlike the
[initial native loader checkpoint](../world-load-native/). All four generated
decomposition source files match the selected release byte for byte; hashes
and independent ROM/ELF checks are recorded in [validation.json](validation.json).
The earlier raw evidence is retained with its original scope.

Each of three clean-source melonDS 1.1 runs passes fifteen actual fixed-point
`World::load` cases and the shared sixteen-case compiled polygon API matrix.
Cases include malformed files, saved and forward-reference pins, ID 50,
out-of-world shapes, open/closed/crossing polygons, and full 50-body scenes.
Successful cases repeat actual reset/step/save/load cycles three times; rejected
loads preserve observed scene state and ownership.

The [native report](native-loader.json) requires the ordered loader and polygon
records to agree between debug output and independently read DLDI/FAT files.
It also requires the successful DS-side close marker. All three payloads hash
to `05da63ce985fc8fbc5fb71884183e6031a8bd54fd006541d66c32588768a43ef`.
Normal SIGINT/Qt shutdown and configuration snapshots are retained; the
[FAT report](fat-readback.json) verifies persisted data rather than relying on
debug markers alone.

Every case returns to 290,080 allocator bytes. This measures retained allocator
usage, not transient staging peaks. All [3,528 recorded interaction body
states](trajectory-comparison.json) match the preceding selected specimen.
Interaction timings exclude the subsequent loader protocol and do not measure
load/save performance.

Build and execution use clean source `7e019c7`; later verification uses
`1a3dd40`, recorded separately from untouched [run metadata](metadata.json).
The [independent builds](independent-builds.csv) match complete ROM and ELF
files. Instrumented ROM SHA-256:
`43d31835dda07e6d11dd172265b2e5b3c6471c20249efb084600713a74823832`.
The uninstrumented release remains
`63333ea6766fa07f330fae0eff5e01c219ab8bfda428a730d203b4709a911696`.

```sh
REPEATS=3 tools/repro/test_world_load_native.sh
```

To recheck the archived files without rerunning the emulator:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/repro/check_world_load_native.py \
  research/results/world-load-native-guarded --repeats 3 --require-polygon-guard
```

Full GUI storage workflows, broader native input and allocation-failure
coverage, transient heap peaks, gravity/material persistence, and physical
flashcart testing remain on the [worklist](../../../docs/research-worklist.md).
