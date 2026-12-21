"""Builds data/names.tsv from the game's language files (read-only) and data/names_ru.tsv (Russian forms per word).
Usage: python -I tools/gen_names.py
Line shapes (read by hook/src/names.rs):
  h  form  places  g  pl  nom gen dat acc ins prep    a reading that can be a head noun (noun, adjective's abstract noun, verbal noun)
  m  form  places  lemma              a reading that stands before a noun as an adjective (adjective, participle, prefix)
  t  topic  g  pl  nom gen dat acc ins prep   a book topic ("quadratic formula")
  x  langs  native                    a native word; langs: D dwarf, E elf, G goblin, H human
Places (where the game may put the form): F front of a compound, R rear of a compound, T after "the", O after "of"."""
import re, unicodedata
from collections import defaultdict
import pymorphy3

MORPH = pymorphy3.MorphAnalyzer()
CASES = ("gent", "datv", "accs", "ablt", "loct")
bad = []

def cases(nom, gen, plural):
    """nom|gen|dat|acc|ins|prep of a Russian phrase: the leading nominative words agree (noun and its adjectives),
    the rest (a genitive tail "до квадрата") stays. Inanimate accusative. Unknown words keep nom/gen."""
    words = nom.split(" ")
    num = "plur" if plural else "sing"
    lead = []
    for w in words:
        ps = [p for p in MORPH.parse(w) if "nomn" in p.tag and p.tag.POS in ("NOUN", "ADJF", "PRTF", "NUMR", "NPRO") and (p.tag.number in (num, None))]
        if not ps:
            break
        lead.append(ps[0])
    if not lead:
        bad.append(nom)
        return [nom, gen, nom, nom, nom, nom]
    tail = words[len(lead):]
    out = [nom, gen]
    for c in CASES[1:]:
        fs = []
        for p in lead:
            want = {c, num}
            if p.tag.POS != "NOUN" and num == "sing" and p.tag.gender:
                want.add(p.tag.gender)
            if c == "accs" and p.tag.POS != "NOUN" and (num == "plur" or p.tag.gender == "masc"):
                want.add("inan")
            f = p.inflect(want) or p.inflect({c})
            fs.append(f.word if f else p.word)
        out.append(" ".join(fs + tail))
    return out

LANG = "D:/steam/steamapps/common/Dwarf Fortress 975370/data/vanilla/vanilla_languages/objects/"
words = open(LANG + "language_words.txt", encoding="cp437").read()
ru = {}
for l in open("data/names_ru.tsv", encoding="utf-8"):
    if l.strip() and not l.startswith("#"):
        c = l.rstrip("\n").split("\t")
        ru[c[0]] = c
out = []
seen = set()
def possessive(lemma):
    """третий, паучий: the genitive takes -ьего (the hook declines them by its POSS paradigm)"""
    w = lemma.split(" ")[0]
    if not w.endswith("ий"):
        return False
    p = [x for x in MORPH.parse(w) if x.tag.POS == "ADJF" and "masc" in x.tag and "nomn" in x.tag]
    g = p[0].inflect({"gent", "masc", "sing"}) if p else None
    return bool(g and g.word.endswith("ьего"))
def add(*f):
    if f[0] == "m" and possessive(f[3]):
        f = f + ("poss",)
    line = "\t".join(f)
    if line not in seen:
        seen.add(line)
        out.append(line)
def places(flags, pairs):
    return "".join(p for flag, p in pairs if flag in flags) or "-"

