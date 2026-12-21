"""Interface strings in the exe that the dictionary does not cover yet (dfint's list misses newer ones).
Keeps strings that read like English UI text: letters, spaces and punctuation only, real words, no code names.
Usage: exe_gap.py <exe_strings.tsv> <dict.tsv> [more dict files...] > gap.txt"""
import re, sys

UI = re.compile(r"^[A-Za-z0-9 ,.'!?:;()%/+&\"-]+$")
CODE = re.compile(r"_|::|[a-z][A-Z]|\.(png|txt|dll|exe|cpp|h|bmp|ogg|wav|dat|sav|ini)\b|^[A-Z0-9 ]+$|%[a-z]")
have = set()
for path in sys.argv[2:]:
    for line in open(path, encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        if f and f[0] and not f[0].startswith("#"):
            have.add(f[0])
seen = set()
for line in open(sys.argv[1], encoding="utf-8"):
    s = line.rstrip("\n").split("\t", 1)[-1]
    words = re.findall(r"[A-Za-z]+", s)
    if (s in seen or s in have or not UI.match(s) or CODE.search(s) or len(s) < 3
            or not any(len(w) >= 3 for w in words) or s.strip() != s and not s.strip()):
        continue
    # code-like single tokens ("vector", "bad allocation") are rare in UI; keep words with a vowel only
    if not all(re.search(r"[aeiouyAEIOUY]", w) for w in words if len(w) > 2):
        continue
    seen.add(s)
    print(s)
