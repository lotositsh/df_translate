#!/bin/sh
# Starts a new adventurer (dwarf hero of the first human civilization, no tutorial, every screen accepted as offered) in the world
# «Зловещие планеты» (region5) from the main menu, Russian on. The dev capture (dfrus/capture.txt) collects the English
# left on the creation screens. Usage: sh tools/adv_start.sh
cd "$(dirname "$0")/.." || exit 1
export PYTHONIOENCODING=utf-8
./.toolchain/venv/Scripts/python.exe tools/drive.py "t=Новая игра в готовом мире" w=3 "t=Зловещие планеты" w=25 \
  "t=Приключенец" w=20 "t=Герой" w=1 "t=С обучением" w=1 "t=Обычная сложность" w=1 "t=К созданию персонажа" w=4 \
  "t=Дварф" w=1 "t=Выбрать дварфа" w=3 "t=Из " w=1 "t=Выбрать: " w=3 \
  "t=Принять биографию" w=2 "t=Принять атрибуты и навыки" w=2 "t=Принять облик" w=2 "t=Принять характер" w=2 \
  "t=Взять снаряжение" w=2 "t=К приключениям готовы!" w=4 "t=Вперёд!" w=25 >/dev/null
./.toolchain/venv/Scripts/python.exe tools/drive.py d | sed -n '/^ *[0-9]/p' | head -12
