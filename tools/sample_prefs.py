"""Whole preference sentences the unit sheet builds from the raws: "He likes <creature plural> for their <PREFSTRING>."
for every creature and every one of its PREFSTRING tokens (raws read-only). Writes work/pref_sents.txt (a corpus of
tools/corpus_sweep.py): a PREFSTRING is never shown alone, so it is measured inside its sentence."""
import glob, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAWS = r"D:\steam\steamapps\common\Dwarf Fortress 975370\data\vanilla"
out = set()
for p in glob.glob(os.path.join(RAWS, "**", "objects", "creature_*.txt"), recursive=True):
    for block in re.split(r"\[CREATURE:", open(p, encoding="latin-1").read())[1:]:
        name = re.search(r"\[NAME:([^:\]]+):([^:\]]+):", block)
        if not name:
            continue
        for pref in re.findall(r"\[PREFSTRING:([^\]]+)\]", block):
            out.add(f"He likes {name.group(2)} for their {pref}.")
open(os.path.join(ROOT, "work", "pref_sents.txt"), "w", encoding="utf-8").write("\n".join(sorted(out)) + "\n")
print(len(out), "sentences")
