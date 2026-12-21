"""Applies data/wiki/*.tsv (lexicon lines that follow the Russian DF wiki) to data/lexicon.tsv and data/lex/*.tsv.
Every existing n/a/g line whose key has an override is removed; the override lines go where the first one was.
Usage: apply_wiki.py   (idempotent: running it twice changes nothing)"""
import glob
import os

root = os.path.join(os.path.dirname(__file__), "..")
kinds = {}  # key -> line kind (n/a/g) -> lines; a later file replaces an earlier one's lines of the kinds it gives
for path in sorted(glob.glob(os.path.join(root, "data", "wiki", "*.tsv"))):
    mine = {}
    for line in open(path, encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        if len(f) >= 3 and f[0] in ("n", "a", "g"):
            mine.setdefault((f[1], f[0]), []).append(line.rstrip("\n"))
    for (key, kind), lines in mine.items():
        kinds.setdefault(key, {})[kind] = lines
over = {key: [l for kind in ("n", "a", "g") for l in ks.get(kind, [])] for key, ks in kinds.items()}
# flags after the Russian ("t": a plant, a thing made of it takes "из") stay with the key when an override line has none
flags = {}
for path in [os.path.join(root, "data", "lexicon.tsv")] + sorted(glob.glob(os.path.join(root, "data", "lex", "*.tsv"))):
    for line in open(path, encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        if f[0] in ("a", "g") and len(f) >= 4:
            flags[(f[0], f[1])] = f[3:]
for key, lines in over.items():
    for i, line in enumerate(lines):
        f = line.split("\t")
        if f[0] in ("a", "g") and len(f) == 3 and (f[0], key) in flags:
            lines[i] = "\t".join(f + flags[(f[0], key)])
placed, changed = set(), 0
for path in [os.path.join(root, "data", "lexicon.tsv")] + sorted(glob.glob(os.path.join(root, "data", "lex", "*.tsv"))):
    old = open(path, encoding="utf-8").read().split("\n")
    new = []
    for line in old:
        f = line.split("\t")
        key = f[1] if len(f) >= 3 and f[0] in ("n", "a", "g") else None
        if key in over:
            if key not in placed:
                placed.add(key)
                new.extend(over[key])
            continue
        new.append(line)
    if new != old:
        changed += 1
        open(path, "w", encoding="utf-8", newline="\n").write("\n".join(new))
missing = sorted(set(over) - placed)
print(f"{len(placed)} keys applied in {changed} files; {len(missing)} keys not in the lexicon: {missing[:20]}")
assert not missing, "an override must replace an existing entry (a new word belongs in data/lex)"
