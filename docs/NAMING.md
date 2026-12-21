# Naming policy

Changed 2026-11-15 at the user's request. The old rule ("names stay as the game writes them, gloss untranslated") is replaced.

## Decision
A generated name has two parts: the native-language form (`Ubasurmim Fongbezemoth`) and the English gloss (`"Screamswam the Pungent Band"`).
- **English gloss: translate by formula.** It is built from the ~2196 entries of `language_words.txt` and their usage flags; translate the words and the joining shapes, never single names.
- **Native form, every race (dwarves and elves too, changed 2026-11-15 after docs/NAMING_RESEARCH.md): transliterate to Cyrillic.** Search fields still take the stored Latin.
- Ordinary words around a name are translated as before (`стальной короткий меч ...`).

## User decisions (2026-11-15)
- Compounds: translated by formula, following Russian grammar so the result reads naturally (`Anvilcover` -> `Покров Наковальни`), not glued or hyphenated word by word.
- Humans: native form transliterated to Cyrillic, like goblins.
- Inside a sentence a translated gloss stays in the nominative in «» quotes, first word capitalized only (`убит чудовищем «Блеск погребений»`).
- The English translation of a surname is translated too: `Datan Anvilcover` -> `Датан Покров Наковальни`; native `Urist Kadôlgeshud` -> `Урист Кадолгешуд`.
- Personal nicknames capitalize every word (`Покров Наковальни`, `Злая Ведьма Мух`); titles of places, works and books only the first word.

## Sources (read-only)
`data/vanilla/vanilla_languages/objects/`:
- `language_words.txt`: 2196 words. Each word has NOUN (singular and plural), ADJ, VERB and PREFIX forms, plus flags that say where it may stand: FRONT_COMPOUND_NOUN_SING, REAR_COMPOUND_NOUN_SING/PLUR, THE_NOUN_SING, OF_NOUN_PLUR, FRONT_COMPOUND_ADJ, THE_COMPOUND_ADJ, STANDARD_VERB and others. The flags define the gloss shapes (`The X of Y`, `XY the Z`, compounds such as `Screamswam`).
- `language_DWARF/ELF/GOBLIN/HUMAN.txt`: `[T_WORD:ABBEY:kulet]` maps each English word to the native word in that language. A native name is a concatenation of these words, which tells the hook which language it is in.

## Open questions for the formula
- Compounds (`Screamswam`, `Fongbezemoth` -> `scream`+`swam`) need a Russian compound rule or a phrase form.
- Transliteration (hook/src/names.rs `translit`): accents dropped (ô -> о), th т, sh ш, ch ч, kh х, zh ж, ph ф, gh г, ng нг, e at the start э, y й after a vowel else и, j дж, x кс, w у. Search fields and typed text still use the stored Latin text.

## Properties
Display-only: no save data is read or written. Deterministic. The Ctrl+F2 toggle shows the original English.
