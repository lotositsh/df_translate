"""Removes dead dictionary rows: the build concatenates data/m1/*.tsv (name order) then data/dict.tsv and the last
live row of an English key wins (text.rs load_dict), so an earlier live row with another translation never reaches the
screen. Live = not a table piece (@name:), not skip/frag/keep, with a ru (or wide with a ru_full); the same rule as
tools/check.py duplicates. Usage: python -I tools/dedupe_dict.py  (prints what it removed)"""
import glob, os
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
files = sorted(glob.glob("data/m1/*.tsv")) + ["data/dict.tsv"]


def live(c):
    c = c + [""] * (6 - len(c))
    fl = set(c[3].split(","))
    return bool(c[0]) and not c[0].startswith("@") and not fl & {"skip", "frag", "keep"} and bool(c[1] or ("wide" in fl and c[5]))


def val(c):
    c = c + [""] * (6 - len(c))
    return c[1], c[5]


texts = {f: open(f, "rb").read().decode("utf-8") for f in files}
last = {}
for f in files:
    for i, l in enumerate(texts[f].replace("\r\n", "\n").split("\n")):
        c = l.split("\t")
        if not l.startswith("#") and live(c):
            last[c[0]] = (f, i, val(c))
removed = 0
for f in files:
    nl = "\r\n" if "\r\n" in texts[f] else "\n"
    lines = texts[f].split(nl)
    keep = []
    for i, l in enumerate(lines):
        c = l.split("\t")
        if not l.startswith("#") and live(c) and last[c[0]][:2] != (f, i) and val(c) != last[c[0]][2]:
            print(f"{f}:{i + 1}: {c[0]!r} {c[1]!r} (wins: {last[c[0]][0]}:{last[c[0]][1] + 1} {last[c[0]][2][0]!r})")
            removed += 1
            continue
        keep.append(l)
    if len(keep) != len(lines):
        open(f, "wb").write(nl.join(keep).encode("utf-8"))
print(removed, "dead rows removed")
