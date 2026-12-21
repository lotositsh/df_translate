"""H6 count: split units that MISS while their whole sentence translates (after tools/corpus_sweep.py).
Writes build/wrap_real.txt (unit, whole) and prints the count."""
import os
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def flagged(name):
    return {l.split("\t")[1].rstrip("\n") for l in open(f"build/corpus_{name}.txt", encoding="utf-8") if "\t" in l}


whole_bad, split_bad = flagged("wrap_whole"), flagged("wrap_split")
pairs = [l.rstrip("\n").split("\t") for l in open("work/wrap_map.tsv", encoding="utf-8") if "\t" in l]
real = [(u, w) for u, w in pairs if u in split_bad and w not in whole_bad]
srcs = {w for _, w in real}
open("build/wrap_real.txt", "w", encoding="utf-8").write("".join(f"{u}\t{w}\n" for u, w in real))
print(f"whole sentences missing: {len(whole_bad)}; units MISS/LATIN with a translated whole: {len(real)} from {len(srcs)} sentences")
