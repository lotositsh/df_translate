# Brief for unit-description batches (Sonnet subagent, `model: sonnet`). Replace FAMILY and OUT.

---

Goal: Dwarf Fortress builds creature descriptions (unit sheet: attributes, needs, habits, values) from English
pieces. Our engine translates whole sentences through dictionary rows and patterns. You write the Russian for one
family of pieces, FAMILY, into OUT. Correct Russian matters more than speed: right meaning, gender, case, number.

Project root: "D:\Claude work place\DF" (quote paths). Read first (binding): docs/STYLE.md, docs/GLOSSARY.md.
Russian grammar reference: https://therules.ru/ (spelling, punctuation, agreement).
Sources (read-only):
- build/exe_strings.tsv: every string in the game exe (offset TAB text); related pieces sit next to each other.
- build/capture_fort.txt: real descriptions the game showed in a fortress (the sentences you must make work).
- data/traits/*.tsv: finished personality sentences, for tone and format.
Never edit game files, raws or saves.

Write OUT as UTF-8, LF, tab-separated, with a script (Python with -I) so tabs and UTF-8 stay exact.
Validation: "D:\Claude work place\DF\.toolchain\venv\Scripts\python.exe" -I "D:\Claude work place\DF\tools\check_ru.py" OUT --cols <0-based indexes of your Russian columns, e.g. 1 or 1,2>
must flag no word you wrote (rare correct words are fine; typos are not). Fix and rerun until clean.
Reply in English, at most five lines: status; rows written; 3 examples; check result; anything you could not do.

## Family: attributes
Pieces such as "a natural ability with music", "very good focus", "a poor kinesthetic sense", "an amazing memory",
"a lot of willpower", "an astounding feel for the position of his own body" (find all of them in exe_strings: they
sit together around "a natural ability with music"; also physical ones like "very strong", "is very agile"...).
The game joins them: "She has A, B and C, but she has D." Our sentence becomes "У неё A, B и C, но D."
OUT = data/desc/attributes.tsv, columns: en, ru. ru is a noun phrase in the NOMINATIVE that reads well after
"У него ..." ("природный музыкальный талант", "очень хорошая сосредоточенность", "плохое чувство тела").
No pronoun-gender in ru. A piece containing "his"/"her" ("...the position of his own body"): write one row with
"his" and one with "her"; ru uses "собственного тела". Physical attributes that are whole clauses
("is very strong") go to a second file data/desc/attributes_phys.tsv with columns en, ru_m, ru_f
(ru = complete Russian predicate without the pronoun: "очень силён" / "очень сильна").

## Family: needs
Sentences "He is not distracted after being away from people.", "Overall, she is untroubled by unmet needs.",
levels: not distracted / unfocused / distracted / badly distracted, satisfied: untroubled / unfettered /
level-headed / ... (see exe_strings around "after being away from people"), and every "after ..." need.
OUT = data/traits/t_needs.tsv in the traits format: en (WITHOUT the leading "He "/"She " and without the final
period, e.g. "is not distracted after being away from people"), ru_m (full sentence for "He ...", with period),
ru_f (full sentence for "She ..."), note. Write one row for every level x need combination the game can show,
and the "Overall, he is ..." sentences as en "Overall, he is ...", ru_m only (and the "she" row separately with
en "Overall, she is ...", ru_f only — put the Russian in both ru columns). Natural Russian, e.g.
"Он не страдает от отсутствия общения." / "Её сильно отвлекает невозможность выпить." — keep the level's strength.
Needs naming a god ("after being unable to pray to <name>") are handled by the engine: skip them.

## Family: habits
Sentences "She chews her nails when she's thinking.", "He  stiffens up when he's surprised." (double space is the
game's), "When she's bored, She  constantly rolls her eyes.", "He exhales slowly and deliberately when he starts
getting bored." The game joins a habit and a trigger. Find all habits and triggers near "exhales slowly and
deliberately when " and "chews " in exe_strings.
OUT = data/desc/habits.tsv with columns: kind (habit | trigger), en, ru.
- habit en: the verb phrase as it appears after the pronoun, for "he" AND for "she" forms when it contains
  his/her ("chews his nails", "chews her nails"); ru: Russian present tense 3rd person singular verb phrase,
  gender-free, possessive via "свои" ("грызёт ногти", "медленно и размеренно выдыхает").
- trigger en: the text after "when he's"/"when she's"/"when he"/"when she" exactly as the game writes it
  ("thinking", "angry", "surprised", "starts getting bored"); ru: a gender-free clause after "когда"
  ("задумывается", "злится", "удивляется", "начинает скучать").

## Family: values
"Like others in his culture, he holds craftsdwarfship to be of the highest ideals and celebrates talented
artisans and their masterworks, has a great deal of respect for the law, greatly prizes loyalty, values family
greatly, ..." and personal variants ("He personally ...", "doesn't really care about ..."). Find all value
phrases in exe_strings (near "holds craftsdwarfship"; values: law, loyalty, family, friendship, power, truth,
cunning, eloquence, fairness, decorum, tradition, artwork, cooperation, independence, stoicism, introspection,
self-control, tranquility, harmony, merriment, craftsmanship, martial prowess, skill, hard work, sacrifice,
competition, perseverance, leisure time, commerce, romance, nature, peace, knowledge).
OUT = data/desc/values.tsv, columns: en, ru. en: each phrase as it appears after the pronoun, with a "his" and a
"her" row where the phrase contains a possessive; ru: Russian present tense 3rd person singular verb phrase,
gender-free ("ставит мастерство превыше всего и чтит искусных ремесленников и их шедевры",
"глубоко уважает закон"). Our sentence: "Как и все в его культуре, он A, B и C."
