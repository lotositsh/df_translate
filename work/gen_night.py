"""Night creatures of the Lua generator (creatures.lua night_troll_names x night_troll_flavor_adjs):
"vile man", "bleak monster", "hag of shadow" -> data/lex/l040_night.tsv (12 case forms by pymorphy3).
Run: .toolchain/venv/Scripts/python.exe work/gen_night.py"""
import pymorphy3

m = pymorphy3.MorphAnalyzer()
CASES = ["nomn", "gent", "datv", "accs", "ablt", "loct"]
ADJ = {"night": "ночной", "dark": "тёмный", "shadow": "теневой", "midnight": "полуночный", "dusk": "сумеречный",
       "vile": "мерзкий", "wicked": "злобный", "twilight": "сумеречный", "moon": "лунный", "gloom": "мрачный", "bleak": "унылый"}
OF = {"shadow": "тени", "night": "ночи", "dusk": "сумерек", "gloom": "мрака", "midnight": "полуночи", "twilight": "сумерек",
      "moon": "луны", "dark": "тьмы"}
# en, en plural, ru noun, gender code (animate), grammatical gender for the adjective
NOUN = [("troll", "trolls", "тролль", "ma", "masc"), ("man", "men", "человек", "ma", "masc"), ("woman", "women", "женщина", "fa", "femn"),
        ("brute", "brutes", "громила", "ma", "masc"), ("hag", "hags", "карга", "fa", "femn"), ("crone", "crones", "старуха", "fa", "femn"),
        ("monster", "monsters", "чудовище", "na", "neut"), ("creature", "creatures", "существо", "na", "neut"),
        ("ogre", "ogres", "огр", "ma", "masc"), ("freak", "freaks", "урод", "ma", "masc"), ("horror", "horrors", "ужас", "ma", "masc")]
# "огриха" is not in the dictionary: written out
OGRESS = "огриха|огрихи|огрихе|огриху|огрихой|огрихе|огрихи|огрих|огрихам|огрих|огрихами|огрихах".split("|")


OGRE = "огр|огра|огру|огра|огром|огре|огры|огров|212|огров|ограми|ограх".replace("212", "ограм").split("|")


# гуль (the wiki's ghoul, masculine): pymorphy reads it as гуля
GHOUL_FORMS = "гуль|гуля|гулю|гуля|гулем|гуле|гули|гулей|гулям|гулей|гулями|гулях".split("|")


def noun_forms(word):
    if word == "гуль":
        return GHOUL_FORMS
    if word == "огриха":
        return OGRESS
    if word == "огр":
        return OGRE
    p = next(x for x in m.parse(word) if "NOUN" in x.tag)
    if word == "человек":  # plural is люди
        sg = [p.inflect({c, "sing"}).word for c in CASES]
        return sg + "люди|людей|людям|людей|людьми|людях".split("|")
    f = [p.inflect({c, n}).word for n in ("sing", "plur") for c in CASES]
    # a creature: accusative = genitive in the masculine singular and the plural ("тёмного ужаса", "тёмных карг");
    # a feminine or neuter singular keeps its own ("тёмную каргу", "тёмное чудовище")
    if p.tag.gender not in ("femn", "neut"):
        f[3] = f[1]
    f[9] = f[7]
    return f


def adj_forms(word, g):
    p = next(x for x in m.parse(word) if "ADJF" in x.tag or "PRTF" in x.tag)
    out = []
    for n in ("sing", "plur"):
        for c in CASES:
            tags = {c, n} | ({g} if n == "sing" else set())
            if c == "accs" and (n == "plur" or g == "masc"):
                tags.add("anim")
            out.append(p.inflect(tags).word)
    return out


rows = ["# night creatures (Lua generator creatures.lua): <flavor adj> <name>, <name> of <flavor>; work/gen_night.py"]
for en, ens, ru, code, g in NOUN + [("ogress", "ogresses", "огриха", "fa", "femn")]:
    nf = noun_forms(ru)
    if g == "masc" and ru == "громила":
        pass
    for a, ra in ADJ.items():
        af = adj_forms(ra, g)
        forms = [f"{x} {y}" for x, y in zip(af, nf)]
        rows.append(f"n\t{a} {en}\t{a} {ens}\t{code}\t" + "|".join(forms))
    for a, ra in OF.items():
        rows.append(f"n\t{en} of {a}\t{ens} of {a}\t{code}\t" + "|".join(f"{x} {ra}" for x in nf))

# V3 (live check 5, report legends_hf_slot_kinds): the flavor words of night_troll_flavor / _strength_ / _agile_
# ("the lumbering horror One Deathdusts") and the end phrases " of the night", " of evil" (creatures.lua)
MORE = {"muttering": "бормочущий", "grumbling": "ворчащий", "whispering": "шепчущий", "brooding": "угрюмый",
        "groaning": "стонущий", "moaning": "стенающий", "screaming": "кричащий", "howling": "воющий", "baying": "завывающий",
        "bellowing": "ревущий", "shrieking": "визжащий", "wailing": "вопящий", "bloated": "раздутый", "backward": "вывернутый",
        "crooked": "кривой", "twisted": "искривлённый", "lumbering": "грузный", "hulking": "громадный", "narrow": "тощий",
        "starved": "изголодавшийся", "emaciated": "истощённый"}
