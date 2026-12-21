"""Lint for translation tables (data/dict.tsv and batch outputs).

Usage: check.py <file.tsv> [...]            exit 1 on any error
Columns: en, ru, budget, flags, note, ru_full   (tab separated; lines starting with # are comments)
Flags: c (centered), skip (not player-facing, ru empty), keep (ru == en on purpose), frag (needs grammar layer, ru empty),
       wide (no readable translation fits the budget: ru empty, natural translation in ru_full; shown in English
       until there is evidence that the field is wider)

Errors: shape, flags, encoding, width over a measured budget (budget column), edge whitespace, tags, final colon,
duplicates (the build concatenates data/m1/*.tsv then data/dict.tsv and the last row wins, so an earlier row with the
same en and another translation is dead data).
Errors also: an abbreviated word in ru or ru_full ("Лёг.", "Гот. хор. блюдо"; P11: full words only, "и т. д." is writing).
Warnings: width over the English length (no measured budget: the hook draws it in the free cells of its field; with no
room the English stays and the field is logged as a P11 miss, never cut), glossary, numbers, final punctuation.
Table rows (@name:en) are pieces joined inside sentences: no width, edge space, colon or Cyrillic checks.
A Russian row without Cyrillic (key names, symbols) needs its reason in the note.
"""
import re, sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from count_short import abbreviated  # noqa: E402

# the same set as text.rs encode_char (dashes are drawn as a hyphen there)
ALLOWED = set(map(chr, range(0x20, 0x7F))) | set(map(chr, range(0x410, 0x450))) | set("Ёё«»°—–")
TAG = re.compile(r"\[[A-Z_]+(?::[^\]]*)?\]")
# W14: words of product and system names that stay Latin on screen (Exceptions in PLAN.md); acronyms (FPS, XML) too
PRODUCT_WORDS = {"Dwarf", "Fortress", "Bay", "Games", "Studio", "Simple", "DirectMedia", "Layer", "Firelight", "Technologies",
                 "Windows", "Mac", "OpenGL", "Steam", "Workshop", "Lanczos", "Tarn", "Adams", "Toady", "DFHack",
                 # key names as printed on the keys
                 "Ctrl", "Shift", "Alt", "Enter", "Backspace", "Tab", "Esc", "Insert", "Print", "Delete", "Home", "End"}
# W10: slang and jargon a player would not expect in the interface (the justice tab "Cold cases" was «Висяки»)
SLANG = ("висяк",)
FLAGS = {"c", "skip", "keep", "frag", "wide", "r"}  # r: right-aligned field (text.rs)


def glossary():
    path = os.path.join(os.path.dirname(__file__), "..", "docs", "GLOSSARY.md")
    terms = []
    for line in open(path, encoding="utf-8"):
        cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
        if line.startswith("|") and len(cells) == 3 and cells[0] not in ("en", "---"):
            terms.append((re.compile(r"\b%s\b" % re.escape(cells[0]), re.I), re.compile("|".join(x.strip() for x in cells[2].split(",")), re.I), cells[0]))
    return terms


def check_file(path, terms, seen):
    errors, warnings, stats = [], [], collections.Counter()
    for n, line in enumerate(open(path, encoding="utf-8").read().split("\n"), 1):
        if not line.strip() or line.startswith("#"):
            continue
        f = line.split("\t") + [""] * 6
        en, ru, budget, flags, note, full = f[:6]
        err = lambda m: errors.append(f"{path}:{n}: {m}: {en!r} -> {ru!r}")
        warn = lambda m: warnings.append(f"{path}:{n}: {m}: {en!r} -> {ru!r}")
        if not en:
            err("empty en")
            continue
        fl = set(flags.split(",")) - {""}
        if fl - FLAGS:
            err(f"unknown flags {sorted(fl - FLAGS)}")
        piece = en.startswith("@")
        live = not piece and not fl & {"skip", "frag", "keep"} and (ru or ("wide" in fl and full))
        if live:
            if en in seen and seen[en] != (ru, full):
                err(f"duplicate en with a different ru (first: {seen[en]!r})")
            seen[en] = (ru, full)
        if fl & {"skip", "frag", "wide"}:
            stats[next(x for x in ("skip", "frag", "wide") if x in fl)] += 1
            if ru:
                err("skip/frag/wide rows must have an empty ru")
            if "wide" in fl and full and len(full) <= len(en):
                err("wide, but ru_full fits the English length: put it into ru")
            if "wide" in fl and (not full or set(full) - ALLOWED or not re.search("[А-Яа-яЁё]", full)):
                err("wide needs a displayable Russian ru_full")
            if "frag" in fl and not note:
                err("frag needs a note")
            continue
        if not ru:
            err("empty ru without skip/frag")
            continue
        if "keep" in fl:
            stats["keep"] += 1
            if ru != en:
                err("keep rows must have ru == en")
            continue
        stats["translated"] += 1
        for label, text in (("ru", ru), ("ru_full", full)):
            bad = sorted(set(text) - ALLOWED)
            if bad:
                err(f"{label} has characters the game font cannot show {bad}")
            if text and sorted(TAG.findall(en)) != sorted(TAG.findall(text)):
                err(f"{label}: tags differ")
        if piece:
            continue
        # W14: an English word copied into the Russian (a Latin target: "Hard" -> "Hard", "temp") needs its reason in
        # the note (a product or file name, a key name); roman numerals and markup tags are no words
        for label, text in (("ru", ru), ("ru_full", full)):
            copied = [w for w in re.findall(r"(?<![A-Za-z])[A-Za-z]{3,}(?![A-Za-z])", TAG.sub("", text))
                      if not re.fullmatch("[A-Z]+", w) and w not in PRODUCT_WORDS
                      and re.search(r"(?<![A-Za-z])" + w + r"(?![A-Za-z])", en, re.I)]
            if copied and not note:
                err(f"{label} keeps English words {copied}: translate them, or give the reason in note")
        if not re.search("[А-Яа-яЁё]", ru) and not note:
            err("ru has no Cyrillic (use the keep flag, or give the reason in note)")
        limit = int(budget) if budget.strip().isdigit() else len(en)
        if budget.strip() and int(limit) > len(en) and not note:
            err("budget above the English length needs evidence in note")
        if len(ru) > limit:
            (err if budget.strip() else warn)(f"width {len(ru)} > budget {limit}")
        for label, text in (("ru", ru), ("ru_full", full)):
            if abbreviated(text, full if label == "ru" else "", en):
                err(f"{label} abbreviated {abbreviated(text, full if label == 'ru' else '', en)} (P11: full words only)")
        for label, text in (("ru", ru), ("ru_full", full)):
            if any(w in text.lower() for w in SLANG):
                err(f"{label} uses slang {[w for w in SLANG if w in text.lower()]} (W10)")
        lead = lambda s: len(s) - len(s.lstrip(" "))
        trail = lambda s: len(s) - len(s.rstrip(" "))
        if (lead(en), trail(en)) != (lead(ru), trail(ru)):
            err("leading/trailing spaces differ")
        if en.rstrip().endswith(":") != ru.rstrip().endswith(":"):
            err("final colon differs")
        if full:
            stats["has_ru_full"] += 1
        if sorted(re.findall(r"\d+", en)) != sorted(re.findall(r"\d+", ru)):
            warn("numbers differ")
        if bool(re.search(r"[.!?]$", en.rstrip())) != bool(re.search(r"[.!?]$", ru.rstrip())):
            warn("final punctuation differs")
        for term, stems, name in terms:
            if term.search(en) and not stems.search(ru) and "glossary" not in note.lower():
                warn(f"glossary '{name}'")
    return errors, warnings, stats


