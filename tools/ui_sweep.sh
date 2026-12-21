#!/bin/sh
# Measures the whole interface at once: every exe string that looks like on-screen text, through the translator.
# Usage: sh tools/ui_sweep.sh   -> build/ui_sweep.txt (OK/MISS per line), prints the counts and the misses by theme.
# Run it before saying an area is done and before every release, not after the user finds a gap.
set -e
cd "$(dirname "$0")/.."
grep -a -E "^[A-Z][A-Za-z' ,/()-]*[a-z][A-Za-z' ,/()!?.:-]*$" work/exe_runs.txt \
  | grep -a -v -E "_|[A-Z]{3,}[a-z]|[a-z][A-Z]|\.(cpp|txt|png|dll)|^[A-Z][a-z]+[A-Z]" \
  | awk 'length>=3 && length<80' | sort -u > build/ui_sweep_in.txt
(cd hook && PROBE="$(pwd)/../build/ui_sweep_in.txt" CARGO_TARGET_DIR="$(pwd)/target_lead" sh ../tools/cargo.sh test --release probe -- --nocapture 2>/dev/null) \
  | grep -a -E "^(OK|MISS)" > build/ui_sweep.txt
echo "lines $(wc -l < build/ui_sweep_in.txt), OK $(grep -c '^OK' build/ui_sweep.txt), MISS $(grep -c '^MISS' build/ui_sweep.txt)"
# whole labels (no trailing slot word), the class worth fixing first
grep -a '^MISS' build/ui_sweep.txt | cut -c6- | grep -a -v -i -E "error|crash|load game|unrecognized|invalid|token|lua|fmod|warning:|failed|null|overflow|could not|file" \
  | grep -a -v -E " (a|an|the|of|to|in|on|by|for|with|from|and|or|as|at|is|was|that|you|your|my|me|we)$" | awk 'length>=4' > build/ui_sweep_miss.txt
echo "label-like misses: $(wc -l < build/ui_sweep_miss.txt) (build/ui_sweep_miss.txt)"
# work/exe_runs.txt cuts strings at 80 chars: those count as translated when a dictionary key starts with them
grep -a -E "^[A-Z]" work/exe_runs.txt | awk 'length==80' | sort -u > build/ui_sweep_cut.txt
cat data/m1/*.tsv data/dict.tsv | cut -f1 | python -c "
import sys,bisect
ks=sorted(l.rstrip('\n') for l in sys.stdin)
cut=[l.rstrip('\n').rstrip() for l in open('build/ui_sweep_cut.txt',encoding='utf-8',errors='replace')]
bad=[c for c in cut if not ((i:=bisect.bisect_left(ks,c))<len(ks) and ks[i].startswith(c))]
open('build/ui_sweep_cut_miss.txt','w',encoding='utf-8').write(chr(10).join(bad))
print(f'cut at 80: {len(cut)}, no dictionary key: {len(bad)} (build/ui_sweep_cut_miss.txt)')"
