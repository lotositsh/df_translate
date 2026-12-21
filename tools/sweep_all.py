"""The whole game's text through the translator, per source, in one run (read-only on the game files).
Sources: interface (exe), raws (names, descriptions, reactions, item and building names), Lua generators,
captured logs (gamelog, legends). Usage: python tools/sweep_all.py  -> build/sweep_<source>.txt, counts printed.
Run it before calling anything done and before a release (see tools/ui_sweep.sh for the interface alone)."""
import glob, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAWS = r"D:\steam\steamapps\common\Dwarf Fortress 975370\data\vanilla"
GAMELOG = r"D:\steam\steamapps\common\Dwarf Fortress 975370\gamelog.txt"
src = {}
def add(s, t):
    t = t.strip()
    if 2 < len(t) < 400 and re.search("[a-z]", t):
        src.setdefault(s, set()).add(t)
# raws: names already extracted (kind, sg, pl), plus free text tokens straight from the raw files
for l in open(os.path.join(ROOT, "build/raw_names.tsv"), encoding="utf-8"):
    f = l.rstrip("\n").split("\t")
    add("raws_names", f[1]); add("raws_names", f[2])
TEXT = re.compile(r"\[(DESCRIPTION|NAME|BUILDING|REACTION_NAME|STATE_NAME_ADJ|CASTE_NAME|GENERAL_CHILD_NAME):([^\]]*)\]")
for p in glob.glob(os.path.join(RAWS, "**", "objects", "*.txt"), recursive=True):
    for m in TEXT.finditer(open(p, encoding="latin-1").read()):
        kind, args = m.group(1), m.group(2).split(":")
        if kind == "DESCRIPTION":
            add("raws_desc", m.group(2))
        elif kind == "NAME" and len(args) <= 3:
            add("raws_names", args[0])
        elif kind == "BUILDING" and len(args) == 2:
            add("raws_buildings", args[0])
for l in open(os.path.join(ROOT, "work/lua_strings.tsv"), encoding="utf-8"):
    f = l.rstrip("\n").split("\t")
    if len(f) >= 3:
        add("lua", f[2])
if os.path.exists(GAMELOG):
    for l in open(GAMELOG, encoding="cp437", errors="replace"):
        add("gamelog", l)
for p in ["work/legends_capture.txt", "work/legends_capture4.txt", "work/r5_all.txt"]:
    for l in open(os.path.join(ROOT, p), encoding="utf-8", errors="replace"):
        add("legends", l)
allt = sorted(set().union(*src.values()))
inp = os.path.join(ROOT, "build/sweep_all_in.txt")
# the game draws CP437 bytes ("«" = 174): give the probe the same, not UTF-8
open(inp, "wb").write("\n".join(allt).encode("cp437", "replace") + b"\n")
env = dict(os.environ, PROBE=inp, CARGO_TARGET_DIR=os.path.join(ROOT, "hook/target_lead"))
out = subprocess.run(["sh", "../tools/cargo.sh", "test", "--release", "probe", "--", "--nocapture"], cwd=os.path.join(ROOT, "hook"),
                     env=env, capture_output=True).stdout.decode("utf-8", "replace").splitlines()
res = [l for l in out if l.startswith(("OK ", "MISS "))]
assert len(res) >= len(allt), f"probe returned {len(res)} of {len(allt)} lines"
ok = {t: r.startswith("OK") for t, r in zip(allt, res)}
for s, ts in sorted(src.items()):
    miss = sorted(t for t in ts if not ok[t])
    open(os.path.join(ROOT, f"build/sweep_{s}.txt"), "w", encoding="utf-8").write("\n".join(miss) + "\n")
    print(f"{s:15} {len(ts) - len(miss):6} / {len(ts):6} translated  ({100 * (len(ts) - len(miss)) // len(ts)}%)  misses: build/sweep_{s}.txt")
