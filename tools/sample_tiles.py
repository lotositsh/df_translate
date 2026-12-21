"""H3 corpus: tile hover captions as the exe composes them (func 0xe95210, pieces in work/fs_e95210.txt):
[state prefix] + ["Unusable "] + [density] + <material | grass | tree> + <shape>. Live evidence: "Unusable Dense
meadow-grass Upward Slope", "mudstone Up/Down Stairway". Materials and plants from the vanilla raws (read-only).
Sampling: every material x 6 shapes, every shape x 4 materials, every prefix x 6, every grass x density x 4 shapes,
every tree with Sapling/wood shapes. Writes work/tiles.txt."""
import glob, os, re
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAWS = r"D:\steam\steamapps\common\Dwarf Fortress 975370\data\vanilla"
P = [l.rstrip("\n") for l in open("work/fs_e95210.txt", encoding="utf-8")]
SHAPES = [p for p in P if p.startswith(" ") and p[1:2].isupper()] + [" " + p for p in ("Wall", "Fortification", "Pillar", "Cluster")]
STATE = ["Muddy ", "Snow-covered ", "Mossy ", "Dead ", "Dry ", "Wet ", "Warm ", "Damp ", "Smooth ", "Shoddy ",
         "Straight ", "Exposed ", "Rough-hewn ", "Furrowed ", "Detailed "]
DENSE = ["Dense ", "Sparse ", ""]


def raws(pattern):
    for p in sorted(glob.glob(os.path.join(RAWS, "**", "objects", pattern), recursive=True)):
        yield open(p, encoding="latin-1").read()


def main():
    mats = sorted({m for t in raws("inorganic_*.txt") for m in re.findall(r"\[STATE_NAME_ADJ:(?:ALL_SOLID|SOLID):([^\]]+)\]", t)})
    grass, trees = [], []
    for t in raws("plant_*.txt"):
        for block in re.split(r"(?=\[PLANT:)", t)[1:]:
            name = re.search(r"\[NAME:([^\]:]+)", block)
            if name and "[GRASS]" in block:
                grass.append(name.group(1))
            elif name and "[TREE:" in block:
                trees.append(name.group(1))
    out = []
    for i, m in enumerate(mats):
        out += [m + SHAPES[(i + k) % len(SHAPES)] for k in range(0, len(SHAPES), max(1, len(SHAPES) // 6))]
    for i, s in enumerate(SHAPES):
        out += [mats[(i * 7 + k) % len(mats)] + s for k in range(4)]
    for i, p in enumerate(STATE):
        out += [p + mats[(i * 11 + k) % len(mats)] + SHAPES[(i + k) % len(SHAPES)] for k in range(6)]
    for i, g in enumerate(grass):
        for d in DENSE:
            out += [d + g] + [u + d + g + s for u, s in (("", " Upward Slope"), ("Unusable ", " Upward Slope"), ("", " Downward Slope"), ("Unusable ", " Floor"))]
    for t in trees:
        out += [t + " Sapling", "Dead " + t + " Sapling", t + " wood Floor", "Unusable " + t + " wood Up/Down Stairway"]
    out = list(dict.fromkeys(out))
    open("work/tiles.txt", "w", encoding="utf-8").write("\n".join(out) + "\n")
    print(len(mats), "materials,", len(grass), "grasses,", len(trees), "trees,", len(SHAPES), "shapes,", len(out), "lines")


assert " Up/Down Stairway" in SHAPES and " Upward Slope" in SHAPES
if __name__ == "__main__":
    main()
