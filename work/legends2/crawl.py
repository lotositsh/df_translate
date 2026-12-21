"""Legends HF page crawl: from the open HF page, click an English figure name in an untranslated line, N times.
The dev capture (dfrus/capture.txt) collects the untranslated lines. Usage: crawl.py [N]"""
import re, sys, random
sys.path.insert(0, r"D:\Claude work place\DF\tools")
from drive import screen, click_cell

n = int(sys.argv[1]) if len(sys.argv) > 1 else 30
seen = set()
random.seed(5)
for step in range(n):
    lines, gx, gy = screen()
    head = lines[7].strip()
    cands = []
    for r in range(9, 66):
        for m in re.finditer(r"(?<![A-Za-z])([A-Z][a-z]+ [A-Z][a-z]+)(?![a-z])", lines[r]):
            name = m.group(1)
            if name.split()[0] in ("In", "The", "Competing", "There") or name in seen:
                continue
            cands.append((name, m.start(1), r))
    print(f"{step:2} {head}  ({len(cands)} links)", flush=True)
    if not cands:
        break
    name, col, row = random.choice(cands[:12])
    seen.add(name)
    click_cell(col + 1, row, gx, gy)
