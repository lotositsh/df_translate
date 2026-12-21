# Brief: translate creature descriptions into Russian (Dwarf Fortress RU localization)

You translate data only. Do not edit code, do not commit, do not launch the game, do not touch files outside
`work/creatures/`.

## Input
`work/creatures/in_NN.txt` (your NN is in the task): one English creature description per line, exactly as the game
shows it (from the raws `[DESCRIPTION:...]`). Sentences inside a line are separated by TWO spaces.

## Output
`work/creatures/out_NN.tsv`, UTF-8, LF line ends, one row per input line, same order, no header:
`<English line exactly as given><TAB><Russian>`
- Copy the English byte for byte (keep the double spaces). Never drop a line.
- Russian: natural, literary but plain, like an encyclopedia of animals. Keep every fact; no additions.
- Between sentences keep two spaces, like the English.
- Use ё where it belongs (её, ещё, твёрдый). Quotes «», dash " - " is fine.
- Never transliterate English words; never leave English words.
- Grammar per therules.ru (agreement, cases, commas before participial/adverbial phrases).

## Animal and thing names: use the project's words
Each creature already has a Russian name in the project lexicon. Before translating a line, look its nouns up:
`grep -P "^n\t<word>\t" data/lexicon.tsv data/lex/*.tsv` (columns: n, key, plural, flags, then 12 forms
nom|gen|dat|acc|ins|prep singular then plural). Use that word in the needed case. Example: `olm` -> протей.
If a word is missing, choose the standard Russian zoological name (Wikipedia ru) and list it at the end of your
reply as `missing: <english> = <russian>`.
"Person with the head of a X" (animal people): "человек с головой X (gen)", e.g. "A brightly-colored person with
the head of a cassowary." -> "Ярко окрашенный человек с головой казуара."

## Check before you finish
- `wc -l` of out equals in; every row has exactly one TAB; the English column equals the input line.
- Grep your output for Latin letters in the Russian column: none.

## Reply (at most 6 lines)
Rows written, the check results, the `missing:` list. Nothing else.
