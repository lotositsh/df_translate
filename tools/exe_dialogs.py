"""Hardcoded texts the game draws as several rows: consecutive string-literal draws (lea rdx,[str]; call
string ctor; call addst*) in one function, where a row continues the one before (it starts in lowercase or the
row before ends without closing punctuation). Prints one joined text per line, the way the hook joins rows
(one space between rows). Usage: exe_dialogs.py > out.txt"""
import struct, sys, bisect
sys.path.insert(0, __import__("os").path.dirname(__file__))
from pe import Image

CTOR, DRAW = 0x69780, {0xAF3400, 0xAF34E0, 0xAF3310}
img = Image()
t, base = img.text_bytes, img.text_rva
starts = [f[0] for f in img.funcs]

def cstr(rva):
    try:
        off = img.pe.get_offset_from_rva(rva)
    except Exception:
        return None
    b = img.data[off:off + 400].split(b"\0")[0]
    return b.decode("latin-1") if b and all(32 <= c < 127 for c in b) else None

def call_to(i, target, span):
    for j in range(i, min(i + span, len(t) - 5)):
        if t[j] == 0xE8 and base + j + 5 + struct.unpack_from("<i", t, j + 1)[0] in target:
            return j
    return None

draws = []  # (function start, rva of the draw call, text)
i = 0
while True:
    i = t.find(b"\x48\x8d\x15", i)
    if i < 0:
        break
    s = cstr(base + i + 7 + struct.unpack_from("<i", t, i + 3)[0])
    if s:
        c = call_to(i + 7, {CTOR}, 24)
        d = c is not None and call_to(c + 5, DRAW, 40)
        if d:
            fn = starts[bisect.bisect_right(starts, base + i) - 1]
            draws.append((fn, base + d, s))
    i += 3

# Short literals the compiler inlined: the string is built by copying constant data ("There are no children"):
# movdqa xmm0,[rip+size,capacity] then movups xmm0,[rip+text], shortly before the draw call.
def rip(at, ilen):
    return base + at + ilen + struct.unpack_from("<i", t, at + ilen - 4)[0]
for j in range(len(t) - 5):
    if t[j] != 0xE8 or base + j + 5 + struct.unpack_from("<i", t, j + 1)[0] not in DRAW:
        continue
    w = t[max(0, j - 0x70):j]
    k = w.rfind(b"")  # movups xmm0, [rip+text]
    q = w.rfind(b"fo")  # movdqa xmm0, [rip+size]
    if k < 0 or q < 0 or q > k:
        continue
    at = j - len(w)
    try:
        size = struct.unpack_from("<Q", img.data, img.pe.get_offset_from_rva(rip(at + q, 8)))[0]
        off = img.pe.get_offset_from_rva(rip(at + k, 7))
    except Exception:
        continue
    b = img.data[off:off + size] if 0 < size <= 64 else b""
    if b and all(32 <= c < 127 for c in b):
        draws.append((starts[bisect.bisect_right(starts, base + j) - 1], base + j, b.decode()))
draws.sort(key=lambda d: d[1])

def continues(prev, cur):
    # a row cut mid-phrase: the row before ends in a letter or a comma and the row starts like the middle of a
    # sentence (the hook joins a capitalized row only from the same call site; literal rows each have their own)
    end = prev.rstrip()[-1:]
    return (end.isalpha() or end == ",") and len(prev.strip()) >= 20 and " " in prev.strip() and (cur[:1].islower() or cur[:1].isdigit())

out, group = [], []
for k, (fn, at, s) in enumerate(draws):
    if group and fn == group[-1][0] and at - group[-1][1] < 0x100 and continues(group[-1][2], s):
        group.append((fn, at, s))
        continue
    if len(group) > 1 and group[-1][2].rstrip()[-1:] in ".!?":
        out.append(group)
    group = [(fn, at, s)]
if len(group) > 1 and group[-1][2].rstrip()[-1:] in ".!?":
    out.append(group)
for g in out:
    print(" ".join(s.rstrip() if n < len(g) - 1 else s for n, (_, _, s) in enumerate(g)))
