"""Splits untranslated source strings of one class into batch input files.
Usage: make_batches.py <en_source.tsv> <class> <out_dir> [size=350]
Skips strings already present in data/dict.tsv or in any <out_dir>/../out/*.tsv."""
import sys, os, glob
src, cls, out = sys.argv[1:4]
size = int(sys.argv[4]) if len(sys.argv) > 4 else 350
root = os.path.join(os.path.dirname(__file__), "..")
done = set()
for p in [os.path.join(root, "data", "dict.tsv")] + glob.glob(os.path.join(out, "..", "out", "*.tsv")):
    done |= {l.split("\t")[0] for l in open(p, encoding="utf-8") if l.strip() and not l.startswith("#")}
todo = [l.split("\t")[0] for l in open(src, encoding="utf-8") if l.rstrip("\n").split("\t")[1] == cls]
todo = [t for t in todo if t not in done]
os.makedirs(out, exist_ok=True)
for i in range(0, len(todo), size):
    with open(os.path.join(out, f"{i // size + 1:03}.tsv"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(todo[i:i + size]) + "\n")
print(f"{len(todo)} strings -> {(len(todo) + size - 1) // size} batches of {size} in {out}")
