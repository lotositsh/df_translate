"""Professions as nouns, so a unit named by its profession declines in any sentence ("The speardwarf stabs the goblin"
-> "Копейщик колет гоблина"). Source: the game's profession names (Spearman...) and the race forms in the raws
([PROFESSION_NAME:SPEARMAN:speardwarf:speardwarves], read-only). Russian: the wiki terms already used in data/dict.tsv.
Writes data/lex/l041_professions.tsv (keys already in the lexicon are skipped).
Run: .toolchain/venv/Scripts/python.exe tools/gen_professions.py"""
import glob, os, re
import pymorphy3

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAWS = r"D:\steam\steamapps\common\Dwarf Fortress 975370\data\vanilla"
m = pymorphy3.MorphAnalyzer()
CASES = ["nomn", "gent", "datv", "accs", "ablt", "loct"]
# profession token -> (English base singular, plural, Russian noun)
BASE = {"SPEARMAN": ("spearman", "spearmen", "копьеносец"), "AXEMAN": ("axeman", "axemen", "топорщик"),
        "BOWMAN": ("bowman", "bowmen", "лучник"), "CROSSBOWMAN": ("crossbowman", "crossbowmen", "арбалетчик"),
        "FISHERMAN": ("fisherman", "fishermen", "рыбак"), "HAMMERMAN": ("hammerman", "hammermen", "молотобоец"),
        "MACEMAN": ("maceman", "macemen", "булавоносец"), "PIKEMAN": ("pikeman", "pikemen", "пикинёр"),
        "SWORDSMAN": ("swordsman", "swordsmen", "мечник"), "CRAFTSMAN": ("craftsman", "craftsmen", "ремесленник"),
        "WRESTLER": ("wrestler", "wrestlers", "борец"), "RECRUIT": ("recruit", "recruits", "рекрут"),
        "LASHER": ("lasher", "lashers", "бичеватель"), "MASTER_BOWMAN": ("elite bowman", "elite bowmen", "элитный лучник"),
        "MASTER_CROSSBOWMAN": ("elite crossbowman", "elite crossbowmen", "элитный арбалетчик")}


def forms(ru):
    words = ru.split()
    noun = next(x for x in m.parse(words[-1]) if "NOUN" in x.tag)
    out = []
    for num in ("sing", "plur"):
        for c in CASES:
            c2 = "gent" if c == "accs" else c  # animate: accusative = genitive
            w = [noun.inflect({c2, num}).word]
            for a in words[:-1]:
                adj = next(x for x in m.parse(a) if "ADJF" in x.tag)
                w.insert(0, adj.inflect({c2, num} | ({"masc"} if num == "sing" else set())).word)
            out.append(" ".join(w))
    return out


known = set()
for p in [os.path.join(ROOT, "data", "lexicon.tsv")] + glob.glob(os.path.join(ROOT, "data", "lex", "*.tsv")):
    if p.endswith("l041_professions.tsv"):
        continue
    for l in open(p, encoding="utf-8"):
        f = l.split("\t")
        if f[0] == "n" and len(f) > 2:
            known.add(f[1])
rows = {}
for k, (sg, pl, ru) in BASE.items():
    rows[sg] = (pl, ru)
for p in glob.glob(os.path.join(RAWS, "**", "objects", "creature_*.txt"), recursive=True):
    for tok, sg, pl in re.findall(r"\[PROFESSION_NAME:([A-Z_]+):([^:\]]+):([^:\]]+)\]", open(p, encoding="latin-1").read()):
        assert tok in BASE, tok  # a new profession in the raws needs its Russian here
        rows[sg.lower()] = (pl.lower(), BASE[tok][2])
out = ["# professions as nouns (tools/gen_professions.py): base names and race forms from the raws"]
for sg, (pl, ru) in rows.items():
    if sg in known:
        continue
    f = forms(ru)
    assert len(f) == 12 and all(f), (sg, f)
    out.append(f"n\t{sg}\t{pl}\tma\t{'|'.join(f)}")
open(os.path.join(ROOT, "data", "lex", "l041_professions.tsv"), "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
print(len(out) - 1, "rows")
