# DeSmuME on two Debian versions

Both versions completed the same improved benchmark once on December 17.
Both emitted 23 records, reported zero retained hit-test growth and returned
the same behavior checksum `8c4d9050`. Both report `file_output_ready=0`.
These results came from debug output. They say nothing about saving,
microphone or audio. Do not rank speed from single runs.

| Emulator | Environment | Evidence |
| --- | --- | --- |
| 0.9.11-4.1 | Debian bookworm, SDL dummy, 60 s | [Checks](0.9.11/assertions.txt), [logs](0.9.11/logs/), [data](0.9.11/results.csv) |
| [0.9.13](https://github.com/TASEmulators/desmume/releases/tag/release_0_9_13) | [Debian trixie CLI](https://packages.debian.org/trixie/amd64/desmume/filelist) 0.9.13-4, Xvfb, software OpenGL, 65 s | [Checks](0.9.13/assertions.txt), [logs](0.9.13/logs/), [data](0.9.13/results.csv) |

The developer build from 59da773 used temporary parallel compilation with
the same profile flags and link order. Both runs used the same [ROM](0.9.11/roms.txt).
The 0.9.13 runner used Debian trixie-slim amd64 digest
`sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0`
with [extracted packages](0.9.13/packages.sha256). Debian epoch aliases
can appear twice. The stock 0.9.11 arguments failed on 0.9.13. Its CLI
uses separate argument values and defaults to the interpreter. SDL dummy
failed to create a GL window. A running Xvfb display worked.

## Repeat from a full clone

```sh
out="$PWD/research-artifacts/build/bench-improved"
BUILD_PROFILE=bench-improved OUT="$out" tools/repro/build_v06_blocksds.sh
rom="$out/pocketphysics-v0.6-blocksds.nds"
shasum -a 256 "$rom"
EMULATOR=desmume REPEATS=1 DURATION=60 REQUIRE_CORRECTNESS=1 \
  tools/repro/benchmark_inrom.sh "bench-improved=$rom"
```

For the newer test use a disposable Debian trixie amd64 environment with
`desmume=0.9.13-4 xvfb xauth libgl1 libglx-mesa0 libgl1-mesa-dri` installed.
Copy the ROM there and set `rom` to its absolute path. Run as a regular user.

```sh
work=$(mktemp -d)
mkdir "$work/card"
export SDL_VIDEODRIVER=x11 SDL_AUDIODRIVER=dummy LIBGL_ALWAYS_SOFTWARE=1
xvfb-run -a timeout 65s /usr/games/desmume-cli --disable-sound --disable-limiter \
  --console-type DEBUG --cflash-path "$work/card" "$rom" \
  >"$work/stdout.log" 2>"$work/stderr.log" || test "$?" = 124
tr -d '\r\n' <"$work/stdout.log" | grep -aoE \
  'PPBENCH,[^,[:space:]]+,[^,[:space:]]+(,[0-9-]+){7},[0-9a-fA-F]+,[01]' >"$work/rows.csv"
wc -l "$work/rows.csv"
grep -E ',(behavior_pass|hit_test_heap_fixed_pass|overall_pass),' "$work/rows.csv"
```

Exit 124 is the timeout after the scene. Require all 23 records and a
final 1 on each of the three flags. Give a slower host more time if needed.
If a wrapper stalls, start Xvfb separately and run the same timeout command
with DISPLAY and XAUTHORITY set to that server. The recorded test used this
second method. Recheck either recorded CSV from the root with
`python3 tools/repro/analyze_inrom.py docs/experiments/desmume-comparison/0.9.13/results.csv /tmp/pp-summary.csv /tmp/pp-checks.txt --expected-repeats 1 --require-correctness`.
