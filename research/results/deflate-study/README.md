# The last zlib archive member

The v0.6 game never links this compression object. Recovering a more
readable implementation cannot change the historical game or close a gap
in its executable coverage. The [assembly](../../reconstruction/v06/dependencies/zlib/deflate.S)
is kept for archive preservation. The original C expressions remain unknown.

## What is verified

The object extracted from the reference library and the two independently
assembled objects share [one normalized identity](assembly-identity.json)
covering 9,556 allocated bytes, ELF flags, relocations and exported symbols.
This is narrower than raw object file equality. Both source builds now check
this separately from the whole-game hash. To verify again after the exact test:

```sh
python3 -B tools/repro/verify_recovered_objects.py \
  research/results/deflate-study/assembly-identity.json \
  research-artifacts/test/v06-exact/first/build/zlib
```

## Attempts that did not match

Start from the locked zlib 1.2.3 deflate.c in a scratch directory. Apply
[diagnostics.patch](diagnostics.patch) with `patch -p1` there. The compiled
longest_match is 536 bytes versus 520 in the target. Applying
[cache70.patch](cache70.patch) next changes local types and check order.
Candidate 70 in [the cache screen](screens/deflate-cache-types-probe.json)
reaches 520 bytes but still differs at 96 byte positions. Neither patch is
used for building. Do not infer functional equivalence from matching sizes.

The [earlier records](screens/) cover seven probe series including compiler
passes, layout, cache types and control flow, plus four narrower screens.
The filenames in them identify temporary variants, some of which failed to
compile. They are experiment labels, not dependencies. The [follow-up](compiler/)
contains 353 whole-unit trials on the original source (plain.jsonl) and the
same screen with only the diagnostics patch (records.jsonl). No identity
matched. Variants can overlap or leave text unchanged. Some deliberately
change semantics to study compiler output. None should be shipped as code.

The experimental Python driver assumes the extracted 2007 toolchain at
`/sdk/devkitPro`, the zlib tree at `/zlib`, the assembled reference at
`/target.o`, and the repository at `/workspace`. Run from a writable copy
of compiler at `/runout` with `PYTHONPATH=/workspace/tools/repro` in the
exact build environment. It overwrites records.jsonl in that copy.
Further work should use evidence of the original library source or compiler
configuration. A replacement must pass the complete object comparison and
both full builds. This is optional preservation research.
