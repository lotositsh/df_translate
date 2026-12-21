"""Accepts a checked batch: demotes unreadable abbreviations to `wide`, moves the file to data/m1/.
Usage: accept.py <work/m1/out/NNN.tsv> [...]   (run tools/check.py on data/m1 afterwards)"""
import re, sys, os
COMMON = {"инф", "макс", "мин", "ур", "доп", "см", "шт", "ед", "вкл", "выкл", "др", "т", "д", "п", "г", "св"}
SHORT = re.compile(r"(?<![А-Яа-яЁё])([А-Яа-яЁё]{1,3})\.(?!\.)")
root = os.path.join(os.path.dirname(__file__), "..")
for path in sys.argv[1:]:
    out, demoted = [], 0
    for line in open(path, encoding="utf-8").read().split("\n"):
        f = line.split("\t") + [""] * 6
        en, ru, budget, flags, note, full = f[:6]
        # sentence batches (sNNN.tsv) are prose: a short word before a period is normal there
        prose = os.path.basename(path).startswith("s")
        bad = [m for m in SHORT.findall(ru) if m.lower() not in COMMON and not en.rstrip().endswith(".") and not prose]
        if line.strip() and not line.startswith("#") and ru and not flags and bad:
            ru, flags, full, note = "", "wide", full or f[1], (note + "; " if note else "") + "auto: unreadable abbreviation"
            demoted += 1
        out.append("\t".join([en, ru, budget, flags, note, full]) if line.strip() else line)
    dest = os.path.join(root, "data", "m1", os.path.basename(path))
    open(dest, "w", encoding="utf-8", newline="\n").write("\n".join(out))
    os.remove(path)
    print(f"{os.path.basename(path)}: accepted, {demoted} rows demoted to wide")
