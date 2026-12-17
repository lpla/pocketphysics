# Why the same scene moves differently

At def7b06 the minimal fixed-point port and improved game first disagreed
at physics step 26. The difference starts as one unit in a 16.16 coordinate.
It spreads to 2,374 of 3,528 recorded body states. Switching only the
angle lookup in **either** direction reproduced the other trajectory exactly
in this replay. This explains the discrepancy in the [earlier comparison](../trajectory-factors/).

| Replay profile | Lookup | Recorded path |
| --- | --- | --- |
| runtime-modern-fixed-ds | libnds | Minimal port |
| runtime-modern-fixed-ds-trig | Quarter wave | Improved |
| runtime-improved | Quarter wave | Improved |
| runtime-improved-libnds-trig | libnds | Minimal port |

The [probe](probe/angles.c) evaluates 512 angles. For sine and cosine
separately, 276 libnds values agree and 236 fall one unit below the improved
lookup. All 1,024 improved values match the two tables in the reconstructed
v0.6 ARM9. This supports retaining that lookup. It does not establish that
the entire original game follows this path.

Each profile had [two matching builds](independent-builds.csv) and three
melonDS 1.1 runs. Compare one replay per profile after verifying repeats.
See [calculations](verification.json) for the comparison fields and limits.
Earlier [single-run screens](screens/) tested LTO, the length and velocity
changes, and runtime fixes separately. None alone moved the baseline.
These exploratory summaries predate the final profile definitions and
carry less weight than the reciprocal test.

## Verify from the repository root

```sh
python3 -B tools/repro/test_angle_trajectory.py
python3 -B tools/repro/check_angle_trajectory.py research/results/angle-trajectory
# After tools/repro/test_v06_exact.sh, also check the historical tables
python3 -B tools/repro/check_angle_trajectory.py research/results/angle-trajectory \
  --arm9 research-artifacts/test/v06-exact/first/pocketphysics.arm9
# Build and run the standalone arithmetic diagnostic
tools/repro/test_angle_probe.sh
```

For fresh game traces use the four profile names as BUILD_PROFILE with
`tools/repro/build_v06_blocksds.sh`. Keep output directories separate.
Use the [normal-loop procedure](../../../docs/runtime-loop-study.md)
and retain the original commit when checking the hashes here.
