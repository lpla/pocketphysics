# World XML Save Boundaries

`World::save` copies ten low bytes of the firmware username into a ten-byte
array. A full-length name leaves no terminator for `TiXmlText`, so serialization
reads beyond the stack buffer. The save-side pin lookup also reads its table
before testing the index bound, leaves entry zero uninitialized, and fills
later entries only as serialization reaches them. An endpoint absent from the
world or serialized after its pin can therefore overrun the table.

## Selected Correction

The [storage transform](../tools/repro/patch_storage_source.py) adds these
changes behind `PP_RUNTIME_FIXES`:

- Reserve an eleventh author byte for the terminator, retaining the existing
  ten-low-byte conversion. This is not a Unicode conversion change.
- Initialize the complete save-side ID table before serializing any object,
  including the null/background entry.
- Test the lookup bound before reading the table.
- Abort before writing the destination when an endpoint is unresolved or the
  ID-table allocation fails. Release the partially constructed XML and table.

The frozen modern specimen and historical reconstruction keep their existing
source behavior. Save failure feedback in the GUI remains separate work.

## Host Protocol

The [runner](../tools/repro/test_world_save.py) extracts unchanged `World::save`,
the directory selector, and actual Thing/Circle/Pin XML methods. It compiles
them with the same checksum-pinned TinyXML 2.6.2 source used by the modern port,
AddressSanitizer, and UndefinedBehaviorSanitizer. Temporary POSIX files are
written and parsed using real TinyXML. Firmware, physics, drawing, and DLDI are
outside this host fixture. Unix directory modes are normalized because libfat
ignores the mode argument.

The initial 534 cases comprise 531 guarded cases and three specific failing controls:

- Author lengths zero through ten, 1/2/3/49/50 total objects, pin before/
  between/after bodies, and legacy/modern/coexisting directories: 495 cases.
- Missing endpoints and injected failure of the ID-table allocation, with
  existing-file preservation checked across object counts, order, and directories:
  36 cases.
- Immutable pre-correction checkpoint `3bd6a14`: a full-length author must report
  stack-buffer-overflow; a forward endpoint and an absent endpoint must each
  report heap-buffer-overflow.

Guarded files must retain the exact author bytes, every body ID, both pin
endpoint IDs, object count, and thumbnail text. An early rejection must preserve
the existing file byte for byte. A failed process without the expected sanitizer
diagnostic does not satisfy a negative control.

```sh
tools/repro/test_source_patches.sh
```

The [published dataset](../research/results/world-save/) includes both host
matrices, with Linux executed on a native case-sensitive filesystem,
independent ROM/ELF pairs for three profiles, and 15 clean-source emulator runs.
All 3,528 recorded normal-loop body states match the preceding improved port.
The [header-constant validation](../research/results/world-save-constants/)
strengthens its host fixture: defaults are extracted from application headers,
both serialized gravity fields are checked, and all 531 guarded files agree
byte for byte across hosts. The first host dataset hardcoded gravity 10 instead
of the app's default 2; its author/ID/lifetime tests and ROM measurements have
their original scope and values.

These are bounded serialization and ownership checks. At this checkpoint the
loader resolved pin endpoints in one pass, and the preserved
[saved-pin constructor control](../research/results/world-load-pin-control/)
reproduced an absent-type failure. The later [transactional loader](world-load-study.md)
repairs and validates these paths on both hosts and through a bounded ARM9/FAT
protocol in melonDS, including real saver/load round trips.

## Overwriting and recovery

The [storage and emulator results](../research/results/storage-roundtrip/) add 624 save cases per host in total and
check the player-facing menus. The selected saver writes a new `.pp.tmp`
file and checks the write and close before moving an existing sketch to
`.pp.bak`. If installing the replacement fails, it tries to restore the
original. A leftover staging file or backup blocks another overwrite.
This protects recovery copies. A failed cleanup can also produce a save
error after a replacement was installed. Back up the entire directory
before inspecting or renaming any such files. FAT power-loss recovery,
additional allocation sites and arbitrary material restoration remain open.
