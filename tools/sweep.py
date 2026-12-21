"""Opens game windows through the dev harness and prints the English text left on each screen.
Usage: sweep.py NAME=STEP,STEP,... [...]   steps as in drive.py (t=TEXT, xy=COL,ROW, k=SYM, w=SEC, c=X,Y pixels).
Before each window the screen is brought back to the map (Esc until no window and no main menu)."""
import os, re, sys, time
sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0])
from drive import cmd, screen, click_text, W, H

SKIP = re.compile(r"Sparkwound|bmatoslan|Dwarf Fortress|Dabu|Swerwer|Copyright|Tarn Adams|Bay 12")


def english(lines):
    out = []
    for i, l in enumerate(lines):
        for m in re.finditer(r"[A-Za-z][A-Za-z ',:.()!?-]{3,}", l):
            s = m.group(0).strip()
            if len(re.sub(r"[^A-Za-z]", "", s)) >= 4 and not SKIP.search(l):
                out.append((i, s))
    return out


def to_map():
    """Esc until the main menu shows (it opens only when nothing else is open), then Esc closes it."""
    for _ in range(6):
        cmd("key 1b 0", 0.8)
        screen()  # a dump shows the previous draw pass: take a second one
        if any("Выйти не сохраняя" in l for l in screen()[0]):
            cmd("key 1b 0", 0.8)
            return
    sys.exit("could not get back to the map")


def step(s):
    k, _, v = s.partition("=")
    if k == "c":
        x, y = v.split(","); cmd(f"click {x} {y}", 1.2)
    elif k == "k":
        sym, _, mods = v.partition(","); cmd(f"key {sym} {mods or 0}", 1.0)
    elif k == "w":
        time.sleep(float(v))
    elif k == "t":
        click_text(v)


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        name, _, steps = arg.partition("=")
        to_map()
        for s in steps.split(";"):
            if s:
                step(s)
        lines, _, _ = screen()
        found = english(lines)
        print(f"== {name}: {len(found)}")
        if os.environ.get("DUMP"):
            for i, l in enumerate(lines):
                if l.strip():
                    print(f"  | {i:2} {l.rstrip()}")
        for i, s in found:
            print(f"  {i:2} {s}")
