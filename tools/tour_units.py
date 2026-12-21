"""Opens every citizen's sheet and every tab so capture mode records the text (dev harness; 2560x1440 client).
Coordinates were read from a screenshot of the unit sheet at this resolution."""
import os, time
CMD = r"D:\steam\steamapps\common\Dwarf Fortress 975370\dfrus\cmd.txt"

def cmd(line, pause=1.2):
    for _ in range(50):
        if not os.path.exists(CMD):
            break
        time.sleep(0.1)
    open(CMD, "w", encoding="ascii").write(line + "\r\n")
    time.sleep(pause)

ROWS = [287, 352, 413, 478, 540, 603, 665]
TABS1 = [(1283, 300), (1696, 300), (1905, 299)]             # relations, thoughts, character
TABS2 = [(1259, 343), (1403, 343), (1528, 343), (1653, 343), (1765, 343), (1877, 343)]  # overview..labor
SUB = [(1253, 383), (1384, 383), (1515, 383), (1726, 383)]  # traits, values, preferences, needs
for y in ROWS:
    cmd("key 1b 0")
    cmd("click 32 1401", 2)
    cmd(f"click 668 {y}", 2)
    for x, ty in TABS2 + TABS1[:2]:
        cmd(f"click {x} {ty}")
    cmd(f"click {TABS1[2][0]} {TABS1[2][1]}")
    for x, sy in SUB:
        cmd(f"click {x} {sy}")
cmd("key 1b 0")
print("done")
