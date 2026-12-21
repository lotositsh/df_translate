"""Legends mode tour: opens each category and the first N entries of its list, prints every screen.
The capture file (dfrus/capture.txt) collects the untranslated strings. Usage: legends_tour.py [N] [category ...]"""
import sys, time
sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0])
from drive import cmd, screen, click_text, click_cell, click_ref

CATS = ["Исторические лица", "Места", "Артефакты", "Кодексы, свитки и т.п.", "Регионы", "Подземные регионы",
        "Цивилизации и прочие сущности", "Сооружения", "Хроники по эпохам"]
n = int(sys.argv[1]) if len(sys.argv) > 1 else 8
cats = sys.argv[2:] or CATS


def show(tag):
    screen()
    lines, gx, gy = screen()
    print(f"==== {tag}")
    for i, l in enumerate(lines):
        if l.strip() and i > 3:
            print(f"{i:2} {l.rstrip()}")
    return lines, gx, gy


for cat in cats:
    for k in range(n):
        lines, gx, gy = screen()
        if not any(cat in l for l in lines[15:50]):  # not on the category menu: breadcrumb (Esc leaves legends)
            for _ in range(40):  # back arrow left of the crumbs (Esc leaves legends)
                if "Легенды" in lines[4]:
                    click_cell(lines[4].index("Легенды") + 3, 4, gx, gy)
                else:  # a long trail hides the first crumbs
                    click_ref(36, 110)  # the back arrow, scaled to the client size (V13)
                lines, gx, gy = screen()
                if any(cat in l for l in lines[15:50]):
                    break
        click_text(cat)
        time.sleep(1.5)
        lines, gx, gy = show(f"{cat} list") if k == 0 else screen()
        rows = [r for r in range(10, 66) if lines[r].strip() and lines[r].strip() != "..."]
        if k >= len(rows):
            break
        col = len(lines[rows[k]]) - len(lines[rows[k]].lstrip()) + 2
        click_cell(col, rows[k], gx, gy)
        time.sleep(1.5)
        show(f"{cat} #{k}")
