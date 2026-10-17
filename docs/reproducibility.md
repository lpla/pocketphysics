# Reproducibility

This archive distinguishes byte identity, source reproducibility, behavioral
equivalence, and performance evidence. They are different claims and are tested
independently.

## Build Roles

| Role | Input program | Toolchain | Status |
| --- | --- | --- | --- |
| `release-reference` | Public v0.6 ROM | Hash verification and ndstool extraction | Binary oracle |
| `historical-repack` | Verified release ARM9 and ARM7 payloads | devkitARM r21 ndstool 1.36 | Byte-identical packaging control |
| `historical-source` | Reconstructed 2008 source and dependencies | devkitARM r20/r21 historical stack | Byte-identical ARM7, ARM9, ELF, and ROM outputs |
| `modern` | v0.6 C++ tree from Git | BlocksDS 1.21.1 and uLibrary 1.14 | Byte-reproducible source port |
| `improved` | Modern source plus explicit fixes and optimizations | Same locked BlocksDS stack | Byte-reproducible measured profile |

The release reference defines the binary oracle. The historical source build
meets that oracle without consuming the release ROM or extracted payloads. The
archival repack is retained as an independent packaging control.

## Locked Inputs

The machine-readable lock is
[`research/provenance/input-locks.csv`](../research/provenance/input-locks.csv).
Important controls include:

- Public release ZIP and both release ROM hashes.
- devkitPro 2007-05-03 SDK, devkitARM r21, and libnds source revision hashes.
- GCC 4.1.2 core/C++ sources, newlib 1.15.0, and the historical devkitPro
  producer revision containing the target-runtime patches and DS startup.
- Debian base image digest and dated signed package snapshots.
- BlocksDS image digest and exact package archive hashes.
- Box2D, TinyXML, and convex-decomposition source hashes.
- melonDS 1.1 AppImage hash, its pinned-source configuration diagnostic, and
  exact DeSmuME package version. The [run-integrity protocol](emulator-run-integrity.md)
  fixes and verifies startup settings independently of ROM timing.
- Explicit `linux/amd64` containers for legacy x86 tooling and emulator parity.

