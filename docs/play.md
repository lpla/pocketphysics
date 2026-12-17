# Play Pocket Physics

[Download the DS test kit](https://github.com/lpla/pocketphysics/releases/download/research-2026-12-17/PocketPhysics-DS-test-kit.zip)
and unzip it. Use **PocketPhysics-improved.nds**. Keep the optional sketch
and the other files on your computer for now. Back up any existing sketches.

## Start the game

- **Nintendo DS** — Use a flashcart or launcher already set up for DS homebrew.
  Copy the NDS file to the card, eject it safely, start it from the launcher
  and press a button at the title screen.
- **Computer** — In [melonDS 1.1](https://github.com/melonDS-emu/melonDS/releases/tag/1.1)
  choose DS mode and use File → Open ROM to select the NDS. Use the mapped
  A button on the title screen. Click and drag on the lower display.
  For saves, before launching enable the homebrew DLDI virtual SD card in
  the emulator's emulation settings. Use a new image and sync only to an
  empty test folder. Quit normally before checking files or adding a sketch.
  Never point sync at your only copy of a real card.

## First drawing

![Lower screen with toolbar and an example sketch](../research/results/stroke-validation/gui/repeated/reopened.png)

1. Use the pencil at bottom left and draw a long, slow line. The pen sound
   should stop when you lift the stylus. Avoid crossing your line.
2. Tap the **second button down on the right** for fixed objects. Choose the
   rectangle at bottom left. Drag a wide, shallow floor across the lower half.
3. Switch to the **top right** button for movable objects. Select the circle
   next to the rectangle and drag out a ball above the floor.
4. Tap the arrow at bottom right to play. The ball should fall onto the floor.
   Tap there again to pause. Try the four-arrow move tool. The square above
   Play stops the simulation and restores the starting layout.

## Save a test without risking an old drawing

The folder and disk on the right mean Load and Save. If both are missing,
the game could not mount storage. You can still try drawing. Report your
launcher or emulator settings and skip the save test.

1. Save under a **new** name, for example `pp`. Add a circle and save to
   the same name. Choose **No**, then Load. The preview should have color.
   Open it. The extra circle should be gone.
2. Add the circle again and save to the same name. Choose **Yes**. Wait
   until the save finishes. Restart the game completely, without a save
   state, and load it. The circle should still be there.
3. Optional steps cover [sideways gravity and physical measurements](real-hardware.md).
   Use a separate card or virtual folder for historical builds.

If saving fails, stop writing to the card. Copy the whole sketches directory
to your computer, including any .pp.tmp or .pp.bak. The backup may contain
the previous version. The temporary file may be incomplete. Keep the
originals. Try a copy under a fresh .pp name on a test volume.
A damaged thumbnail can appear blank even if the drawing still opens.

## Report what happened

Copy the lines below into your reply to the maintainer or a report with
your test results. One failed step is useful even if you stop there.
Include a photo or the test sketch only if you are comfortable sharing it.

```text
Game file and release tag
Console and flashcart/launcher, or emulator version and operating system
Drawing / both screens / play / pause / stop
Sound during a stroke and after lifting
Preview and choosing No
Choosing Yes and loading after restart
Optional gravity
First unexpected result and last tap
```