for en, ens, ru, code, g in NOUN + [("ogress", "ogresses", "огриха", "fa", "femn")]:
    nf = noun_forms(ru)
    for a, ra in MORE.items():
        rows.append(f"n	{a} {en}	{a} {ens}	{code}	" + "|".join(f"{x} {y}" for x, y in zip(adj_forms(ra, g), nf)))
    for a, ra in (("the night", "ночи"), ("evil", "зла")):
        rows.append(f"n	{en} of {a}	{ens} of {a}	{code}	" + "|".join(f"{x} {ra}" for x in nf))
# the spouse caste of a night creature: "<sn> of the <adj> <name>", "<adj> <name> <sn>" (the noun phrase rules
# join them: «пара грузного ужаса»)
for en, ens, ru in (("mate", "mates", "пара"), ("bride", "brides", "невеста"), ("bridegroom", "bridegrooms", "жених"), ("groom", "grooms", "жених")):
    p_ = next(x for x in m.parse(ru) if "NOUN" in x.tag)
    code = {"masc": "ma", "femn": "fa", "neut": "na"}.get(p_.tag.gender, "ma")
    rows.append(f"n	{en}	{ens}	{code}	" + "|".join(noun_forms(ru)))

# V3 (report legends_hf_title_slayer): a necromancer's raised dead, ghosts and ghouls ("the dwarf dark slayer Rimtar
# Gangink"): secret.lua necromancer_raise_adjectives x necromancer_raise_nouns, necromancer_ghost_*, ghoul_*
RAISE = {"night": "ночной", "risen": "восставший", "sunless": "бессолнечный", "dark": "тёмный", "pale": "бледный",
         "returned": "вернувшийся", "hollow": "полый", "cold": "холодный", "gaunt": "измождённый", "doomed": "обречённый",
         "death": "смертный", "empty": "пустой", "void": "пустотный", "fallen": "павший", "fell": "лютый", "cursed": "проклятый",
         "damned": "окаянный", "lost": "заблудший", "ruined": "погубленный", "dismal": "безрадостный", "fetid": "зловонный",
         "rotten": "гнилой", "putrid": "гниющий", "corrupted": "осквернённый", "bitter": "озлобленный", "bleak": "унылый",
         "frozen": "замёрзший", "faded": "поблёкший", "faint": "тусклый", "sallow": "бескровный", "forlorn": "покинутый",
         "grim": "суровый", "wasting": "чахнущий"}
RAISE_N = [("one", "ones", None), ("corpse", "corpses", "труп"), ("ghoul", "ghouls", "упырь"), ("zombie", "zombies", "зомби"),
           ("stalker", "stalkers", "преследователь"), ("butcher", "butchers", "мясник"), ("hunter", "hunters", "охотник"),
           ("slayer", "slayers", "убийца")]
GHOST_N = [("haunt", "haunts", "привидение"), ("shade", "shades", "тень"), ("wraith", "wraiths", "призрак"), ("spirit", "spirits", "дух")]
GHOUL = {"blighted": "порченый", "infected": "заражённый", "diseased": "больной", "poisoned": "отравленный", "tainted": "осквернённый",
         "plague": "чумной"}
GHOUL_N = [("ghoul", "ghouls", "упырь"), ("thrall", "thralls", "невольник")]
def undead(adjs, nouns):
    for en, ens, ru in nouns:
        if ru is None:  # "dark one": the adjective alone names the being («тёмный»)
            g, code, nf = "masc", "ma", None
        else:
            p_ = next(x for x in m.parse(ru) if "NOUN" in x.tag)
            g = "masc" if ru == "гуль" else {"femn": "femn", "neut": "neut"}.get(p_.tag.gender, "masc")
            code = {"femn": "fa", "neut": "na"}.get(g, "ma")
            nf = [ru] * 12 if "Fixd" in p_.tag else noun_forms(ru)
        for a, ra in adjs.items():
            af = adj_forms(ra, g)
            forms = af if nf is None else [f"{x} {y}" for x, y in zip(af, nf)]
            rows.append(f"n	{a} {en}	{a} {ens}	{code}	" + "|".join(forms))
undead(RAISE, RAISE_N)
undead(RAISE, GHOST_N)
undead(GHOUL, GHOUL_N)
import glob
have = {l.split("	")[1] for f in ["data/lexicon.tsv"] + glob.glob("data/lex/*.tsv") if not f.endswith("l040_night.tsv")
        for l in open(f, encoding="utf-8") if l.startswith("n	")}
rows = rows[:1] + [r for r in rows[1:] if r.split("	")[1] not in have]  # an existing word keeps its own entry
for r in rows[1:]:
    assert len(r.split("\t")[4].split("|")) == 12, r
open("data/lex/l040_night.tsv", "w", encoding="utf-8", newline="\n").write("\n".join(rows) + "\n")
print(len(rows) - 1, "entries")
