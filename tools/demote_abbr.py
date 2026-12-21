"""Markup/prose files skip accept.py's abbreviation demotion; this applies it to word abbreviations
like "Сильн." (4+ letters before a period, followed by a word) in the given files, in place."""
import re, sys
ABBR = re.compile(r"(?<![А-Яа-яЁё])[А-Яа-яЁё]{2,6}\.(?= ?[А-Яа-яЁё])")
COMMON = {"инф", "макс", "мин", "ур", "доп", "см", "шт", "ед", "вкл", "выкл", "др", "св"}
for path in sys.argv[1:]:
    lines, n = open(path, encoding="utf-8").read().split("\n"), 0
    for i, line in enumerate(lines):
        f = line.split("\t")
        if len(f) < 6 or not f[1] or f[3]:
            continue
        bad = [m for m in ABBR.findall(f[1]) if m[:-1].lower() not in COMMON]
        # a real sentence end is followed by a capital letter; abbreviations by lowercase
        bad = [m for m in bad if re.search(re.escape(m) + r" ?[а-яё]", f[1])]
        if bad and not f[5]:
            print(f"{path}:{i + 1}: abbreviation without ru_full, fix by hand: {f[1]}")
        elif bad:
            f[1], f[3] = "", "wide"
            f[4] = (f[4] + "; " if f[4] else "") + "auto: unreadable abbreviation"
            lines[i], n = "\t".join(f), n + 1
    open(path, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
    print(path, n, "demoted")
