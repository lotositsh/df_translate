"""Turns trait tables (data/traits/*.tsv: en, ru_m, ru_f, note) into dictionary sentences for unit descriptions:
"He <en>." -> ru_m, "She <en>." -> ru_f. Output: data/m1/st_traits.tsv (loaded with the other accepted batches).
A Russian sentence longer than the English goes to ru_full (`wide`); multi-sentence paragraphs use the full form."""
import glob, os, re

FEM = {"he": "she", "He": "She", "his": "her", "His": "Her", "him": "her", "himself": "herself"}


def feminine(en):
    """The game's English for a female unit: "he/his/him/himself" -> "she/her/her/herself"."""
    return re.sub(r"\b(he|He|his|His|him|himself)\b", lambda m: FEM[m.group(1)], en)


assert feminine("He wishes his family well and keeps to himself") == "She wishes her family well and keeps to herself"
root = os.path.join(os.path.dirname(__file__), "..")
rows, seen = [], set()
for p in sorted(glob.glob(os.path.join(root, "data", "traits", "*.tsv"))):
    for line in open(p, encoding="utf-8"):
        f = line.rstrip("\n").split("\t") + ["", "", "", ""]
        en, m, fem = f[0], f[1], f[2]
        if not en or not m or not fem:
            continue
        # a whole sentence of its own ("Overall, he is untroubled by unmet needs"): no pronoun is added
        if en[0].isupper():
            for key, ru in ((f"{en}.", m), (f"{feminine(en)}.", fem)):
                if key not in seen:
                    seen.add(key)
                    rows.append(f"{key}	{ru}				" if len(ru) <= len(key) else f"{key}			wide		{ru}")
            continue
        for pron, ru in (("He", m), ("She", fem)):
            if pron == "He" and feminine(en) == en and re.search(r"\b(her|herself)\b", en):
                continue  # a row written for women only ("neglects herself"): "He ... herself" never shows up
            key = f"{pron} {en if pron == 'He' else feminine(en)}."
            if key in seen:
                continue
            seen.add(key)
            rows.append(f"{key}\t{ru}\t\t\t\t" if len(ru) <= len(key) else f"{key}\t\t\twide\t\t{ru}")
out = os.path.join(root, "data", "m1", "st_traits.tsv")
open(out, "w", encoding="utf-8", newline="\n").write("\n".join(rows) + "\n")
print(len(rows), "sentences ->", out)
