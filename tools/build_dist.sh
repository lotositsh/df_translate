#!/bin/sh
# Builds the installable package in build/dist. Usage: sh tools/build_dist.sh
set -e
cd "$(dirname "$0")/.."
GAME="/d/steam/steamapps/common/Dwarf Fortress 975370"
DFHACK="$GAME"  # no DFHack on this PC: the chainloader dfhooks.dll in the game folder
PY=./.toolchain/venv/Scripts/python.exe

$PY tools/check_lex.py data/lexicon.tsv data/lex/*.tsv  # stops the build on a lexicon error
$PY -I tools/check_shadow.py  # a catch-all above a specific row stops the build
# dictionary lint (shape, flags, font, measured budgets, dead duplicates): errors stop the build, the log keeps warnings
$PY -I tools/check.py data/m1/*.tsv data/dict.tsv > build/check.log || { grep "^ERROR" build/check.log | head -20; tail -1 build/check.log; exit 1; }
sh tools/cargo.sh build --release
rm -rf build/dist
mkdir -p build/dist/dfrus build/dist/redist
cp hook/target/release/dfrus.dll build/dist/dfhooks_dfrus.dll
# dfhooks calls these by name: a lost #[no_mangle] leaves the game without fonts, flushes and dev commands
for f in dfhooks_init dfhooks_prerender dfhooks_sdl_event; do
  grep -a -q "$f" build/dist/dfhooks_dfrus.dll || { echo "export missing: $f"; exit 1; }
done
cat data/patterns_instruments.tsv data/patterns_books.tsv data/patterns_talk.tsv data/patterns_origin.tsv data/patterns.tsv data/patterns_ann.tsv data/patterns_desc.tsv data/patterns_gen.tsv data/patterns_you.tsv data/patterns_thoughts.tsv data/patterns_legends.tsv data/patterns_beasts.tsv data/patterns_artforms.tsv data/patterns_items.tsv data/patterns_app.tsv data/patterns_last.tsv > build/dist/dfrus/patterns.tsv
cp data/names.tsv build/dist/dfrus/
cat data/lexicon.tsv data/lex/*.tsv > build/dist/dfrus/lexicon.tsv 2>/dev/null || cp data/lexicon.tsv build/dist/dfrus/
# accepted batches first, hand-written dict last (later rows win in the hook)
cat data/m1/*.tsv data/dict.tsv > build/dist/dfrus/dict.tsv 2>/dev/null || cp data/dict.tsv build/dist/dfrus/dict.tsv
printf 'lang=ru\r\n' > build/dist/dfrus/config.txt
$PY tools/make_font.py "$GAME/data/art" build/dist/dfrus/fonts
# MIT chainloader from the local DFHack install; -p keeps its date so DFHack's launcher can still update it
cp -p "$DFHACK/dfhooks.dll" build/dist/redist/dfhooks.dll
cp redist/dfhooks-LICENSE.txt build/dist/redist/
# Windows PowerShell 5.1 reads BOM-less scripts as ANSI: ship them as UTF-8 with BOM and CRLF
for f in scripts/*.ps1; do
  $PY -I -c "import sys; s=open(sys.argv[1],encoding='utf-8-sig').read(); open(sys.argv[2],'w',encoding='utf-8-sig',newline='\r\n').write(s)" "$f" "build/dist/$(basename "$f")"
done
sed 's/$/\r/' scripts/install.cmd > build/dist/install.cmd
if [ -f README.md ]; then cp README.md build/dist/; fi
echo "dist ready: build/dist"
