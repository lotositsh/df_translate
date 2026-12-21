"""Audit against the Russian DF wiki editor's glossary sheet (work/wiki/sheet.csv: English, Russian, kind): our
lexicon noun (nominative) or dictionary label for each English term, printed where it differs. Deviations kept on
purpose are listed in data/wiki/NOTES.txt. Usage: python tools/wiki_audit.py"""
import csv, glob, os, re, sys
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
lex = {}
for p in ["data/lexicon.tsv"] + sorted(glob.glob("data/lex/*.tsv")):
    for l in open(p, encoding="utf-8"):
        f = l.rstrip("\n").split("\t")
        if f[0] == "n" and len(f) >= 5:
            lex[f[1]] = (f[4].split("|")[0], os.path.basename(p))
dic = {}
for p in sorted(glob.glob("data/m1/*.tsv")) + ["data/dict.tsv"]:
    for l in open(p, encoding="utf-8"):
        f = l.rstrip("\r\n").split("\t")
        if len(f) >= 2 and not f[0].startswith("#"):
            dic[f[0]] = (f[5] if len(f) > 5 and f[5] else f[1], os.path.basename(p))
norm = lambda s: re.sub(r"\s+", " ", s.lower().replace("ё", "е").strip())
notes = open("data/wiki/NOTES.txt", encoding="utf-8").read().lower()
miss = diff = same = 0
for en, ru, kind, *_ in csv.reader(open("work/wiki/sheet.csv", encoding="utf-8")):
    if not en or not ru:
        continue
    key = re.sub(r"\s*\(.*?\)", "", en).strip().lower()
    first = {"Культуры": [key + " plant", key], "Деревья": [key + " tree", key]}.get(kind, [key])
    hit = next((k for k in first + [key + " tree"] if k in lex), None)
    ours = (lex[hit] if hit in first else None) or dic.get(en) or dic.get(en.title()) or (lex[hit] if hit else None)
    if not ours:
        miss += 1; print(f"NONE\t{kind}\t{en}\t{ru}"); continue
    if norm(ours[0]) == norm(ru):
        same += 1; continue
    diff += 1
    mark = "NOTE" if key in notes else "DIFF"
    print(f"{mark}	{kind}	{en}	wiki: {ru}	ours: {ours[0]}	{ours[1]}	{hit or ''}")
print(f"same {same}, differ {diff}, not found {miss}", file=sys.stderr)
