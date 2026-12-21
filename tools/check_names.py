"""Checks name word translations (data/names_ru.tsv or agent batches) against their input rows.
Usage: python -I tools/check_names.py OUT.tsv [IN.tsv]   (IN: work/names/in/wN.tsv, to check coverage)"""
import re, sys
import pymorphy3
MORPH = pymorphy3.MorphAnalyzer()
CYR = re.compile(r"^[а-яё -]+$")
def noun(f, n):  # g|nom|gen|nompl|genpl
    p = f.split('|')
    if len(p) != n or p[0] not in ('m', 'f', 'n', 'p') or not all(CYR.match(x) for x in p[1:]):
        return False
    return True
def real(f):  # a head noun must be a dictionary word: no coined "фуксиновость", "хромание"
    return noun(f, 3) and all(MORPH.word_is_known(w) for w in re.split(r"[ -]", f.split('|')[1]) if w)
def adj(f):
    return CYR.match(f) and re.search(r"(ый|ий|ой)$", f.split(' ')[0])
errs = []
out = [l.rstrip('\n').split('\t') for l in open(sys.argv[1], encoding='utf-8') if l.strip() and not l.startswith('#')]
need = {}
if len(sys.argv) > 2:
    for l in list(open(sys.argv[2], encoding='utf-8'))[1:]:
        c = l.rstrip('\n').split('\t')
        need[c[0]] = c
seen = set()
for i, c in enumerate(out, 1):
    if len(c) != 8:
        errs.append(f"{i}: need 8 columns, got {len(c)}"); continue
    w, n, a, ab, vn, pp, pr, pre = c
    if w in seen: errs.append(f"{i}: {w} twice")
    seen.add(w)
    chk = [(n, lambda f: noun(f, 5), 'noun'), (ab, real, 'abstract (a dictionary word, or -)'), (vn, real, 'verbal noun (a dictionary word, or -)'),
           (a, adj, 'adj'), (pp, adj, 'past participle'), (pr, adj, 'present participle'), (pre, adj, 'prefix')]
    for f, ok, what in chk:
        if f != '-' and not ok(f): errs.append(f"{i} {w}: bad {what}: {f}")
    if w in need:
        r = need[w]
        has = {'noun': bool(r[1]), 'adj': bool(r[3]), 'verb': bool(r[4]), 'prefix': bool(r[5])}
        for f, kind, what in [(n, 'noun', 'noun'), (a, 'adj', 'adj'), (ab, 'adj', 'abstract'), (vn, 'verb', 'verbal noun'),
                              (pp, 'verb', 'past participle'), (pr, 'verb', 'present participle'), (pre, 'prefix', 'prefix')]:
            if has[kind] and f == '-' and what not in ('abstract', 'verbal noun'): errs.append(f"{i} {w}: missing {what}")
            if not has[kind] and f != '-': errs.append(f"{i} {w}: {what} given but the word has no {kind}")
for w in need:
    if w not in seen: errs.append(f"missing row {w}")
print('\n'.join(errs[:60]))
print(f"{len(out)} rows, {len(errs)} errors")
sys.exit(1 if errs else 0)
