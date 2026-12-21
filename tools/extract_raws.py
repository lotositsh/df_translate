"""Lists the nouns and material names of the vanilla raws (read-only) for the lexicon (M2).
Usage: extract_raws.py <game data/vanilla dir> <out.tsv>
Out: kind <TAB> en_sg <TAB> en_pl <TAB> en_adj <TAB> source, unique by (kind, en_sg)."""
import os, re, sys
TOK = re.compile(r"\[([A-Z_0-9]+)((?::[^\]]*)*)\]")
# token -> (kind, which args are sg, pl, adj); STP = standard plural marker in raws
RULES = {
    "NAME": None,  # depends on the object type, see below
    "CASTE_NAME": ("creature", 0, 1, 2), "GENERAL_CHILD_NAME": ("creature", 0, 1, None),
    "GENERAL_BABY_NAME": ("creature", 0, 1, None), "GROWTH_NAME": ("plant", 0, 1, None),
    "BP": ("bodypart", 1, 2, None),
}
OBJ_KIND = {"CREATURE": "creature", "PLANT": "plant", "COLOR": "color", "SHAPE": "shape", "POSITION": "position"}
# other object headers end the previous object, so their [NAME] is not misread
OTHER = ("ENTITY", "BUILDING_WORKSHOP", "BUILDING_FURNACE", "REACTION", "BODY", "BODY_DETAIL_PLAN", "TISSUE_TEMPLATE", "INTERACTION", "LANGUAGE", "SYMBOL", "TRANSLATION", "WORD")
rows, seen = [], set()

def add(kind, sg, pl, adj, src):
    if not sg or sg.upper() == sg and "_" in sg or (kind, sg) in seen:
        return
    if pl == "STP":
        pl = sg + "s"
    seen.add((kind, sg))
    rows.append((kind, sg, pl or "", adj or "", src))

for dirpath, _, files in os.walk(sys.argv[1]):
    if "graphics" in dirpath or "examples" in dirpath:
        continue
    for fn in sorted(files):
        if not fn.endswith(".txt"):
            continue
        obj, plant, fileobj = None, {}, ""
        for m in TOK.finditer(open(os.path.join(dirpath, fn), encoding="latin-1").read()):
            tok, args = m.group(1), m.group(2).split(":")[1:]
            if tok == "COLOR" and args and args[0].isdigit():
                pass  # [COLOR:fg:bg:br] is a display color inside another object, not a color object
            elif tok == "OBJECT":
                fileobj = args[0] if args else ""
            elif tok in OTHER and fileobj not in ("CREATURE", "PLANT", "INORGANIC", "MATERIAL_TEMPLATE"):
                # in those files [BODY_DETAIL_PLAN:...], [BODY:...] etc. are references inside the object
                obj = None
            elif tok in OBJ_KIND or tok.startswith("ITEM_") or tok in ("INORGANIC", "MATERIAL_TEMPLATE"):
                obj = tok
            get = lambda i: args[i] if i is not None and i < len(args) else ""
            if tok == "NAME" and obj:
                kind = "item" if obj.startswith("ITEM_") else OBJ_KIND.get(obj)
                if kind == "plant":
                    if plant:  # previous plant had no [ADJ] (grasses): keep it anyway
                        add("plant", plant["sg"], plant.get("pl"), "", fn)
                    plant = {"sg": get(0)}
                elif kind:
                    add(kind, get(0), get(1), get(2), fn)
            elif tok == "ALL_NAMES" and obj == "PLANT":  # grasses: one name for sg, pl and adj
                add("plant", get(0), get(0), "", fn)
            elif tok == "NAME_PLURAL" and plant:
                plant["pl"] = get(0)
            elif tok == "ADJ" and plant:
                add("plant", plant["sg"], plant.get("pl"), get(0), fn)
                plant = {}
            elif tok in ("STATE_NAME_ADJ", "STATE_NAME") and obj in ("INORGANIC", "MATERIAL_TEMPLATE", "CREATURE", "PLANT") and get(0) in ("ALL_SOLID", "SOLID", "LIQUID", "ALL"):
                # creature and plant materials too: wool, silk, wine, flour, oil...
                add("material", get(1), "", "", fn)
            elif tok == "IS_GEM":  # gems are named here: [IS_GEM:red diamond:STP:OVERWRITE_SOLID]
                add("material", get(0), get(1), "", fn)
            elif tok == "PREFSTRING":  # why a creature is liked: "geese for their formation flying"
                add("prefstring", get(0), "", "", fn)
            elif tok in RULES and RULES[tok]:
                kind, s, p, a = RULES[tok]
                add(kind, get(s), get(p), get(a), fn)
        if plant:
            add("plant", plant["sg"], plant.get("pl"), "", fn)

with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as out:
    for r in sorted(rows):
        out.write("\t".join(r) + "\n")
counts = {}
for r in rows:
    counts[r[0]] = counts.get(r[0], 0) + 1
print(len(rows), counts)
