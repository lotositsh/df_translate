"""Game-folder snapshot for install/uninstall checks.
  snapshot.py take <dir> <out.json>      hash every file
  snapshot.py diff <a.json> <b.json>     list added / removed / changed; exit 1 if any
"""
import hashlib, json, os, sys

def take(root):
    out = {}
    for d, _, files in os.walk(root):
        for f in files:
            p = os.path.join(d, f)
            h = hashlib.sha256()
            with open(p, "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b""):
                    h.update(chunk)
            out[os.path.relpath(p, root)] = h.hexdigest()
    return out

if sys.argv[1] == "take":
    snap = take(sys.argv[2])
    json.dump(snap, open(sys.argv[3], "w"), indent=0)
    print(len(snap), "files")
else:
    a, b = (json.load(open(p)) for p in sys.argv[2:4])
    added, removed = sorted(b.keys() - a.keys()), sorted(a.keys() - b.keys())
    changed = sorted(k for k in a.keys() & b.keys() if a[k] != b[k])
    for name, items in (("added", added), ("removed", removed), ("changed", changed)):
        for i in items:
            print(name, i)
    print(f"{len(added)} added, {len(removed)} removed, {len(changed)} changed")
    sys.exit(1 if added or removed or changed else 0)
