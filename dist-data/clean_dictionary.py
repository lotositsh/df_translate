#!/usr/bin/env python3
"""Делает dictionary.csv в ТЕКУЩЕЙ папке без подозрительных ключей.

Запуск:   python3 clean_dictionary.py [исходный.csv] [--keep-lower] [--keep-tokens] [--keep-short]
По умолчанию исходник — ./dictionary.csv (перед перезаписью копия -> dictionary.backup.csv).

Убирает:
  - строчные однословные ключи (earth, desert, ash, no, on ...)   — оставить: --keep-lower
  - фрагменты рав-токенов ([NAME:..., [CONTAINS:...)               — оставить: --keep-tokens
  - ключи длиной до 3 символов                                     — оставить: --keep-short
  - битые строки без перевода ("is",  "The",)  и дубликаты ключей — всегда
"""
import re
import shutil
import sys
from pathlib import Path

args = [a for a in sys.argv[1:] if not a.startswith("--")]
flags = {a for a in sys.argv[1:] if a.startswith("--")}
src = Path(args[0]) if args else Path("dictionary.csv")
dst = Path("dictionary.csv")

if not src.exists():
    sys.exit(f"Не найден {src}")

data = src.read_bytes()
if src.resolve() == dst.resolve():
    shutil.copyfile(src, "dictionary.backup.csv")

line = re.compile(rb'^"(.+)","(.+)"\r?$')
rules = []
if "--keep-lower" not in flags:
    rules.append(("строчные однословные", lambda k: re.fullmatch(rb"[a-z][a-z0-9_\-]*", k)))
if "--keep-tokens" not in flags:
    rules.append(("рав-токены", lambda k: b"[" in k and re.search(rb"\[[A-Z_]{2,}[:\]]", k)))
if "--keep-short" not in flags:
    rules.append(("короче 4 символов", lambda k: len(k) <= 3))

out, seen = [], set()
stats = {name: 0 for name, _ in rules}
stats["битые строки"] = 0
stats["дубликаты"] = 0
for i, raw in enumerate(data.split(b"\n")):
    l = raw.rstrip(b"\r")
    if not l:
        continue
    m = line.match(raw)
    if not m:
        if i > 0:  # первая строка — заголовок "text","translation"
            stats["битые строки"] += 1
            continue
        out.append(l)
        continue
    k = m.group(1)
    hit = next((n for n, t in rules if t(k)), None)
    if hit:
        stats[hit] += 1
        continue
    if k in seen:
        stats["дубликаты"] += 1
        continue
    seen.add(k)
    out.append(l)

dst.write_bytes(b"\r\n".join(out) + b"\r\n")
print(f"Записан {dst.resolve()}: {len(out)} строк (с заголовком)")
for n, c in stats.items():
    print(f"  убрано, {n}: {c}")
