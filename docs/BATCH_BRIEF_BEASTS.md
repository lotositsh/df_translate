# Brief: generated creature descriptions (forgotten beasts, titans, demons, night creatures, experiments), Sonnet subagent

Dwarf Fortress (Steam 53.17) Russian localization. Procedural creatures get an English description at world generation, written by Lua scripts shipped with the game. The player sees it in legends and in fortress mode, e.g.:
- `Tharumi Werefiend the Evil Witch of Flies was a forgotten beast. It was the only one of its kind. A great wolf composed of solid salt. It has large mandibles and it has a bloated body. Beware its poisonous gas! Tharumi was associated with caverns and murder.`
- `Meli was a forgotten beast. It was the only one of its kind. An enormous three-eyed buffalo. It has three long, spiral horns and it undulates rhythmically. Its foxglove hair is very curly. Beware its webs! Meli was associated with caverns, chaos and water.`
The engine splits the paragraph into sentences and matches each one against patterns. A wrong ending is worse than no translation.

Project root: "D:\Claude work place\DF" (quote paths). Read first: `docs/STYLE.md`, `docs/GLOSSARY.md`, `docs/BATCH_BRIEF_PATTERNS.md` (pattern syntax), `docs/PROCEDURAL_TEXTS.md`, and the generator example `work/gen_legends.py`. Russian rules: https://therules.ru/.

## Source (read-only, never edit)
`D:\SteamLibrary\steamapps\common\Dwarf Fortress\data\vanilla\vanilla_procedural\scripts\generators\`:
- `creatures/shared_info.lua`, function `build_description` (~line 6437): sentence 1 = `A` + size (` great`/` gigantic`/` towering`/`n enormous`/` huge`/` very large`/` large`/` very small`/` small`/none) + ` ` + tweak adjectives (`tweaks[..].adj`) + `options.rcp.name_string` (base animal) + `form_desc`/`twisted_desc` + `with_desc` + ` composed of <material>` + `.`; then `has_desc_func` (`" It has ..."`), ` and ` + one entry of `default_desc_adds`/`good_desc_adds`/`evil_desc_adds` (capitalized when it starts a sentence), material lines `post_mat_adj`.
- `creatures/rcp.lua`: base animals (`name_string`).
- `creatures.lua`: forgotten beasts, titans, demons, night creatures, experiments, angels; `experiment_description`, `angel_description`; "Beware its ...!" lines and the sphere list for "X was associated with ...".
- `work/lua_strings.tsv` (from `tools/extract_lua.py`): all literals with file and line.

## Task
1. Read the Lua code and list every piece and how pieces join.
2. Write `work/gen_beasts.py`: it holds Russian tables for every closed set (sizes, tweak adjectives, base animals, form/with phrases, materials, has-phrases, adds, attacks after "Beware its", spheres) and writes `data/patterns_beasts.tsv` (first line a `#` comment) with patterns per sentence shape. Use `{N:@table}` slots (see `Kind::Table` in `hook/src/text.rs` and `@mood` in `data/dict.tsv`) or explicit lines, whichever works.
   Russian shapes: `Огромный волк из твёрдой соли.` (size and adjectives agree with the animal's gender: tables need m/f/n forms or use the lexicon via `{N:np}` if the animal is in `data/lex/*.tsv`), `У него большие жвала и раздутое тело.` (the beast is "оно/он": use `У него`; "it has a bloated body" -> `раздутое тело`), `Берегитесь его ядовитого газа!`, `{1:any} — забытое чудовище.` (`was a`), `Единственный в своём роде.` -> use a gender-free form: `Существо, единственное в своём роде.`, `{1:any} связан со сферами: пещеры, убийство.` (gender-free: `Сферы {1}: пещеры и убийство.` or similar).
3. Also write a sampler in the same script (or `work/sample_beasts.py`) that composes 300 random English sentences the way the Lua does, to `work/beast_sents.txt`, and use the real sentences above too.
4. Register the file: add `data/patterns_beasts.tsv` to the `cat data/patterns.tsv ...` line of `tools/build_dist.sh` and `+ &read("patterns_beasts.tsv")` to the loader line in `hook/src/text.rs` (after the last `&read("patterns_...")`). Another agent may be editing the same two lines for `patterns_artforms.tsv`: re-read the line right before editing and keep both.
5. Golden cases at the end of `tests/golden.tsv` under `# beasts` (re-read the file before appending: another agent appends too).

## Validation
`cd "D:/Claude work place/DF" && sh tools/cargo.sh test --release` must pass. Probe: `cd "D:/Claude work place/DF/hook" && PROBE="D:/Claude work place/DF/work/beast_sents.txt" sh ../tools/cargo.sh test --release probe -- --nocapture` prints `MISS` lines: aim for 0 misses on generated sentences; a slow sentence means too many `any` slots.

Reply in English, at most six lines: patterns; tables; probe misses / total; golden cases; skipped pieces; blockers.
