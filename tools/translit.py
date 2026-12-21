"""Words written by sound: lexicon nouns/adjectives whose Russian is the English spelled in Cyrillic. Usage: MIN=0.72 python tools/translit.py
(translit2.py: dictionary rows and multi-word entries, word by word; translit3.py: name glossary). Lists candidates
for a person to judge: most are real loanwords (гранит)."""
import os, re, sys, difflib
sys.stdout.reconfigure(encoding="utf-8")
# rough English -> Cyrillic spelling, enough to spot a word written by sound
MULTI = [("tch","ч"),("sch","ш"),("ch","ч"),("sh","ш"),("th","т"),("ph","ф"),("ck","к"),("qu","кв"),("oo","у"),("ee","и"),
         ("ea","и"),("ou","ау"),("ai","ай"),("ay","эй"),("kh","х"),("zh","ж"),("ts","ц"),("ya","я"),("yu","ю"),("x","кс"),("j","дж")]
SINGLE = dict(zip("abcdefghiklmnoprstuvwyz", "абкдефгхиклмнопрстуввйз"))
def tr(w):
    w = w.lower(); out = ""; i = 0
    while i < len(w):
        for a, b in MULTI:
            if w.startswith(a, i): out += b; i += len(a); break
        else:
            out += SINGLE.get(w[i], w[i]); i += 1
    return out
def norm(s): return re.sub(r"[ьъ]", "", s.lower().replace("ё", "е"))
rows = []
for f in sorted(os.listdir("data/lex")) + ["../lexicon.tsv"]:
    for n, l in enumerate(open(os.path.join("data/lex", f), encoding="utf-8"), 1):
        p = l.rstrip("\n").split("\t")
        if p[0] == "n" and len(p) >= 5: en, ru = p[1], p[4].split("|")[0]
        elif p[0] == "a" and len(p) >= 3: en, ru = p[1], p[2]
        else: continue
        if " " in en or len(en) < 4: continue
        a, b = norm(tr(en)), norm(ru)
        r = difflib.SequenceMatcher(None, a, b).ratio()
        if r >= float(os.environ.get("MIN","0.72")): rows.append((r, f, n, en, ru))
for r, f, n, en, ru in sorted(rows, reverse=True): print(f"{r:.2f}\t{f}:{n}\t{en}\t{ru}")