missing = []
for blk in re.split(r"\n\[WORD:", words)[1:]:
    w = blk.split("]")[0]
    if w not in ru:
        missing.append(w)
        continue
    _, noun, adj, abstract, vnoun, ppart, prpart, prefix = ru[w]
    flags = set(re.findall(r"\[([A-Z_]+)\]", blk))
    get = lambda k: (re.search(r"\[" + k + r":([^\]]*)\]", blk) or [None, ""])[1]
    if noun != "-" and get("NOUN"):
        g, nom, gen, npl, gpl = noun.split("|")
        sg, pl = (get("NOUN").split(":") + [""])[:2]
        plonly = g == "p"
        G = "n" if plonly else g
        if sg:
            add("h", sg, places(flags, [("FRONT_COMPOUND_NOUN_SING", "F"), ("REAR_COMPOUND_NOUN_SING", "R"), ("THE_NOUN_SING", "T"), ("THE_COMPOUND_NOUN_SING", "T"), ("OF_NOUN_SING", "O")]), G, "1" if plonly else "0", *cases(nom, gen, plonly))
        if pl:
            add("h", pl, places(flags, [("FRONT_COMPOUND_NOUN_PLUR", "F"), ("REAR_COMPOUND_NOUN_PLUR", "R"), ("THE_NOUN_PLUR", "T"), ("THE_COMPOUND_NOUN_PLUR", "T"), ("OF_NOUN_PLUR", "O")]), G, "1", *cases(npl, gpl, True))
    if adj != "-" and get("ADJ"):
        a = get("ADJ")
        add("m", a, places(flags, [("FRONT_COMPOUND_ADJ", "F"), ("REAR_COMPOUND_ADJ", "R"), ("THE_COMPOUND_ADJ", "T")]).replace("-", "") + "T", adj)
        # "-": Russian has no real noun for this quality, so the word is never a head
        if abstract != "-" and "REAR_COMPOUND_ADJ" in flags:
            g, nom, gen = abstract.split("|")
            add("h", a, "R", g, "0", *cases(nom, gen, False))
    if get("VERB"):
        inf, s3, past, pp, ing = get("VERB").split(":")
        for f in (past, pp):
            if ppart != "-":
                add("m", f, "FT", ppart)
        if prpart != "-":
            add("m", ing, "T", prpart)
        if vnoun != "-":  # "-": no real verbal noun, the verb is never a head
            g, nom, gen = vnoun.split("|")
            vc = cases(nom, gen, False)
            add("h", inf, "FR", g, "0", *vc)
            add("h", s3, "R", g, "0", *vc)
            for f in (past, pp):
                add("h", f, "R", g, "0", *vc)
            add("h", ing, "O", g, "0", *vc)
    if prefix != "-" and get("PREFIX"):
        add("m", get("PREFIX"), "F", prefix)

# words the game puts into names outside language_words.txt (event names: "The Second Theft at X"):
# data/names_extra.tsv, hand-written: "h  en  places  g  nom  gen" or "m  en  places  lemma"
for l in open("data/names_extra.tsv", encoding="utf-8"):
    f = l.rstrip("\n").split("\t")
    if f[0] == "h":
        add("h", f[1], f[2], f[3], "0", *cases(f[4], f[5], False))
    elif f[0] == "m":
        add("m", f[1], f[2], f[3])

native = defaultdict(set)
for code, f in [("D", "DWARF"), ("E", "ELF"), ("G", "GOBLIN"), ("H", "HUMAN")]:
    for m in re.finditer(r"\[T_WORD:[^:\]]+:([^\]]+)\]", open(LANG + f"language_{f}.txt", encoding="cp437").read()):
        native[unicodedata.normalize("NFD", m.group(1).lower()).encode("ascii", "ignore").decode()].add(code)
for n in sorted(native):
    add("x", "".join(sorted(native[n])), n)

# book topics (data/names_topics.tsv: en, g|nom|gen; g = p for plural phrases)
import os
if os.path.exists("data/names_topics.tsv"):
    for l in open("data/names_topics.tsv", encoding="utf-8"):
        if l.strip() and not l.startswith("#"):
            en, ru = l.rstrip("\n").split("\t")
            g, nom, gen = ru.split("|")
            key = en.lower()
            key = key[4:] if key.startswith("the ") else key
            add("t", key, "n" if g == "p" else g, "1" if g == "p" else "0", *cases(nom, gen, g == "p"))

with open("data/names.tsv", "w", encoding="utf-8", newline="\n") as f:
    f.write("# generated by tools/gen_names.py from language_words.txt, language_*.txt and data/names_ru.tsv; do not edit\n")
    f.write("\n".join(out) + "\n")
print(f"{len(out)} lines; words without Russian: {len(missing)} {missing[:10]}; phrases pymorphy could not decline: {len(set(bad))} {sorted(set(bad))[:15]}")
