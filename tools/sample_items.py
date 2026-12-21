"""Item names as the unit sheet, stocks and the embark items screen draw them alone: "<material> <item>" for every raws
item (singular and plural) x one material of each class, every material x a few items, the organ meats
("prepared <creature> <organ>"), and the item marks around a name (quality - + * ≡ ☼ (CP437 15, written as \x0f), decoration « », foreign ( ),
wear x X XX). Raws read-only. Writes work/item_names.txt (a corpus of tools/corpus_sweep.py; user reports U1, U9)."""
import glob, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAWS = r"D:\steam\steamapps\common\Dwarf Fortress 975370\data\vanilla"


def raws(pattern):
    for p in sorted(glob.glob(os.path.join(RAWS, "**", "objects", pattern), recursive=True)):
        yield open(p, encoding="latin-1").read()


items = set()  # (sg, pl, adjective)
for t in raws("item_*.txt"):
    for kind, block in re.findall(r"\[ITEM_(\w+):\w+\](.*?)(?=\[ITEM_|\Z)", t, re.S):
        if kind == "FOOD":
            continue
        m = re.search(r"\[NAME:([^:\]]+):([^:\]]+)", block)
        # W7: the raws ADJECTIVE goes before the material ("giant iron axe blades", "large, serrated iron discs")
        adj = re.search(r"\[ADJECTIVE:([^\]]+)\]", block)
        if m:
            items.add((m.group(1), m.group(2), adj.group(1) + " " if adj else ""))
            if kind == "GLOVES":  # gloves are drawn with their hand
                items |= {("left " + m.group(1), "left " + m.group(2), ""), ("right " + m.group(1), "right " + m.group(2), "")}

# material adjectives by class: the item name takes STATE_ADJ (woods: "saguaro rib", gems: "pipe opal")
mats = {}
for t in raws("inorganic_*.txt"):
    for name, block in re.findall(r"\[INORGANIC:([^\]]+)\](.*?)(?=\[INORGANIC:|\Z)", t, re.S):
        if "[SPECIAL]" in block or "DIVINE" in name:
            continue
        adj = re.search(r"\[IS_GEM:([^:\]]+)", block) or re.search(r"\[STATE_(?:NAME_)?ADJ:(?:ALL_SOLID|SOLID):([^\]]+)\]", block)
        cls = "metal" if "METAL_TEMPLATE" in block else "gem" if "IS_GEM" in block else "stone"
        if adj:
            mats.setdefault(cls, []).append(adj.group(1))
for t in raws("plant_*.txt"):
    for name, block in re.findall(r"\[PLANT:([^\]]+)\](.*?)(?=\[PLANT:|\Z)", t, re.S):
        for tmpl, rest in re.findall(r"\[USE_MATERIAL_TEMPLATE:(WOOD|THREAD):\w+\](.*?)(?=\[USE_MATERIAL_TEMPLATE|\Z)", block, re.S):
            adj = re.search(r"\[STATE_(?:NAME_)?ADJ:(?:ALL_SOLID|SOLID):([^\]]+)\]", rest)
            if adj:
                mats.setdefault(tmpl.lower(), []).append(adj.group(1))
creatures = []
organs = []
for t in raws("creature_*.txt"):
    for name, block in re.findall(r"\[CREATURE:([^\]]+)\](.*?)(?=\[CREATURE:|\Z)", t, re.S):
        m = re.search(r"\[NAME:([^:\]]+):", block)
        if m and "[DOES_NOT_EXIST]" not in block and "[EQUIPMENT_WAGON]" not in block:
            creatures.append(m.group(1))
for t in raws("material_template_*.txt"):
    for pre, noun in re.findall(r"\[MEAT_NAME:(\w+):([^:\]]+):", t):
        organs.append(("" if pre == "NONE" else pre + " ") + "{} " + noun)
creatures = sorted(set(creatures))
animal = creatures[::12]  # every 12th creature: leathers, bones, organs (all creature names are measured elsewhere)
for c in animal:
    mats.setdefault("animal", []).extend([f"{c} leather", f"{c} bone"])
# the other animal materials only where the creature has them
mats["animal"] += ["giant cave spider silk", "cave spider silk", "sheep wool", "llama wool", "alpaca wool", "yak hair",
                   "turtle shell", "cow horn", "elephant ivory", "dog tooth"]

