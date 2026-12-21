"""P11 measure: abbreviated and cut wordings in data/ and in the live field-width captures.

Usage: python -I tools/count_short.py [-v]
data: rows whose ru (the short form drawn where the full one has no room) holds an abbreviation ("Лёг.", "Гот. хор.
блюдо") or a cut ("...", "…" after a letter); `wide` rows (no Russian until the frame has room).
captures (work/live*_budget.txt: cells, full length, stop, short, full): fields whose drawn form is abbreviated or cut,
and P11 misses (stop "P11": no wording fits, the English stays).
"""
import glob, re, sys

WORD = re.compile(r"[А-Яа-яЁё]+")
ABBR = re.compile(r"(?<![А-Яа-яЁё])([А-Яа-яЁё]+)\.")
STANDARD = re.compile(r"(?<![А-Яа-яЁё])т\. ?[дп]\.")
CUT = re.compile(r"[А-Яа-яЁёA-Za-z](\.\.\.|…)")


_KNOWN = None


def known_words():
    """Russian words that stand as words in two rows of data or more: a short form that is one of them is a word, not a
    cut ("Род" for "Lineage", "Рассказ")."""
    global _KNOWN
    if _KNOWN is None:
        from collections import Counter
        count = Counter()
        for p in glob.glob("data/**/*.tsv", recursive=True):
            for line in open(p, encoding="utf-8"):
                # the Russian columns; a word of two rows or more is a word ("Род", "Устал"), a cut stands in its own row
                count.update({w.lower().replace("ё", "е") for w in WORD.findall("	".join(line.split("	")[1:]))})
        _KNOWN = {w for w, n in count.items() if n >= 2}
    return _KNOWN


def abbreviated(ru, full="", en=""):
    """Abbreviated words of `ru`: a word ending in '.' that is the start of a longer word of `full`; or a word of up to 6 letters ending in '.' followed by a lowercase word, or ending a label whose English has
    no period (a sentence end is followed by a capital letter)."""
    norm = lambda w: w.lower().replace("ё", "е")
    words = {norm(w) for w in WORD.findall(full)}
    out = []
    # "и т. д." / "и т. п." are standard writing (the English has "etc."), not a shortened label
    ru = STANDARD.sub("", ru)
    for m in ABBR.finditer(ru):
        w, rest = m.group(1), ru[m.end():]
        if words and norm(w) not in words and any(x.startswith(norm(w)) and x != norm(w) for x in words):
            out.append(w + ".")
        # W3: a period before lowercase, a bracket or a number ("ч. II" for "Part II"), or ending a short label whose
        # English has no period ("Мастерск." for "Workshops")
        elif re.match(r" ?[а-яё/]|\(| ?[0-9]| [IVXLC]+\b", rest) or (
                not rest.strip() and not en.rstrip().endswith(".") and (len(w) <= 6 or len(ru.split()) <= 3)):
            out.append(w + ".")
    # W3: a cut word with no period ("Проф" for "Prof", full «Профессия»): the word of a one-word label ("Маст-во"
    # too), up to 6 letters, that only starts a word of the full form and stands in no other row of data; a short
    # adjective ("Смел" for "Bold", full «Смелый») is a word
    one = len(re.sub(r"\[[^\]]*\]", "", ru).split()) == 1
    for w in WORD.findall(ru) if one else []:
        n = norm(w)
        if words and len(w) <= 6 and n not in words and n not in known_words() \
                and any(x.startswith(n) and len(x) > len(n) for x in words) \
                and not any(n + e in words for e in ("ый", "ий", "ой", "ный")):
            out.append(w)
    return out


def rows():
    for p in sorted(glob.glob("data/m1/*.tsv")) + ["data/dict.tsv"]:
        for n, line in enumerate(open(p, encoding="utf-8"), 1):
            f = line.rstrip("\n").split("\t")
            if line.startswith("#") or len(f) < 2 or f[0].startswith("@"):
                continue
            f += [""] * (6 - len(f))
            yield p, n, f


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    verbose = "-v" in sys.argv
    abbr = cut = wide = 0
    for p, n, f in rows():
        en, ru, flags, full = f[0], f[1], f[3].split(","), f[5]
        if "wide" in flags:
            wide += 1
            continue
        a, c = abbreviated(ru, full, en), CUT.search(ru) and not CUT.search(en)
        abbr += bool(a)
        cut += bool(c)
        if verbose and (a or c):
            print(f"{p}:{n}\t{en}\t{ru}\t{full}")
    # pattern rows: a short word with a period before lowercase, a bracket or the end ("{1} (подзаб.)"); "шт." after a
    # count and "г." after a year are unit marks
    pat = 0
    for p in sorted(glob.glob("data/patterns*.tsv")):
        for n, line in enumerate(open(p, encoding="utf-8"), 1):
            f = line.rstrip("\n").split("\t")
            if line.startswith("#") or len(f) < 2 or f[0].rstrip().endswith((".", ".)")):
                continue
            ru = re.sub(r"(?<![А-Яа-яЁё])(г|шт)\.", "", STANDARD.sub("", f[1]))
            if any(len(m.group(1)) <= 6 and re.match(r" ?[а-яё/]|[()]|$", ru[m.end():]) for m in ABBR.finditer(ru)):
                pat += 1
                if verbose:
                    print(f"{p}:{n}\t{f[0]}\t{f[1]}")
    print(f"data: abbreviated {abbr}, cut {cut}, wide {wide}; pattern rows abbreviated {pat}")
    # the same fields with the current data (a field is found by the wording the capture drew)
    by = {}
    for p, n, f in rows():
        for k in {f[1], f[5]} - {""}:
            by.setdefault(k, []).append(f)
    drawn_abbr = drawn_cut = misses = now_abbr = 0
    for p in sorted(glob.glob("work/live*_budget.txt")):
        for line in open(p, encoding="utf-8"):
            f = line.rstrip("\n").split("\t")
            if len(f) < 5 or not f[0].isdigit():
                continue
            if f[2] == "P11":
                misses += 1
                continue
            cells, short, full = int(f[0]), f[3], f[4]
            drawn = full if full and len(full) < cells else short
            drawn_abbr += bool(abbreviated(drawn, full))
            drawn_cut += bool(CUT.search(drawn) and not CUT.search(full or short))
            for r in by.get(full, []) + by.get(short, []):
                w = r[5] if r[5] and len(r[5]) < cells else r[1]
                now_abbr += bool(abbreviated(w, r[5], r[0]))
    print(f"captures: drawn abbreviated {drawn_abbr} (with the current data {now_abbr}), drawn cut {drawn_cut}, P11 misses {misses}")


if __name__ == "__main__":
    main()
