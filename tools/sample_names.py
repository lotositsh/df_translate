"""Name glosses as the embark site panel, the world map and the unit sheet draw them (user report U6): one compound of a
front word and a rear word of the language list ("Kinthief", "Westmines"), quoted after a native name. Every front word
once and every rear word once (data/names.tsv places: F front, R rear). Writes work/name_glosses.txt (a corpus of
tools/corpus_sweep.py)."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
front, rear = [], []
for l in open(os.path.join(ROOT, "data", "names.tsv"), encoding="utf-8"):
    f = l.rstrip("\n").split("\t")
    if f[0] in ("h", "m") and len(f) > 2 and f[1].isalpha():
        if "F" in f[2]:
            front.append(f[1])
        if f[0] == "h" and "R" in f[2]:
            rear.append(f[1])
front, rear = sorted(set(front)), sorted(set(rear))
out = set()
for i, w in enumerate(front):
    out.add(f'Ral Tunom, "{(w + rear[(i * 7) % len(rear)]).capitalize()}"')
for i, w in enumerate(rear):
    out.add(f'"{(front[(i * 11) % len(front)] + w).capitalize()}"')
open(os.path.join(ROOT, "work", "name_glosses.txt"), "w", encoding="utf-8").write("\n".join(sorted(out)) + "\n")
print(len(out), "glosses;", len(front), "front words,", len(rear), "rear words")
