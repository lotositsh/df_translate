"""Dev: reads every category of the embark "prepare carefully" item list (tab Вещи open, dev=1, DFHack on: see
tools/dfhack.sh). Sets the category and the list scroll through DFHack, reads the drawn rows from the screen dump;
English rows are marked "EN". The P11 misses (a translation with no room) land in dfrus/budget.txt meanwhile.
Usage: python tools/prep_scan.py [first_category [last_category]]"""
import os, re, subprocess, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import drive

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT_COL = (86, 126)  # the category list's columns (a 192-column grid at 1920x1080)
ITEM_COL = 130       # the item list
EN = re.compile(r"[A-Za-z]{3,}")


def lua(code):
    subprocess.run(["sh", os.path.join(ROOT, "tools", "dfhack.sh"), "run", "lua",
                    f"local v=dfhack.gui.getCurViewscreen() {code}"], capture_output=True)


def shown():
    """the item rows on screen (name and price)"""
    return [l[ITEM_COL:].strip() for l in drive.screen()[0][8:60] if l[ITEM_COL:].strip() and not l[ITEM_COL:].strip().startswith("...")]


def category_name(cat):
    """the highlighted category: scrolled so that it is the first row of the category list"""
    lua(f"v.scroll_position_category={cat}")
    time.sleep(0.4)
    r = drive.screen()[0]
    return next((l[CAT_COL[0]:CAT_COL[1]].strip() for l in r[8:20] if l[CAT_COL[0]:CAT_COL[1]].strip()), "?")


def main(first, last):
    prev = None
    for cat in range(first, last + 1):
        lua(f"v.current_category={cat} v.scroll_position_category_item=0")
        time.sleep(0.4)
        rows, seen, pos = [], set(), 0
        while True:
            new = [t for t in shown() if t not in seen]
            if not new:
                break
            for t in new:
                seen.add(t); rows.append(t)
            pos += 12
            lua(f"v.scroll_position_category_item={pos}")
            time.sleep(0.4)
        if not rows or rows == prev:
            break
        prev = rows
        print(f"=== {cat} {category_name(cat)}", flush=True)
        for t in rows:
            print(("EN  " if EN.search(t) else "    ") + t, flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = [int(x) for x in sys.argv[1:]]
    main(a[0] if a else 0, a[1] if len(a) > 1 else 80)
