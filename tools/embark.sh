#!/bin/sh
# Dev: from the main menu (game running, dev=1, Russian, 1920x1080 window) to the embark "prepare carefully" screen
# in the region4 world (a forest site; the clicks are client pixels of this PC's window). Usage: sh tools/embark.sh
set -e
cd "$(dirname "$0")/.."
PY=./.toolchain/venv/Scripts/python.exe
D() { PYTHONIOENCODING=utf-8 $PY tools/drive.py "$@" > /dev/null; }
C() { powershell -ExecutionPolicy Bypass -File tools/game.ps1 click "$1" "$2" > /dev/null; }
on() { until PYTHONIOENCODING=utf-8 $PY tools/drive.py 2>/dev/null | grep -q "$1"; do sleep 2; done; }
D "t=Новая игра в готовом мире" w=3
D "t=Мир: Оспазмон"
on "Крепость"
D "t=Крепость"
on "Найти место высадки"
sleep 2
C 958 332   # no tutorial
C 948 364   # OK on the advice box
C 860 560   # the region
C 1458 1036 # embark here
C 900 450   # the site
on "Принять"
D "t=Принять"
on "Тщательно готовиться к пути"
D "t=Тщательно готовиться к пути" w=3
