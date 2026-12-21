#!/bin/sh
# Dev only: DFHack next to dfrus in the test game, for tools/spawn.lua (arena items, statues, engravings).
# Usage: sh tools/dfhack.sh on|off|run "<dfhack command>"
# on: copies the local DFHack 53.17-r1 (left in the other Steam folder) into the game; off: removes it again.
# The game must be closed for on/off. DFHack is never part of the release package.
set -e
GAME="/d/steam/steamapps/common/Dwarf Fortress 975370"
SRC="/d/steam/steamapps/common/Dwarf Fortress"
case "$1" in
  on)
    [ -d "$GAME/hack" ] || cp -r "$SRC/hack" "$GAME/hack"
    cp "$SRC/dfhooks_dfhack.ini" "$GAME/"
    mkdir -p "$GAME/dfhack-config/scripts"
    cp "$(dirname "$0")/spawn.lua" "$GAME/dfhack-config/scripts/dfrus-spawn.lua"
    # user 2026-12-04 "Моды отключи": no DFHack overlays or tools on screen, only the scripting core for spawn.lua
    mkdir -p "$GAME/dfhack-config/init"
    for f in dfhack.init onMapLoad.init; do
      printf 'disable overlay buildingplan burrow logistics preserve-rooms\n' > "$GAME/dfhack-config/init/$f"
    done
    echo "DFHack on" ;;
  off)
    rm -rf "$GAME/hack" "$GAME/dfhack-config" "$GAME/dfhooks_dfhack.ini" "$GAME/stonesense"
    echo "DFHack off" ;;
  run)
    shift
    cd "$GAME" && ./hack/dfhack-run.exe "$@" ;;
  *) echo "usage: dfhack.sh on|off|run <command>"; exit 2 ;;
esac
