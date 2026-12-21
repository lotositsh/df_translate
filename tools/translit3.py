import re, sys, difflib
sys.stdout.reconfigure(encoding="utf-8")
exec(open("tools/translit.py", encoding="utf-8").read().split("rows = []")[0])
seen = set()
for l in open("data/names.tsv", encoding="utf-8"):
    p = l.rstrip("\n").split("\t")
    if p[0] != "h" or len(p) < 6 or p[4] != "0": continue
    en, ru = p[1], p[5]
    if len(en) < 4 or en in seen: continue
    seen.add(en)
    r = difflib.SequenceMatcher(None, norm(tr(en)), norm(ru)).ratio()
    if r >= 0.72: print(f"{en}={ru}", end=" ")
