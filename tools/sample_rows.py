"""H2/H5 corpora: rows the exe joins from a translated piece and a runtime value.
- save_rows.txt (H2): load screen row '<native name>, "<gloss>" <day> <month>, <season part>, <year>'. Live evidence:
  'Ogradushal Zustashzanginog?k Durad, "Reasontreason the Ancient Creek-Camp of Beards" 17th Opal, midwinter, 100'.
  Glosses from work/name_glosses.txt (read-only), months and season parts as the date code prints them.
- label_nums.txt (H5): short exe labels with a number the code appends ("Felsite 50", "Skills (10)", "Wealth: 3"),
  labels from work/exe_runs.txt that the ui_sweep filter keeps (1-3 words)."""
import glob, os, random, re
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
rnd = random.Random(5)
MONTHS = "Granite Slate Felsite Hematite Malachite Galena Limestone Sandstone Timber Moonstone Opal Obsidian".split()
PARTS = ["early spring", "midspring", "late spring", "early summer", "midsummer", "late summer", "early autumn",
         "midautumn", "late autumn", "early winter", "midwinter", "late winter"]
NATIVE = ["Ogradushal Zustashzanginogék Durad", "Kogan Ustuthrakust", "Litast Momuzrith"]


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


glosses = [l.strip() for l in open("work/name_glosses.txt", encoding="utf-8") if l.strip().startswith('"')]
rows = []
for i, g in enumerate(rnd.sample(glosses, 200)):
    m = i % 12
    rows.append(f"{NATIVE[i % 3]}, {g} {ordinal(1 + i % 28)} {MONTHS[m]}, {PARTS[m]}, {100 + i}")
rows += [f'{NATIVE[0]}, "Reasontreason the Ancient Creek-Camp of Beards" {ordinal(d)} {MONTHS[m]}, {PARTS[m]}, 100'
         for d, m in ((17, 10), (1, 0), (2, 5))]
open("work/save_rows.txt", "w", encoding="utf-8").write("\n".join(rows) + "\n")

KEEP = re.compile(r"^[A-Z][a-z]+( [A-Za-z][a-z]+){0,2}$")
# only labels that are dictionary rows: the corpus measures the number rule; a label without a row is ui_sweep's class
# (with Cyrillic: a kept row like the game title stays English), and no piece the game continues with a name ("Pray to",
# "Tell me about", "We have", "The presence of"): those never get a number
rows_en = {l.split("\t")[0] for f in glob.glob("data/m1/*.tsv") + ["data/dict.tsv"] for l in open(f, encoding="utf-8")
           if re.search("[а-яё]", l.split("\t")[1] if "\t" in l else "", re.I)}
PIECE = re.compile(r"^(We|There|You|Your|Their|Where|The) | (to|of|about|have|are|on|into|for|is|at|partners)$")
labels = sorted({l.strip() for l in open("work/exe_runs.txt", encoding="cp437") if KEEP.match(l.strip())} & rows_en)
labels = [l for l in labels if not PIECE.search(l)]
out = []
for lab in rnd.sample(labels, 300):
    out += [f"{lab} 50", f"{lab} (10)", f"{lab}: 3"]
open("work/label_nums.txt", "w", encoding="utf-8").write("\n".join(out) + "\n")
print(len(rows), "save rows,", len(out), "label rows from", len(labels), "labels")
assert ordinal(17) == "17th" and ordinal(22) == "22nd" and ordinal(11) == "11th"
