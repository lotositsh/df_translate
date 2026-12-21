"""Lexicon nouns for the game's professions that had none (user's legends 2026-12-05: "In 2, Ngoso became a woodcutter
in Witchbites" stayed English: the sentence needs the profession as a noun in the instrumental). The Russian is the
profession label of the interface (data/m1, its full form), declined with pymorphy3 (tools/gen_wiki_lex.py decline).
The English list: DFHack `df.profession.attrs[i].caption` (work/legends2/professions.txt).
Usage: python -I tools/gen_prof_lex.py   (writes data/lex/l047_professions_all.tsv: professions, then entity positions)"""
import glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_wiki_lex import decline, ROOT  # noqa: E402
sys.stdout.reconfigure(encoding="utf-8")

# label -> lexicon term where the label is no person noun or is missing
FIX = {"Diagnoser": "диагност", "Swordsmaster": "мастер меча", "Drunk": "пьяница", "Performer": "артист",
       "Metalcrafter": "резчик по металлу"}
# substantivized adjectives (pymorphy finds no head noun): gender code and 12 forms
MANUAL = {"учёный": ("ma", "учёный|учёного|учёному|учёного|учёным|учёном|учёные|учёных|учёным|учёных|учёными|учёных")}
SKIP = {"Hunting Animal", "War Animal", "Baby"}  # creature roles and a baby: no figure takes these up
PLURAL = {"master thief": "master thieves"}  # English plural: the regular "s" unless listed

keys, labels = set(), {}
for p in [os.path.join(ROOT, "data", "lexicon.tsv")] + sorted(glob.glob(os.path.join(ROOT, "data", "lex", "*.tsv"))):
    if p.endswith("l047_professions_all.tsv"):
        continue
    for l in open(p, encoding="utf-8"):
        f = l.split("\t")
        if f[0] == "n" and len(f) > 2:
            keys.add(f[1])
for p in sorted(glob.glob(os.path.join(ROOT, "data", "m1", "*.tsv"))) + [os.path.join(ROOT, "data", "dict.tsv")]:
    for l in open(p, encoding="utf-8"):
        f = l.rstrip("\n").split("\t") + [""] * 6
        if f[0] and not f[0].startswith(("#", "@")) and f[1]:
            labels[f[0]] = f[5] or f[1]
rows = ["# professions as nouns (tools/gen_prof_lex.py): the interface labels, declined"]
for en in open(os.path.join(ROOT, "work", "legends2", "professions.txt"), encoding="utf-8").read().split("\n"):
    key = en.lower()
    if not en or key in keys or en in SKIP:
        continue
    term = FIX.get(en) or labels.get(en) or labels.get(en.title())
    assert term, f"no label for {en}"
    term = term[0].lower() + term[1:]
    try:
        g, forms = (MANUAL[term][0], MANUAL[term][1].split("|")) if term in MANUAL else decline(term, True)[::-1]
    except StopIteration:
        sys.exit(f"cannot find the head noun of {term!r} ({en})")
    rows.append("\t".join(["n", key, PLURAL.get(key, key + "s"), g, "|".join(forms)]))
# entity positions with no lexicon noun ("In 12, Atu became the head counselor of The Bent Sins"; DFHack: the world's
# entity positions, work/legends2/positions.txt): the players' dfint dictionary where it has them (steward, ringleader,
# boss, recordkeeper, doyen, overlord, chieftain, alderperson, dean, chieftess, consorts, chief, commander)
POS = {"alderperson": "старейшина", "baron consort": "барон-консорт", "boss": "босс", "building commissioner": "комиссар по строительству",
       "chief": "вождь", "chief chef": "главный повар", "chief doctor": "главный врач", "chief executioner": "главный палач",
       "chief housekeeper": "главный домоправитель", "chief justiciar": "верховный юстициарий",
       "chief keeper of the seal": "главный хранитель печати", "chief treasurer": "главный казначей", "chieftain": "вожак",
       "chieftess": "атаманша", "commander": "командир", "count consort": "граф-консорт", "dean": "декан", "doyen": "старейшина",
       "doyenne": "старейшина", "duke consort": "герцог-консорт", "field marshal": "фельдмаршал",
       "fire commissioner": "пожарный комиссар", "grain administrator": "распорядитель зерна", "head advisor": "главный советник",
       "head butler": "главный дворецкий", "head chamberlain": "главный камергер", "head chef": "шеф-повар",
       "head counselor": "главный наставник", "head cup-bearer": "главный виночерпий", "head housekeeper": "главный домоправитель",
       "head keeper of the seal": "главный хранитель печати", "head treasurer": "главный казначей",
       "high cup-bearer": "верховный виночерпий", "high doctor": "верховный врач", "high treasurer": "верховный казначей",
       "king consort": "король-консорт", "lord consort": "лорд-консорт", "overlord": "повелитель",
       "recordkeeper": "хранитель документов", "ringleader": "главарь", "road official": "дорожный чиновник",
       "royal chancellor": "королевский канцлер", "royal chef": "королевский повар", "royal executioner": "королевский палач",
       "royal treasurer": "королевский казначей", "steward": "управляющий"}
FEM = {"chieftess", "doyenne"}  # a woman's title: feminine agreement ("стала атаманшей")
MANUAL["старейшина"] = ("ma", "старейшина|старейшины|старейшине|старейшину|старейшиной|старейшине|старейшины|старейшин|старейшинам|старейшин|старейшинами|старейшинах")  # -а: accusative -у
MANUAL["управляющий"] = ("ma", "управляющий|управляющего|управляющему|управляющего|управляющим|управляющем|управляющие|управляющих|управляющим|управляющих|управляющими|управляющих")
listed = set(open(os.path.join(ROOT, "work", "legends2", "positions.txt"), encoding="utf-8").read().split("\n"))
for key, term in POS.items():
    if key in keys:
        continue
    # the plural the raws give: "chieftesses", "barons consort", "chief keepers of the seal"
    w = key.split(" ")
    tries = [key + "es", w[0] + "s " + " ".join(w[1:]), " ".join(w[:2]) + "s " + " ".join(w[2:])]
    plural = next((p.strip() for p in tries if p.strip() in listed), key + "s")
    g, forms = (MANUAL[term][0], MANUAL[term][1].split("|")) if term in MANUAL else decline(term, True)[::-1]
    if key in FEM:
        g = "f" + g[1:]
    rows.append("\t".join(["n", key, plural, g, "|".join(forms)]))
open(os.path.join(ROOT, "data", "lex", "l047_professions_all.tsv"), "w", encoding="utf-8", newline="\n").write("\n".join(rows) + "\n")
print(len(rows) - 1, "nouns")
