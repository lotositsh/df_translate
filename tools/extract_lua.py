"""Lists English text literals of the game's procedural generators (forgotten beasts, titans, angels,
experiments, gods). Read-only source of strings. Usage: python -I tools/extract_lua.py > work/lua_strings.tsv
Output: file<TAB>line<TAB>literal (only literals with at least two words or a leading space)."""
import pathlib, re
G = pathlib.Path(r"D:\steam\steamapps\common\Dwarf Fortress 975370\data\vanilla\vanilla_procedural\scripts\generators")
LIT = re.compile(r'"([^"]*)"')
for f in sorted(G.rglob("*.lua")):
    for n, line in enumerate(f.read_text(encoding="latin-1").splitlines(), 1):
        if line.lstrip().startswith("--"):
            continue
        for m in LIT.finditer(line):
            s = m.group(1)
            if re.search(r"[a-z]", s) and (" " in s.strip() or s.startswith(" ")) and not s.startswith("["):
                print(f"{f.relative_to(G)}\t{n}\t{s}")
