#!/usr/bin/env python3
"""Package a checked, uninstrumented improved build for a short console test."""

import argparse
import hashlib
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = ROOT / "research-artifacts"
GAME = "PocketPhysics-improved.nds"
GRAVITY = (
    '<?xml version="1.0"?>\n<ppsketch><author>Pocket Physics test</author><image>'
    + "/" * 8192
    + '</image>\n<world gravity_x="0" gravity_y="2">'
    '<circle id="1" type="dynamic" x="75" y="80" radius="9" rotation="0"/>'
    "</world>\n</ppsketch>\n"
).encode()
GUIDE = """Pocket Physics on Nintendo DS  |  About five minutes

1. Back up your card. Use a card and launcher that already run DS homebrew.
   Copy only PocketPhysics-improved.nds from this folder to the card.
   Eject the card, insert it into the DS and launch the game as usual.
   Press a button at the title screen.

2. Draw a long, slow line. Listen for a continuous pen sound until you lift
   the stylus.
   Tap the second button down on the right (fixed), then the rectangle
   at bottom left. Drag out a wide, flat floor near the bottom. Switch to
   the top right button (movable), then the circle at bottom left. Draw a
   ball above the floor. Tap Play at bottom right. Does the ball fall and
   hit the floor? Pause there, try the four-arrow move tool, then tap the
   square above Play to stop. Check that the starting layout comes back.

3. Find the folder (Load) and disk (Save) on the right. If both are missing,
   report that storage was unavailable. Skip the remaining steps.
   Tap Save, type pp and accept. Pick another name if pp exists.
   Draw an extra shape. Save under the same name and choose No. Open Load.
   Check the preview and open your sketch. The extra shape should be gone.

4. Draw another shape. Save to your test name and choose Yes. Wait until
   saving finishes. Power off, restart the game and load that sketch.
   Check that the preview has color and the new shape is still there.

If you see an error, stop and note the last tap. Keep the .pp file and any
.pp.bak or .pp.tmp beside it. Leave your original files alone.

Optional sideways gravity check

Copy optional/gravity.pp to data/pocketphysics/sketches/ on the card.
If your earlier save went into pocketphysics/sketches/ instead, use that
folder. Skip this step if gravity.pp already exists. Eject the card.
Open gravity in Load. The supplied preview is blank. Press Play and the
circle should move right. Press Stop. Save under a fresh name, restart
and reopen the copy. Look for a color preview and movement to the right.

Reply with whatever you manage to check. A photo is useful if anything fails.

Console and flashcart or launcher (version if known)
Play, touch and both screens
Sound during a long stroke and after lifting the pen
Preview and choosing No
Choosing Yes and reopening after power-off
Optional sideways gravity
Any problem and last tap

Game file  PocketPhysics-improved.nds
SHA-256    {digest}
"""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def package(rom, output):
    data = rom.read_bytes()
    expected = re.search(
        r'^EXPECTED_SHA="([a-f0-9]{64})"$',
        (ROOT / "tools/repro/test_v06_perf.sh").read_text(),
        re.MULTILINE,
    )
    if not expected or digest(data) != expected.group(1):
        raise SystemExit(
            "Expected the current improved game ROM. Check test_v06_perf.sh."
        )
    files = {
        "gpl-3.0.txt": (ROOT / "gpl-3.0.txt").read_bytes(),
        "SOURCE.txt": (b"Pocket Physics by 0xtob, modified by the lpla fork (GPLv3).\n"
                       b"https://github.com/lpla/pocketphysics - see docs/build-guide.md\n"
                       b"Use the full history and the tag accompanying your download.\n"),
        GAME: data,
        "optional/gravity.pp": GRAVITY,
        "START-HERE.txt": GUIDE.format(digest=digest(data)).encode(),
    }
    files["SHA256SUMS"] = "".join(
        f"{digest(content)}  {name}\n" for name, content in files.items()
    ).encode()
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w") as archive:
        for name, content in files.items():
            entry = ZipInfo(name)
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, content, compress_type=ZIP_DEFLATED)
    with ZipFile(output) as archive:
        for name, content in files.items():
            if archive.read(name) != content:
                raise SystemExit(f"Archive verification failed for {name}")
    print(f"{digest(output.read_bytes())}  {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--rom",
        type=Path,
        default=ARTIFACTS / "build/v06-blocksds-perf/pocketphysics-v0.6-blocksds.nds",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ARTIFACTS / "hardware-smoke/PocketPhysics-DS-test-kit.zip",
    )
    args = parser.parse_args()
    package(args.rom, args.output)
