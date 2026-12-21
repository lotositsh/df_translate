"""Writes data/lex/l036_plant_parts.tsv: the nouns that name a part of a plant ("p leaf"), from the plant raws'
growth names (their last word), seeds and tree parts. After a plant they keep the genitive ("листья свинохвоста");
anything else is made of the plant ("платье из свинохвоста"). Usage: plant_parts.py <game data/vanilla folder>"""
import glob, os, re, sys
words = {"seed", "seeds", "pit", "pits", "bean", "beans", "trunk", "trunks", "branch", "branches", "twig", "twigs",
         "root", "roots", "cap", "caps", "bark", "plant", "plants", "sapling", "saplings", "shrub", "shrubs"}
for f in glob.glob(os.path.join(sys.argv[1], "vanilla_plants", "objects", "*.txt")):
    for m in re.finditer(r"\[GROWTH_NAME:([^:\]]+):([^:\]]+)", open(f, encoding="latin-1").read()):
        for name in m.groups():
            if name not in ("STP", "NP"):
                words.add(name.split()[-1])
out = os.path.join(os.path.dirname(__file__), "..", "data", "lex", "l036_plant_parts.tsv")
open(out, "w", encoding="utf-8", newline="\n").write("# parts of a plant (tools/plant_parts.py)\n" + "".join(f"p\t{w}\n" for w in sorted(words)))
print(len(words), "plant part words")
