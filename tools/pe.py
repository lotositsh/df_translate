"""PE helpers for recon on the DF exe: string search, RIP-relative xrefs, function bounds (.pdata), disassembly.

Usage:
  pe.py xref "<ascii string>"        -> functions referencing the string
  pe.py dis <rva_hex> [count]        -> disassemble count instructions at rva
  pe.py func <rva_hex>               -> bounds of the function containing rva
"""
import struct, sys
import pefile, capstone

EXE = r"D:\steam\steamapps\common\Dwarf Fortress 975370\Dwarf Fortress.exe"


class Image:
    def __init__(self, path=EXE):
        self.pe = pefile.PE(path, fast_load=True)
        self.data = self.pe.__data__
        self.base = self.pe.OPTIONAL_HEADER.ImageBase
        self.text = next(s for s in self.pe.sections if s.Name.startswith(b".text"))
        self.text_rva = self.text.VirtualAddress
        self.text_bytes = self.text.get_data()
        pd = next(s for s in self.pe.sections if s.Name.startswith(b".pdata"))
        raw = pd.get_data()[: pd.Misc_VirtualSize]
        # RUNTIME_FUNCTION {begin, end, unwind}; sorted by begin
        self.funcs = [struct.unpack_from("<II", raw, i) for i in range(0, len(raw) - 11, 12)]
        self.funcs = [f for f in self.funcs if f[0]]
        self.md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)

    def off2rva(self, off):
        return self.pe.get_rva_from_offset(off)

    def find_str(self, s: bytes):
        """RVAs of every NUL-terminated occurrence of s."""
        out, i = [], 0
        needle = s + b"\0"
        while (i := self.data.find(needle, i)) != -1:
            if i == 0 or self.data[i - 1] == 0:
                out.append(self.off2rva(i))
            i += 1
        return out

    def xrefs(self, target_rva):
        """RVAs of disp32 fields in .text that resolve (rip-relative) to target_rva. Any opcode: short
        strings are loaded with movups, longer ones with lea."""
        t, base = self.text_bytes, self.text_rva
        return [base + i for i in range(len(t) - 4)
                if base + i + 4 + struct.unpack_from("<i", t, i)[0] == target_rva]

    def func_of(self, rva):
        import bisect
        k = bisect.bisect_right(self.funcs, (rva, 0xFFFFFFFF)) - 1
        if k >= 0 and self.funcs[k][0] <= rva < self.funcs[k][1]:
            return self.funcs[k]
        return None

    def dis(self, rva, count=40, size=None):
        code = self.pe.get_data(rva, size or count * 15)
        out = []
        for ins in self.md.disasm(code, rva):
            out.append(ins)
            if len(out) >= count and size is None:
                break
        return out


def main():
    img = Image()
    cmd = sys.argv[1]
    if cmd == "xref":
        for srva in img.find_str(sys.argv[2].encode()):
            print(f"string @ rva {srva:#x}")
            for x in img.xrefs(srva):
                f = img.func_of(x)
                print(f"  xref {x:#x} in func {f[0]:#x}-{f[1]:#x}" if f else f"  xref {x:#x}")
    elif cmd == "dis":
        for ins in img.dis(int(sys.argv[2], 16), int(sys.argv[3]) if len(sys.argv) > 3 else 40):
            print(f"{ins.address:#x}\t{ins.mnemonic}\t{ins.op_str}")
    elif cmd == "func":
        f = img.func_of(int(sys.argv[2], 16))
        print(f"{f[0]:#x}-{f[1]:#x}" if f else "none")


if __name__ == "__main__":
    main()
