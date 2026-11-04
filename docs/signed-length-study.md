# Signed Vector Length Boundary

The positive [length-threshold matrix](length-threshold-study.md) covers 19,662
nonnegative pairs. The [signed matrix](../tools/repro/benchmark_source/pp_signed_length_validation.h)
extends the same raw L1 sums 6,552, 6,553, and 6,554 to all four sign
combinations. It executes 78,648 cases, including intentionally repeated axes
(78,636 unique pairs), through actual `Length` and `Normalize` methods.

The current locked ARM compiler reports `__cplusplus=202002L`; the modern build
does not override its C++20 default. Signed arithmetic host checks must use that
language mode before interpreting a shift sanitizer diagnostic. The
[runner](../tools/repro/test_signed_length.py) compiles the following four roles
with ASan/UBSan and no undefined-behavior recovery:

- C++20 reference: zero mismatches, checksum `86e2a12f`.
- C++20 corrected fixed estimate: identical zero mismatches and checksum.
- C++20 legacy threshold: 26,176 mismatches, actual checksum `a41ac8af`, with
  unchanged reference checksum `86e2a12f`.
- C++17 language control: require the specific left-shift-of-negative-value
  diagnostic for raw `-6552`. This diagnoses the older host language mode;
  it is not evidence of a current C++20 target failure.

The reference retains the original floating estimate and the configured
normalization method. The legacy numerical control distinguishes the known
threshold error from a vacuous comparison. Input source hashes, complete
compiler commands, compiler versions, statuses, JSON results, and diagnostics
are retained by the runner.

```sh
tools/repro/test_source_patches.sh
```

The [published clean-source results](../research/results/signed-length/) retain
matching macOS and Linux numerical outcomes and input hashes, all four role
streams, and the pinned target compiler's language macro probe.

The [native signed matrix](../research/results/signed-length-native/) now passes
three original-estimate and three corrected-estimate ARM9 runs, each with
78,648 cases and zero mismatches. The deliberate legacy control fails exactly
26,176. Complete runtime gates, including the positive boundary matrix and
eight arithmetic-preemption cases, are checked alongside signed output.

| Division mode | Reference/corrected checksum | Legacy actual checksum |
| --- | --- | --- |
| Host software | `86e2a12f` | `a41ac8af` |
| ARM9 `div64` | `d28443dd` | `b44ec6f9` |

The independent [integer model](../tools/repro/signed_length_model.py) reproduces
both families. Software division works at 32 fractional bits before shifting
to 16; DS division works at 16 fractional bits and truncates toward zero.
For raw component `-1` and length `6552`, normalization therefore yields
software `-11` and native `-10`. Shared C++ input hashes match the earlier
host study. The archive retains the initial checker rejection caused by its
incorrect host-checksum assumption, plus the corrected analysis revision.
No firmware arithmetic changed to obtain acceptance.

This establishes the signed boundary protocol under emulation. Full fixed-point
ranges, extreme values, division boundaries, reciprocal-multiply normalization,
force/impulse scales, complete arithmetic-unit ownership, and physical-console
validation remain separate acceptance work. No historical source or selected
release arithmetic is changed by this test.
