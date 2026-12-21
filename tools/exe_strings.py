"""Dump printable ASCII strings (>=4 chars) from the DF exe with file offsets. Usage: exe_strings.py <exe> <out.tsv>"""
import re, sys
data = open(sys.argv[1], 'rb').read()
with open(sys.argv[2], 'w', encoding='utf-8') as f:
    for m in re.finditer(rb'[\x20-\x7e]{4,}', data):
        f.write(f"{m.start():x}\t{m.group().decode('ascii')}\n")
