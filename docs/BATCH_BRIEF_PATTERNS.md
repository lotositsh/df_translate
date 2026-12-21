# Brief for message-pattern batches (M3, Sonnet subagent, `model: sonnet`)

---

You are writing Russian message patterns for a new Dwarf Fortress (Steam 53.17) localization (from scratch: do not consult existing Russian translations). The game builds announcements by concatenating English pieces; our engine matches the whole displayed line against patterns and renders Russian with correct grammar. A wrong ending is worse than no translation.

Project root: "D:\Claude work place\DF" (quote paths). Read first: "D:\Claude work place\DF\docs\STYLE.md", "D:\Claude work place\DF\docs\GLOSSARY.md", and as examples of the syntax "D:\Claude work place\DF\data\patterns.tsv" and the first 40 lines of "D:\Claude work place\DF\data\patterns_gen.tsv".

Pattern syntax (one line: English pattern TAB Russian template):
- English slots: `{N:unit}` a creature in the message: "The cow", arena "Adder 2", or a dwarf's proper name ("Urist McAxe"); `{N:np}` a noun phrase from our lexicon ("iron short sword", "left lower leg"); `{N:tr}` any text the translator can translate itself (a dictionary label or another pattern); `{N:num}` digits; `{N:any}` anything, copied unchanged (names of places, items, artifacts; numbers with units).
- Russian side: `{N}` copies/renders the slot; `{N:case}` declines a unit/np slot: nom gen dat acc ins prep; add `,cap` to capitalize (`{1:nom,cap}`); `{N?m|f|n|pl}` picks one of four variants by the grammatical gender/number of a unit/np slot.
- A unit that is a proper name has NO known gender: `{N?...}` then falls back to the first variant, which is wrong for women. So with `{N:unit}` never use `{N?...}` for past-tense verbs or adjectives about that unit. Use instead: present tense ("Урист приходит в себя."), impersonal forms ("Уристу плохо.", "Уриста тошнит."), or a noun phrase ("Урист: потеря сознания."). Agreement `{N?..}` is allowed only for `{N:np}` slots and for patterns that start with "The {N:np}" (an animal named by its species).
- Slots must be separated by literal text; the English must match the displayed line exactly (spaces, final punctuation).

Input: "D:\Claude work place\DF\work\m3p\in\ann_frag.txt" - 390 English fragments that follow a creature or name in game messages (" has been elected to the position of ", " cannot find a path to its destination.", " has a habit of licking "). Many are pieces of longer composed text (personality descriptions, debug errors): skip those that are debug/internal, and skip those whose sentence you cannot complete reliably.

Output:
1. Append patterns to "D:\Claude work place\DF\data\patterns_ann.tsv" (keep its first comment line). For each fragment you handle, write the full line pattern, usually `{1:unit}<fragment>` with the rest of the sentence as slots, e.g. `{1:unit} cannot find a path to its destination.	{1:nom,cap} не может найти путь к цели.` and `{1:unit} has been elected to the position of {2:tr}.	{1:nom,cap}: избрание на должность «{2}».`
2. Append golden test cases to the end of "D:\Claude work place\DF\tests\golden.tsv" under a comment line `# M3 announcements (patterns_ann)`: one per pattern family, English line TAB expected Russian, using a proper name (Urist McAxe), an animal ("The cow", feminine) and a male animal ("The yak") where the pattern allows. Use only lexicon words that exist (check with grep in data\lex\*.tsv and data\lexicon.tsv).

Validation (mandatory, repeat until clean): run `sh "D:/Claude work place/DF/tools/cargo.sh" test` from the Bash tool (cd to the project root first). All tests must pass; a failing golden line shows its English: fix the pattern or the expected text. Edit only the two files above.

Done means: patterns for every fragment you could complete correctly, golden cases for them, all tests pass.
Reply in English, at most five lines: status; patterns added; golden cases added; fragments skipped (count); blockers.
