"""Flags Russian words the morphology dictionary does not know (typos like "способн", broken endings).
Usage: check_ru.py <file.tsv> [...] [--cols 1,2]  (0-based TSV columns to check; default: every column)
Prints file:line: word (column). Exit 1 if anything is flagged. Needs the project venv (pymorphy3)."""
import re, sys
import pymorphy3
morph = pymorphy3.MorphAnalyzer()
args = [a for a in sys.argv[1:] if not a.startswith("--")]
cols = None
if "--cols" in sys.argv:
    cols = {int(c) for c in sys.argv[sys.argv.index("--cols") + 1].split(",")}
    args = [a for a in args if a != sys.argv[sys.argv.index("--cols") + 1]]
WORD = re.compile(r"[А-Яа-яЁё]+(?:-[А-Яа-яЁё]+)*")
bad = 0
for path in args:
    for n, line in enumerate(open(path, encoding="utf-8"), 1):
        for c, cell in enumerate(line.rstrip("\n").split("\t")):
            if cols is not None and c not in cols:
                continue
            for w in WORD.findall(cell):
                parts = w.split("-")
                if all(morph.word_is_known(p.lower()) or len(p) < 3 for p in parts):
                    continue
                print(f"{path}:{n}: {w} (col {c})")
                bad += 1
print(f"{bad} unknown words")
sys.exit(1 if bad else 0)
