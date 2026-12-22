#!/usr/bin/env python3
"""Раскладывает перевод из 2 (df_translate) в dist-data/screen для translate_internal = false.

Запуск из корня 1:  python3 tools/make_screen.py <путь к df_translate> [dist-data/screen]
Порядок файлов важен (первое совпадение побеждает), поэтому номера в начале имён не менять.
"""
import shutil
import sys
from pathlib import Path

# тот же порядок, что в tools/build_dist.sh из 2
PATTERNS = [
    ("instruments", "instruments"), ("books", "books"), ("talk", "talk"), ("origin", "origin"),
    ("", "general"), ("ann", "announcements"), ("desc", "descriptions"), ("gen", "generated"),
    ("you", "adventurer"), ("thoughts", "thoughts"), ("legends", "legends"), ("beasts", "beasts"),
    ("artforms", "art_forms"), ("items", "items"), ("app", "appearance"), ("last", "fallback"),
]

# названия для файлов лексикона, у которых в 2 есть только номер
LEXICON = {
    1: "equipment_materials", 2: "stones_tissues", 3: "colors_body_parts", 4: "body_parts",
    5: "body_titles_animals", 6: "animals_1", 7: "animals_2", 8: "animals_3",
    9: "animal_people_1", 10: "animal_people_giants_1", 11: "giant_animals",
    12: "animal_people_2", 13: "animal_people_3", 14: "plants_1", 15: "plants_2",
    16: "plants_3", 17: "limbs", 18: "grasses", 19: "drinks_dyes_1", 20: "drinks_dyes_2",
    21: "gems_drinks", 22: "item_types", 23: "material_nouns", 24: "misc_words",
    26: "beasts_titles",
}


def dict_name(path):
    stem = path.stem
    if stem.isdigit():
        return f"{stem}_interface.tsv"
    if stem.startswith("s") and stem[1:].isdigit():
        return f"{stem}_phrases.tsv"
    return path.name


def lexicon_name(path):
    number, _, label = path.stem[1:].partition("_")
    label = label or LEXICON.get(int(number), "words")
    return f"{number}_{label}.tsv"


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    data = Path(sys.argv[1]) / "data"
    out = Path(sys.argv[2] if len(sys.argv) > 2 else "dist-data/screen")
    if not (data / "dict.tsv").is_file():
        sys.exit(f"не найден {data / 'dict.tsv'}")

    plan = []  # (откуда, куда)
    for f in sorted((data / "m1").glob("*.tsv")):
        plan.append((f, f"dict/{dict_name(f)}"))
    plan.append((data / "dict.tsv", "dict/zz_exact_strings.tsv"))

    plan.append((data / "lexicon.tsv", "lexicon/000_base.tsv"))
    for f in sorted((data / "lex").glob("*.tsv")):
        plan.append((f, f"lexicon/{lexicon_name(f)}"))

    for number, (source, label) in enumerate(PATTERNS, 1):
        name = f"patterns_{source}.tsv" if source else "patterns.tsv"
        plan.append((data / name, f"patterns/{number:02}_{label}.tsv"))

    plan.append((data / "names.tsv", "names/names.tsv"))

    missing = [str(src) for src, _ in plan if not src.is_file()]
    if missing:
        sys.exit("не найдены файлы:\n" + "\n".join(missing))

    # старые файлы убираются только в четырёх своих папках
    for sub in ("dict", "lexicon", "patterns", "names"):
        (out / sub).mkdir(parents=True, exist_ok=True)
        for old in (out / sub).glob("*.tsv"):
            old.unlink()

    for src, dst in plan:
        shutil.copyfile(src, out / dst)
    print(f"готово: {len(plan)} файлов в {out}")


if __name__ == "__main__":
    main()
