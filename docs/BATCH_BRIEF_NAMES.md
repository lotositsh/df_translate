# Brief: Russian forms of the name words (language_words.txt), Sonnet subagent. Replace N (1..4).

Dwarf Fortress (Steam 53.17) Russian localization. Every generated name (people, beasts, gods, sites, civilizations, artifacts, wars) has an English gloss built from 2196 English words: compounds (`Anvilcover` = anvil + cover, `Leafsizzled`, `Tinloves`) and phrases (`the Pungent Band`, `The Sheen of Burials`, `the Assault of Daggers`). The hook composes the Russian gloss from your table by fixed rules (docs/NAMING.md):
- compound X+Y: the head is Y as a noun (a noun; an adjective's abstract noun; a verb's verbal noun). X before it as an agreeing adjective (adjective or participle) or after it in the genitive (noun or verbal noun): `Anvilcover` -> `Покров наковальни`, `Feralcudgel` -> `Свирепая дубина`, `Witchfastened` -> `Скрепление ведьмы`, `Axestable` -> `Стойкость топора`, `Soaredbrightness` -> `Взмывшая яркость`.
- `the A N of M`: `Едкая банда`, `Блеск погребений`, `Битва клыков`, `the Battle of Denting` -> `Битва вмятия`, `the Aching Hell` -> `Ноющий ад`.
So every word needs only nominative and genitive forms plus gender. A wrong form is worse than a missing one.

Project root: "D:\Claude work place\DF" (quote paths). Read first: `docs/STYLE.md`, `docs/GLOSSARY.md` (use its terms where the word is a game term), `docs/NAMING.md`. Russian rules: https://therules.ru/. Do NOT consult any existing Russian translation of Dwarf Fortress.

Input: `work/names/in/wN.tsv` (header row, then tab-separated): WORD id, noun_sg, noun_pl, adj, verb forms (inf:3sg:past:pp:ing), prefix, flags (where the game may place the word).
Output: `work/names/out/wN.tsv`, UTF-8, LF, no header, one line per input row, in input order, exactly 8 tab-separated columns:
1. WORD id, copied.
2. noun: `g|nom sg|gen sg|nom pl|gen pl` (g = m/f/n, or p for plural-only nouns), or `-` if the input has no noun.
3. adjective lemma (masculine nominative singular, ends in -ый/-ий/-ой), or `-` if no adj.
4. abstract noun of the adjective: `g|nom|gen` (`stable` -> `f|стойкость|стойкости`, `evil` -> `n|зло|зла`, `black` -> `f|чернота|черноты`), or `-` if no adj.
5. verbal noun of the verb: `g|nom|gen` (`fasten` -> `n|скрепление|скрепления`, `roar` -> `m|рёв|рёва`, `sizzle` -> `n|шипение|шипения`, `swim` -> `n|плавание|плавания`), or `-` if no verb.
6. past participle lemma for the verb's past form used as an adjective (`fastened` -> `скреплённый`, `soared` -> `взмывший`, `cremated` -> `сожжённый`): passive for transitive verbs, active past for intransitive ones; or `-` if no verb.
7. present active participle lemma for the `-ing` form (`aching` -> `ноющий`, `roaring` -> `ревущий`), or `-` if no verb.
8. prefix as an adjective lemma (`after` -> `последующий` or the closest adjective), or `-` if no prefix.

Choice of meaning: these are names of heroes, monsters, fortresses and wars, so prefer the strong, concrete, fantasy-epic sense (band -> банда or лента: pick by how the flags use it; `will` -> воля; `mine` noun -> шахта, verb -> добывать, `mined` -> добытый). One meaning per word, used in all columns where possible. Lowercase everything; letters а-я, ё, space, hyphen only. Multi-word forms are allowed (`n|сломанный клинок|...`) but keep them short.

Validation (mandatory, repeat until 0 errors):
  "D:\Claude work place\DF\.toolchain\venv\Scripts\python.exe" -I "D:\Claude work place\DF\tools\check_names.py" "D:\Claude work place\DF\work\names\out\wN.tsv" "D:\Claude work place\DF\work\names\in\wN.tsv"
Then re-read your genitives and genders once more: the checker cannot see a wrong ending.

Edit only your output file. Write it with a script or the Write tool; do not print the table in your reply.
Reply in English, at most four lines: status; rows; checker result; doubtful words.
