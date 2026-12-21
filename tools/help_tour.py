"""Opens every guide in the help menu (the "?" button), pages through it with "Далее" and prints English left
on each page. Dev harness, 2560x1440 client. Usage: help_tour.py [first last]  (guide rows, 0-based)."""
import re, sys, time
sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0])
from drive import cmd, screen, click_text
from sweep import english, to_map

first, last = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, 16)
for i in range(first, last + 1):
    to_map()
    cmd("click 2190 26", 2)  # help menu
    if i >= 17:  # rows below the visible list: scroll the guide list
        for _ in range(i - 16):
            cmd("scroll 1580 900 -1", 0.3) if False else None
    cmd(f"click 1396 {288 + 63 * min(i, 16)}", 2.5)
    seen = set()
    for page in range(25):
        screen()
        lines, _, _ = screen()
        title = next((l.strip() for l in lines[5:9] if l.strip()), "?")
        for r, s in english(lines):
            if s not in seen:
                seen.add(s)
                print(f"{i:2} p{page} {s}")
        if not any("Далее" in l for l in lines):
            break
        click_text("Далее")
        time.sleep(1.5)
    print(f"== guide {i}: {page + 1} pages")
