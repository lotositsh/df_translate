"""Applies reviewed rows to the accepted data: a row replaces every row with the same `en` in data/m1/*.tsv;
an `en` found nowhere is appended to data/dict.tsv. Run tools/check.py afterwards.
Usage: review.py <data/review/NAME.tsv>   (columns as everywhere: en, ru, budget, flags, note, ru_full)"""
import glob, os, sys
root = os.path.join(os.path.dirname(__file__), "..")
new = {}
for line in open(sys.argv[1], encoding="utf-8").read().split("\n"):
    if line.strip() and not line.startswith("#"):
        new[line.split("\t")[0]] = "\t".join((line.split("\t") + [""] * 6)[:6])
seen = set()
for path in sorted(glob.glob(os.path.join(root, "data", "m1", "*.tsv"))) + [os.path.join(root, "data", "dict.tsv")]:
    lines = open(path, encoding="utf-8").read().split("\n")
    out = [new.get(l.split("\t")[0], l) if not l.startswith("#") else l for l in lines]
    seen |= {l.split("\t")[0] for l in lines}
    if out != lines:
        open(path, "w", encoding="utf-8", newline="\n").write("\n".join(out))
rest = [row for en, row in new.items() if en not in seen]
if rest:
    with open(os.path.join(root, "data", "dict.tsv"), "a", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(rest) + "\n")
print(f"{len(new) - len(rest)} rows replaced, {len(rest)} appended to data/dict.tsv")
