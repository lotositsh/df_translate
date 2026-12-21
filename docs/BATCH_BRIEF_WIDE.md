# Brief for the wide-row pass (Sonnet subagent, `model: sonnet`). Replace FILES.

---

Goal: in the accepted Russian translation of Dwarf Fortress interface labels, many rows are flagged `wide`: the natural Russian (column ru_full) is longer than the English, so the game shows English where the field has no extra room. Find, for as many of these rows as possible, a correct Russian label that fits the English length, so players see Russian.

Project root: "D:\Claude work place\DF" (quote paths). Read first (binding): "D:\Claude work place\DF\docs\STYLE.md" (allowed abbreviations, recurring patterns) and "D:\Claude work place\DF\docs\GLOSSARY.md".
Files to edit in place: FILES (UTF-8, LF, tab-separated: en, ru, budget, flags, note, ru_full). Touch only rows whose flags column contains `wide`; change only their ru and flags cells.

For each wide row: write a Russian label with no more characters than en (count characters, not bytes): a shorter synonym, a shorter wording, dropping a filler word, a noun instead of a phrase, or one of the common abbreviations listed in STYLE.md. Keep the meaning exact and the grammar correct; never invent abbreviations, never cut words, never change gender or case to save space. If you find one: put it into ru, remove `wide` from flags (keep any other flag), keep ru_full. If no correct short label exists, leave the row unchanged.

Validation (mandatory): python -I "D:\Claude work place\DF\tools\check.py" on your files must report 0 errors, and "D:\Claude work place\DF\.toolchain\venv\Scripts\python.exe" -I "D:\Claude work place\DF\tools\check_ru.py" <your files> --cols 1 must not flag any word you wrote (rare correct words are fine, typos are not). Write with a script so tabs and UTF-8 stay exact.
Reply in English, at most four lines: status; rows changed / rows left wide; 3 examples (en -> ru); check result.
