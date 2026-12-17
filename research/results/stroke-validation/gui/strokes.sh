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
draw() {
    xd mousemove --window "$wid" "$1" "$((bottom+$2))" mousedown 1
    shift 2
    sleep .60
    while [ "$#" -gt 0 ]; do
        xd mousemove --window "$wid" "$1" "$((bottom+$2))"
        shift 2
        sleep .22
    done
    xd mouseup 1
    sleep 1
}
click 12 181
case "$GUI_CASE" in
  tiny) draw 55 35 55 35 56 36 57 37 ;;
  repeated) draw 35 35 35 35 80 35 80 35 80 95 35 95 35 35 ;;
  crossed) draw 35 35 110 110 35 110 110 35 35 35 ;;
  narrow) draw 35 35 170 35 170 38 35 38 35 35 ;;
  flat) draw 35 35 115 35 175 35 85 35 35 35 ;;
  fast) xd mousemove --window "$wid" 35 "$((bottom+35))" mousedown 1 mousemove --window "$wid" 110 "$((bottom+95))" mouseup 1; sleep 2 ;;
  long) points=()
        for ((i=1;i<=86;i++));do points+=("$((25+2*i))" "$((50+20*(i%2)))");done
        draw 25 50 "${points[@]}" ;;
esac
snap drawn
click 244 130
click 190 77
click 190 77
click 154 154
sleep 3
snap saved
click 244 110
click 44 40
snap reopened
sleep 2
