#!/bin/sh
# Every generated data file must come out of its generator unchanged: a row written into the output by hand is lost on
# the next run (found 2026-11-20: 33 rows in patterns_legends.tsv, 21 in patterns_desc.tsv).
# Usage: sh tools/check_generated.sh   (run with a clean data/ tree; prints the generators whose output differs)
cd "$(dirname "$0")/.."
PY=python; VPY=.toolchain/venv/Scripts/python.exe
git diff --quiet -- data || { echo "data/ has uncommitted changes: commit first"; exit 2; }
bad=0
for g in tools/gen_patterns.py tools/gen_desc.py tools/gen_traits.py tools/gen_thoughts.py tools/gen_talk.py \
         tools/gen_books.py tools/gen_appearance.py tools/gen_origin.py tools/gen_divine.py tools/gen_instruments.py \
         tools/gen_sites.py tools/gen_you.py tools/gen_materials.py tools/gen_professions.py tools/gen_names.py tools/gen_buildings.py tools/gen_proc_items.py \
         work/gen_legends.py work/gen_artforms.py work/gen_items.py work/gen_beasts.py work/gen_books.py work/gen_night.py; do
    [ -f "$g" ] || continue
    $VPY -I "$g" > /dev/null 2>build/check_generated.err || { echo "FAILED to run: $g ($(tail -1 build/check_generated.err))"; bad=1; }
    if ! git diff --quiet -- data; then
        echo "DIFFERS: $g -> $(git diff --stat -- data | tail -1)"
        git diff --stat -- data | head -5
        git checkout -q -- data
        bad=1
    fi
done
[ $bad = 0 ] && echo "all generated files reproduce"
exit $bad
