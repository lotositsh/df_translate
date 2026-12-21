"""A catch-all "{1:any} <tail>" matches any text before the tail, so a specific row with the same tail loaded later
never wins ("{1:any} has been ignored." took "The citizenship petition of X has been ignored."). Catch-alls belong in
data/patterns_last.tsv. Usage: python -I tools/check_shadow.py  -> exit 1 and the pairs when a catch-all shadows a row.
Load order = text.rs shipped() / build_dist.sh."""
import os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORDER = ["instruments", "books", "talk", "origin", "", "ann", "desc", "gen", "you", "thoughts", "legends", "beasts",
         "artforms", "items", "app", "last"]
rows = []
for o in ORDER:
    for l in open(os.path.join(ROOT, "data", f"patterns{'_' + o if o else ''}.tsv"), encoding="utf-8"):
        if not l.startswith("#") and "\t" in l:
            rows.append((o or "main", l.split("\t")[0], l.rstrip("\r\n").split("\t")[1]))
bad = []
# the slot names differ between rows: compare the Russian with them blanked
same_ru = lambda a, b: re.sub(r"\{[^}]*\}", "{}", a) == re.sub(r"\{[^}]*\}", "{}", b)
for k, (o, en, ru) in enumerate(rows):
    # a unit-first row is as generic ("{1:unit} was expelled." took "The human X was expelled." from the agreeing row)
    if o == "last" or not re.fullmatch(r"\{1:(any|unit)\}[^{}]+", en):
        continue
    tail = en[en.index("}") + 1:]
    for o2, en2, ru2 in rows[k + 1:]:
        # a unit slot reads "The <np> <name>": it shadows only the rows that start so (a later "{1:tr} ..." is its
        # intended fallback, and "The guildhall agreement with X" is no unit)
        if en.startswith("{1:unit}") and not en2.startswith(("The {", "The consort of the {")):
            continue
        # an any slot never holds an opening date (text.rs date_lead): the dated rows are no victims; nor is a row
        # that says the same
        if en2.startswith("In ") or same_ru(ru, ru2):
            continue
        if en2.endswith(tail) and not en2.startswith(("{1:any}", "{1:unit}")):
            bad.append(f"{o}: {en!r} shadows {o2}: {en2!r}")
            break
print("\n".join(bad) or "no catch-all shadows a later row")
sys.exit(1 if bad else 0)
