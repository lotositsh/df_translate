"""World map site labels: "Dwarven fortress", "Dark goblin pits" = [Dark] + race adjective + site type (exe pieces
near "mountain halls|hillocks|pits|forest retreat|hamlet"). Every combination becomes a dictionary row.
Usage: python tools/gen_sites.py -> data/m1/s049_sites.tsv"""

RACE = {"dwarven": "дварфов", "goblin": "гоблинов", "elven": "эльфов", "human": "людей", "kobold": "кобольдов"}
# site type: Russian nominative, gender for "тёмный" (m, f, n, p)
TYPE = {"fortress": ("крепость", "f"), "mountain halls": ("горные чертоги", "p"), "hillocks": ("холмы", "p"),
        "pits": ("ямы", "p"), "forest retreat": ("лесное убежище", "n"), "hamlet": ("деревня", "f"),
        "town": ("город", "m"), "labyrinth": ("лабиринт", "m"), "monastery": ("монастырь", "m"),
        "castle": ("замок", "m"), "tower": ("башня", "f"), "camp": ("лагерь", "m"), "monument": ("памятник", "m"),
        "vault": ("хранилище", "n"), "cave": ("пещера", "f"), "lair": ("логово", "n"), "shrine": ("святилище", "n"),
        "tomb": ("гробница", "f"), "important location": ("важное место", "n"), "dark fortress": ("тёмная крепость", "f"),
        "dark pits": ("тёмные ямы", "p")}
DARK = {"m": "Тёмный", "f": "Тёмная", "n": "Тёмное", "p": "Тёмные"}

rows = []
for r_en, r_ru in RACE.items():
    for t_en, (t_ru, g) in TYPE.items():
        rows.append((f"{r_en.capitalize()} {t_en}", f"{t_ru.capitalize()} {r_ru}"))
        rows.append((f"Dark {r_en} {t_en}", f"{DARK[g]} {t_ru} {r_ru}"))
assert ("Dark goblin pits", "Тёмные ямы гоблинов") in rows
with open("data/m1/s049_sites.tsv", "w", encoding="utf-8", newline="\n") as f:
    f.write("".join(f"{en}\t{ru}\n" for en, ru in rows))
print(len(rows), "rows")
