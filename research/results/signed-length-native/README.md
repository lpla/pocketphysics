# Signed ARM9 Length and Normalization Boundary

Six clean-source melonDS 1.1 executions pass the shared 78,648-case C++20 signed
boundary matrix: three original floating-estimate runs and three corrected
fixed-estimate runs, both using actual ARM9 fixed-point `Length`/`Normalize`
and DIV/SQRT operations. Each reports zero mismatches and checksum `d28443dd`.
The deliberate legacy-threshold control reports exactly 26,176 mismatches,
actual checksum `b44ec6f9`, and reference checksum `d28443dd`.

The [acceptance report](signed-native.json) verifies the complete interaction
replay gates as well as the signed matrix. Positive 19,662-case boundaries,
eight forced arithmetic-preemption cases, drawing/state/trace checks, and
normal-loop completion pass. Only the specific intended length failure is
accepted in the legacy control. The signed work follows interaction timing;
it is not a performance measurement.

## Independent Arithmetic Oracle

The initial checker incorrectly required the host software checksum. Its
[rejection log](initial-checker-rejection.log) is preserved. Native results
were reanalyzed after correcting that assumption; no firmware arithmetic was
changed. The independent [integer model](../../../tools/repro/signed_length_model.py)
uses integer square roots and explicit signed division to reproduce both
checksum families:

| Division mode | Correct/reference | Legacy actual | Legacy mismatches |
| --- | --- | --- | --- |
| Host software | `86e2a12f` | `a41ac8af` | 26,176 |
| ARM9 `div64` | `d28443dd` | `b44ec6f9` | 26,176 |

Software division computes at 32 fractional bits and then shifts to 16;
the DS path divides at 16 fractional bits with truncation toward zero.
Normalizing raw component `-1` by length `6552` consequently gives software
`-11` and DS `-10`. The [oracle report](integer-oracle.json) records this
distinction. The five shared C++ inputs still match the earlier
[host study](../signed-length/); [validation.json](validation.json) records
their hashes, checker/model hashes, and source identities.

The native C++ fixture compares actual and reference values per case. The
independent model corroborates aggregate checksums; no per-vector target dump
is claimed. Coverage is limited to raw L1 sums 6,552–6,554 and direct component
normalization, not the full fixed-point range or reciprocal-multiply variant.

## Provenance and Reproduction

All three instrumented profiles have independently matching complete
[ROM/ELF builds](independent-builds.csv). Build/run source is clean `7e019c7`;
the mode-aware checker/model refinement is committed as `1a3dd40`. Original
execution metadata and logs remain unchanged. This archive adds later
reanalysis; it does not represent another emulator or physical-console run.
Model/checker unit suites pass on macOS and [Linux](analysis-tests-linux.log).

All 3,528 recorded body states match the preceding specimen for each role:
[selected](selected-trajectory-comparison.json) and
[fixed modern reference](reference-trajectory-comparison.json). This does not
remove the pre-existing trajectory differences between those roles. The
uninstrumented selected release retains complete ROM/ELF identity.

```sh
REPEATS=3 tools/repro/test_signed_length_native.sh
```

To reanalyze this archive:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/repro/check_signed_length_native.py \
  research/results/signed-length-native --repeats 3
```

Full arithmetic ranges, extremes, division boundaries, force/impulse scaling,
arithmetic-unit ownership, full physics equivalence, and physical-console
validation remain on the [worklist](../../../docs/research-worklist.md).