GameBrew's download host requires the public Pocket Physics page as the HTTP
referrer. The release extractor supplies that header explicitly and still
rejects any archive that does not match the locked SHA-256. If GameBrew is
unavailable, it uses the checksum-identical
[preservation release](https://github.com/lpla/pocketphysics/releases/tag/historical-input-v0.6)
on this fork.

The modern build never runs `pacman -Sy` or resolves an unversioned package at
build time. It installs the archives in
[`blocksds-packages.lock`](../tools/repro/blocksds-packages.lock) with
`wf-pacman -U`.
If a pinned package is missing or its upstream contents have changed, the
build tries its preservation URL, where present in the lock. Every location
must satisfy the same original SHA-256. BlocksDS 1.21.1 and uLibrary 1.14 have
preservation URLs because their upstream packages were removed or replaced.
A failed or mismatching download never causes an implicit version upgrade.

## Historical Source Build

Run:

```sh
tools/repro/build_v06_exact.sh
```

The script performs these steps:

1. Reconstruct the application tree from Git revisions `e9b621e` and `3e538e0`.
2. Download and verify the 2007 SDK, devkitARM r21, libnds source revision,
   zlib 1.2.3, libpng 1.2.8, GCC/newlib, and historical producer sources.
3. Rebuild the target runtime and DS startup; verify 1,774 archive-member
   instances and 12 startup/CRT objects, restore archive order, and remove the
   SDK's precompiled target archives/objects before the application links.
4. Build libnds, libfat, libpng, zlib, TinyXML, uLibrary, and Box2D from the
   tracked/downloaded C, C++, and mnemonic assembly corpus. Check the 26
   recovered C objects against normalized historical ELF identities.
5. Clean-build ARM7 and ARM9 with the recovered flags and object order.
6. Guard the complete ordinary ARM9 link hash. No post-link replacement or
   reconstructed executable region is inserted into either processor payload.
7. Package with historical ndstool 1.36, title, and icon.
8. Refuse output unless the ARM7, ARM9, and ROM hashes match the public release.

Payload identities:

| Payload | Size | SHA-256 |
| --- | ---: | --- |
| ARM9 | 827,636 B | `0fd7bb49061be1d25dfa09dda2185c68ca61d149f76c67a93707971aab7ecb89` |
| ARM7 | 62,828 B | `b8ddd521ce08eec45adfaf263828f21d950eeb03c87e664e0da71a3ba71c23ec` |
| Final ROM | 894,016 B | `9e0f44b5bc817ea0c91ab889abcbc64c0f09f2439208679f67542a77bce4de64` |

`test_v06_exact.sh` performs two clean source builds and byte-compares both
payloads, the ordinary ARM9 links, ELF files, and final ROMs. The ordinary link
is already canonical and is copied unchanged into the packaging stage.

The source corpus and assembly policy are documented in
[`research/reconstruction/v06`](../research/reconstruction/v06/README.md).
`audit_reconstruction_source.py` rejects embedded binaries, binary includes,
and `.word`-encoded recovered assembly.
It is a lexical check, not a high-level recovery proof. The
[runtime source report](runtime-source-recovery.md) documents startup, libgcc,
newlib, and libstdc++ independently; compiler/assembler/linker/packager
executables remain pinned bootstrap tools.
The [linked-source validation](../research/results/linked-source-complete/)
records zero residual executable bytes in both processor payloads.
See [C-Source Recovery](c-source-recovery.md) for the remaining archive-only boundary.

## Archival Repack Control

`build_v06_repack_control.sh` separately downloads the release and repackages
its verified processor payloads. It validates historical ndstool behavior but
is not a source build and is never used by `build_v06_exact.sh`.

## Modern Source Build

[`build_v06_blocksds.sh`](../tools/repro/build_v06_blocksds.sh) reconstructs the
source tree from repository history rather than trusting a generated source
archive:

- Base tree: commit `e9b621e`.
- Missing source/assets restored from commit `3e538e0`.
- Compatibility and bug-fix transforms:
  [`patch_v06_source.py`](../tools/repro/patch_v06_source.py).
- Dependency transforms:
  [`patch_box2d_source.py`](../tools/repro/patch_box2d_source.py).

Path-prefix maps remove checkout-specific paths. Source enumeration and asset
conversion are sorted. The modern role uses Thumb/O3 and Box2D compiled in
floating-point mode. The 2008 release instead uses
fixed-point DS hardware math. This baseline separates the selected runtime
fixes from the compatibility port, but it does **not** isolate the cost of
dependency/toolchain modernization: numeric mode, libraries, and compiler
settings differ. The separate `repro-fixed-ds` / `bench-modern-fixed-ds`
control retains Thumb/O3 and compatibility behavior while selecting fixed-point
DS math; its [matched-mode comparison](../research/results/matched-numeric-control/)
and [normal-loop results](runtime-loop-study.md) keep the floating-point
baseline intact. Further compiler and dependency factors remain to isolate.
"Modern" names the locked research specimen, not the newest currently available
version of every dependency.

```sh
tools/repro/build_v06_blocksds.sh
tools/repro/test_v06_repro.sh
```

Expected uninstrumented result:

```text
93776d717fa58da9b5d70aee8240b0a0a569e8411817e26d580d28d6a408ff06  739328 bytes
```

## Improved Source Build

The improved role enables the selected bug fixes and optimizations, ARM code,
fixed-point Box2D, the original DS hardware divider/square-root/trigonometry
path, two conservative later-Box2D backports, physics and line-renderer ITCM
placement, batched rendering, polygon-validation guards, and whole-program LTO. The uninstrumented ITCM
section remains well below the ARM9's 32 KiB limit. LTO archives are created
with `arm-none-eabi-gcc-ar`, which loads GCC's LTO plugin; plain `ar` was
empirically found to produce unresolved archive symbols.

```sh
tools/repro/build_v06_perf.sh
tools/repro/test_v06_perf.sh
```

Expected uninstrumented result:

```text
bdb7f37880b89e158230c070fef13ed58c53c55563c0710d1484d4bdd44b478d  814080 bytes
```

The accepted and rejected changes are documented in
[Optimization Study](optimization-study.md).

The complete 17-profile attribution screen has its own reproducible entry
point because it is substantially longer than a release-role comparison:

```sh
tools/repro/test_optimization_screening.sh
```

## Complete Validation

```sh
tools/repro/test_all.sh
```

The default full loop performs:

- Python syntax and Thumb branch-encoding unit tests.
- Reconstruction source-integrity audit.
- Source-transform preimage checks for application and Box2D patches.
- Tracked-binary manifest verification.
- Two historical source builds and byte comparisons.
- Independent release-payload repack control.
- Two modern builds and byte comparisons.
- Two improved builds and byte comparisons.
- Historical benchmark overlay build on the exact source output with base-hash guards.
- Three complete in-ROM runs for all roles in melonDS.
- Correctness, allocation, checksum, sample-count, and timing assertions.
- Sanitized polygon API negative controls and shared ARM9 validation cases,
  in a separate regression specimen from the primary timing builds.

Generated build products and raw logs are written under `research-artifacts/`.
Versioned evidence is published in [`research/results`](../research/results/)
with source revision, runtime identity, ROM hashes, and assertion output.

DeSmuME can be requested with `EMULATORS=desmume` for supplemental compatibility
work. melonDS is the primary emulator and the pre-hardware optimization
decision baseline.

## Residual Limits

- Docker itself and the host kernel are outside the bit-reproducibility claim.
  All target binaries nevertheless compare byte-for-byte after independent
  clean builds.
- melonDS is not a substitute for physical hardware. The repository
  provides a hardware ingestion and assertion path in
  [Real Hardware](real-hardware.md).
- Future reconstruction changes remain subject to the exact ARM7, ARM9, and ROM
  hashes and the two-clean-build acceptance test in
  [Historical Source Reconstruction](reverse-engineering.md).
