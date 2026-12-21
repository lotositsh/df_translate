# Batch brief: short forms for wide interface rows

Dwarf Fortress Russian localization. Interface strings are drawn in fields sized for the English text. Each row below has a natural Russian translation (`ru_full`) that is longer than the English, so today the game shows **English** whenever the field has no spare room. English on screen is a bug. Give every row a short Russian form that fits.

Russian spelling and agreement: https://therules.ru/. Style rules: `docs/STYLE.md` (read it first, especially the abbreviation rules).

## Input

`work/short/in/wN.tsv`, one row per line, tab-separated: `english`, `max cells` (the English length), `ru_full`.

## Task

For every row write a short Russian form, **at most `max cells` characters** (spaces and punctuation count; Cyrillic letters count one each):
1. First try a shorter synonym or a shorter wording with the same meaning (`Оставить стену` -> `Не трогать` is wrong in meaning; `Огромный профиль` -> `Огромн. профиль` keeps it).
2. Then abbreviate per STYLE.md: cut on a consonant, add a period, keep at least four letters before the period unless the abbreviation is a common one (`макс.`, `мин.`, `ур.`, `доп.`, `см.`, `шт.`, `ед.`, `вкл.`, `выкл.`). Never cut to one letter, never drop the period.
3. Keep game codes as they are: directions in brackets use the Russian letters already in `ru_full` (С, Ю, З, В), numbers, `%`, `[...]`, keys.
4. Keep the meaning of a verb button as a verb (`Признать отсутствие радости` -> `Признать: нет радости` if it fits).
5. If nothing readable fits (very short English such as `Door` -> 4 cells), write the best readable form that fits; only if that is impossible, write `-` in the short column.
6. Same English word in several rows: use the same short form everywhere.

## Output

`work/short/out/wN.tsv`: one line per input row, same order, tab-separated: `english`, `short`. Nothing else: no headers, no comments.
Before finishing, check every short form with a script: its length must be <= max cells. Fix any row that is longer.

Do not edit any other file.
