"""Unit lines the fortress draws, built the way the game builds them (user reports U2-U4):
- work/unit_headers.txt: unit sheet header "<native name>, <profession>" for every profession (exe skill-holder and job
  profession names, race forms from the raws [PROFESSION_NAME], children and babies by race);
- work/job_cancels.txt: "<name>, <profession> cancels <job>: <reason>." for every cancel reason of the exe (the table
  around " cancels "), every whole job name of the exe job table, every profession;
- work/key_hints.txt: hints with the key name the game writes into an empty slot of the text ("press wasd or");
- work/stray_animals.txt: "An animal has grown to become a Stray <creature or caste name>." for every raws creature.
Sources: work/exe_runs_off.txt (exe strings in file order: the tables are contiguous) and the raws (read-only).
Each list is a corpus of tools/corpus_sweep.py."""
import glob, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAWS = r"D:\steam\steamapps\common\Dwarf Fortress 975370\data\vanilla"
exe = [l.split(":", 1)[1] for l in open(os.path.join(ROOT, "work", "exe_runs_off.txt"), encoding="utf-8", errors="replace")
       .read().split("\n") if ":" in l]


def run(first, last):
    i = exe.index(first)
    return exe[i:exe.index(last, i) + 1]


def raws(pattern):
    for p in sorted(glob.glob(os.path.join(RAWS, "**", "objects", pattern), recursive=True)):
        yield open(p, encoding="latin-1").read()


title = lambda s: " ".join(w[:1].upper() + w[1:] for w in s.split(" "))
# cancel reasons: the exe table from "No infant" to the last collection-zone reason (pieces with spaces are not whole)
reasons = [r for r in run("No infant", "Need valid, active sand collection zone")
           if r[:1].isupper() and not r.endswith(" ") and r not in ("Bad script! #1", "Bad script! #2", "Bad script! #3")]
reasons += ["Needs rough gems", "Interrupted by Goblin", "Interrupted by Cave Crocodile"]
# professions: lowercase job professions after the cancel reasons, skill-holder names around "Gem Cutter"
profs = {title(p) for p in run("strand extractor", "crossbowman") + run("woodcutter", "engraver")
         if p.islower() and not p.endswith(("men",))}
profs |= {p for p in run("Swordsman", "Potter") + run("Spinner", "Climber") + run("Beekeeper", "Milker")
          if p[:1].isupper() and not p.startswith(("Skill", "Misc.")) and not p.endswith(": ")}  # Misc. Object User: a skill
races = {}
for t in raws("creature_*.txt"):
    for block in re.split(r"\[CREATURE:", t)[1:]:
        for tok, sg in re.findall(r"\[PROFESSION_NAME:(\w+):([^:\]]+):", block):
            profs.add(title(sg))
        adj = re.search(r"\[GENERAL_CHILD_NAME:([^:\]]+):", block)
        name = re.search(r"\[NAME:([^:\]]+):[^:\]]+:([^:\]]+)\]", block)
        if name and adj and "[INTELLIGENT]" in block:
            races[title(name.group(2))] = title(adj.group(1))
for a in races:
    profs |= {f"{a} Child", f"{a} Baby"}
profs = sorted(profs)
# native names: words of the language files, "First Lastlast" as the game joins them
names = []
for t in raws("language_*.txt"):
    words = re.findall(r"\[T_WORD:\w+:([^\]]+)\]", t)
    for i in range(0, min(len(words), 120), 12):
        names.append(f"{title(words[i])} {title(words[i + 1] + words[i + 2])}")
names = [n for n in names if re.fullmatch(r"[^\W\d_]+ [^\W\d_]+", n)]
jobs = [j for j in run("Recover pet", "Return kill") if j[:1].isupper() and not j.endswith(" ") and len(j) > 3]
jobs += ["Pen/pasture Stray Dog (Tame)", "Pen/pasture Cow", "Slaughter Stray Pig", "Tame Giant Eagle", "Construct Bed",
         "Make granite Table", "Cut gems", "Smelt hematite ore"]
out_h = {f"{names[i % len(names)]}, {p}" for i, p in enumerate(profs)}
cancels = set()
for i, r in enumerate(reasons):
    cancels.add(f"{names[i % len(names)]}, {profs[i % len(profs)]} cancels {jobs[i % len(jobs)]}: {r}.")
for i, j in enumerate(jobs):
    cancels.add(f"{names[i % len(names)]}, {profs[(i * 7) % len(profs)]} cancels {j}: {reasons[(i * 3) % len(reasons)]}.")
for i, p in enumerate(profs):
    cancels.add(f"{names[i % len(names)]}, {p} cancels {jobs[(i * 5) % len(jobs)]}: {reasons[(i * 11) % len(reasons)]}.")
strays = set()
for t in raws("creature_*.txt"):
    for block in re.split(r"\[CREATURE:", t)[1:]:
        if "[DOMESTIC]" not in block and "[PET]" not in block and "[PET_EXOTIC]" not in block:
            continue
        for sg in re.findall(r"\[(?:NAME|CASTE_NAME):([^:\]]+):", block):
            strays.add(f"An animal has grown to become a Stray {title(sg)}.")
# hints with a key name the game writes into the text (user report U7): dictionary rows keep an empty slot
# ("To recenter, press  or hold+drag ..."); filled with the key names the game prints
gap = re.compile(r"(?<=[^\W\d_])  (?=\S)")
hints = set()
for p in sorted(glob.glob(os.path.join(ROOT, "data", "m1", "*.tsv"))) + [os.path.join(ROOT, "data", "dict.tsv")]:
    for l in open(p, encoding="utf-8"):
        f = l.rstrip("\n").split("\t")
        if len(f) > 1 and f[1] and not f[0].startswith("@") and "{" not in f[0] and "press  " in f[0]:
            for keys in (["wasd", "<"], ["Tab", ">"], ["Shift+Enter", "Ctrl+Up"]):
                k = iter(keys + keys)
                hints.add(gap.sub(lambda m: " " + next(k) + " ", f[0]))
for f, rows in (("unit_headers", out_h), ("job_cancels", cancels), ("stray_animals", strays), ("key_hints", hints)):
    open(os.path.join(ROOT, "work", f + ".txt"), "w", encoding="utf-8").write("\n".join(sorted(rows)) + "\n")
print(len(out_h), "headers,", len(cancels), "cancels,", len(strays), "strays;", len(profs), "professions,",
      len(reasons), "reasons,", len(jobs), "jobs,", len(names), "names")
