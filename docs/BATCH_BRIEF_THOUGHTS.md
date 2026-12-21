# Batch brief: dwarf thoughts

The unit sheet's Thoughts tab shows lines like these:

    He felt love as he was caught up in a new romance.
    She feels tenderness talking with a lover.
    He felt satisfaction after producing a masterwork.

The engine translates them as «<Pronoun> <verb> <emotion> <circumstance>.»:

    Он испытал любовь, увлёкшись новым романом.
    Она испытывает нежность, беседуя с любовником.
    Он испытал удовлетворение после создания шедевра.

The verb (испытал / испытала / испытывает) comes from the engine. You translate two lists. Russian spelling and agreement: https://therules.ru/. Terms must match the Russian DF wiki (dfwk.ru), and emotion names must follow the wiki editor's table exactly.

## Task E: emotion words (`work/thoughts/in/emotion_words.txt`)

Each line is the word the game prints after "felt/feels" (a noun such as «love», or an adjective such as «lustful», «horrified»). `work/thoughts/in/wiki_emotions.tsv` is the wiki editor's emotion table: ID, English emotion name, Russian name, divider.

For every word:
1. Find the wiki emotion it belongs to («lustful» → Lust, «horrified» → Horror, «grumpy» → Grumpiness, «rages/raged» → Rage).
2. Write the wiki's Russian name **in the accusative singular**, as it stands after «испытал» («испытал любовь», «испытал тревогу»). The wiki names were chosen to be distinct from each other, so keep them as they are. Only change the case.

Output `work/thoughts/out/emotions.tsv`: `word<TAB>wiki English name<TAB>accusative`. Words that are verbs (rages, raged, grieves, grieved, panics, panicked) also get one line each.

## Task C: circumstances (`work/thoughts/in/cNN.txt`)

Each line is a circumstance as the game composes it, taken from the DFHack structure captions. Placeholders in brackets are filled by the game:
- `[he]` / `[his]`: the unit's pronoun.
- `[somebody]`, `[deity]`, `[entity]`, `[site]`, `[book]`, `[relative]`, and similar: a name or a short noun phrase.
- `[skill]`, `[quality]`, `[building]`, `[animal]`, and similar: a game word.

For every line, write a Russian adverbial phrase that can follow «Он испытал удовлетворение…»:
- A participle phrase starts with a comma, for example `, беседуя с другом` or `, увлёкшись новым романом`. A prepositional phrase has no comma: `после создания шедевра`, `когда хочет пить`.
- `[he]` / `[his]`: give the masculine and the feminine wording in separate columns. The feminine column is the same as the masculine when nothing changes.
- Other placeholders: keep them as `{1}`, `{2}`… in order of appearance, and put each where the Russian needs it. Add the case the slot must take after a colon: `{1:gen}`, `{1:ins}`. Use the case only for game words that decline (`[skill]`, `[animal]`, `[building]`). Leave names (`[somebody]`, `[deity]`, `[site]`, `[entity]`, `[book]`) bare as `{1}`, because names are shown as is.
- Obvious typos in the source (`nauseated bu the sun`): translate the meaning and copy the English exactly as given.

Output `work/thoughts/out/cNN.tsv`: `english<TAB>ru_m<TAB>ru_f`, one line per input line, in the same order.

Write only your output files. Report anything you were unsure about in `work/thoughts/out/<name>_notes.txt`.