if __name__ == "__main__":
    terms, seen, total = glossary(), {}, collections.Counter()
    all_err = []
    for path in sys.argv[1:]:
        errors, warnings, stats = check_file(path, terms, seen)
        total.update(stats)
        all_err += errors
        for m in errors:
            print("ERROR", m)
        for m in warnings:
            print("warn ", m)
        print(f"{path}: {dict(stats)}; {len(errors)} errors, {len(warnings)} warnings")
    # W10: one Russian label for an English word and a compound of it ("Mill", "Windmill", "Millstone": all
    # «Мельница» in one build menu): the compound names another thing and needs its own word
    nouns = set()
    for p in __import__("glob").glob(os.path.join(os.path.dirname(__file__), "..", "data", "lex", "*.tsv")):
        for line in open(p, encoding="utf-8"):
            f = line.split("	")
            if f[0] == "n" and len(f) > 2:
                nouns |= {f[1], f[2]}
    by_ru = collections.defaultdict(set)
    for en, (ru, full) in seen.items():
        if ru and " " not in en and en[:1].isupper():
            by_ru[ru].add(en)
    for ru, ens in sorted(by_ru.items()):
        for a in sorted(ens):
            for b in sorted(ens):
                al, bl = a.lower(), b.lower()
                rest = bl.replace(al, "", 1) if al in bl and al != bl and not al.endswith("s") else ""
                # the wiki translator dictionary names both by one word (Millstone «Мельница», the mill building)
                if rest and (bl.startswith(al) or bl.endswith(al)) and rest in nouns and (al, bl) not in {("mill", "millstone")}:
                    all_err.append(f"{a!r} and {b!r} are both {ru!r}: the compound needs its own word (W10)")
                    print("ERROR", all_err[-1])
    # R3 (player request): "forgotten beast" is «забытая тварь» everywhere (lexicon, patterns, labels); «забытой
    # божественной ...» is another phrase
    beast = re.compile(r"забыт[а-яё]* (звер|чудовищ|чудищ)", re.I)
    # an English word written in Cyrillic letters where Russian has its own word (user, 2026-12-04: chert was «черт»):
    # merman водяной, perry грушевый сидр, cavern подземная пещера (the wiki has priority: chert черт, sole солей and
    # puddingstone пуддингстон stay), and slang in the interface (Рандом, Игнор, Тренинг, Ресентимент)
    sound = re.compile(r"(?<![а-яё])(мерман[а-я]*|перри|каверн[а-я]*"
                       r"|рандом|игнор|тренинг[а-я]*|ресентимент[а-я]*)(?![а-яё])", re.I)
    for p in sorted(__import__("glob").glob(os.path.join(os.path.dirname(__file__), "..", "data", "**", "*.tsv"), recursive=True)):
        for n, line in enumerate(open(p, encoding="utf-8"), 1):
            ru = "	".join(line.split("	")[1:])
            if beast.search(ru):
                all_err.append(f"{os.path.relpath(p)}:{n}: forgotten beast is «забытая тварь» (R3): {beast.search(ru).group()!r}")
                print("ERROR", all_err[-1])
            if sound.search(ru):
                all_err.append(f"{os.path.relpath(p)}:{n}: an English word spelled in Cyrillic: {sound.search(ru).group()!r}")
                print("ERROR", all_err[-1])
    print(f"TOTAL {dict(total)}; {len(all_err)} errors")
    sys.exit(1 if all_err else 0)
