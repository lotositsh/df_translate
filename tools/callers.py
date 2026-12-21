"""Direct callers of a function (E8 rel32 and E9 jmp rel32) in the DF exe.
Usage: callers.py <rva_hex> [...]"""
import sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
from pe import Image
import bisect

img = Image()
t, base = img.text_bytes, img.text_rva
starts = [f[0] for f in img.funcs]
for arg in sys.argv[1:]:
    target = int(arg, 16)
    print(f"callers of {target:#x}:")
    i = t.find(b"\xe8")
    while i != -1 and i + 5 <= len(t):
        rel = int.from_bytes(t[i + 1:i + 5], "little", signed=True)
        if base + i + 5 + rel == target:
            k = bisect.bisect_right(starts, base + i) - 1
            print(f"  call at {base + i:#x} in func {img.funcs[k][0]:#x}-{img.funcs[k][1]:#x}")
        i = t.find(b"\xe8", i + 1)
