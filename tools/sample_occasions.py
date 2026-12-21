"""Occasion summaries on a legends event collection page (exe 0xd5e9f0: "A holy period dedicated to <deity> ... occurred in
<site>.", "A recital of <work> occurred in <site>.", "A procession occurred in <site>.  It started at ..."): every shape
of that function, every sphere once, every written work title once, site and deity names from a legends XML.
Also every circumstance of the exe table (func 0xb72380) after a dated event sentence, as data/patterns_legends.tsv
reads them ("{1:tr} after a nightmare.").
Writes work/occasion_sents.txt (a corpus of tools/corpus_sweep.py)."""
import os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
xml = open(os.path.join(ROOT, "work", "region2-00100-01-01-legends.xml"), encoding="cp437").read()
title = lambda s: " ".join(w if w in ("of", "the", "and", "on", "in") and i else w.capitalize() for i, w in enumerate(s.split()))
sites = [title(s) for s in re.findall(r"<site>\s*<id>\d+</id>\s*<type>[^<]*</type>\s*<name>([^<]+)", xml)][:60]
deities = [title(m) for m in re.findall(r"<name>([^<]+)</name>(?:(?!</historical_figure>).)*?<deity/>", xml, re.S)][:40]
spheres = sorted(set(re.findall(r"<sphere>([^<]+)</sphere>", xml)))
works = sorted(set(re.findall(r"<title>([^<]+)", xml)))
assert sites and deities and spheres and works, (len(sites), len(deities), len(spheres), len(works))
S = lambda i: sites[i % len(sites)]
out = []
for i, z in enumerate(spheres):
    d = deities[i % len(deities)]
    out.append(f"A holy period dedicated to {d} centered around the divine aspect of {z} occurred in {S(i)}.")
    out.append(f"A holy period dedicated to {d} occurred in {S(i + 1)}.")
for i, w in enumerate(works):
    out.append(f"A recital of {w} occurred in {S(i)}.")
    out.append(f"A performance of {w} occurred in {S(i + 3)}.")
for i, k in enumerate(("A fair", "A story recital", "A poetry recital", "A concert", "A dance", "A performance", "A procession",
                       "A ceremony", "A competition", "A dance competition", "A music competition", "A poetry competition",
                       "A foot race", "A flying race", "A wrestling competition", "A gladiatory competition",
                       "A spear throwing competition", "A horse race")):
    out.append(f"{k} occurred in {S(i)}.")
for i in range(10):
    out.append(f"A procession occurred in {S(i)}.  It started at {S(i + 5)} and returned there after following its route.")
    out.append(f"A procession occurred in {S(i)}.  It started at {S(i + 5)} and ended at {S(i + 7)}.")
FILL = {"any": lambda i: S(i), "@bsphere": lambda i: spheres[i % len(spheres)], "tr": lambda i: ("philosophy", "history", "music")[i % 3], "@belief": lambda i: ("law", "martial prowess", "romance")[i % 3]}
for i, l in enumerate(open(os.path.join(ROOT, "data", "patterns_legends.tsv"), encoding="utf-8")):
    en, ru = (l.rstrip("\n").split("\t") + [""])[:2]
    if en.startswith("{1:tr} ") and ru.startswith("{1}, "):
        body = re.sub(r"\{\d+:([^}]+)\}", lambda m: FILL[m.group(1)](i), en[len("{1:tr} "):])
        out.append(f"In the early summer of {i % 90 + 1}, the dwarf Urist Tunom visited {S(i + 2)} {body}")
open(os.path.join(ROOT, "work", "occasion_sents.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print(len(out), "lines;", len(sites), "sites,", len(deities), "deities,", len(spheres), "spheres,", len(works), "works")
