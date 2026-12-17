#!/usr/bin/env bash
set -euo pipefail
source /gui/prepare_run.sh
prepare_melonds_run "/gui/$GUI_CASE/run" "/gui/$GUI_CASE/seed.toml" /opt/melonds/usr/bin/portable
xd() { LD_LIBRARY_PATH=/gui/tools/usr/lib/x86_64-linux-gnu /gui/tools/usr/bin/xdotool "$@"; }
/opt/melonds/AppRun --boot always /gui/PocketPhysics-improved.nds > "/gui/$GUI_CASE/emulator.log" 2>&1 &
emu_pid=$!
trap 'kill -INT "$emu_pid" 2>/dev/null || true; wait "$emu_pid" || true' EXIT
wid=$(xd search --sync --onlyvisible --name melonDS | head -1)
xd windowfocus "$wid"
sleep 13
xd getwindowgeometry --shell "$wid"
height=$(xd getwindowgeometry --shell "$wid" | awk -F= '$1=="HEIGHT" {print $2}')
width=$(xd getwindowgeometry --shell "$wid" | awk -F= '$1=="WIDTH" {print $2}')
[[ "$width" == 256 && "$height" -ge 384 && "$height" -le 420 ]]
bottom=$((height-192))
xd keydown x
sleep 0.25
xd keyup x
sleep 7
click() {
    xd mousemove --window "$wid" "$1" "$((bottom+$2))" mousedown 1
    sleep .30
    xd mouseup 1
    sleep .85
}
snap() { cp "/gui/$GUI_CASE/Xvfb_screen0" "/gui/$GUI_CASE/$1.xwd"; }
click 244 110
snap load
case "$GUI_CASE" in
  canceldelete)
    click 87 24; click 102 137; snap cancel ;;
  badload)
    click 44 40; snap error; click 120 103
    click 244 130; click 190 77; click 190 77; click 154 154; snap saved ;;
  blocksave)
    click 44 40; click 244 130; click 154 154; click 73 103; snap error; click 120 103
    click 244 130; click 190 77; click 154 154; snap saved ;;
  ordinary)
    click 44 40; snap loaded; click 244 130; click 154 154; click 73 103; snap saved; click 244 110; snap reopened ;;
esac
sleep 3
