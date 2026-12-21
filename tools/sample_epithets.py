"""Legends sentences around a historical figure whose name carries an epithet ("Ura Tombdust the Ghost of Burying",
"Ushmal the Murky") or none, in the places where the epithet meets the next words: "<name> of <entity>", "<name>
during The Rampage of <name> in <site>.", a false identity "the elf the bard <name> of <entity>" in quotes (exe 0xb90e6f).
Names, entities, sites and artifacts from a legends XML; every epithet figure once, plain names as the control.
Writes work/epithet_sents.txt (a corpus of tools/corpus_sweep.py)."""
import os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
xml = open(os.path.join(ROOT, "work", "region2-00100-01-01-legends.xml"), encoding="cp437").read()
title = lambda s: " ".join(w if w in ("of", "the", "and", "in") and i else w.capitalize() for i, w in enumerate(s.split()))
hfs = re.findall(r"<historical_figure>\s*<id>\d+</id>\s*<name>([^<]+)</name>", xml)
epi = [title(n) for n in hfs if " the " in n]
plain = [title(n) for n in hfs if " the " not in n and len(n.split()) == 2][:len(epi)]
ents = [title(n) for n in re.findall(r"<entity>\s*<id>\d+</id>\s*<name>([^<]+)", xml) if n.startswith("the ")][:40]
sites = [title(s) for s in re.findall(r"<site>\s*<id>\d+</id>\s*<type>[^<]*</type>\s*<name>([^<]+)", xml)][:40]
arts = [title(s) for s in re.findall(r"<artifact>\s*<id>\d+</id>\s*<name>([^<]+)", xml)]
assert epi and plain and ents and sites and arts, (len(epi), len(plain), len(ents), len(sites), len(arts))
RACES = ("dwarf", "elf", "human", "goblin", "kobold", "giantess", "troll", "panda devil", "bison devil", "bronze colossus")
SEASONS = ("early spring", "midsummer", "late autumn", "midwinter")
out = []
for i, n in enumerate(epi + plain):
    r, e, s, a = RACES[i % len(RACES)], ents[i % len(ents)], sites[i % len(sites)], arts[i % len(arts)]
    d = f"In the {SEASONS[i % 4]} of {i % 90 + 1}, "
    out.append(f"{d}the {r} {n} of {e} created the position of master of beasts as a matter of course.")
    out.append(f"{d}{a} was stolen from {s} by the {r} {n} during The Rampage of the {r} {n} in {s}.")
    out.append(f"{d}{a} was stolen from {s} by the {r} {n} during The Second Rampage of the {r} {n} in {s}.")
    pn = ("she", "he", "it")[i % 3]
    out.append(f'{d}the elf Tosace Rosebalanced fooled {e} into believing {pn} was "the {r} the bard {n} of {e}".')
    out.append(f'{d}the elf Tosace Rosebalanced fooled {e} into believing {pn} was "the {r} {n}".')
    out.append(f"In {i % 90 + 1}, the {r} {n} thrust a spire of slade up from the underworld, naming it {a}, and established a gateway between worlds.")
open(os.path.join(ROOT, "work", "epithet_sents.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print(len(out), "lines;", len(epi), "epithet figures,", len(plain), "plain,", len(ents), "entities")
