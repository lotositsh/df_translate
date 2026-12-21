"""P11: measured fields (work/live*_budget.txt) whose drawn wording no longer fits after the full-word rewrite.
A field fits a wording of n cells when n < cells (n <= cells where the field ends at a background or the edge)."""
import glob, sys
sys.path.insert(0, "tools")
from count_short import rows
sys.stdout.reconfigure(encoding="utf-8")
by = {}
for p, n, f in rows():
    for k in {f[1], f[5]} - {""}:
        by.setdefault(k, []).append((f[0], f[1], f[5], f[3]))
seen = set()
for path in sorted(glob.glob("work/live*_budget.txt")):
    for line in open(path, encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        if len(f) < 5 or not f[0].isdigit() or f[2] in ("overwritten", "P11"):
            continue
        cells, stop, short, full = int(f[0]), f[2], f[3], f[4]
        room = cells + 1 if stop in ("background", "edge") else cells
        for en, ru, rfull, flags in by.get(full, []) + by.get(short, []):
            shortest = min((w for w in (ru, rfull) if w), key=len)
            if "wide" not in flags and len(shortest) >= room and en not in seen:
                seen.add(en)
                print(f"{path[5:10]}\t{cells}\t{stop}\t{en}\t{ru}\t{rfull}\t{len(shortest)}")
