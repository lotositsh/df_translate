"""Functions whose code uses a given 32-bit displacement (a struct field offset), confirmed by disassembly.
Usage: disp.py <disp_hex> [rva_lo_hex rva_hi_hex]"""
import sys, bisect
sys.path.insert(0, __import__("os").path.dirname(__file__))
from pe import Image

img = Image()
t, base = img.text_bytes, img.text_rva
disp = int(sys.argv[1], 16)
lo, hi = (int(sys.argv[2], 16), int(sys.argv[3], 16)) if len(sys.argv) > 3 else (0, 1 << 40)
needle = disp.to_bytes(4, "little")
starts = [f[0] for f in img.funcs]
found = {}
i = t.find(needle)
while i != -1:
    rva = base + i
    if lo <= rva <= hi:
        k = bisect.bisect_right(starts, rva) - 1
        if k >= 0:
            f0 = img.funcs[k][0]
            # disassemble a little before to find the instruction containing the displacement
            for back in range(2, 9):
                ins = list(img.md.disasm(t[i - back:i - back + 15], rva - back, 1))
                if ins and ins[0].address + ins[0].size >= rva + 4 and hex(disp) in ins[0].op_str:
                    found.setdefault(f0, []).append(f"{ins[0].address:#x} {ins[0].mnemonic} {ins[0].op_str}")
                    break
    i = t.find(needle, i + 1)
for f, ins in sorted(found.items()):
    print(f"func {f:#x}: {len(ins)} uses; e.g. {ins[0]}")
