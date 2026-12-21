# Batch brief: help and tutorial sentences

Dwarf Fortress Russian localization. The game's help popups and guides ("?" button, first-visit popups, tutorial) are laid out word by word; the hook joins the words back into text and translates it sentence by sentence. The dictionary holds most of this text as whole paragraphs (`data/m1/sm001-004.tsv`, `data/m1/sp001.tsv`, `data/m1/s0*.tsv`, with color tags like `[C:6:0:1]`), so single sentences are not found. Your job: one dictionary row per sentence.

Russian spelling and agreement: https://therules.ru/. Style: `docs/STYLE.md`. Terms: use the terms our dictionary already uses (grep `data/dict.tsv` and `data/m1/*.tsv` for the English word; e.g. Stockpile = склад, Work detail = наряд, Manager = управляющий, Militia Commander = командир ополчения). If a paragraph that contains the sentence is already translated, reuse its wording for that sentence.

## Input
`work/help/in/hN.txt`: one English sentence per line, color tags already removed.
Some lines are artifacts of how they were extracted: a heading glued to the text (`AbandonedYour settlement has been abandoned.`, `(1 of 8)Your view is ...`) or several menu labels glued together. For a glued heading, translate only the real sentence and use the sentence without the heading as the key (`Your settlement has been abandoned.`). Skip lines that are only glued labels or error messages with file names.

## Output
`work/help/out/hN.tsv`: tab-separated `english<TAB>russian`, one sentence per row, no header. English exactly as in the input (or with the glued heading removed). Russian: one sentence, ending punctuation kept, no color tags, no quotes added. Keep the English capitalized game terms as ordinary Russian words (lowercase unless a sentence starts with them).

Do not edit any other file.
