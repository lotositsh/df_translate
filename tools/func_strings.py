"""Every string literal one exe function refers to, in code order (for a probe of a whole screen).
Usage: .toolchain/venv/Scripts/python.exe tools/func_strings.py <rva inside the function> > out.txt"""
import sys

sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0])
from pe import Image

img = Image()
start, end = img.func_of(int(sys.argv[1], 16))
seen = []
for ins in img.dis(start, size=end - start):
    if "rip + " not in ins.op_str:
        continue
    try:
        target = ins.address + ins.size + int(ins.op_str.split("rip + ")[1].split("]")[0], 16)
        s = img.pe.get_data(target, 4000).split(b"\0")[0]
        # long literals are copied in chunks: a reference into the middle of a string is not a string of its own
        if img.pe.get_data(target - 1, 1) != b"\0":
            continue
    except Exception:
        continue
    if len(s) > 1 and all(32 <= c < 127 for c in s) and any(chr(c).isalpha() for c in s) and s not in seen:
        seen.append(s)
sys.stdout.buffer.write(b"\n".join(seen) + b"\n")
