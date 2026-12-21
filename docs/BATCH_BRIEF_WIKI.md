# Batch brief: align the lexicon with the Russian DF wiki

The user wants our Russian terms to match the Russian Dwarf Fortress wiki (dfwk.ru) and the wiki editor's glossary. Where they differ, **the wiki term wins**. Russian spelling and agreement: https://therules.ru/.

## Input

`work/wiki/in/wN.txt`. Each item:

```
### <english key> | wiki: <wiki term> | category: <wiki category>
<our current lexicon lines for this key, tab-separated>
```

Line formats (tab-separated):
- `n  key  key_plural  gender  12 forms` — noun. Gender: `m`/`f`/`n` + `a` (animate) or `i` (inanimate), e.g. `mi`, `fa`; `pi`/`pa` = plural-only (inanimate/animate). 12 forms separated by `|`: singular nom gen dat acc ins prep, then plural nom gen dat acc ins prep.
- `a  key  lemma  [p|t]` — adjective (masculine nom sg lemma), optional 4th column kept as is.
- `g  key  text` — postmodifier placed after the noun (usually a genitive: «восковницы»).

## Task

For every item, write replacement lines that use the wiki term:
1. Rewrite the `n` line with the wiki term. Keep the key and key_plural columns exactly. Set the gender/animacy of the new word. Give all 12 forms, correctly declined. For a mass noun or a word without a natural plural, repeat the singular forms in the plural slots (as the existing lines do).
2. If the item has an `a` or `g` line, rewrite it to agree with the new noun: `a` = an adjective derived from the wiki word if Russian has a natural one (кровошипник → кровошипниковый), otherwise turn it into `g` with the genitive of the wiki term («цвета…», «махагони»). `g` = genitive of the new term.
3. **Sense check.** Keys are used by the game in several ways: a creature or plant name, a material prefix («bayberry wood» = wood of the bayberry tree, «llama leather»), a gem or stone. If the wiki term names a different thing than our entry (wiki says the tree, our entry is the fruit; wiki «Яблоко» for a tree), choose what the game means by that key in materials and names. Usually that is the plant or creature itself. If you keep our version, say why in the notes file.
4. Capitalization: lexicon forms are lowercase (the engine capitalizes when needed). Write ё where Russian has it.
5. Keep the line count for each key: one output line per input line, unless a conversion from step 2 changes `a` into `g`.

## Output

- `work/wiki/out/wN.tsv`: only the replacement lines, tab-separated, same formats, no `###` headers, no comments.
- `work/wiki/out/wN_notes.txt`: one line per item where you kept our version or were unsure, with the reason.

Do not edit any other file.
