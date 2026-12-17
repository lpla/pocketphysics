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
case "$GUI_CASE" in
new*)
    click 244 130
    click 190 77
    click 190 77
    click 154 154 ;;
delete*)
    click 244 110
    click 87 24
    click 102 137
    click 87 24
    click 151 137 ;;
*)
    click 244 110
    click 44 40
    click 244 130
    click 103 154
    click 244 130
    click 154 154
    if [[ "$GUI_CASE" == decline* ]]; then click 174 103; else click 73 103; fi ;;
esac
sleep 7
