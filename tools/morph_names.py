"""Morphology check of data/names_ru.tsv: single-word noun forms (gen sg, nom pl, gen pl) against pymorphy3.
Prints suspects: WORD, column, given form, forms pymorphy3 expects. Usage: python -I tools/morph_names.py"""
import pymorphy3, sys
sys.stdout.reconfigure(encoding="utf-8")
m = pymorphy3.MorphAnalyzer()
def expect(nom, tags):
    ps = [p for p in m.parse(nom) if p.tag.POS == 'NOUN' and 'nomn' in p.tag and p.normal_form == nom]
    out = set()
    for p in ps:
        f = p.inflect(tags)
        if f: out.add(f.word)
    return out
bad = 0
for l in open('data/names_ru.tsv', encoding='utf-8'):
    c = l.rstrip('\n').split('\t')
    for col, f in ((1, c[1]), (3, c[3]), (4, c[4])):
        if f == '-': continue
        p = f.split('|')
        nom = p[1]
        if ' ' in nom or '-' in nom: continue
        checks = [('gen', p[2], {'sing', 'gent'})]
        if col == 1: checks += [('nom pl', p[3], {'plur', 'nomn'}), ('gen pl', p[4], {'plur', 'gent'})]
        for what, got, tags in checks:
            if p[0] == 'p' and 'sing' in tags: continue
            e = expect(nom, tags)
            if e and got.replace('ё', 'е') not in {x.replace('ё', 'е') for x in e}:
                bad += 1; print(c[0], what, got, '->', '/'.join(sorted(e)))
print(bad, 'suspects')
