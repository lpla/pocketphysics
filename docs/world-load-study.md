# World XML Loading and Scene Ownership

The previous loader removed the current objects before opening its input. A
missing or damaged sketch therefore discarded the scene despite returning
failure. It also indexed a 50-entry ID table with the valid saved ID 50,
resolved references before later bodies existed, and passed absent pin `type`
attributes to `strcmp`. The saver deliberately emits pins without that
attribute.

## Selected Implementation

The selected port validates the XML and constructs a separate physics world
before replacing the live state. File, schema, numeric, ID, reference, geometry,
object-allocation, and detected shape-construction failures return without
changing the existing objects, body states, gravity, mouse joint, or deferred
boundary work. The historical reconstruction and frozen modernization control
retain their original implementations.

Body IDs span 1 through `MAX_THINGS`, inclusive. ID zero remains the background
endpoint. IDs must be unique; the first pin endpoint must identify a body, and
both endpoints must differ. A second pass creates joints after every body
exists, preserving pins placed before their endpoints in file order. Older
unwrapped world files and the historical gravity-axis swap remain supported.

The XML constructor initializes rotation, visibility, creation origin, and a
default solid type for pins. `solid` and the older `static` spelling both load
as solid bodies. Numeric fields require a complete conversion. Coordinates
and polygon vertices are limited to -16,383 through 16,383 so the existing
signed 32-bit segment differences and squared-length sum remain representable.
Radii must be positive and at most 16,383. Real fields must be finite and inside
the signed 16.16 conversion range. These are input limits, not a proof of the
entire physics arithmetic range.

Geometry must also fit inside the world's existing broad-phase bounds, with
clearance for fixed-point conversion and open-line thickness. This rejects
out-of-world shapes before Box2D's shape-proxy assertion can terminate a load.

Polygons require bounded vertex counts, complete coordinates, distinct adjacent
points, and at least two open or three closed vertices. Closed outlines must
have nonzero area, no repeated vertices, and no intersecting nonadjacent edges.
The existing guarded decomposition and actual shape creation still run in the
staged physics world. A missing shape or frozen body rejects that replacement.
Complete decomposition equivalence and every narrow geometry remain separate
acceptance work.

Committing a successful load transfers physics ownership and rebinds both
boundary listeners. The temporary world then destroys the old scene. Selected
world destruction detaches mouse and pin joints before deleting endpoints and
releases the physics world and listeners. Reset clears deferred work, releases
old listeners, and creates bodies before pins, allowing loaded forward
references to survive later resets.

The selected Box2D joint destructor also saves the joint type before ending
the object's lifetime. Its previous read after the destructor triggers GCC's
vptr sanitizer when releasing the old mouse joint. The correction belongs to
the selected dependency transform and runs in both host and DS builds.

## Host Protocol

The [runner](../tools/repro/test_world_load.py) compiles the actual application
translation units with real Box2D 2.0.1, the pinned convex-decomposition utility,
and TinyXML 2.6.2. It uses POSIX files and ASan/UBSan with undefined-behavior
recovery disabled. Linux also enables LeakSanitizer. The fixture supplies
firmware and integer-square-root declarations and observes private ownership
fields; it does not replace the loader or physics methods.

Two host adaptations are explicit: pointer debug output uses `%p`, and the
32-bit Box2D allocator's header/stack alignment is extended to `max_align_t` on
64-bit hosts. Alignment checking remains enabled. These adaptations do not
alter the DS dependency source or establish numerical equivalence with its
fixed-point hardware math.

Cases cover both XML root formats, modern/legacy/coexisting directories,
empty through 50-body scenes, ID 50, pins before/between/after endpoints,
background and solid endpoints, supported types, omitted rotation, open and
closed polygons, malformed attributes, invalid IDs/references, corrupted files,
object-allocation failures after earlier bodies have been staged, and shapes
outside the physics world. Successful
cases repeatedly load, reset, step, and reload files from the actual saver.
Failed cases compare the complete observed live state, including pointers,
transforms, velocities, joint ownership, gravity, and pending boundary work.
An explicit boundary callback verifies that successful ownership transfer
targets the live world.

Three immutable controls at `2a2492b` require the specific missing-file scene
preservation failure, saved-pin null access, and ID-50 out-of-bounds pointer
store. Clang's AddressSanitizer and GCC's earlier object-size check can diagnose
the same invalid store at different instrumentation boundaries.
An arbitrary failing process does not satisfy a control. The controls seed two
circles; selected cases additionally begin with a pin, an active mouse joint,
and deferred boundary work.

```sh
tools/repro/test_source_patches.sh
```

The [archived clean-source acceptance records](../research/results/world-load/)
retain 183 guarded cases and three specific controls on each host, with matching
source/fixture/dependency hashes. Six independent native builds match in three
ROM/ELF pairs. Twelve direct, three ordinary runtime, and three FAT logger runs
pass; all 3,528 recorded selected-port body states match the preceding
checkpoint. These native regressions do not execute the sketch loader.

## Remaining Acceptance Work

The separate [guarded ARM9 fixed-point/FAT protocol](../research/results/world-load-native-guarded/)
passes fifteen loading cases and sixteen compiled polygon API cases in each
of three clean melonDS runs, including
saved and forward-reference pins, ID 50, malformed files, polygon inputs, and
50-body scenes. Actual reset/step/save/load cycles run after successful loads.
Failed loads preserve observed body state and ownership. All cases return to
the same 290,080 retained allocator bytes; this is not a transient heap peak.
Independent ROM/ELF pairs match, and the selected release remains unchanged.
The [initial native checkpoint](../research/results/world-load-native/) omitted
the selected decomposition transform; it is retained as earlier bounded
evidence. All four transformed source files now match the selected release.

The FAT readback gate also exposed an emulator-persistence boundary: the older
SIGTERM runner could lose a buffered host directory update despite successful
debug records. Current FAT runs request normal Qt shutdown, retain Xvfb until
exit, verify the DS-side close marker, and compare independently read file data.
Configuration validation allows only saved Qt window geometry and two known
frontend defaults after shutdown; emulation settings retain equality checks.

The [storage and emulator results](../research/results/storage-roundtrip/) extend this to 184 guarded
host cases and 16 native loader cases, including gravity, in three runs
on each of two emulator builds. Eleven separate game sessions use folder
sync to check real menu actions, previews and error recovery. A physical
flashcart remains untested.

Whole-world/dependency/XML allocation failures
are not yet injected; the bounded object-allocation controls do not establish
universal out-of-memory recovery. Staging also increases transient memory use,
which still needs allocation high-water measurements with dense scenes.

The selected saver writes the current gravity on both axes, using the same
axis order as older sketches. It writes enough decimal digits to preserve
the fixed-point value on readback. Old files that omit gravity still load
with the default. The host and ARM9 fixtures check a non-default gravity
pair through the actual save and load methods. The separate
[removal ownership repair](world-removal-study.md) now passes cross-host
sanitizer/leak and native pin/drag/deferred-work cases. Broader GUI lifetimes,
arbitrary material-property restoration and complete physics equivalence stay
on the [research worklist](research-worklist.md).
