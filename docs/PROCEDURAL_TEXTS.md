# Procedural texts: forgotten beasts, titans, angels, experiments, gods (to do)

Found 2026-11-14 (session 6). Not translated yet.

## Where the text comes from
Not the exe and not the ordinary raws: Lua generators shipped with the game, run at world generation. Read-only source of strings (never edit them):
`D:\SteamLibrary\steamapps\common\Dwarf Fortress\data\vanilla\vanilla_procedural\scripts\generators\`
- `creatures.lua`: creature names (`[NAME:forgotten beast:forgotten beasts:...]`, titans `<subregion> titan`, angels, night creatures, experiments: `experiment_description`, `angel_description`), FAMILY phrases ("it appears to be closely related to every other of its kind").
- `creatures/shared_info.lua` (~7000 lines): description pieces. Body: `" It has a "` + part, `" It has a long, swinging trunk"`, `" It has a pair of spindly antennae"`, shells; material: `options.post_mat_adj = "composed of salt"` (ash, mud, vomit, snow, water, grime and filth...); attacks: `"Beware its fire!"`, `"Beware its poisonous sting!"`.
- `creatures/rcp.lua`: random creature profile pieces (base animal shapes).
- `divine.lua`: gods, religions, probably generated titles like "chaos adept", "elf ancient of chaos" (seen English on the world screen).
- `interactions/mythical.lua`: mythical powers/blessings text.

Extraction: `python -I tools/extract_lua.py > work/lua_strings.tsv` -> 575 literals, 498 unique (file, line, text). Most are pieces, not whole sentences: read the code around each to know how they join (`options.end_phrase`, `post_mat_adj`, `has_desc_func`).

## What the player sees (legends, test world region2)
- Page title: `Tharumi ..., "Tharumi Werefiend the Evil Witch of Flies", forgotten beast`.
- Description: `X was a forgotten beast. It was the only one of its kind. A great wolf composed of solid salt. It has large mandibles and it has a bloated body. Beware its poisonous gas! X was associated with caverns and murder.`
- The same descriptions appear in fortress mode when a beast arrives (announcement + unit description).

## Plan
1. Lexicon: forgotten beast, titan, colossus, the base animals of rcp.lua, materials of post_mat_adj, body parts in " It has ..." pieces (check `data/lex/*.tsv` first).
2. Patterns per sentence type (they are split into sentences by the engine): `A great {np} composed of {any}.`, `It has {list}.` (and-joined), `Beware its {np}!`, `{any} was a {tr}.`, `It was the only one of its kind.`, `{any} was associated with {list}.` (spheres: caverns, murder... from divine.lua / raws spheres).
3. Generated titles from divine.lua (`{race} ancient of {sphere}`, `chaos adept`).
4. Golden tests from real legends sentences; live check in region2 legends (tools/legends_tour.py).
Agreement: "It" = the beast, neuter in English; in Russian agree with the species noun (зверь m, тварь f).

## Map of the generators (2026-11-14, second look)
`scripts/init.lua` loads `scripts/generators/`:
- `divine.lua`: divine materials per sphere (`materials.divine.metal/silk.default(sphere)`): names and descriptions of god-made metal and silk; 63 phrases.
- `entities.lua`: angels' equipment (`angel_item_info.*.gen.*`: greaves, skirt, breastplate ... shield) and the vault / mythical guardian entities (`entities.vault_guardian`, `entities.mythical_guardian`).
- `evil.lua`: evil clouds and evil rain (`materials.clouds/rain.default`): names like "... blood rain" and their effects.
- `interactions/`: `blessing.lua`, `curse.lua` (werebeasts, vampires), `disturbance.lua`, `item_power.lua`, `mythical.lua` (87 phrases), `secret.lua` (necromancy secrets: book titles).
- `language.lua`, `items.lua`, `materials.lua`: little or no English text.
Not in Lua: world history, heroes, civilizations/factions, religion and guild names, art forms (music, dance, poetry), site names. These are built by the exe from the language raws (words in `data/vanilla/vanilla_languages/objects/language_*.txt`) and hardcoded templates. Names stay English by policy; the hardcoded template sentences ("X was a forgotten beast.", art form descriptions) must be found in the exe: the plain search for "was the only one of its kind" gave 0 hits, so the sentence is assembled from smaller pieces. Next step: search the exe for short pieces ("only one of", "of its kind", "associated with") with tools that read the dfint msgid list (`build/en_source.tsv`).

## How world history text is built (exe, 2026-11-14)
The exe holds short pieces, not sentences: " the only one of" (1 hit), " devoured " (1), "struck down" (6), "Age of " (11), "Creating " (4), "settled in " (1); "became an enemy of" has 0 hits as one string (built from smaller pieces, e.g. "became" + " an enemy" + " of"). Most of these pieces are not in the dfint msgid list (`build/en_source.tsv`: "of its kind", "became an enemy of" 0 hits), so a per-string dictionary cannot catch them: the game joins the pieces into a sentence and draws it word by word; our running-text join + whole-sentence patterns (`data/patterns_legends.tsv`) is the right layer. The world-generation screen ("Creating X (9 rejected)", "Age of A and B, year 100", "Historical figures: 1429", "An abridged chronicle (N events total):", chronicle lines) uses the same event sentences: one pattern set covers both. To list all pieces: search the exe for printable runs around known words (`grep -a -o -E "[ -~]{0,30}PIECE[ -~]{0,30}"`).

## Inventory of history event pieces (2026-11-14)
`work/history_pieces.txt`: printable runs of the exe that start with an event verb (became, attacked, founded, stole, was, settled, fought, devoured, ruled, constructed, decided to, destroyed, married, composed, wrote, performed, held, ...). Made by:
`grep -a -o -E "[ -~]{3,60}" "Dwarf Fortress.exe" | grep -E "^ ?(became|attacked|...)" | sort -u`
Examples: " became embroiled in a dispute over ", " became infatuated with ", "became the master of", "decided to become a baby-snatcher, opera(ting out of)", " constructed a masterful ", " fought with and subdued ". Each piece is one event type: use the list as the checklist of event shapes for `work/gen_legends.py` (then real sentences from legends pages for golden tests).

## Re-check of open defects with the source-inventory rule (2026-11-14)
- RESOLVED (source found): generated titles on the world screen ("the elf chaos adept", "elf ancient of chaos") were noted as "not in exe or raws". They come from `scripts/generators/interactions/mythical.lua` (~line 250: word lists "adept", "ancient", ...). Translate them from that list (titles of mythical power holders), not per string.
- To re-check next session with the same rule: the 14 wide rows with no short form; colors lost in joined text; art forms (music/dance/poetry descriptions: search the exe pieces "is a form of", "melody", "rhythm"); "Year Old" age line (not a single exe string: built from pieces).

## Session 6, part 5: formula sources (2026-11-14)
- Legends XML export (button "Экспорт XML" in legends; writes `regionN-...-legends.xml` into the game folder: move it to `work/` at once so the install folder stays clean) is the best sample source: art forms with full descriptions (poetic/musical/dance), site and structure types, region types, 66 history event types (`work/legends_event_types.txt`: the checklist of event shapes for `work/gen_legends.py`).
- Art forms: pieces in the exe (`work/artform_missing.txt`, 162 untranslated); patterns from the formula: docs/BATCH_BRIEF_ARTFORMS.md.
- Beasts: `build_description` in creatures/shared_info.lua: docs/BATCH_BRIEF_BEASTS.md.
- Mythical titles: mythical.lua names x sphere words -> data/lex/l027_mythical.tsv (work/gen_mythical.py); engine: a race before a person noun is an apposition (эльф-адепт хаоса).
- Items (masterpieces, artifacts, decorations, images, engravings) and prepared food: exe pieces ("This is a ", "It is made from ", "decorated with", "encircled with bands of ", "studded with", "is adorned with hanging rings of ", "masterfully ...") + item_food.txt (biscuits/stew/roast) + ingredient materials: docs/BATCH_BRIEF_ITEMS.md.
- Site/structure/region types were missing from the lexicon: data/lex/l029_sites.tsv.
Rule for all of these: translate the formula (pieces, tables, slots), never generated samples; samples are tests.
