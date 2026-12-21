"""Marks lexicon adjectives and genitive rows that name a plant with 't' in column 4: tree parts after an adjective
take the tree sense (see parse_np: "trunk@tree"); a thing made of a plant takes "из" ("платье из свинохвоста"),
its parts keep the genitive ("листья свинохвоста"). Plant names come from build/raw_names.tsv (extract_raws.py).
Usage: mark_plants.py <raw_names.tsv> <lexicon.tsv> [...]   rewrites the lexicon files in place."""
import sys

plants = set()
for line in open(sys.argv[1], encoding="utf-8"):
    f = line.rstrip("\n").split("\t")
    if f[0] == "plant":
        for name in (f[1], f[3] if len(f) > 3 else ""):
            name = name.lower()
            if name:
                plants.add(name)
                plants.add(name.removesuffix(" tree"))
marked = 0
for path in sys.argv[2:]:
    out = []
    for line in open(path, encoding="utf-8", newline="").read().split("\n"):
        f = line.split("\t")
        if f[0] in ("a", "g") and len(f) in (3, 4) and f[1].lower() in plants and (len(f) == 3 or f[3] == ""):
            f = f[:3] + ["t"]
            marked += 1
        out.append("\t".join(f))
    open(path, "w", encoding="utf-8", newline="").write("\n".join(out))
print(f"{len(plants)} plant names, {marked} rows marked")
