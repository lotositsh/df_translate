"""Rebuilds hardcoded multi-line texts (dialogs, help) from pieces that sit next to each other in the exe:
a `frag` row of data/m1 starts a run, the following exe strings continue it while the current piece has no
closing mark. The hook joins such lines on screen and looks the whole up; this lists the wholes to translate.
Usage: make_paragraphs.py <out.tsv>   (needs build/exe_strings.tsv from tools/exe_strings.py)"""
import glob, os, re, sys
root = os.path.join(os.path.dirname(__file__), "..")
exe = [l.rstrip("\n").split("\t", 1)[1] for l in open(os.path.join(root, "build", "exe_strings.tsv"), encoding="utf-8") if "\t" in l]
known, frags = set(), set()
for p in glob.glob(os.path.join(root, "data", "m1", "*.tsv")) + [os.path.join(root, "data", "dict.tsv")]:
    for l in open(p, encoding="utf-8"):
        f = l.rstrip("\n").split("\t") + [""] * 6
        known.add(f[0])
        if "frag" in f[3]:
            frags.add(f[0])
closed = lambda s: re.search(r"[.!?:]\s*$", s) is not None
out = []
for i, s in enumerate(exe):
    if s not in frags or (i > 0 and exe[i - 1] in frags and not closed(exe[i - 1])):
        continue  # not a piece, or the middle of a run that starts earlier
    run = [s]
    while not closed(run[-1]) and i + len(run) < len(exe) and len(run) < 8:
        run.append(exe[i + len(run)])
    if len(run) < 2 or not closed(run[-1]):
        continue
    whole = re.sub(r" {2,}", "  ", " ".join(x.strip() for x in run))
    if whole not in known and whole not in out:
        out.append(whole)
open(sys.argv[1], "w", encoding="utf-8", newline="\n").write("".join(w + "\n" for w in out))
print(len(out), "paragraphs")
