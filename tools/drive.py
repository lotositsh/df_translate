"""Drives the running game through the dev harness (dfrus\\cmd.txt), no focus needed.
Usage: drive.py step [step ...]   steps: t=TEXT (click the first screen cell run containing TEXT),
  t=TEXT@N (N-th match), xy=COL,ROW (click a grid cell), k=SYM[,MODS] (hex SDL keycode), wh=COL,ROW,N (wheel, N<0 down), w=SECONDS, d (print screen).
  top (print the top layer: popups, hover boxes).
Always prints the screen at the end. Cell size = the game window's client size / grid, read from the window (V13:
the window is not always 2560x1440)."""
import ctypes, os, sys, time
from ctypes import wintypes
GAME = r"D:\steam\steamapps\common\Dwarf Fortress 975370\dfrus"


def client_size():
    """The game window's client width and height in pixels; exits when the window is not found."""
    u = ctypes.windll.user32
    h = u.FindWindowW(None, "Dwarf Fortress")
    r = wintypes.RECT()
    if not h or not u.GetClientRect(h, ctypes.byref(r)) or r.right <= 0:
        sys.exit("game window not found")
    return r.right, r.bottom


def click_ref(x, y):
    """Clicks pixel x, y given for a 2560x1440 client (read off an old screenshot), scaled to this client."""
    w, h = client_size()
    cmd(f"click {int(x * w / 2560)} {int(y * h / 1440)}", 1.0)

def cmd(line, pause=1.0):
    path = os.path.join(GAME, "cmd.txt")
    for _ in range(50):  # wait until the hook took the previous command
        if not os.path.exists(path):
            break
        time.sleep(0.1)
    open(path, "w", encoding="ascii").write(line + "\r\n")
    time.sleep(pause)

def screen(layer="dump"):
    out = os.path.join(GAME, "drv.txt")
    if os.path.exists(out):
        os.remove(out)
    cmd(f"{layer} drv.txt", 0.8)
    for _ in range(30):
        if os.path.exists(out):
            break
        time.sleep(0.1)
    lines = open(out, encoding="utf-8").read().split("\n")
    gx, gy = map(int, lines[0].split()[1].split("x"))
    return lines[1:], gx, gy

def click_cell(col, row, gx, gy):
    w, h = client_size()
    cmd(f"click {int((col + 0.5) * w / gx)} {int((row + 0.5) * h / gy)}", 1.5)

def click_text(text):
    """Clicks the n-th screen run containing TEXT ("TEXT@N"); exits if it is not on screen."""
    text, _, nth = text.partition("@")
    rows, gx, gy = screen()
    hits = [(r, l.index(text)) for r, l in enumerate(rows) if text in l]
    if len(hits) < int(nth or 1):
        sys.exit(f"not on screen: {text}")
    r, c = hits[int(nth or 1) - 1]
    click_cell(c + len(text) / 2, r, gx, gy)


if __name__ == "__main__":
    for step in sys.argv[1:]:
        if step.startswith("t="):
            click_text(step[2:])
        elif step.startswith("xy="):
            _, gx, gy = screen()
            col, row = map(float, step[3:].split(","))
            click_cell(col, row, gx, gy)
        elif step.startswith("wh="):  # wh=COL,ROW,N: mouse wheel over a grid cell, N ticks (negative: down)
            _, gx, gy = screen()
            col, row, n = step[3:].split(",")
            w, h = client_size()
            cmd(f"wheel {int((float(col) + 0.5) * w / gx)} {int((float(row) + 0.5) * h / gy)} {n}", 1.0)
        elif step.startswith("k="):
            sym, _, mods = step[2:].partition(",")
            cmd(f"key {sym} {mods or '0'}", 0.8)
        elif step.startswith("w="):
            time.sleep(float(step[2:]))
        elif step == "d":
            print("\n".join(l for l in screen()[0] if l.strip()))
        elif step == "top":
            print("\n".join(l for l in screen("dumptop")[0] if l.strip()))
    rows = screen()[0]
    sys.stdout.reconfigure(encoding="utf-8")
    print("\n".join(f"{i:2} {l}" for i, l in enumerate(rows) if l.strip()))
