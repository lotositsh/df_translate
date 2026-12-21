#!/bin/sh
# Dev: from the main menu (game running, dev=1, Russian) into a small arena with one creature, ready for
# tools/spawn.lua (sh tools/dfhack.sh run dfrus-spawn ...). Usage: sh tools/arena.sh
set -e
cd "$(dirname "$0")/.."
PY=./.toolchain/venv/Scripts/python.exe
D() { PYTHONIOENCODING=utf-8 $PY tools/drive.py "$@" > /dev/null; }
D "t=Арена испытаний" w=3
D "t=Малая арена" w=1 "t=Создать арену"
# the arena loads for a while: wait for its hint row
until sh tools/dfhack.sh run lua "print(dfhack.world.isArena() and dfhack.isMapLoaded())" 2>/dev/null | grep -q true; do sleep 2; done
sleep 3
# the toolbar's first button (create creature), the first creature in the list, then place it in the middle
powershell -ExecutionPolicy Bypass -File tools/game.ps1 click 728 1050 > /dev/null
D "t=Создать" w=1
powershell -ExecutionPolicy Bypass -File tools/game.ps1 click 960 540 > /dev/null
D k=1b w=1
sh tools/dfhack.sh run lua "print(#df.global.world.units.active .. ' creature(s) in the arena')"
