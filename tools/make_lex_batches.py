"""Splits build/raw_names.tsv into lexicon batches work/m2/in/lNNN.tsv (200 rows), priority order by kind,
skipping English keys already in data/lexicon.tsv or data/lex/*.tsv."""
import glob, os
root = os.path.join(os.path.dirname(__file__), "..")
ORDER = ["item", "material", "color", "shape", "bodypart", "position", "creature", "plant"]
done = set()
for p in [os.path.join(root, "data", "lexicon.tsv")] + glob.glob(os.path.join(root, "data", "lex", "*.tsv")):
    done |= {l.split("\t")[1] for l in open(p, encoding="utf-8") if "\t" in l and not l.startswith("#")}
rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(root, "build", "raw_names.tsv"), encoding="utf-8")]
rows = [r for r in rows if r[1] not in done and r[0] in ORDER]  # prefstring: a table of its own (gen_desc)
def rank(r):
    # fortress-relevant first: domestic creatures, then ordinary animals; animal people and giants last
    late = r[0] == "creature" and (r[1].endswith((" man", " woman", " men", " women")) or r[1].startswith("giant "))
    return (ORDER.index(r[0]), "domestic" not in r[4], late)
rows.sort(key=rank)  # stable: keeps alphabetical order inside a group
out = os.path.join(root, "work", "m2", "in")
os.makedirs(out, exist_ok=True)
os.makedirs(os.path.join(root, "work", "m2", "out"), exist_ok=True)
# continue numbering after accepted batches so names never collide
first = 1 + max([int(os.path.basename(p)[1:4]) for p in glob.glob(os.path.join(root, "data", "lex", "l*.tsv"))] or [0])
for f in glob.glob(os.path.join(out, "l*.tsv")):
    os.remove(f)
for i in range(0, len(rows), 200):
    with open(os.path.join(out, "l%03d.tsv" % (first + i // 200)), "w", encoding="utf-8", newline="\n") as f:
        f.write("".join("\t".join(r) + "\n" for r in rows[i:i + 200]))
print(len(rows), "rows ->", (len(rows) + 199) // 200, "batches in", out)
