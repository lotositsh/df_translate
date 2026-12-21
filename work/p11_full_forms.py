"""P11 (no cuts, no abbreviations), one-off rewrite of data/m1/*.tsv and data/dict.tsv, 2026-11-21.

Rule: a row whose short form (ru) is abbreviated gets a full-word short form:
1. it has a full form (ru_full): the full form becomes ru (ru_full empty); the hook draws it in the free cells of its
   field, and where the field has no room the English stays and the field is logged as a P11 miss (budget.txt);
2. no full form: the wording below (HAND), written in full words;
3. then the phrase rules (PHRASES): shorter full-word wordings ("Минимальное число клеток" -> "Минимум клеток").
Measured fields (work/live*_budget.txt) where the result does not fit get their own wording (FIT, by the cells).
Run: python -I work/p11_full_forms.py   (prints what it changed; rows it cannot resolve stop it)
"""
import glob, re, sys

sys.path.insert(0, "tools")
from count_short import abbreviated  # noqa: E402

HAND = {
    "Forgotten beast irritation minimum (less = sooner)": "Минимальное раздражение забытой твари (меньше = раньше)",
    "Forbid your death items": "Запретить вещи погибших",
    "Move keyboard cursor up, fast": "Курсор клавиатуры вверх, быстро",
    "Horizontal keyboard scroll tiles (fast)": "Сдвиг по горизонтали клавишами, клеток (быстро)",
    "Economy trade trigger 3": "Экономика: порог торговли 3",
    "Maximum key repeat acceleration multiplier": "Максимальный множитель ускорения повтора клавиш",
    "Economy production trigger 5": "Экономика: порог производства 5",
    "Default high traffic path cost": "Цена оживлённого пути по умолчанию",
    "Move keyboard cursor down (z), aux": "Курсор клавиатуры вниз (z), дополнительно",
    "Linguistic Ability": "Языковые способности",
    "Move keyboard cursor up and left": "Курсор клавиатуры вверх и влево",
    "Secondary Select": "Дополнительный выбор",
    "Horizontal keyboard scroll tiles (world)": "Прокрутка по горизонтали клавишами, клеток (мир)",
    "Storage path decrease (# of contained item cap)": "Путь склада: уменьшить (лимит предметов)",
    "Climate Zones": "Климатические зоны",
    "Grazing coefficient (higher = less grass)": "Коэффициент выпаса (больше = меньше травы)",
    "Max wheelbarrows": "Максимум тачек",
    "Max barrels": "Максимум бочек",
    "Cavern Layer Water Max": "Максимум воды в слое пещер",
    "Cavern Layer Water Min": "Минимум воды в слое пещер",
    "Minimum Complete Edge Oceans": "Минимум полных краевых океанов",
    "Forced wild attack: enraged": "Принудительная дикая атака: ярость",
    "Cavern Layer Openness Max": "Максимальная открытость пещер",
    "Maximum embark dimension": "Максимальный размер высадки",
    "Minimum raids before first siege (per civ)": "Минимум набегов до первой осады (на цивилизацию)",
    "Enable caveins": "Включить обвалы",
    "Open building mode": "Открыть режим зданий",
    "Enable weather": "Включить погоду",
    "Confirm": "Подтвердить",
    "Update equipment": "Обновить снаряжение",
    "Hourglasses": "Песочные часы",
    "Unknown region": "Неизвестный регион",
    "Vertical Bars": "Вертикальные полосы",
    "Toggle cloud view.": "Показать или скрыть облака.",
    "Musical instruments": "Музыкальные инструменты",
    "Main: Toggle fluid numbers": "Главное: показать или скрыть глубину жидкостей",
    "Main: Toggle ramp indicators": "Главное: показать или скрыть значки пандусов",
    "Designate, Toggle Advanced Options": "Разметка: показать или скрыть дополнительные параметры",
    "Designate, Toggle Blueprint": "Разметка: включить или выключить план",
    "Move view/cursor down (z), aux": "Вид/курсор на уровень ниже, дополнительно",
    "Move view/cursor up (z), aux": "Вид/курсор на уровень выше, дополнительно",
    "Numpad Divide": "Цифровой блок: /",
    "Rooms": "Комнаты",
    "(Strange mood) Building claimed": "(Странное настроение) Здание занято",
    "Plural Noun": "Существительное во множественном числе",
    "Minimum Natural Cave Size": "Минимальный размер природных пещер",
    "Toggle auto-pause on new report.": "Включить или выключить автопаузу при новом отчёте.",
    "E(Copy": "E(Копировать",
    "(0 for unnumbered plural)": "(0 - множественное число без номера)",
    "Site Cap After Civ Creation": "Лимит мест после создания цивилизаций",
    "Page secondary selector down": "Дополнительный выбор: страница вниз",
    "Cavern Layer Passage Density Max": "Максимальная плотность проходов слоя пещер",
    "Mouse-context scrollbar page up": "Полоса прокрутки: страница вверх",
    "Move keyboard cursor up (z), aux": "Курсор клавиатуры вверх (z), дополнительно",
    "Cavern Layer Openness Min": "Минимальная открытость слоя пещер",
    # W3 (2026-11-22, live check 6): count_short now also catches long words cut with a period, a period before a
    # number ("ч. II") and cut words with no period ("Проф")
    "Historical figure #": "Историческая личность #",
    "Historical figure": "Историческая личность",
    "Wilderness sensitivity (less = sooner)": "Чувствительность к глуши (меньше = раньше)",
    "Suite Espagnole Part I": "Испанская сюита, часть I",
    "Suite Espagnole Part II": "Испанская сюита, часть II",
    "Suite Espagnole Part III": "Испанская сюита, часть III",
    "Game frames-per-second cap (default 100)": "Предел кадров в секунду (по умолчанию 100)",
    "Astronomy": "Астрономия",
    "Satisfied for next check": "Удовлетворено до проверки",
    "Workshops": "Мастерские",
    "Historical maps": "Исторические карты",
}

