"""English source list for the interface: dfint 'hardcoded_steam' msgids (English side only) that exist
as strings in this game's exe. Translations in the .po are never read into the output.

Usage: extract_en.py <any-language.po> <exe_strings.tsv> <out.tsv>
Output columns: en, class (label | sentence | fragment | markup)
"""
import re, sys, ast

def msgids(path):
    out, cur, on = [], [], False
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if line.startswith("msgid "):
            cur, on = [line[6:]], True
        elif line.startswith("msgstr"):
            if on:
                out.append("".join(ast.literal_eval(p) for p in cur if p.startswith('"')))
            on = False
        elif on and line.startswith('"'):
            cur.append(line)
    return [m for m in out if m]

def classify(s):
    if "[C:" in s or "[B]" in s or "[P]" in s or "[R]" in s:
        return "markup"
    if s != s.strip() or s[:1].islower() or s[:1] in ",.;:)]-'":
        return "fragment"
    if len(s) > 60 or re.search(r"[.!?]$", s):
        return "sentence"
    return "label"

if __name__ == "__main__":
    po, exe, out = sys.argv[1:4]
    in_exe = {l.rstrip("\n").split("\t", 1)[1] for l in open(exe, encoding="utf-8") if "\t" in l}
    ids = list(dict.fromkeys(msgids(po)))
    kept = [m for m in ids if m in in_exe and "\t" not in m and "\n" not in m]
    counts = {}
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        for m in kept:
            c = classify(m)
            counts[c] = counts.get(c, 0) + 1
            f.write(f"{m}\t{c}\n")
    print(f"msgids {len(ids)}, present in this exe {len(kept)}, classes {counts}")
