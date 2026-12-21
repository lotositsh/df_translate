"""H4 corpus: personality change memories, exe func 0x48be90 (pieces work/fs_48be90.txt): "Became " + change
("more cheerful", "quicker to love", "greedier"...), alone and with the screen's markup. Writes work/changes.txt."""
import os, re
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = [l.rstrip("\n") for l in open("work/fs_48be90.txt", encoding="utf-8")]
CH = [p for p in P if re.match(r"(more|less|quicker|slower|greedier|inclined) ", p) or p in ("greedier",)]
out = []
for c in CH:
    out += [f"Became {c}.", f"[C:7:0:0]Became [C:5:0:1]{c}[C:7:0:0]."]
VAL = P[P.index("law"):P.index("knowledge") + 1]  # values after "value " / "disdain " (exe order)
for i, v in enumerate(VAL):
    verb = ("value", "disdain")[i % 2]
    out += [f"Learned to {verb} {v}.", f"Became {CH[i % len(CH)]} and learned to {verb} {v}."]
open("work/changes.txt", "w", encoding="utf-8").write("\n".join(out) + "\n")
print(len(CH), "changes")
