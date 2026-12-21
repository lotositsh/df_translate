"""Checks lexicon files (data/lexicon.tsv format). Errors: line shape, gender code, form count,
characters, duplicate keys across all given files, adjective lemmas the engine cannot decline.
Warn: single-word noun forms that pymorphy3 does not produce for that word (needs the project venv).
Usage: check_lex.py <lexicon.tsv> [...]   exit 1 on any error"""
import os, re, sys
CYR = re.compile(r"^[А-Яа-яЁё][А-Яа-яЁё \-,()'/]*$")  # '/': лестница вверх/вниз
CASES = ["nomn", "gent", "datv", "accs", "ablt", "loct"]
try:
    import pymorphy3
    morph = pymorphy3.MorphAnalyzer()
except ImportError:
    morph = None

def expected(word, anim_code, plural):
    """All pymorphy3 forms per case for a noun lemma, or None if the word is unknown."""
    for p in morph.parse(word):
        if p.tag.POS == "NOUN" and p.tag.case == "nomn" and p.tag.number == ("plur" if plural else "sing") \
                and (p.tag.animacy == ("anim" if anim_code == "a" else "inan")):
            out = []
            for c in CASES:
                forms = {f.word for f in p.lexeme if f.tag.case == c and f.tag.number == p.tag.number}
                forms |= {f.word for f in p.lexeme if c == "ablt" and f.tag.case == c and f.tag.number == p.tag.number}
                out.append(forms)
            return out
    return None

errors = warns = 0
seen = {}
for path in sys.argv[1:]:
    for n, line in enumerate(open(path, encoding="utf-8").read().split("\n"), 1):
        if not line.strip() or line.startswith("#"):
            continue
        f = line.split("\t")
        where = f"{path}:{n}"
        def err(m):
            global errors
            errors += 1
            print(f"ERROR {where}: {m}")
        def warn(m):
            global warns
            warns += 1
            print(f"warn  {where}: {m}")
        kind = f[0]
        if kind == "n" and len(f) == 5:
            if not re.fullmatch(r"[mfnp][ai]", f[3]):
                err("gender+animacy must be one of m/f/n/p then a/i")
            forms = f[4].split("|")
            if len(forms) != 12:
                err(f"need 12 forms, got {len(forms)}")
                continue
            if any(not CYR.match(x) for x in forms):
                err("forms must be Cyrillic words")
            key = ("n", f[1])
            # a Russian plural used for both numbers ("валики свитка", "кишки") agrees as a plural: gender p
            if f[3][0] != "p" and forms[0] == forms[6] and forms[1] == forms[7] and re.search("[ыи]$", forms[0].split()[0]) \
                    and forms[1] != forms[0]:
                err(f"{forms[0]!r} is a plural in both numbers: gender must be p")
            if morph and " " not in forms[0] and "-" not in forms[0] and f[3][0] != "p":
                for plural in (False, True):
                    exp = expected(forms[6 if plural else 0].lower(), f[3][-1], plural)
                    got = forms[6:] if plural else forms[:6]
                    if exp:
                        bad = [CASES[i] for i in range(6) if got[i].lower() not in exp[i]]
                        if bad:
                            warn(f"{forms[0]} {'pl' if plural else 'sg'}: pymorphy disagrees on {','.join(bad)}")
        elif kind == "a" and len(f) in (3, 4):
            key = ("m", f[1])
            if len(f) == 4 and f[3] not in ("p", "t"):
                err("4th column of an a line must be p (possessive) or t (plant)")
            last = f[2].split(" ")[-1]
            if not re.search("(ый|ий|ой)$", last) and not (len(f) == 4 and last.endswith("ий")):
                warn(f"lemma {f[2]!r} does not end in ый/ий/ой: it will not decline")
            if not CYR.match(f[2]):
                err("lemma must be Cyrillic")
        elif kind == "g" and len(f) in (3, 4):
            key = ("m", f[1])
            if len(f) == 4 and f[3] != "t":
                err("4th column of a g line must be t (plant)")
            if not CYR.match(f[2]):
                err("postmodifier must be Cyrillic")
        elif kind == "p" and len(f) == 2:
            key = ("p", f[1])  # a part of a plant (tools/plant_parts.py)
        elif kind == "i" and len(f) == 4:
            key = ("i", f[1], f[3])  # W7: a raws item ADJECTIVE with its item noun ("giant" + "axe blade")
            if len(f[1].split()) != len(f[2].split()) or not CYR.match(f[2]):
                err("i line: one Cyrillic adjective per English word")
        else:
            err("unknown line shape (n: 5 columns, a: 3-4, g: 3-4, p: 2, i: 4)")
            continue
        if not f[1].strip():
            err("English key must not be empty")
        if key in seen:
            err(f"duplicate {key[0]} key {f[1]!r} (first at {seen[key]})")
        seen[key] = where
# the plural key must be the plural the raws give (else "seeds"/"emeralds" never match a lexicon entry)
raw_path = os.path.join(os.path.dirname(__file__), "..", "build", "raw_names.tsv")
if os.path.exists(raw_path):
    raw_pl = {}
    for line in open(raw_path, encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        if len(f) > 2 and f[2] and f[0] in ("creature", "plant", "item", "material"):
            raw_pl.setdefault(f[1], set()).add(f[2])
    for path in sys.argv[1:]:
        for n, line in enumerate(open(path, encoding="utf-8").read().split("\n"), 1):
            f = line.split("\t")
            if len(f) == 5 and f[0] == "n" and f[1] in raw_pl and f[2] not in raw_pl[f[1]]:
                errors += 1
                print(f"ERROR {path}:{n}: plural key {f[2]!r}, the raws have {sorted(raw_pl[f[1]])}")
# A body part by side: "left X" and "right X" name one part, so their Russian head noun is the same (L12: rows from
# two batches gave left «стопа», right «ступня»). Side rows the engine can compose (only position words before a
# lexicon noun) were dropped; the rest keep a wording of their own (hip -> тазобедренный сустав) and must agree.
side = {}
for path in sys.argv[1:]:
    for n, line in enumerate(open(path, encoding="utf-8").read().splitlines(), 1):
        f = line.split("	")
        if len(f) == 5 and f[0] == "n" and f[1].split()[0] in ("left", "right") and " " in f[1]:
            side.setdefault(f[1].split(" ", 1)[1], []).append((f"{path}:{n}", f[1], f[4].split("|")[0].split()[-1]))
for rest, rows in side.items():
    if len({r[2] for r in rows}) > 1:
        errors += 1
        print("ERROR " + "; ".join(f"{w} {en!r} -> {head}" for w, en, head in rows) + ": one part, one noun")
# Russian spelling: never ы after к г х ж ш ч щ (большые, цветкы: a declension made by rule, not by ear)
for path in sys.argv[1:]:
    for n, line in enumerate(open(path, encoding="utf-8").read().splitlines(), 1):
        f = line.split("\t")
        if len(f) > 2 and f[0] in ("n", "a", "g") and re.search("[кгхжшчщ]ы", " ".join(f[2:])):
            errors += 1
            print(f"ERROR {path}:{n}: ы after к/г/х/ж/ш/ч/щ in {f[1]!r}")
print(f"{errors} errors, {warns} warnings")
sys.exit(1 if errors else 0)