out = set()
one = {cls: sorted(set(v))[len(set(v)) // 2] for cls, v in mats.items()}  # one stable material per class
for sg, pl, adj in items:
    for m in one.values():
        out |= {f"{adj}{m} {sg}", f"{adj}{m} {pl}"}
probe = [("war hammer", "war hammers"), ("shield", "shields"), ("left glove", "left gloves"), ("high boot", "high boots"),
         ("scroll rollers", "scroll rollers"), ("book binding", "book bindings"), ("mail shirt", "mail shirts")]
for cls, v in mats.items():
    for m in sorted(set(v)):
        for sg, pl in probe:
            out |= {f"{m} {sg}", f"{m} {pl}"}
for c in animal:
    for o in organs:
        out.add(o.format(c))
MARKS = ["-{}-", "+{}+", "*{}*", "\u2261{}\u2261", "\x0f{}\x0f", "\u00ab{}\u00bb", "(-{}-)", "((+{}+))",
         "((-\u00ab{}\u00bb-))", "x{}x", "X{}X", "XX{}XX", "x(-{}-)x", "{{\u00ab+{}+\u00bb}}"]
# instrument pieces as items (embark items screen, U9): "<made-up instrument> <piece>", with a material before it
pieces = re.findall(r'"([\w-]+)": \("', open(os.path.join(ROOT, "tools", "gen_instruments.py"), encoding="utf-8").read()
                    .split("PIECE = {", 1)[1].split("}", 1)[0])
for i, p in enumerate(pieces):
    out |= {f"sibrek {p}", f"{one['metal']} oddom {p}"}
# stocks / hover / unit sheet forms seen live (L4, capture 2026-11-21), every piece from the exe: the state prefixes
# ("live ", "tame ", "withered ", "rotten ", "Rotten ", "raw " at 0x16f0..), plants and seeds with a stack count
# " [N]", "a colony of <vermin>", containers "<content> Bin|Bag|Barrel (<material>)" + " <#N>" (contents: the exe's
# stock labels or an item name), "<name>'s family heirloom"
plants, vermin = [], []
for t in raws("plant_*.txt"):
    for name, block in re.findall(r"\[PLANT:([^\]]+)\](.*?)(?=\[PLANT:|\Z)", t, re.S):
        sg, pl = re.search(r"\[NAME:([^\]]+)\]", block), re.search(r"\[NAME_PLURAL:([^\]]+)\]", block)
        seed = re.search(r"\[SEED:([^:\]]+):([^:\]]+):", block)
        if sg and pl and seed:
            plants.append((sg.group(1), pl.group(1), seed.group(2)))
for t in raws("creature_*.txt"):
    for name, block in re.findall(r"\[CREATURE:([^\]]+)\](.*?)(?=\[CREATURE:|\Z)", t, re.S):
        m = re.search(r"\[NAME:([^:\]]+):([^:\]]+):", block)
        if m and re.search(r"\[VERMIN_|\[SMALL_REMAINS\]", block) and "[DOES_NOT_EXIST]" not in block:
            vermin.append((m.group(1), m.group(2)))
plants, vermin = sorted(set(plants)), sorted(set(vermin))
forms = set()
for i, (sg, pl, seeds) in enumerate(plants):
    n = 2 + i % 30
    forms |= {f"withered {sg}", f"withered {pl} [{n}]", f"rotten {pl} [{n}]", f"Rotten {sg}", f"{pl} [{n}]", f"{seeds} [{n}]"}
for i, (sg, pl) in enumerate(vermin):
    forms |= {f"live {sg}", f"live {pl} [{1000 + i * 37}]", f"tame {sg}", f"a colony of {pl}"}
LABELS = ["Seed", "Cheese", "Spice", "Mill", "Rendered Fat", "Pressed Material", "Coin", "Bar/Block", "Finished Goods", "Cloth"]
BOXMAT = [mats["wood"][0], mats["wood"][-1], mats["thread"][0], "pig tail", "cave spider silk", f"{animal[3]} leather"]
contents = LABELS + [seeds for _, _, seeds in plants[::9]]
for i, c in enumerate(contents):
    for j, box in enumerate(("Bin", "Bag", "Barrel")):
        m = BOXMAT[(i + j) % len(BOXMAT)]
        forms |= {f"{c} {box} ({m})", f"{c} {box} ({m}) <#{1 + i % 9}>", f"({c} {box} ({m}))", f"-{c} {box} ({m}) <#1>-"}
forms |= {"Urdim Knifebreach's family heirloom", "Olon Ezumtosid's family heirloom"}
open(os.path.join(ROOT, "work", "item_states.txt"), "w", encoding="utf-8").write("\n".join(sorted(forms)) + "\n")
base = sorted(out)
for i, n in enumerate(base[::7]):
    out.add(MARKS[i % len(MARKS)].format(n))
open(os.path.join(ROOT, "work", "item_names.txt"), "w", encoding="utf-8").write("\n".join(sorted(out)) + "\n")
# written content forms in the legends lists and descriptions (user report U5): "<Material>-bound Codex" in Title Case,
# book titles of data/patterns_books.tsv with each kind of name filler
title = lambda s: " ".join(w[:1].upper() + w[1:] for w in s.split(" "))
books = set()
for cls, v in mats.items():
    for m in sorted(set(v)):
        books.add(f"{title(m)}-bound Codex")
fill = ["The Wilds", "the Denial", "Toxic Substances", "Ghosts", "Happiness"]  # language-word glosses and topics
for l in open(os.path.join(ROOT, "data", "patterns_books.tsv"), encoding="utf-8"):
    en = l.split("\t")[0]
    if "{1:name}" in en and not re.search(r"\{[2-9]", en) and not en.startswith("#"):
        books |= {en.replace("{1:name}", f) for f in fill}
open(os.path.join(ROOT, "work", "book_forms.txt"), "w", encoding="utf-8").write("\n".join(sorted(books)) + "\n")
print(len(out), "item names,", len(forms), "item states,", len(books), "book forms;", {k: len(set(v)) for k, v in mats.items()}, len(items), "items", len(organs), "organs")
