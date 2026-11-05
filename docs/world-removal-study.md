# World Removal and Deferred Ownership

The previous selected `World::remove` implementation shifted one element past
the 50-entry array at full capacity. Removing a dragged body also let a mouse
joint reach a destruction callback that assumed `Pin` user data. A queued
boundary pointer could survive scene removal and later refer to a deleted
object. Recursively removed attached pins left their C++ objects unowned.

The selected transform now finds membership before mutating physics, shifts
only live array entries, and clears the vacated slot. Removing the requested
object retains the caller's ownership of that object. The world detaches and
deletes its attached pins while endpoint objects still exist, preserving
unrelated bodies, pins, and scene order. A matching mouse joint is released
before its body; the destruction listener accepts only a non-null revolute
pin whose stored joint matches the callback.

Boundary callbacks borrow scene pointers. The queue now accepts only current
members, ignores duplicate notifications, and remains bounded by `MAX_THINGS`.
Removal purges borrowed references to the requested object and its deleted
pins. Making a boundary body unphysical retains its scene object and pin
endpoints so reset can restore them.

These transformations are conditional on `PP_RUNTIME_FIXES`; the historical
corpus and frozen modern branch remain separate specimens.

## Acceptance Protocol

The shared [seventeen-case matrix](../tools/repro/runtime_source/pp_world_removal_validation.h)
calls actual application methods with real physics ownership. It checks:

- Full-capacity removal at the first, middle, and last indices, retained order,
  repeated removal of a detached object, reset, and stepping.
- Direct pin deletion, triangle/background pin graphs from both endpoint
  positions, a pin preceding its bodies, and 24 repeated graph lifecycles.
- Deleting a dragged body, preserving an unrelated drag, direct body
  deactivation, destruction with active joints, and subsequent reset.
- Removal before deferred work drains, queued pins, repeated notifications
  at full capacity, and null/foreign-world notifications and removals.

The [host runner](../tools/repro/test_world_removal.py) uses the loader fixture's
sanitized Box2D/TinyXML dependencies and actual application translation units.
Three pinned pre-repair controls must exhibit the specific array, mouse-joint,
and deferred-pointer diagnostics; all selected cases must pass without
sanitizer output. Linux additionally enables leak detection.

```sh
tools/repro/test_source_patches.sh
```

The dedicated `runtime-improved-removal` profile runs the same matrix after
the ordinary interaction replay using actual ARM9 fixed-point math. Its
[checker](../tools/repro/check_world_removal_native.py) requires every ordered
case, equal retained allocator bytes before/after each case, a successful
summary, repeated agreement, and the full ordinary runtime gates.

```sh
REPEATS=3 tools/repro/test_world_removal_native.sh
```

The [clean-source acceptance archive](../research/results/world-removal/)
retains all seventeen cases and three specific controls on both hosts,
including Linux leak detection, plus three native repetitions. Each host also
passes 163 unit tests in 27 suites and the dialog, saver, and loader regression
matrices. Source, shared matrix, and dependency hashes match across hosts.

Every native case returns to 288,940 retained allocator bytes. Independent
release and instrumented ROM/ELF pairs match, all 3,528 recorded interaction
body states match the preceding selected specimen, and twelve refreshed direct
comparison runs pass with zero timing spread. Host/native qualification is
bound to `612d875`; the direct refresh at `2f3b14e` changes only historical-image
selection and its documentation. Production application/physics source is
unchanged between those revisions.

Retained allocator usage does not bound transient peaks. This protocol does
not establish all GUI pointer lifetimes, arbitrary allocation-failure recovery,
complete physics equivalence, or physical Nintendo DS behavior. These remain
on the [worklist](research-worklist.md), together with full public CI before
promotion.
