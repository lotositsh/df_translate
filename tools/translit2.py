import os, re, sys, difflib
sys.path.insert(0, "build"); sys.argv = ["x"]
import importlib.util
spec = importlib.util.spec_from_file_location("t", "tools/translit.py")
src = open("tools/translit.py", encoding="utf-8").read().split("rows = []")[0]
exec(src)
seen = {}
def check(en, ru, where):
    for w in re.findall(r"[A-Za-z]{4,}", en):
        for v in re.findall(r"[А-Яа-яЁё]{4,}", ru):
            a, b = norm(tr(w)), norm(v)
            r = difflib.SequenceMatcher(None, a, b).ratio()
            if r >= 0.8 and len(b) <= len(a) + 3:
                seen.setdefault((w.lower(), v.lower()), where)
files = [os.path.join("data/m1", f) for f in sorted(os.listdir("data/m1"))] + ["data/dict.tsv"]
for f in files:
    for n, l in enumerate(open(f, encoding="utf-8"), 1):
        p = l.rstrip("\r\n").split("\t")
        if len(p) >= 2 and not p[0].startswith("#"): check(p[0], p[1], f"{f}:{n}")
for f in sorted(os.listdir("data/lex")):
    for n, l in enumerate(open(os.path.join("data/lex", f), encoding="utf-8"), 1):
        p = l.rstrip("\n").split("\t")
        if p[0] == "n" and len(p) >= 5 and " " in p[1]: check(p[1], p[4].split("|")[0], f"{f}:{n}")
        if p[0] in ("a", "g") and len(p) >= 3 and " " in p[1]: check(p[1], p[2], f"{f}:{n}")
for (w, v), where in sorted(seen.items()): print(f"{w}={v}\t{where}")
