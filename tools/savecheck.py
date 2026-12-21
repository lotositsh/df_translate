"""Fast check that no save was touched: path, size and mtime of every file under the save folder.
Usage: savecheck.py snap   (records build/save_stat.txt)   |   savecheck.py   (compares, prints the differences)"""
import os, sys
root = os.path.join(os.environ["APPDATA"], "Bay 12 Games", "Dwarf Fortress", "save")
SNAP = os.path.join(os.path.dirname(__file__), "..", "build", "save_stat.txt")
now = {}
for d, _, fs in os.walk(root):
    for n in fs:
        st = os.stat(os.path.join(d, n))
        now[os.path.relpath(os.path.join(d, n), root)] = f"{st.st_size} {st.st_mtime_ns}"
if sys.argv[1:] == ["snap"]:
    open(SNAP, "w", encoding="utf-8").write("".join(f"{k}\t{v}\n" for k, v in sorted(now.items())))
    sys.exit(print(len(now), "files recorded"))
old = dict(l.rstrip("\n").split("\t") for l in open(SNAP, encoding="utf-8"))
diff = sorted(k for k in old.keys() | now.keys() if old.get(k) != now.get(k))
print(len(now), "files,", len(diff), "differ", diff[:5])
sys.exit(1 if diff else 0)