# shorter full-word wordings, applied to every rewritten row
PHRASES = [
    (r"^Мин\. число ", "Минимум "),
    (r"^Макс\. число ", "Максимум "),
    (r"^Минимальное число ", "Минимум "),
    (r"^Максимальное число ", "Максимум "),
]

# measured fields (work/live*_budget.txt: cells) whose rewritten row does not fit: a wording that fits, by the cells
FIT = {}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    left, changed = [], 0
    for path in sorted(glob.glob("data/m1/*.tsv")) + ["data/dict.tsv"]:
        raw = open(path, encoding="utf-8", newline="").read()
        nl = "\r\n" if "\r\n" in raw else "\n"
        lines = raw.split(nl)
        for i, line in enumerate(lines):
            f = line.split("\t")
            if line.startswith("#") or len(f) < 2 or f[0].startswith("@") or "wide" in (f[3] if len(f) > 3 else "").split(","):
                continue
            f += [""] * (6 - len(f))
            en, ru, full = f[0], f[1], f[5]
            if not abbreviated(ru, full, en):
                continue
            new = FIT.get(en) or HAND.get(en) or full or None
            if new is None:
                for pat, rep in PHRASES:
                    ru = re.sub(pat, rep, ru)
                new = ru if not abbreviated(ru, "", en) else None
            if new is None:
                left.append(f"{path}:{i + 1}\t{en}\t{f[1]}")
                continue
            for pat, rep in PHRASES:
                new = re.sub(pat, rep, new)
            if abbreviated(new, "", en):
                left.append(f"{path}:{i + 1}\t{en}\t{new}\t(still abbreviated)")
                continue
            print(f"{en}\t{f[1]}\t-> {new}")
            f[1], f[5] = new, ""
            lines[i] = "\t".join(f[:len(line.split("\t"))])
            changed += 1
        open(path, "w", encoding="utf-8", newline="").write(nl.join(lines))
    print(f"changed {changed}")
    if left:
        print("unresolved:", *left, sep="\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
