# Transactional World Loading and Port Replay

Application checkpoint `5390c8af6d988c8ce70503a5e202a6b766321ae2` validates
sketch XML and constructs a replacement physics world before changing the live
scene. The [loader study](../../../docs/world-load-study.md) describes ID 50,
forward pin references, constructor initialization, geometry bounds, ownership
transfer, and the remaining acceptance work.

## Host Loader Protocol

The clean macOS/Clang and native Linux/GCC executions each pass 183 guarded
cases and three specific controls at the immutable preceding checkpoint.
The controls require missing-file scene loss, the saved-pin null access, and
the ID-50 invalid store. Compiler-specific sanitizer diagnoses remain in the
complete case records, rather than accepting arbitrary process failures.

Both hosts agree on every application, fixture, and dependency source hash.
The [macOS](host-macos/results.json) and [Linux](host-linux/results.json)
manifests retain clean source state, exact commands, versions, input hashes,
and the explicit host adaptations. Each `cases.jsonl` preserves every input
case, exit status, and raw output stream. The archived fixture checks actual
files, serialized fields, pin endpoints, physics objects, reset/save/reload
cycles, and failed-load scene preservation. Linux also enables LeakSanitizer.

The complete source suite passes on both hosts: 147 unit tests across 23
suites, 284 dialog cases, 534 save cases, and the loader matrix above.
These host tests use real floating-point Box2D and TinyXML; they do not execute
the ARM9 fixed-point loader or GUI file dialogs.

## Independent Native Builds and Repeated Runs

[Three independent profile pairs](independent-builds.csv) match complete ROMs
and ELFs. The selected release is 821,248 bytes, SHA-256
`63333ea6766fa07f330fae0eff5e01c219ab8bfda428a730d203b4709a911696`.
The direct specimen is
`07abbfaf18c823ae593a6f102c9b9a3e2514dd6b0b2b31a7c54c89e3cf10f309`;
the runtime specimen is
`de1c606ee080b54c45b9d4034f7b6d9402bc8585b6ff6cad974723921503a923`.

The [direct comparison](direct/assertions.txt) passes twelve clean-source
melonDS runs, repeating each of four roles three times. The historical and two
modernization controls retain their existing verified ROMs. The improved
specimen has hit-test mean 1,554, physics mean 110,875, and complete-frame mean
557,014 ARM9 timer ticks. It has no tolerant cadence overruns or picking heap
growth. The measured sequence does not load XML; small timing changes with
this new binary layout do not measure loader performance.

The [normal-loop replay](runtime/assertions.txt) passes three repetitions with
252 physics steps, zero unconsumed samples, physics elapsed mean 56,242 ticks,
VBlank-handler mean 15,215, and sample-age mean 30,953. Every repeated timing
record and raw trace agrees within the binary. All
[3,528 recorded body states](trajectory-comparison.json) match the preceding
world-save checkpoint. Hidden contact manifolds and joint parameters remain
outside this comparison.

The [FAT logger regression](fat/fat-readback.json) passes three additional
isolated DLDI/FAT runs. Each independently read file is 428,459 bytes with
SHA-256 `93f6e7f4ba0b8a4bbc3a0099e6184f0b5a787e7566ea6472fbd34b32f8fac773`;
all debug/runtime records and write-error gates agree. Raw sparse card files,
configuration snapshots, statuses, and payloads are retained. This is native
runtime-log storage, not native sketch loading or a GUI save/load round trip.

## Reproduce

```sh
git checkout 5390c8af6d988c8ce70503a5e202a6b766321ae2
tools/repro/test_source_patches.sh
tools/repro/build_v06_perf.sh
REPEATS=3 tools/repro/test_v06_inrom.sh
REPEATS=3 tools/repro/test_runtime_loop.sh
REPEATS=3 tools/repro/test_runtime_fat.sh
```

The archived direct comparison reuses its byte-verified reference controls;
these commands rebuild the profiles. At the application checkpoint the
`test_v06_perf.sh` expected-hash gate still names the preceding release;
the subsequent evidence commit updates that gate to the release above.
No physical-console result or universal allocation-failure recovery is claimed.
