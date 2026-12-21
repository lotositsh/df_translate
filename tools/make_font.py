"""Builds Cyrillic font bitmaps from the game's own fonts (read-only) and fonts/cyr_8x12.txt.

Usage: make_font.py <game data/art dir> <out dir>
Cyrillic goes to cells 176..239 (А..я), Ё=244, ё=245; see docs/ARCHITECTURE.md.
"""
import sys, glob, os
from PIL import Image

LOOKALIKE = dict(zip("АВЕКМНОРСТХаеорсух", "ABEKMHOPCTXaeopcyx"))
CODES = {chr(0x410 + i): 176 + i for i in range(64)} | {"Ё": 244, "ё": 245}


def load_glyphs(path):
    glyphs, cur = {}, None
    for line in open(path, encoding="utf-8").read().splitlines():
        if line.startswith("@"):
            cur = glyphs.setdefault(line[1:].strip(), [])
        elif cur is not None and line and line[0] in ".#":
            cur.append(line)
    for ch, rows in glyphs.items():
        assert len(rows) == 12 and all(len(r) == 8 for r in rows), f"glyph {ch}: need 12 rows of 8"
        assert all(r[7] == "." for r in rows), f"glyph {ch}: column 7 must stay empty"
    missing = [c for c in CODES if c not in glyphs and c not in LOOKALIKE]
    assert not missing, f"glyphs missing: {missing}"
    return glyphs


def build(src, dst, glyphs):
    im = Image.open(src)
    assert im.mode == "P", f"{src}: expected a palette image"
    cw, ch = im.width // 16, im.height // 16
    px = im.load()
    bg = px[0, 0]
    fg = max((px[x, y] for x in range(cw, 2 * cw) for y in range(4 * ch, 5 * ch)), key=lambda i: i != bg)  # cell 'A'
    assert fg != bg
    sx, sy = max(1, cw // 8), max(1, ch // 12)
    ox, oy = (cw - 8 * sx) // 2, (ch - 12 * sy) // 2
    for char, code in CODES.items():
        cx, cy = (code % 16) * cw, (code // 16) * ch
        if char in LOOKALIKE:
            s = ord(LOOKALIKE[char])
            cell = im.crop(((s % 16) * cw, (s // 16) * ch, (s % 16 + 1) * cw, (s // 16 + 1) * ch))
            im.paste(cell, (cx, cy))
            continue
        for y in range(ch):
            for x in range(cw):
                gx, gy = (x - ox) // sx, (y - oy) // sy
                ink = 0 <= gx < 8 and 0 <= gy < 12 and x >= ox and y >= oy and glyphs[char][gy][gx] == "#"
                px[cx + x, cy + y] = fg if ink else bg
    im.save(dst)
    # tab labels: the game draws each glyph unscaled in the middle of a cell twice as tall (top and bottom
    # halves); the hook loads this sheet with a 16x32 grid, so it matches the game's own tab letters
    tab = Image.new("P", (im.width, im.height * 2), bg)
    tab.putpalette(im.getpalette())
    if "transparency" in im.info:
        tab.info["transparency"] = im.info["transparency"]
    for code in range(256):
        cell = im.crop(((code % 16) * cw, (code // 16) * ch, (code % 16 + 1) * cw, (code // 16 + 1) * ch))
        tab.paste(cell, ((code % 16) * cw, (code // 16) * 2 * ch + ch // 2))
    tab.save(os.path.join(os.path.dirname(dst), "tab_" + os.path.basename(dst)), **({"transparency": im.info["transparency"]} if "transparency" in im.info else {}))
    return cw, ch


if __name__ == "__main__":
    art, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    glyphs = load_glyphs(os.path.join(os.path.dirname(__file__), "..", "fonts", "cyr_8x12.txt"))
    for src in sorted(glob.glob(os.path.join(art, "curses_*.png"))):
        cw, ch = build(src, os.path.join(out, os.path.basename(src)), glyphs)
        print(f"{os.path.basename(src)}: cell {cw}x{ch}, {len(CODES)} Cyrillic glyphs")
